"""사운드하트 음성 — 한 줄을 통째로 읽는 신경망 낭독.

왜 이렇게 만드나
- 예전에는 한 줄을 문장부호로 2~3토막 내어 **따로 합성해 이어 붙였습니다**. 토막마다 억양이
  새로 시작하니 문장이 끊기고, 톤을 -14%·-5Hz 로 눌러 늘어지고, 마스터링에서 3.2k·7.2k 를
  깎아 먹먹하게 들렸습니다(사용자 지적: "AI 목소리 너무 이상해").
- 지금은 ① 지문(*...*)만 걷어 내고 ② **한 줄을 한 번에** 합성해 문장 안 억양이 자연스럽고
  ③ 속도·음높이는 사람이 말하는 범위(-8% 이내, 음높이 0)로만 주고 ④ 마스터링은 존재감을
  살리는 얕은 보정(고역 살짝, 약한 디에서, 라이트 컴프레션, 라우드니스)만 겁니다.
- 엔진은 두 가지입니다.
  1) edge-tts — 키 없이 쓰는 한국어 신경망 음성(기본). 발음이 정확하고 2~3초에 만들어집니다.
  2) Gemini TTS(오리건 릴레이 경유) — 감정 연기가 좋지만 문장당 10~40초가 걸려 기본은 꺼 둡니다
     (SH_TTS_ENGINE=gemini 로만 켜집니다). 실패하면 edge 로 조용히 내려갑니다.
- 같은 줄·같은 설정은 ① 저장소에 미리 만들어 둔 대표작 음성(voice/) ② 메모리 ③ 임시디스크
  순서로 돌려주므로, 첫 클릭에도 기다림이 없습니다.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import io
import os
import re
import shutil
import subprocess
import time
import wave
from collections import OrderedDict

VOICES = {
    "ko-KR-SunHiNeural": {"label": "선희 · 다정한 여성", "gender": "f", "default": True, "gemini": "Aoede"},
    "ko-KR-InJoonNeural": {"label": "인준 · 차분한 남성", "gender": "m", "gemini": "Charon"},
    "ko-KR-HyunsuMultilingualNeural": {"label": "현수 · 낮고 깊은 남성", "gender": "m", "gemini": "Fenrir"},
}

# 톤 = 장면 분위기. (rate %, pitch Hz, volume %) — 사람이 말할 때의 범위를 넘지 않게 둡니다.
# 음높이를 크게 내리면 남의 목소리를 흉내 낸 것처럼 들려서 0~-2Hz 안에서만 움직입니다.
TONES = {
    "warm": {"rate": -3, "pitch": 0, "volume": 0, "label": "다정하게", "gem": "warm, affectionate and intimate"},
    "calm": {"rate": -5, "pitch": 0, "volume": -1, "label": "차분하게", "gem": "calm, low and unhurried"},
    "sleepy": {"rate": -8, "pitch": -1, "volume": -2, "label": "나른하게(ASMR)", "gem": "sleepy, whisper-soft ASMR"},
    "narrate": {"rate": -4, "pitch": -1, "volume": -1, "label": "낭독", "gem": "gentle storytelling"},
    "love": {"rate": -3, "pitch": 1, "volume": 0, "label": "설레는 마음", "gem": "shy, warm and fluttery"},
    "sad": {"rate": -6, "pitch": -1, "volume": -2, "label": "조용히 가라앉아", "gem": "quiet, sad and tender"},
    "play": {"rate": 2, "pitch": 2, "volume": 2, "label": "장난스럽게", "gem": "playful and teasing"},
}

MAX_CHARS = 420
PRESET_VERSION = "v2"          # 마스터링·발성 방식을 바꾸면 올립니다(미리 만든 음성 무효화).
_MEM: OrderedDict[str, bytes] = OrderedDict()
_MEM_MAX = 300
_MEM_BYTES_MAX = 24 * 1024 * 1024      # 512MB 인스턴스 — 메모리 캐시는 24MB까지만
_MEM_ITEM_MAX = 400 * 1024             # 한 개 상한(420자 낭독은 보통 40~120KB)
_MEM_BYTES = 0
_LOCKS: dict[str, asyncio.Lock] = {}
_SYNTH_SEM = asyncio.Semaphore(2)      # 동시 합성 2개 — 512MB 에서 메모리·CPU 폭주를 막습니다
PLAY = {"neural": 0, "browser": 0, "last": "", "fails": 0}   # 휴대폰에서 실제로 무엇이 울렸는지

GEMINI_TTS_MODEL = os.environ.get("SH_TTS_MODEL") or "gemini-2.5-flash-preview-tts"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cache_dir() -> str:
    d = os.environ.get("SH_TTS_DIR") or os.path.join(ROOT, ".data", "tts")
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        pass
    return d


def preset_dirs() -> list[str]:
    """저장소에 함께 올린 대표작 음성 폴더(배포해도 사라지지 않는 곳)."""
    env = os.environ.get("SH_TTS_PRESET_DIR")
    return [env] if env else [os.path.join(ROOT, "voice")]


# ---------------------------------------------------------------- text
_STAGE = re.compile(r"\*[^*]*\*|\([^)]{0,40}(?:웃|바라|고개|숨|손|눈|입|말|걷|앉|일어|돌아|내밀|들|씀|흔)[^)]{0,40}\)")


def clean_text(text: str) -> str:
    """지문은 소리 내지 않는다. 꾸밈 기호만 걷어 낸다."""
    t = str(text or "")
    t = re.sub(r"\*[^*]*\*", " ", t)
    t = re.sub(r"（[^）]*）", " ", t)
    t = re.sub(r"\[[^\]]*\]", " ", t)
    t = _STAGE.sub(" ", t)
    t = t.replace("“", "").replace("”", "").replace("‘", "").replace("’", "").replace('"', "")
    t = re.sub(r"[#*_`>{}|]", " ", t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\s*([,\.!?…~])\s*", r"\1 ", t)
    return t.strip()[:MAX_CHARS]


# ---------------------------------------------------------------- 엔진
def _ffmpeg() -> str:
    p = shutil.which("ffmpeg")
    if p:
        return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return ""


def _run_async(coro):
    """동기 코드(FastAPI 스레드풀·스크립트) 어디서 불려도 asyncio 루프를 만들어 돌린다."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    # 이미 도는 루프 안이면 별도 스레드에서 실행
    import concurrent.futures
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
        return ex.submit(asyncio.run, coro).result()


def _edge_one(text: str, voice: str, rate: str, pitch: str, volume: str, timeout: float = 20) -> bytes | None:
    try:
        import edge_tts
    except Exception:
        return None

    async def _run():
        comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, volume=volume)
        buf = bytearray()
        async for chunk in comm.stream():
            if chunk.get("type") == "audio":
                buf.extend(chunk["data"])
        return bytes(buf) if len(buf) > 400 else None

    async def _guarded():
        return await asyncio.wait_for(_run(), timeout=timeout)

    try:
        return _run_async(_guarded())
    except Exception:
        return None


_LAST: dict = {"gemini": "", "ms": 0}


def _gemini_one(text: str, voice: str, tone: str, timeout: float = 25) -> bytes | None:
    """Gemini TTS — 감정 연기가 들어간 PCM(24kHz) 을 돌려준다. 실패하면 None."""
    key = (os.environ.get("GEMINI_API_KEY") or os.environ.get("SH_GEMINI_API_KEY") or "").strip()
    if not key:
        return None
    base = (os.environ.get("SH_GEMINI_BASE_URL") or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
    style = TONES.get(tone, TONES["warm"]).get("gem", "warm")
    gvoice = VOICES.get(voice, VOICES["ko-KR-SunHiNeural"]).get("gemini", "Aoede")
    prompt = (f"Read the following Korean line aloud as a character in a romance audio drama. "
              f"Style: {style}, very natural acting, soft breath, small pauses, intimate close-mic tone, "
              f"never like a news announcer or audiobook narrator. Line: {text}")
    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": gvoice}}},
        },
    }
    import json
    import urllib.error
    import urllib.parse
    import urllib.request
    url = f"{base}/models/{GEMINI_TTS_MODEL}:generateContent?key={urllib.parse.quote(key)}"
    headers = {"Content-Type": "application/json"}
    token = (os.environ.get("SH_RELAY_TOKEN") or "").strip()
    if token:
        headers["x-aica-relay"] = token
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            payload = json.loads(r.read().decode("utf-8"))
        parts = (((payload.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
        for p in parts:
            inline = p.get("inlineData") or p.get("inline_data") or {}
            data = inline.get("data")
            if data:
                _LAST["gemini"] = ""
                _LAST["ms"] = int((time.time() - t0) * 1000)
                return base64.b64decode(data)
        _LAST["gemini"] = "no-audio: " + json.dumps(payload, ensure_ascii=False)[:220]
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", "ignore")[:220]
        except Exception:
            pass
        _LAST["gemini"] = f"HTTP {e.code} {body}"
    except Exception as e:
        _LAST["gemini"] = f"{type(e).__name__}: {str(e)[:160]}"
    _LAST["ms"] = int((time.time() - t0) * 1000)
    try:
        print(f"[tts] gemini 실패({_LAST['ms']}ms): {_LAST['gemini'][:180]}", flush=True)
    except Exception:
        pass
    return None


def _mp3_to_pcm(data: bytes, sample_rate: int = 24000) -> bytes:
    ff = _ffmpeg()
    if not ff:
        return b""
    try:
        p = subprocess.run([ff, "-v", "error", "-i", "pipe:0", "-f", "s16le", "-ac", "1",
                            "-ar", str(sample_rate), "pipe:1"],
                           input=data, capture_output=True, timeout=60)
        return p.stdout if p.returncode == 0 else b""
    except Exception:
        return b""


def _trim_pcm(pcm: bytes, sample_rate: int = 24000, thresh: int = 120) -> bytes:
    """앞뒤의 군더더기 무음을 잘라낸다(edge-tts 가 붙이는 0.5초 안팎의 여백)."""
    if not pcm:
        return pcm
    import array
    a = array.array("h")
    try:
        a.frombytes(pcm[: len(pcm) // 2 * 2])
    except Exception:
        return pcm
    win = max(1, sample_rate // 100)  # 10ms
    n = len(a)
    if n < win * 4:
        return pcm
    first, last = 0, n
    for i in range(0, n - win, win):
        if max(abs(x) for x in a[i:i + win:4]) > thresh:
            first = max(0, i - win)
            break
    for i in range(n - win, 0, -win):
        if max(abs(x) for x in a[i:i + win:4]) > thresh:
            last = min(n, i + win * 2)
            break
    return _fade(a[first:last])


def _fade(a) -> bytes:
    """5ms 페이드 인/아웃으로 조각 경계의 딱딱한 소리를 없앤다."""
    import array
    n = len(a)
    if n < 400:
        return a.tobytes()
    k = 120
    out = array.array("h", a)
    for i in range(k):
        g = i / k
        out[i] = int(out[i] * g)
        out[n - 1 - i] = int(out[n - 1 - i] * g)
    return out.tobytes()


def _silence(ms: int, sample_rate: int = 24000) -> bytes:
    return b"\x00\x00" * int(sample_rate * ms / 1000)


def _pcm_to_wav(pcm: bytes, sample_rate: int = 24000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(pcm)
    return buf.getvalue()


# 사람 목소리를 살리는 최소 보정만 — 먹먹하게 만드는 컷과 인공 잔향은 넣지 않습니다.
MASTER_CHAIN = (
    "highpass=f=70,"
    "equalizer=f=150:t=q:w=1.0:g=1.4,"          # 가슴을 울리는 아주 얕은 온기
    "equalizer=f=420:t=q:w=1.2:g=-0.8,"         # 코맹맹이만 살짝
    "equalizer=f=2700:t=q:w=1.4:g=0.8,"         # 말소리 존재감
    "equalizer=f=6800:t=q:w=1.8:g=-1.2,"        # 치찰음만 부드럽게
    "acompressor=threshold=0.12:ratio=2.2:attack=10:release=170,"
    "loudnorm=I=-16:TP=-1.5:LRA=7"
)


def _master(wav: bytes, mp3: bool = True) -> bytes:
    ff = _ffmpeg()
    if not ff:
        return wav
    cmd = [ff, "-v", "error", "-f", "wav", "-i", "pipe:0", "-af", MASTER_CHAIN, "-ar", "24000", "-ac", "1"]
    cmd += ["-c:a", "libmp3lame", "-b:a", "96k", "-f", "mp3", "pipe:1"] if mp3 else ["-f", "wav", "pipe:1"]
    try:
        p = subprocess.run(cmd, input=wav, capture_output=True, timeout=90)
        if p.returncode == 0 and len(p.stdout) > 800:
            return p.stdout
    except Exception:
        pass
    return wav


# ---------------------------------------------------------------- 설정
def params(voice: str | None, tone: str | None):
    v = voice if voice in VOICES else next(k for k, x in VOICES.items() if x.get("default"))
    preset = TONES.get((tone or "warm").strip(), TONES["warm"])
    return v, preset


def _offset(value: str, limit: int = 40) -> int:
    """'1.25배속'·'+25%'·'-40Hz' 같은 값을 정수 퍼센트로. 부호를 존중하고 범위만 제한합니다."""
    raw = str(value or "").strip()
    if not raw:
        return 0
    m = re.search(r"[-+]?\d+(?:\.\d+)?", raw)
    if not m:
        return 0
    try:
        num = float(m.group(0))
    except Exception:
        return 0
    # '1.25' 처럼 배속을 그대로 보낸 경우(1.25배속 = +25%)
    if 0.5 <= abs(num) <= 3 and ("." in m.group(0) or re.search(r"\d\s*(x|배)", raw, re.I)):
        num = (abs(num) - 1) * 100 * (1 if num >= 0 else -1)
    return max(-limit, min(limit, int(round(num))))


def _prosody(tone: str, rate: str = "", pitch: str = "") -> tuple[str, str, str]:
    p = TONES.get(tone, TONES["warm"])
    r = max(-18, min(30, p["rate"] + _offset(rate, 30)))
    pt = max(-12, min(12, p["pitch"] + _offset(pitch, 12)))
    return f"{r:+d}%", f"{pt:+d}Hz", f"{p['volume']:+d}%"


def _key(text: str, voice: str, tone: str, rate: str = "", pitch: str = "", engine: str = "") -> str:
    """캐시 키 — 출력에 영향을 주는 값(엔진 포함)을 모두 넣습니다. 개행·특수문자는 해시 안으로만."""
    raw = f"{voice}|{tone}|{PRESET_VERSION}|{rate}|{pitch}|{(engine or '').strip().lower()}|{text}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:40]


def _preset_key(text: str, voice: str, tone: str) -> str:
    """1.0배속 기본 음성 — 저장소에 미리 만들어 둔 파일 이름."""
    raw = f"{voice}|{tone}|{PRESET_VERSION}|{text}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:40]


def _engine_order(engine: str) -> list[str]:
    """기본은 edge-tts.

    Gemini TTS 는 문장당 10~40초가 걸려(오리건 릴레이) 실시간 재생에 쓰지 않습니다.
    SH_TTS_ENGINE=gemini 로만 켭니다.
    """
    forced = (engine or os.environ.get("SH_TTS_ENGINE") or "auto").strip().lower()
    if forced == "gemini":
        return ["gemini", "edge"] if time.time() >= _GEMINI_DOWN_UNTIL else ["edge"]
    return ["edge"]


_GEMINI_DOWN_UNTIL = 0.0


def _lookup_preset(pkey: str) -> bytes | None:
    for d in preset_dirs():
        try:
            path = os.path.join(d, pkey + ".mp3")
            if os.path.exists(path) and os.path.getsize(path) > 800:
                return open(path, "rb").read()
        except Exception:
            continue
    return None


# ---------------------------------------------------------------- 합성
async def synth(text: str, voice: str = "", tone: str = "warm",
                rate: str = "", pitch: str = "", engine: str = "") -> tuple[bytes | None, str, int]:
    """(MP3 bytes, 사용한 경로, 문장 수). 실패하면 (None, '', 0)."""
    line = clean_text(text)
    if not line:
        return None, "", 0
    v, _ = params(voice, tone)
    tone = (tone or "warm").strip()
    if tone not in TONES:
        tone = "warm"
    r, pt, vol = _prosody(tone, rate, pitch)
    no_speed = not _offset(rate, 30) and not _offset(pitch, 12)
    eng_key = (engine or os.environ.get("SH_TTS_ENGINE") or "auto").strip().lower()
    key = _key(line, v, tone, "" if no_speed else r, "" if no_speed else pt, eng_key)

    hit = _MEM.get(key)
    if hit:
        _MEM.move_to_end(key)
        return hit, "cache", 1

    if no_speed:
        preset = _lookup_preset(_preset_key(line, v, tone))
        if preset:
            _remember(key, preset)
            return preset, "preset", 1

    path = os.path.join(cache_dir(), key + ".mp3")
    try:
        if os.path.exists(path) and os.path.getsize(path) > 800:
            data = open(path, "rb").read()
            _remember(key, data)
            return data, "cache", 1
    except Exception:
        pass

    lock = _LOCKS.setdefault(key, asyncio.Lock())
    async with lock:
        hit = _MEM.get(key)
        if hit:
            return hit, "cache", 1
        data, used = None, ""
        try:
            # 합성은 인스턴스 전체에서 2개까지만 — 넘치는 요청은 기다렸다가 실패하면 503
            await asyncio.wait_for(_SYNTH_SEM.acquire(), timeout=25)
        except asyncio.TimeoutError:
            return None, "busy", 0
        try:
            for eng in _engine_order(engine):
                try:
                    data, used = await _build(line, v, tone, eng, r, pt, vol)
                except asyncio.TimeoutError:
                    data, used = None, ""
                except Exception:
                    data, used = None, ""
                if data:
                    break
                if eng == "gemini":
                    globals()["_GEMINI_DOWN_UNTIL"] = time.time() + 600
        finally:
            _SYNTH_SEM.release()
        if not data:
            return None, "", 0
        try:
            with open(path, "wb") as f:
                f.write(data)
        except Exception:
            pass                       # 디스크가 막혀도 음성은 정상으로 내려줍니다
        _remember(key, data)
        return data, used, 1


async def _build(line: str, voice: str, tone: str, engine: str,
                 rate: str, pitch: str, volume: str) -> tuple[bytes | None, str]:
    """한 줄을 통째로 합성하고 한 번만 마스터링합니다(문장 토막내기 없음)."""
    if engine == "gemini":
        raw = await asyncio.to_thread(_gemini_one, line, voice, tone)
        if not raw:
            return None, ""
        pcm = raw if raw[:2] not in (b"\xff\xfb", b"\xff\xf3") else _mp3_to_pcm(raw)
        if not pcm:
            return None, ""
        out = await asyncio.to_thread(_master, _pcm_to_wav(_trim_pcm(pcm)), True)
        return (out, "gemini") if out else (None, "")

    mp3 = await asyncio.to_thread(_edge_one, line, voice, rate, pitch, volume)
    if not mp3:
        return None, ""
    if not _ffmpeg():
        return mp3, "edge"
    pcm = _mp3_to_pcm(mp3)
    if not pcm:
        return mp3, "edge"
    out = await asyncio.to_thread(_master, _pcm_to_wav(_trim_pcm(pcm)), True)
    return (out, "edge+master") if out else (mp3, "edge")


def _remember(key: str, data: bytes):
    """메모리 캐시 — 개수와 바이트를 함께 제한합니다(512MB 인스턴스 보호)."""
    global _MEM_BYTES
    if not data or len(data) > _MEM_ITEM_MAX:
        return
    old = _MEM.pop(key, None)
    if old:
        _MEM_BYTES -= len(old)
    _MEM[key] = data
    _MEM_BYTES += len(data)
    while _MEM and (len(_MEM) > _MEM_MAX or _MEM_BYTES > _MEM_BYTES_MAX):
        _, v = _MEM.popitem(last=False)
        _MEM_BYTES -= len(v)
    while len(_LOCKS) > 400:              # 끝난 락은 정리(무한 증가 방지)
        k = next(iter(_LOCKS))
        if not _LOCKS[k].locked():
            _LOCKS.pop(k, None)
        else:
            break


def stats() -> dict:
    d = cache_dir()
    try:
        files = [f for f in os.listdir(d) if f.endswith(".mp3")]
        size = sum(os.path.getsize(os.path.join(d, f)) for f in files)
    except Exception:
        files, size = [], 0
    presets = 0
    for pd in preset_dirs():
        try:
            presets += len([f for f in os.listdir(pd) if f.endswith(".mp3")])
        except Exception:
            pass
    return {"voices": len(VOICES), "memory": len(_MEM), "memory_bytes": _MEM_BYTES,
            "disk_files": len(files), "disk_bytes": size,
            "presets": presets, "preset_version": PRESET_VERSION,
            "engine": (os.environ.get("SH_TTS_ENGINE") or "auto"), "ffmpeg": bool(_ffmpeg()),
            "gemini_tts": bool((os.environ.get("GEMINI_API_KEY") or "").strip()),
            "play": dict(PLAY)}


def note_play(path: str, ok: bool = True, err: str = "") -> dict:
    """화면이 알려 준 실제 재생 경로를 모읍니다(휴대폰에서 신경망 음성이 울렸는지 확인용)."""
    k = "neural" if path != "browser" else "browser"
    PLAY[k] = int(PLAY.get(k, 0)) + 1
    if not ok:
        PLAY["fails"] = int(PLAY.get("fails", 0)) + 1
    PLAY["last"] = f"{time.strftime('%H:%M:%S')} {k}{' 실패' if not ok else ''} {err[:80]}"
    try:
        print(f"[tts] play {PLAY['last']}", flush=True)
    except Exception:
        pass
    return dict(PLAY)


def duration_of(data: bytes) -> float:
    """MP3 길이(초). ffprobe 가 있으면 그것으로, 없으면 ffmpeg 안내문에서 읽는다."""
    if not data:
        return 0.0
    import tempfile
    tmp = ""
    try:
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            f.write(data)
            tmp = f.name
        probe = shutil.which("ffprobe")
        if probe:
            p = subprocess.run([probe, "-v", "error", "-show_entries", "format=duration",
                                "-of", "csv=p=0", tmp], capture_output=True, timeout=30)
            try:
                return float(p.stdout.decode().strip() or 0)
            except Exception:
                pass
        ff = _ffmpeg()
        if ff:
            p = subprocess.run([ff, "-i", tmp], capture_output=True, timeout=30)
            m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", p.stderr.decode("utf-8", "ignore"))
            if m:
                return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    except Exception:
        pass
    finally:
        try:
            if tmp:
                os.unlink(tmp)
        except Exception:
            pass
    return 0.0


def diag_gemini(text: str = "", voice: str = "", tone: str = "warm") -> dict:
    """Gemini TTS 한 줄 진단 — 릴레이가 TTS 모델을 통과시키는지 확인."""
    v, _ = params(voice, tone)
    t0 = time.time()
    data = _gemini_one(text or "안녕하세요, 오늘 밤은 별이 참 많네요.", v, tone or "warm", timeout=45)
    ms = int((time.time() - t0) * 1000)
    if not data:
        globals()["_GEMINI_DOWN_UNTIL"] = time.time() + 600
    return {"ok": bool(data), "ms": ms, "bytes": len(data) if data else 0,
            "model": GEMINI_TTS_MODEL, "voice": v, "error": _LAST.get("gemini", ""),
            "key": bool((os.environ.get("GEMINI_API_KEY") or "").strip())}


def preview_plan(lines: list[tuple[str, str, str]]) -> list[dict]:
    """미리 만들어야 할 (목소리·톤·줄) 목록 — 도구(gen_voice_presets)가 씁니다."""
    out, seen = [], set()
    for voice, tone, text in lines:
        line = clean_text(text)
        if not line:
            continue
        v, _ = params(voice, tone)
        k = _preset_key(line, v, (tone or "warm").strip())
        if k in seen:
            continue
        seen.add(k)
        out.append({"key": k, "voice": v, "tone": (tone or "warm").strip(), "text": line})
    return out


# 장르·장면별 기본 발성 — 화면(app.js)과 같은 규칙입니다.
VOICE_BY_GENRE = {"asmr": "ko-KR-SunHiNeural", "drama": "ko-KR-SunHiNeural",
                  "romance": "ko-KR-InJoonNeural", "noir": "ko-KR-InJoonNeural",
                  "thriller": "ko-KR-InJoonNeural"}
TONE_BY_SCENE = {"rain": "sleepy", "night": "sleepy", "snow": "sleepy", "library": "calm",
                 "fire": "calm", "ocean": "calm", "forest": "warm", "aurora": "calm",
                 "cafe": "warm", "city": "calm", "room": "warm", "garden": "warm"}


def warm_plan(works: list[dict]) -> list[dict]:
    """서버에만 있는 19+ 작품은 저장소에 음성을 둘 수 없으므로, 켜질 때 조용히 미리 합성합니다."""
    lines = []
    for w in works or []:
        voice = VOICE_BY_GENRE.get(w.get("genre") or "", "ko-KR-SunHiNeural")
        tone = TONE_BY_SCENE.get(w.get("scene") or "", "calm")
        for line in w.get("script") or []:
            lines.append((voice, tone, (line or {}).get("text") or ""))
    return preview_plan(lines)


async def warm(items: list[dict], gap: float = 0.35) -> int:
    """한 줄씩(동시에 하지 않음) 캐시에 담아 둡니다. 실패해도 조용히 넘어갑니다."""
    made = 0
    for it in items:
        try:
            data, used, _ = await synth(it["text"], it["voice"], it["tone"])
            if data and used not in ("preset", "cache"):
                made += 1
        except Exception:
            pass
        await asyncio.sleep(gap)
    try:
        print(f"[tts] warm {made}/{len(items)} ready", flush=True)
    except Exception:
        pass
    return made
