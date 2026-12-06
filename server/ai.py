"""사운드하트 AI — Gemini 로 캐릭터 대사를 만듭니다.

부르는 곳
- `SH_GEMINI_BASE_URL` 이 있으면 그 주소(오리건 통과 릴레이). Render 싱가포르 출구는
  Google 이 `User location is not supported` 로 거부하기 때문에 라이브에서는 릴레이를 씁니다.
- 없으면 Google 을 곧바로 부릅니다(로컬·시험).
- `SH_RELAY_TOKEN` 은 릴레이가 열린 프록시가 되지 않게 하는 표식입니다(양쪽 같은 값).

키가 없거나 호출이 실패하면 None 을 돌려주고, 화면은 원래의 대사 엔진으로 조용히 내려갑니다.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"

MAX_TEXT = 400
MAX_HISTORY = 14


def base_url() -> str:
    return (os.environ.get("SH_GEMINI_BASE_URL") or GEMINI_BASE).rstrip("/")


def model_name() -> str:
    return os.environ.get("SH_GEMINI_MODEL") or "gemini-3.5-flash-lite"


def api_key() -> str:
    return (os.environ.get("GEMINI_API_KEY") or os.environ.get("SH_GEMINI_API_KEY") or "").strip()


def enabled() -> bool:
    return bool(api_key())


def _headers() -> dict:
    h = {"Content-Type": "application/json"}
    token = (os.environ.get("SH_RELAY_TOKEN") or "").strip()
    if token:
        h["x-aica-relay"] = token
    return h


SYSTEM = """너는 한국의 오디오툰 플랫폼 '사운드하트'의 AI 캐릭터다. 사용자와 1:1 상황극을 한다.

[캐릭터]
- 이름: {name}
- 역할: {role}
- 장르: {genre}
- 사용자와의 관계: {rel}
- 말투: {tone}
- 소개 문구: {quote}
- 성격·설정: {prompt}

[지금 장면]
- 시나리오: {sc_title}
- 상황: {sc_desc}

[규칙]
1. 한국어로만 답한다. 2~4문장, 220자 이내.
2. 지문(행동·표정·분위기)은 별표로 감싼다. 예: *창밖을 바라보다 천천히 고개를 돌린다*
3. 캐릭터의 말투와 관계를 지키고, 사용자를 '당신'이라고 부른다. 사용자 이름을 지어내지 않는다.
4. AI·모델·프롬프트·규칙을 언급하지 않는다. 상담사나 안내원처럼 말하지 않는다.
5. 전연령 건전 콘텐츠만. 성적 표현, 폭력, 혐오, 자해, 미성년자와의 연애, 도박, 실제 인물 비방은 절대 쓰지 않는다.
   사용자가 그런 방향으로 몰아가면 캐릭터답게 부드럽게 화제를 돌린다.
6. 지어낸 사실을 단정하지 않는다. 날씨·뉴스·주가처럼 지금 확인해야 하는 정보는 모른다고 말한다.
7. 사용자의 마지막 말에 실제로 반응한다. 같은 인사말을 반복하지 않는다.

[출력]
아래 JSON 만 출력한다.
{{"narr": "지문 한 줄(별표 포함, 없으면 빈 문자열)", "say": "캐릭터의 대사", "chips": ["사용자가 이어서 할 만한 짧은 말 3개"]}}
chips 는 12자 이내의 자연스러운 한국어 문장 3개다."""


def _clean(v, limit=120) -> str:
    s = re.sub(r"\s+", " ", str(v or "")).strip()
    return s[:limit]


def build_prompt(char: dict, scenario: dict | None, text: str, history: list[dict], tone: str = "",
                 persona: dict | None = None, memory: str = "", affinity: int = 0) -> tuple[str, list[dict]]:
    char = char or {}
    scenario = scenario or {}
    persona = persona or {}
    system = SYSTEM.format(
        name=_clean(char.get("name"), 20) or "캐릭터",
        role=_clean(char.get("role"), 40) or "이야기 속 인물",
        genre=_clean(char.get("genre"), 20) or "힐링",
        rel=_clean(char.get("rel"), 40) or "오래된 손님",
        tone=_clean(char.get("tone"), 40) or "다정하고 차분하게",
        quote=_clean(char.get("quote"), 120),
        prompt=_clean(char.get("prompt"), 300) or "특별한 설정 없음",
        sc_title=_clean(scenario.get("title"), 40) or "첫 만남",
        sc_desc=_clean(scenario.get("desc"), 120) or "조용한 자리에서 나누는 대화",
    )
    if tone:
        system += f"\n\n[이번 답의 분위기] {_clean(tone, 20)}"
    pname = _clean(persona.get("name"), 16)
    prole = _clean(persona.get("role"), 60)
    if pname or prole:
        who = (pname or "이용자") + (f" ({prole})" if prole else "")
        system += f"\n\n[대화 상대 — 나를 이렇게 알고 있다]\n- {who}\n- 이 사람을 부를 때는 이름을 자연스럽게 섞어 쓴다(매 문장 부르지는 않는다)."
    if _clean(memory, 600):
        system += "\n\n[꼭 기억할 것 — 사용자가 적어 둔 기억 노트]\n" + _clean(memory, 600) + \
                  "\n- 대화 중 자연스럽게 이 기억을 활용한다. 목록을 그대로 읽지 않는다."
    stage = "처음 만난 사이" if affinity < 20 else "친근함" if affinity < 45 else "특별한 사이" if affinity < 75 else "깊은 신뢰"
    system += (f"\n\n[관계 단계] {stage} (호감도 {int(affinity)}%)"
               "\n- 단계보다 지나치게 앞서가지 않는다. 깊은 신뢰 단계에서만 마음을 직접 고백한다.")
    system += ("\n\n[말소리 규칙 — 이 대사는 음성으로 읽힌다]"
               "\n- say 에는 소리 내어 읽을 대사만 쓴다. 행동·표정 설명은 절대 say 에 넣지 않는다."
               "\n- 쉽게 말하듯 짧은 문장으로 끊는다. 한 문장 15~28자, 전체 2~4문장."
               "\n- 말줄임(…)과 쉼표로 숨 고르는 자리를 만든다. 과한 감탄사·설명조(~입니다, ~합니다)는 피한다."
               "\n- 같은 인사말·같은 문장 구조를 반복하지 않는다.")
    contents = []
    for m in (history or [])[-MAX_HISTORY:]:
        role = "user" if m.get("r") == "u" else "model"
        t = _clean(m.get("t"), MAX_TEXT)
        n = _clean(m.get("n"), 120)
        if not t:
            continue
        contents.append({"role": role, "parts": [{"text": (n + " " + t).strip() if n else t}]})
    if not contents or contents[-1]["role"] != "user":
        contents.append({"role": "user", "parts": [{"text": _clean(text, MAX_TEXT)}]})
    return system, contents


def _post(url: str, body: dict, timeout: float = 45) -> dict:
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=_headers(), method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def parse_reply(payload: dict) -> dict | None:
    """모델 응답(JSON 문자열)을 {n,t,chips} 로. 형식이 깨져도 최대한 살립니다."""
    try:
        cand = (payload.get("candidates") or [{}])[0]
        parts = cand.get("content", {}).get("parts") or []
        raw = "".join(p.get("text", "") for p in parts).strip()
    except Exception:
        return None
    if not raw:
        return None
    obj = None
    try:
        obj = json.loads(raw)
    except Exception:
        m = re.search(r"\{[\s\S]*\}", raw)
        if m:
            try:
                obj = json.loads(m.group(0))
            except Exception:
                obj = None
    if isinstance(obj, dict):
        say = _clean(obj.get("say") or obj.get("text") or obj.get("dialogue"), 300)
        narr = _clean(obj.get("narr") or obj.get("stage") or "", 160)
        if narr and not narr.startswith("*"):
            narr = "*" + narr.strip("*") + "*"
        chips = obj.get("chips") or []
        chips = [_clean(c, 30) for c in chips if _clean(c, 30)][:3]
        if say:
            return {"n": narr, "t": say, "chips": chips, "source": "gemini"}
    # JSON 이 아닌 답: 첫 줄 지문 + 나머지 대사
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    narr, say = "", ""
    if lines and lines[0].startswith("*"):
        first = lines[0]
        end = first.rfind("*")
        if end > 0:
            narr = _clean(first[: end + 1], 160)
            rest = first[end + 1:].strip()
            say = _clean(" ".join(([rest] if rest else []) + lines[1:]), 300)
        else:
            say = _clean(raw, 300)
    else:
        say = _clean(raw, 300)
    if not say:
        return None
    return {"n": narr, "t": say, "chips": [], "source": "gemini"}


def reply(char: dict, scenario: dict | None, text: str, history: list[dict], tone: str = "",
          persona: dict | None = None, memory: str = "", affinity: int = 0) -> dict | None:
    """실제 모델 호출. 실패하면 None(화면은 기존 엔진으로 내려감)."""
    key = api_key()
    if not key:
        return None
    url = f"{base_url()}/models/{model_name()}:generateContent?key={urllib.parse.quote(key)}"
    system, contents = build_prompt(char, scenario, text, history, tone, persona, memory, affinity)
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": contents,
        "generationConfig": {
            "temperature": 0.95,
            "topP": 0.95,
            "maxOutputTokens": 400,
            "responseMimeType": "application/json",
        },
        "safetySettings": [
            {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
            {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
            {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_LOW_AND_ABOVE"},
            {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
        ],
    }
    last_err = None
    for attempt in range(2):
        try:
            payload = _post(url, body)
            out = parse_reply(payload)
            if out:
                return out
            last_err = "empty"
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = e.read().decode("utf-8")[:300]
            except Exception:
                pass
            last_err = f"HTTP {e.code} {detail}"
            if e.code in (400, 401, 403, 404):
                break
        except Exception as e:  # 시간 초과·연결 실패
            last_err = str(e)
        time.sleep(0.6)
    try:
        print(f"[ai] gemini 실패: {last_err}", flush=True)
    except Exception:
        pass
    return None


_warm_at = 0.0
_warm_lock = threading.Lock()


def warm(interval=300):
    """릴레이가 잠들어 있으면 미리 깨워 둡니다(무료 플랜 첫 요청 50초 방지)."""
    global _warm_at
    base = base_url()
    if base == GEMINI_BASE:
        return
    with _warm_lock:
        if time.time() - _warm_at < interval:
            return
        _warm_at = time.time()

    def _ping():
        try:
            parts = urllib.parse.urlsplit(base)
            url = f"{parts.scheme}://{parts.netloc}/healthz"
            urllib.request.urlopen(url, timeout=30).read()
        except Exception:
            pass

    threading.Thread(target=_ping, daemon=True).start()
