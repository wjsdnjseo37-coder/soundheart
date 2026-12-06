"""사운드하트 음성 — 감정·호흡을 살린 신경망 낭독.

왜 이렇게 만드나
- 예전에는 문장 전체를 edge-tts 에 한 번에 넣어서, 아나운서가 뉴스 읽듯 밋밋하게 들렸습니다.
- 지금은 ① 지문(*...*)을 소리 내지 않고 ② 문장부호로 문장을 쪼개 ③ 문장마다 속도·음높이·쉼을
  다르게 주고 ④ 쉼(무음)을 실제로 넣은 뒤 ⑤ 따뜻한 EQ·아주 옅은 잔향·라우드니스 정규화를 겁니다.
- 엔진은 두 가지입니다.
  1) Gemini TTS(오리건 릴레이 경유) — 실제 감정 연기가 가능한 음성. 키가 있고 릴레이가 TTS 모델을
     통과시키면 이쪽을 먼저 씁니다(SH_TTS_ENGINE=gemini|auto).
  2) edge-tts — 키 없이 쓰는 신경망 음성. 위 후처리를 거쳐 낭독기 느낌을 크게 줄였습니다.
  한쪽이 실패하면 다른 쪽으로 조용히 내려갑니다.
- 같은 문장·같은 설정은 디스크/메모리 캐시에서 즉시 돌려줍니다.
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
    "ko-KR-SunHiNeural": {"label": "다정한 여성", "gender": "f", "default": True, "gemini": "Aoede"},
    "ko-KR-InJoonNeural": {"label": "차분한 남성", "gender": "m", "gemini": "Charon"},
    "ko-KR-HyunsuMultilingualNeural": {"label": "낮고 깊은 남성", "gender": "m", "gemini": "Fenrir"},
}

# 톤 = 캐릭터·장면 분위기. (rate %, pitch Hz, volume %)
TONES = {
    "warm": {"rate": -3, "pitch": -1, "volume": 0, "label": "다정하게", "gem": "warm, affectionate and intimate"},
    "calm": {"rate": -8, "pitch": -3, "volume": -2, "label": "차분하게", "gem": "calm, low and unhurried"},
    "sleepy": {"rate": -14, "pitch": -5, "volume": -6, "label": "나른하게(ASMR)", "gem": "sleepy, whisper-soft ASMR"},
    "play": {"rate": 4, "pitch": 3, "volume": 3, "label": "장난스럽게", "gem": "playful and teasing"},
    "narrate": {"rate": -9, "pitch": -3, "volume": -2, "label": "낭독", "gem": "gentle storytelling"},
    "sad": {"rate": -12, "pitch": -4, "volume": -3, "label": "조용히 가라앉아", "gem": "quiet, sad and tender"},
    "love": {"rate": -7, "pitch": 1, "volume": -1, "label": "설레는 마음", "gem": "shy, warm and fluttery"},
}

MAX_CHARS = 420
MAX_SEGMENTS = 9
_MEM: OrderedDict[str, bytes] = OrderedDict()
_MEM_MAX = 300
_LOCKS: dict[str, asyncio.Lock] = {}

GEMINI_TTS_MODEL = os.environ.get("SH_TTS_MODEL") or "gemini-2.5-flash-preview-tts"


def cache_dir() -> str:
    d = os.environ.get("SH_TTS_DIR") or os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".data", "tts")
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        pass
    return d


# ---------------------------------------------------------------- text → 연기 단위
_STAGE = re.compile(r"\*[^*]*\*|\([^)]{0,40}(?:웃|바라|고개|숨|손|눈|입|말|걷|앉|일어|돌아|내밀|들|씀|흔)[^)]{0,40}\)")


def clean_text(text: str) -> str:
    """지문은 소리 내지 않는다. 꾸밈 기호만 걷어 낸다."""
    t = str(text or "")
    t = re.sub(r"\*[^*]*\*", " ", t)
    t = re.sub(r"（[^）]*）", " ", t)
    t = re.sub(r"\[[^\]]*\]", " ", t)
    t = _STAGE.sub(" ", t)
    t = t.replace("“", "").replace("”", "").replace("\"", "")
    t = re.sub(r"[#*_`>{}|]", " ", t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\s*([,\.!?…~])\s*", r"\1 ", t)
    return t.strip()[:MAX_CHARS]


def _split_long(chunk: str, limit: int = 42) -> list[str]:
    """긴 문장은 쉼표·연결어미 근처에서 한 호흡 단위로 자른다."""
    if len(chunk) <= limit:
        return [chunk]
    out, buf = [], ""
    for piece in re.split(r"(?<=[,、])\s*", chunk):
        if len(buf) + len(piece) > limit and buf:
            out.append(buf.strip())
            buf = piece
        else:
            buf += piece
    if buf.strip():
        out.append(buf.strip())
    # 아직 길면 어절 단위로
    final = []
    for c in out:
        while len(c) > limit * 1.6:
            cut = c.rfind(" ", 0, limit)
            if cut < limit * 0.5:
                cut = limit
            final.append(c[:cut].strip())
            c = c[cut:].strip()
        if c:
            final.append(c)
    return final


def split_segments(text: str) -> list[dict]:
    """문장부호 기준으로 나누고, 문장마다 쉼 길이를 정한다."""
    t = clean_text(text)
    if not t:
        return []
    raw = re.findall(r"[^.!?…]+[.!?…]*|[.!?…]+", t)
    sentences: list[str] = []
    for r in raw:
        r = r.strip()
        if not r:
            continue
        if r in ".!?…":
            if sentences:
                sentences[-1] += r
            continue
        sentences.append(r)
    segs: list[dict] = []
    for si, sent in enumerate(sentences):
        tail = sent[-3:]
        kind = "end"
        pause = 340
        if "?" in tail:
            kind, pause = "question", 420
        elif "!" in tail:
            kind, pause = "exclaim", 360
        elif "…" in tail or "..." in tail:
            kind, pause = "trail", 560
        elif sent.endswith(","):
            kind, pause = "clause", 210
        for part in _split_long(sent):
            p = pause if part is sent or sent.endswith(part) else 190
            if part.endswith(","):
                p = 200
            segs.append({"text": part, "pause": p, "kind": kind})
            if len(segs) >= MAX_SEGMENTS:
                return segs
    return segs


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


def _edge_one(text: str, voice: str, rate: str, pitch: str, volume: str) -> bytes | None:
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
    try:
        return asyncio.run(_run())
    except Exception:
        try:
            loop = asyncio.get_event_loop()
            return loop.run_until_complete(_run())
        except Exception:
            return None


_LAST: dict = {"gemini": "", "ms": 0}


def _gemini_one(text: str, voice: str, tone: str, timeout: float = 18) -> bytes | None:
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


def _trim_pcm(pcm: bytes, sample_rate: int = 24000, thresh: int = 200) -> bytes:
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
    first, last = 0, n
    for i in range(0, n - win, win):
        if max(abs(x) for x in a[i:i + win:4]) > thresh:
            first = max(0, i - win)  # 10ms 여유
            break
    for i in range(n - win, 0, -win):
        if max(abs(x) for x in a[i:i + win:4]) > thresh:
            last = min(n, i + win * 2)
            break
    f = _fade(a[first:last])
    return f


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


def _master(wav: bytes, mp3: bool = True) -> bytes:
    """따뜻한 EQ + 옅은 잔향 + 라우드니스 정규화. ffmpeg 이 없으면 원본을 돌려준다."""
    ff = _ffmpeg()
    if not ff:
        return wav
    chain = (
        "highpass=f=75,"
        "equalizer=f=190:t=q:w=1.1:g=2.4,"          # 가슴을 울리는 온기
        "equalizer=f=340:t=q:w=1.4:g=-1.2,"         # 코맹맹이 완화
        "equalizer=f=3200:t=q:w=1.6:g=-2.2,"        # 아나운서 특유의 쨍함 제거
        "equalizer=f=7200:t=q:w=1.2:g=-3.0,"        # 치찰음 부드럽게
        "acompressor=threshold=0.09:ratio=2.6:attack=8:release=180,"
        "aecho=0.8:0.72:26:0.055,"                    # 아주 옅은 방 울림
        "loudnorm=I=-16:TP=-1.6:LRA=9"
    )
    cmd = [ff, "-v", "error", "-f", "wav", "-i", "pipe:0",
           "-af", chain, "-ar", "24000", "-ac", "1"]
    cmd += ["-c:a", "libmp3lame", "-b:a", "64k", "-f", "mp3", "pipe:1"] if mp3 else ["-f", "wav", "pipe:1"]
    try:
        p = subprocess.run(cmd, input=wav, capture_output=True, timeout=90)
        if p.returncode == 0 and len(p.stdout) > 800:
            return p.stdout
    except Exception:
        pass
    return wav


def _concat_mp3(frames: list[bytes], sample_rate: int = 24000) -> bytes:
    """ffmpeg 이 없을 때: MP3 프레임을 그대로 이어 붙인다(재생은 됨)."""
    return b"".join(frames)


# ---------------------------------------------------------------- 합성
def _key(text: str, voice: str, tone: str, engine: str) -> str:
    raw = f"{engine}|{voice}|{tone}|{text}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:40]


def params(voice: str | None, tone: str | None, rate: str | None = None, pitch: str | None = None):
    v = voice if voice in VOICES else next(k for k, x in VOICES.items() if x.get("default"))
    preset = TONES.get((tone or "warm").strip(), TONES["warm"])
    return v, preset


def _prosody(seg: dict, tone: str, idx: int) -> tuple[str, str, str]:
    """문장 하나의 속도·음높이·음량. 문장부호와 톤, 아주 작은 흔들림."""
    p = TONES.get(tone, TONES["warm"])
    rate = p["rate"]
    pitch = p["pitch"]
    vol = p["volume"]
    k = seg["kind"]
    if k == "question":
        pitch += 3
        rate += 1
    elif k == "exclaim":
        rate += 5
        pitch += 4
        vol += 6
    elif k == "trail":
        rate -= 7
    if seg["text"].endswith("~") or "~" in seg["text"]:
        rate += 2
        pitch += 2
    seed = sum(ord(c) for c in seg["text"][:12]) + idx * 7
    rate += (seed % 5) - 2
    pitch += ((seed // 3) % 3) - 1
    rate = max(-45, min(35, rate))
    pitch = max(-25, min(25, pitch))
    return f"{rate:+d}%", f"{pitch:+d}Hz", f"{max(-40, min(30, vol)):+d}%"


_GEMINI_DOWN_UNTIL = 0.0


def _engine_order(engine: str) -> list[str]:
    """기본은 edge-tts. Gemini TTS 는 명시적으로 요청했고 최근 실패가 없을 때만.

    오리건 릴레이가 TTS 모델을 25초 안에 돌려주지 못하는 것을 /api/tts/diag 로 확인했습니다.
    자동 모드에서 Gemini 를 먼저 부르면 매 요청이 25초씩 기다리게 되어, edge 를 먼저 씁니다.
    """
    forced = (engine or os.environ.get("SH_TTS_ENGINE") or "auto").strip().lower()
    if forced in ("edge", "edge-tts"):
        return ["edge"]
    if forced == "gemini":
        return ["edge"] if time.time() < _GEMINI_DOWN_UNTIL else ["gemini", "edge"]
    return ["edge"]


async def synth(text: str, voice: str = "", tone: str = "warm",
                rate: str = "", pitch: str = "", engine: str = "") -> tuple[bytes | None, str, int]:
    """(MP3 bytes, 사용한 엔진, 문장 수). 실패하면 (None, '', 0)."""
    segs = split_segments(text)
    if not segs:
        return None, "", 0
    v, preset = params(voice, tone)
    order = _engine_order(engine)
    # 캐시 키에는 원문이 아니라 정리된 문장들을 쓴다
    norm = " | ".join(s["text"] for s in segs)
    key = _key(norm, v, tone or "warm", "+".join(order))

    hit = _MEM.get(key)
    if hit:
        _MEM.move_to_end(key)
        return hit, "cache", len(segs)
    path = os.path.join(cache_dir(), key + ".mp3")
    try:
        if os.path.exists(path) and os.path.getsize(path) > 800:
            data = open(path, "rb").read()
            _remember(key, data)
            return data, "cache", len(segs)
    except Exception:
        pass

    lock = _LOCKS.setdefault(key, asyncio.Lock())
    async with lock:
        hit = _MEM.get(key)
        if hit:
            return hit, "cache", len(segs)
        used = ""
        data = None
        for eng in order:
            try:
                if eng == "gemini":
                    # 감정 연기가 좋지만 느릴 수 있다 — 30초를 넘기면 edge 로 내려간다
                    data, used = await asyncio.wait_for(_build(segs, v, tone or "warm", eng), timeout=30)
                else:
                    data, used = await _build(segs, v, tone or "warm", eng)
            except asyncio.TimeoutError:
                data, used = None, ""
                globals()["_GEMINI_DOWN_UNTIL"] = time.time() + 600
            if data:
                break
            if eng == "gemini":
                globals()["_GEMINI_DOWN_UNTIL"] = time.time() + 600
        if not data:
            return None, "", len(segs)
        try:
            with open(path, "wb") as f:
                f.write(data)
        except Exception:
            pass
        _remember(key, data)
        return data, used, len(segs)


async def _build(segs: list[dict], voice: str, tone: str, engine: str) -> tuple[bytes | None, str]:
    """문장별로 합성해 쉼을 넣고, 마지막에 한 번만 마스터링한다."""
    items: list[tuple[bytes, int, bool]] = []   # (오디오, 뒤 쉼 ms, PCM 여부)
    usable = [(i, s) for i, s in enumerate(segs) if s["text"].strip()]
    if engine == "gemini":
        for i, seg in usable:
            raw = await asyncio.to_thread(_gemini_one, seg["text"].strip(), voice, tone)
            if not raw:
                return None, ""
            pcm = raw if raw[:2] not in (b"\xff\xfb", b"\xff\xf3") else _mp3_to_pcm(raw)
            if not pcm:
                return None, ""
            items.append((_trim_pcm(pcm), seg["pause"], True))
    else:
        # 문장끼리 독립적이므로 동시에 합성한다(첫 소리까지 기다리는 시간을 1/3로).
        sem = asyncio.Semaphore(4)

        async def one(i, seg):
            async with sem:
                r, p, vol = _prosody(seg, tone, i)
                return await asyncio.to_thread(_edge_one, seg["text"].strip(), voice, r, p, vol)

        got = await asyncio.gather(*[one(i, s) for i, s in usable], return_exceptions=True)
        for (i, seg), mp3 in zip(usable, got):
            if isinstance(mp3, Exception) or not mp3:
                return None, ""
            items.append((mp3, seg["pause"], False))
    if not items:
        return None, ""

    if engine == "gemini":
        pcm_all = b"".join(a + _silence(ms) for a, ms, _ in items)
        out = await asyncio.to_thread(_master, _pcm_to_wav(pcm_all), True)
        return (out, "gemini") if out else (None, "")

    if _ffmpeg():
        pcm_all = bytearray()
        for audio, ms, is_pcm in items:
            pcm = audio if is_pcm else _trim_pcm(_mp3_to_pcm(audio))
            if not pcm:
                return None, ""
            pcm_all.extend(pcm)
            pcm_all.extend(_silence(ms))
        out = await asyncio.to_thread(_master, _pcm_to_wav(bytes(pcm_all)), True)
        if out:
            return out, "edge+master"
        return None, ""
    return _concat_mp3([a for a, _, _ in items]), "edge"


def _remember(key: str, data: bytes):
    _MEM[key] = data
    _MEM.move_to_end(key)
    while len(_MEM) > _MEM_MAX:
        _MEM.popitem(last=False)


def stats() -> dict:
    d = cache_dir()
    try:
        files = [f for f in os.listdir(d) if f.endswith(".mp3")]
        size = sum(os.path.getsize(os.path.join(d, f)) for f in files)
    except Exception:
        files, size = [], 0
    return {"voices": len(VOICES), "memory": len(_MEM), "disk_files": len(files), "disk_bytes": size,
            "engine": (os.environ.get("SH_TTS_ENGINE") or "auto"), "ffmpeg": bool(_ffmpeg()),
            "gemini_tts": bool((os.environ.get("GEMINI_API_KEY") or "").strip())}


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


def diag_gemini(text: str, voice: str = "", tone: str = "warm") -> dict:
    """Gemini TTS 한 문장 진단 — 릴레이가 TTS 모델을 통과시키는지 확인."""
    v, _ = params(voice, tone)
    t0 = time.time()
    data = _gemini_one(text or "안녕하세요, 오늘 밤은 별이 참 많네요.", v, tone or "warm", timeout=25)
    ms = int((time.time() - t0) * 1000)
    if not data:
        globals()["_GEMINI_DOWN_UNTIL"] = time.time() + 600
    return {"ok": bool(data), "ms": ms, "bytes": len(data) if data else 0,
            "model": GEMINI_TTS_MODEL, "voice": v, "error": _LAST.get("gemini", ""),
            "key": bool((os.environ.get("GEMINI_API_KEY") or "").strip())}
