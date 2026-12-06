"""사운드하트 음성 — Microsoft Edge 신경망 음성(edge-tts)으로 자연스러운 한국어 낭독.

왜 서버에서 만드나
- 브라우저 기본 음성(speechSynthesis)은 기기·브라우저마다 소리가 달라지고 로봇처럼 들립니다.
  ASMR·보이스 드라마 서비스에서는 그 소리가 상품의 질을 결정합니다.
- edge-tts 는 **키·결제 없이** 쓰는 신경망 음성입니다(한국어: SunHi 여성, InJoon 남성, Hyunsu 낮은 남성).
- 같은 문장은 한 번만 합성합니다(메모리 + 디스크 해시 캐시). 다시 들을 때는 즉시 재생됩니다.

톤(rate/pitch)은 캐릭터·장면 분위기에 맞춰 조금씩 다르게 씁니다.
"""

from __future__ import annotations

import asyncio
import hashlib
import os
import re
import time
from collections import OrderedDict

VOICES = {
    "ko-KR-SunHiNeural": {"label": "다정한 여성", "gender": "f", "default": True},
    "ko-KR-InJoonNeural": {"label": "차분한 남성", "gender": "m"},
    "ko-KR-HyunsuMultilingualNeural": {"label": "낮고 깊은 남성", "gender": "m"},
}

TONES = {
    "warm": {"rate": "-6%", "pitch": "-2Hz", "label": "다정하게"},
    "calm": {"rate": "-12%", "pitch": "-4Hz", "label": "차분하게"},
    "sleepy": {"rate": "-18%", "pitch": "-6Hz", "label": "나른하게(ASMR)"},
    "play": {"rate": "+6%", "pitch": "+3Hz", "label": "장난스럽게"},
    "narrate": {"rate": "-10%", "pitch": "-3Hz", "label": "낭독"},
}

MAX_CHARS = 400
_MEM: OrderedDict[str, bytes] = OrderedDict()
_MEM_MAX = 400
_LOCKS: dict[str, asyncio.Lock] = {}


def cache_dir() -> str:
    d = os.environ.get("SH_TTS_DIR") or os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".data", "tts")
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        pass
    return d


def clean_text(text: str) -> str:
    t = re.sub(r"\*[^*]*\*", " ", str(text or ""))          # 지문(*...*)은읽지 않음
    t = re.sub(r"[#*_`>\[\]{}|]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t[:MAX_CHARS]


def _key(text: str, voice: str, rate: str, pitch: str) -> str:
    raw = f"{voice}|{rate}|{pitch}|{text}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:40]


def params(voice: str | None, tone: str | None, rate: str | None, pitch: str | None):
    v = voice if voice in VOICES else next(k for k, x in VOICES.items() if x.get("default"))
    preset = TONES.get((tone or "warm").strip(), TONES["warm"])
    r = (rate or "").strip() or preset["rate"]
    p = (pitch or "").strip() or preset["pitch"]
    if not re.match(r"^[+-]\d{1,3}%$", r):
        r = preset["rate"]
    if not re.match(r"^[+-]\d{1,3}Hz$", p):
        p = preset["pitch"]
    return v, r, p


async def synth(text: str, voice: str = "", tone: str = "warm",
                rate: str = "", pitch: str = "") -> bytes | None:
    """MP3 바이트. 실패하면 None(화면은 기기 음성으로 내려감)."""
    sentence = clean_text(text)
    if not sentence:
        return None
    v, r, p = params(voice, tone, rate, pitch)
    key = _key(sentence, v, r, p)

    hit = _MEM.get(key)
    if hit:
        _MEM.move_to_end(key)
        return hit
    path = os.path.join(cache_dir(), key + ".mp3")
    try:
        if os.path.exists(path) and os.path.getsize(path) > 512:
            data = open(path, "rb").read()
            _remember(key, data)
            return data
    except Exception:
        pass

    lock = _LOCKS.setdefault(key, asyncio.Lock())
    async with lock:
        hit = _MEM.get(key)
        if hit:
            return hit
        try:
            import edge_tts
            comm = edge_tts.Communicate(sentence, v, rate=r, pitch=p)
            buf = bytearray()
            async for chunk in comm.stream():
                if chunk.get("type") == "audio":
                    buf.extend(chunk["data"])
            if len(buf) < 512:
                return None
            data = bytes(buf)
        except Exception as e:
            try:
                print(f"[tts] edge-tts 실패: {e}", flush=True)
            except Exception:
                pass
            return None
        try:
            with open(path, "wb") as f:
                f.write(data)
        except Exception:
            pass
        _remember(key, data)
        return data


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
    return {"voices": len(VOICES), "memory": len(_MEM), "disk_files": len(files), "disk_bytes": size}
