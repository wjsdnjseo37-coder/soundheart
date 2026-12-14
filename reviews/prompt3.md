# 검수 요청 — 사운드하트 AI 성우 음성 교체 (2026-12-15)

한국 실서비스(모바일 웹앱, Render 무료 512MB, FastAPI + 정적 JS). 사용자가 "AI 목소리 너무 이상해"라고
지적해 음성 경로를 다시 만들었습니다. 배포 전 **보안·에러 처리·실패 시 동작**만 냉정하게 봐 주세요.

## 무엇을 바꿨나

1. `server/tts.py`
   - 예전: 한 줄을 문장부호로 토막 내 각각 edge-tts 로 합성 → 쉼(무음) 삽입 → ffmpeg 마스터링
     (고역 -3dB 컷 + 인공 잔향 + 컴프레션).
   - 지금: **한 줄을 한 번에** 합성. 톤은 rate -3~-8%, pitch 0~-1Hz. 마스터링은
     `highpass=70, eq150 +1.4, eq420 -0.8, eq2700 +0.8, eq6800 -1.2, acompressor, loudnorm -16LUFS` 만.
   - 캐시 조회 순서: 메모리(300개) → **저장소 voice/ 폴더의 사전 생성 MP3(preset)** → 임시디스크 → 합성.
     preset 키 = sha256(voice|tone|PRESET_VERSION|text)[:40]. 1.25배속처럼 rate/pitch 요청이 있으면
     preset 을 쓰지 않고 새로 합성(캐시 키에 rate/pitch 포함).
   - `_offset()` 이 '1.25배속'→+25, '-40Hz'→-40 처럼 문자열에서 숫자만 뽑아 범위 제한(±30/±12).
   - `PLAY` 카운터로 neural/browser 재생 횟수를 메모리에 셈.

2. `server/app.py`
   - `GET /api/tts?text&voice&tone&rate&pitch&engine` → 400(빈 문장), 503(합성 실패), 정상 시 audio/mpeg
     + `Cache-Control: public, max-age=604800, immutable` + ETag + `X-TTS-*` 헤더.
   - 새 `POST /api/tts/report` {path:'neural'|'browser', ok, err} → 400 if unknown path, 카운터 증가.
   - `GET /api/tts/voices` → 3 voices(선희/인준/현수) + 7 tones.

3. `assets/js/audio.js` (NEURAL)
   - 화면 첫 터치(pointerdown/touchstart/keydown, capture)에서 무음 data URI 로 공유 `<audio>` 를 한 번
     재생해 잠금 해제. 이후 모든 낭독은 그 요소 하나로 재생.
   - `play()`: `el.play()` 실패 시 unlock() 후 canplay 를 1.2초 기다렸다 한 번 더 시도. 연속 4회 실패면
     60초간 quietUntil → 그동안은 `speechSynthesis`(기기 음성) 폴백. 성공/실패는 `/api/tts/report` 로 전송
     (성공은 세션당 1회만).
   - `prefetch()`: 다음 줄을 `new Audio()` 로 미리 받음(최대 6개, 넘치면 src 해제).

4. `assets/js/app.js`
   - 재생 화면에 `.voice-bar` (AI 성우 · 이름 · 톤 / 목소리 변경) 추가, 모달에서 성우·톤 선택 + 미리 듣기,
     선택은 localStorage(`soundheart.voice.v1`)에 저장.
   - 장르별 기본 성우(asmr·drama=선희, romance·noir·thriller=인준), 장면별 톤(rain/night/snow=sleepy 등).
   - 배속 1.25/1.5 를 서버 rate 파라미터로 전달(예전엔 전달되지 않아 자막과 음성이 어긋났음).

## 특히 봐 주세요
- `/api/tts` 의 남용 여부: 인증 없이 임의 텍스트(최대 420자) 합성 + 캐시. 디스크/메모리 고갈, 캐시 키 충돌,
  헤더 인젝션(text 에 개행), 무한 합성 요청(동시성) 위험과 현실적 완화책.
- preset 정적 파일(저장소 voice/ 54개, sha256 이름) 공개로 새는 정보가 있는지.
- 19+ 콘텐츠 경계: 19+ 작품 텍스트는 정적 번들에 없고 인증 세션에만 내려가며, 업로드 음원은 `/api/media` 로
  인증 확인 후 전송. `/api/tts` 가 이 경계를 우회하는 통로가 되는지.
- 휴대폰 자동재생 실패 시 동작(무음? 기기 음성? 중복 재생?), 줄이 겹칠 때 이전 오디오 정지.
- 에러 처리: edge-tts 타임아웃(20s)·ffmpeg 없음·디스크 쓰기 실패 시 응답.
- 512MB 메모리에서 6MB preset + 메모리 캐시(최대 300×~90KB) 운영 위험.

코드 발췌는 아래와 같습니다.

```python
# server/tts.py (요지)
MAX_CHARS = 420
PRESET_VERSION = "v2"
_MEM: OrderedDict[str, bytes] = OrderedDict(); _MEM_MAX = 300
PLAY = {"neural": 0, "browser": 0, "last": "", "fails": 0}

async def synth(text, voice="", tone="warm", rate="", pitch="", engine=""):
    line = clean_text(text)
    if not line: return None, "", 0
    v, _ = params(voice, tone); tone = (tone or "warm").strip()
    r, pt, vol = _prosody(tone, rate, pitch)
    no_speed = not _offset(rate, 30) and not _offset(pitch, 12)
    key = _key(line, v, tone, "" if no_speed else r, "" if no_speed else pt)
    hit = _MEM.get(key)
    if hit: return hit, "cache", 1
    if no_speed:
        preset = _lookup_preset(_preset_key(line, v, tone))
        if preset: _remember(key, preset); return preset, "preset", 1
    path = os.path.join(cache_dir(), key + ".mp3")
    if os.path.exists(path) and os.path.getsize(path) > 800: ...return "cache"
    lock = _LOCKS.setdefault(key, asyncio.Lock())
    async with lock:
        ...
        for eng in _engine_order(engine):
            data, used = await _build(line, v, tone, eng, r, pt, vol)
        if not data: return None, "", 0
        write file, _remember(key, data); return data, used, 1

async def _build(line, voice, tone, engine, rate, pitch, volume):
    if engine == "gemini": ...
    mp3 = await asyncio.to_thread(_edge_one, line, voice, rate, pitch, volume)  # wait_for 20s
    if not mp3: return None, ""
    if not _ffmpeg(): return mp3, "edge"
    pcm = _mp3_to_pcm(mp3)
    out = await asyncio.to_thread(_master, _pcm_to_wav(_trim_pcm(pcm)), True)
    return (out, "edge+master") if out else (mp3, "edge")

def _offset(value, limit=40):
    m = re.search(r"[-+]?\d+(?:\.\d+)?", str(value or ""))
    if not m: return 0
    return max(-limit, min(limit, int(round(float(m.group(0))))))
```

```python
# server/app.py (요지)
@app.get("/api/tts")
async def api_tts(text: str, voice: str = "", tone: str = "warm", rate: str = "", pitch: str = "", engine: str = ""):
    sentence = tts.clean_text(text)
    if not sentence: raise HTTPException(400, "읽을 문장이 없어요")
    data, used, nseg = await tts.synth(sentence, voice, tone, rate, pitch, engine)
    if not data: raise HTTPException(503, "음성을 만들지 못했어요")
    headers = {"Cache-Control": "public, max-age=604800, immutable", "ETag": etag,
               "X-TTS-Voice": v, "X-TTS-Tone": tone, "X-TTS-Engine": used, "X-TTS-Segments": str(nseg)}
    return Response(content=data, media_type="audio/mpeg", headers=headers)

@app.post("/api/tts/report")
async def api_tts_report(request: Request):
    body = await request.json() (실패 시 {})
    path = _clean(body.get("path"), 20)
    if path not in ("neural", "browser"): raise HTTPException(400, "알 수 없는 경로예요")
    return {"ok": True, **tts.note_play(path, bool(body.get("ok", True)), _clean(body.get("err"), 120))}
```

```javascript
// assets/js/audio.js — NEURAL.play 요지
async play(text, o) {
  if (!sentence || !this.on) return false;
  if (Date.now() < this.quietUntil) return false;
  const url = this.url(sentence, o); const a = this.element();
  try { a.pause(); } catch (e) {}
  a.src = url;
  a.addEventListener('ended', finish, { once: true });
  a.addEventListener('error', () => { finish(); ttsReport('neural', false, 'media-error'); }, { once: true });
  try { await a.play(); this.fails = 0; ttsReport('neural', true); return true; }
  catch (e) {
    this.unlock();
    try { a.src = url; await waitCanPlay(a, 1200); await a.play(); this.fails = 0; return true; }
    catch (e2) { this.fails += 1; if (this.fails >= 4) this.quietUntil = Date.now() + 60000;
                 ttsReport('neural', false, e2.name); finish(); return false; }
  }
}
```
