"""사운드하트 모바일 실서비스 — FastAPI 백엔드.

- 정적 화면(index.html · assets/)을 같은 서버에서 내보내고, 같은 출처의 /api 로 데이터를 주고받습니다.
- 회원·출석·쿠폰·리뷰·댓글·캐릭터·대화·코인은 PostgreSQL(라이브) 또는 SQLite(로컬)에 남습니다.
- AI 캐릭터 대사는 Gemini(릴레이 경유 가능)로 만들고, 실패하면 화면이 기존 엔진으로 내려갑니다.
"""

from __future__ import annotations

import asyncio
import base64
import binascii
import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import time
from datetime import date, datetime, timedelta
from typing import Any

from fastapi import Cookie, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import ai, content, tts
from . import adult_content as adult_media
from .db import KST, new_id, now_iso, store, today_kst

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COOKIE = "sh_sid"
SESSION_DAYS = 90
GUEST_COINS = 200
START_COINS = 300

app = FastAPI(title="사운드하트", docs_url=None, redoc_url=None)


@app.middleware("http")
async def _same_origin(request: Request, call_next):
    """쿠키 세션을 쓰는 상태 변경 요청은 같은 출처에서 온 것만 받습니다(CSRF 방지)."""
    if request.method in ("POST", "PUT", "DELETE", "PATCH") and request.url.path.startswith("/api/"):
        origin = request.headers.get("origin") or ""
        if origin:
            host = request.headers.get("host") or ""
            if origin.split("://")[-1].rstrip("/") != host:
                return JSONResponse({"ok": False, "error": "cross_site_blocked"}, status_code=403)
    return await call_next(request)
BUILD = "2026-12-15-voice-natural-1"


# ---------------------------------------------------------------- helpers
def _hash_pw(pw: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(8)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), salt.encode("utf-8"), 120_000).hex()
    return f"pbkdf2$120000${salt}${h}"


def _check_pw(pw: str, stored: str) -> bool:
    try:
        _, it, salt, h = stored.split("$")
        calc = hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), salt.encode("utf-8"), int(it)).hex()
        return hmac.compare_digest(calc, h)
    except Exception:
        return False


def _email_ok(email: str) -> bool:
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email or ""))


def _clean(v, limit=200) -> str:
    return re.sub(r"\s+", " ", str(v or "")).strip()[:limit]


def client_ip(request: Request) -> str:
    """방문자 IP — Render 프록시가 붙인 X-Forwarded-For 의 **마지막** 값을 쓴다.

    `request.client.host` 은 프록시 뒤에서 모두 같은 주소라 한 사람의 요청이 전체 한도가
    되었다. 맨 앞 값은 브라우저가 지어낼 수 있어 바꿔 넣으면 제한을 피할 수 있으므로
    목록의 마지막 값부터 IP 모양인 것을 고르고, 없으면 X-Real-IP → 소켓 순서로 돌아간다.
    """
    # Cloudflare 를 거치면 이 값이 실제 방문자 IP — 플랫폼이 덮어쓰므로 위조할 수 없습니다.
    cf = (request.headers.get("cf-connecting-ip") or "").strip()
    if cf:
        try:
            return str(ipaddress.ip_address(cf))
        except ValueError:
            pass
    forwarded = request.headers.get("x-forwarded-for") or ""
    for raw in reversed([part.strip() for part in forwarded.split(",") if part.strip()]):
        try:
            return str(ipaddress.ip_address(raw))
        except ValueError:
            continue
    real = (request.headers.get("x-real-ip") or "").strip()
    if real:
        try:
            return str(ipaddress.ip_address(real))
        except ValueError:
            pass
    return (request.client.host if request.client else "") or "-"


# 로그인·가입·체험 생성 시도 제한 — IP 기준(메모리). 시험에서는 conftest가 비웁니다.
_AUTH_HITS: dict[str, list[float]] = {}
_LOGIN_FAILS: dict[str, list[float]] = {}


def _auth_limit(key: str, limit: int, window: int) -> bool:
    """window 초 안에 limit 번을 넘으면 True(막는다)."""
    now = time.time()
    hits = [t for t in _AUTH_HITS.get(key, []) if now - t < window]
    if len(hits) >= limit:
        _AUTH_HITS[key] = hits
        return True
    hits.append(now)
    _AUTH_HITS[key] = hits
    if len(_AUTH_HITS) > 4000:
        for k in list(_AUTH_HITS)[:1000]:
            if all(now - t >= window for t in _AUTH_HITS.get(k, [])):
                _AUTH_HITS.pop(k, None)
    return False


# ---------------------------------------------------------------- 성인인증(19+)
ADULT_AGE = 19
ADULT_VALID_DAYS = 365  # 본인인증 유효기간 1년 — 만료되면 다시 인증


def _parse_birth(v) -> str | None:
    """'1991-03-14' · '19910314' · '1991.03.14' 만 받습니다(그 외 문자 거부)."""
    m = re.fullmatch(r"(\d{4})[-./]?(\d{2})[-./]?(\d{2})", str(v or "").strip())
    if not m:
        return None
    y, mo, dy = (int(x) for x in m.groups())
    try:
        d = date(y, mo, dy)
    except ValueError:
        return None
    if d.year < 1900 or d > datetime.now(KST).date():
        return None
    return d.isoformat()


def _age_of(birth: str) -> int:
    b = datetime.strptime(birth, "%Y-%m-%d").date()
    t = datetime.now(KST).date()
    return t.year - b.year - ((t.month, t.day) < (b.month, b.day))


def _mask_birth(birth: str | None) -> str:
    """DB에는 생년월일 전체를 남기지 않고 일(day)을 가립니다. 1991-03-14 → 1991.03.**"""
    if not birth:
        return ""
    try:
        d = datetime.strptime(str(birth)[:10], "%Y-%m-%d")
    except Exception:
        return ""
    return f"{d.year}.{d.month:02d}.**"


def _require_provider() -> bool:
    """실서비스에서 '생년월일 자기신고'를 막고 본인인증사 연동만 인정하려면 SH_ADULT_REQUIRE_PROVIDER=1."""
    return (os.environ.get("SH_ADULT_REQUIRE_PROVIDER") or "").strip() == "1"


def _latest_adult_rows(uid: str) -> tuple[dict | None, dict | None]:
    """(마지막 상태 행, 마지막 성공 행) — 인증 상태는 sh_adult_verify 감사 로그가 원본입니다."""
    s = store()
    last = s.one("SELECT * FROM sh_adult_verify WHERE user_id=? AND result IN ('ok','revoked') "
                 "ORDER BY created_at DESC LIMIT 1", [uid])
    ok = s.one("SELECT * FROM sh_adult_verify WHERE user_id=? AND result='ok' "
               "ORDER BY created_at DESC LIMIT 1", [uid])
    return last, ok


def _adult_state(user: dict | None) -> dict:
    """사용자의 19+ 인증 상태. 마지막 행이 'ok' 이고 1년 안이면 인증으로 봅니다."""
    empty = {"verified": False, "age": None, "birth": "", "method": "",
             "verifiedAt": "", "expiresAt": ""}
    if not user:
        return empty
    last, ok = _latest_adult_rows(user["id"])
    birth = (ok or {}).get("birth") or ""
    age = (ok or {}).get("age")
    try:
        age = int(age) if age is not None else None
    except Exception:
        age = None
    if not last or last.get("result") != "ok":
        return {"verified": False, "age": age, "birth": birth, "method": "",
                "verifiedAt": "", "expiresAt": ""}
    at = last.get("created_at") or ""
    valid, expires = False, ""
    try:
        exp = datetime.fromisoformat(at) + timedelta(days=ADULT_VALID_DAYS)
        expires = exp.date().isoformat()
        valid = datetime.now(KST) <= exp
    except Exception:
        valid = False
    method = (last.get("method") or "")
    if valid and _require_provider() and method != "provider":
        valid = False
    return {"verified": valid, "age": age, "birth": birth,
            "method": method if valid else "",
            "verifiedAt": at[:10] if valid else "", "expiresAt": expires if valid else ""}


_BANNED = ("섹스", "성관계", "야한", "노출 신", "자위", "음란", "포르노", "야동", "강간", "성폭행",
           "미성년", "초등학생", "중학생과", "신음", "애액", "정사")


def _blocked_text(*parts) -> bool:
    hay = " ".join(str(x or "") for x in parts).lower()
    return any(b in hay for b in _BANNED)


def _adult_ok(user: dict | None) -> bool:
    return bool(_adult_state(user).get("verified"))


def _work_is_adult(work_id: str) -> bool:
    """서버 전용 19+ 카탈로그와 스튜디오 작품의 adult 플래그를 모두 봅니다."""
    if any(w["id"] == work_id for w in adult_media.WORKS):
        return True
    return bool(store().one("SELECT 1 AS a FROM sh_adult_works WHERE work_id=?", [work_id]))


def user_of(sid: str | None) -> dict | None:
    if not sid:
        return None
    row = store().one(
        "SELECT u.* FROM sh_sessions s JOIN sh_users u ON u.id=s.user_id "
        "WHERE s.token=? AND s.expires_at>?",
        [sid, now_iso()],
    )
    return row


def require_user(sid: str | None) -> dict:
    u = user_of(sid)
    if not u:
        raise HTTPException(status_code=401, detail="login_required")
    return u


def _set_session(resp: Response, user_id: str) -> str:
    token = secrets.token_urlsafe(24)
    now = datetime.now(KST)
    store().insert("sh_sessions", {
        "token": token, "user_id": user_id, "created_at": now.isoformat(timespec="seconds"),
        "expires_at": (now + timedelta(days=SESSION_DAYS)).isoformat(timespec="seconds"),
    })
    resp.set_cookie(COOKIE, token, max_age=SESSION_DAYS * 86400, httponly=True, samesite="lax",
                    secure=os.environ.get("SH_COOKIE_SECURE", "1") == "1")
    return token


def _add_coins(user_id: str, delta: int, reason: str, ref: str = "") -> int:
    s = store()
    s.x("UPDATE sh_users SET coins=coins+? WHERE id=?", [delta, user_id])
    s.insert("sh_coins", {"id": new_id(), "user_id": user_id, "delta": delta, "reason": reason,
                          "ref": ref, "created_at": now_iso()})
    row = s.one("SELECT coins FROM sh_users WHERE id=?", [user_id])
    return int(row["coins"] if row else 0)


def _coins_of(user_id: str) -> int:
    row = store().one("SELECT coins FROM sh_users WHERE id=?", [user_id])
    return int(row["coins"] if row else 0)


def _streak(days: list[str]) -> int:
    if not days:
        return 0
    have = set(days)
    d = datetime.now(KST).date()
    if d.isoformat() not in have:
        d -= timedelta(days=1)
    n = 0
    while d.isoformat() in have:
        n += 1
        d -= timedelta(days=1)
    return n


def _state_of(user_id: str) -> dict:
    row = store().one("SELECT data FROM sh_state WHERE user_id=?", [user_id])
    if not row:
        return {}
    try:
        return json.loads(row["data"])
    except Exception:
        return {}


def _gifts(user_id: str) -> list[dict]:
    s = store()
    if not s.one("SELECT id FROM sh_gifts WHERE user_id=? LIMIT 1", [user_id]):
        for label, amount in (("가입 축하 코인", 100), ("주말 힐링 쿠폰", 50)):
            s.insert("sh_gifts", {"id": new_id(), "user_id": user_id, "label": label,
                                  "amount": amount, "claimed": 0, "created_at": now_iso()})
    rows = s.q("SELECT * FROM sh_gifts WHERE user_id=? ORDER BY claimed, created_at DESC", [user_id])
    return [{"id": r["id"], "label": r["label"], "amount": r["amount"], "claimed": bool(r["claimed"]),
             "created_at": r["created_at"]} for r in rows]


def _sessions_payload(user_id: str, limit_sessions: int = 12, limit_msgs: int = 40) -> dict:
    s = store()
    rows = s.q(
        "SELECT * FROM sh_chat_sessions WHERE user_id=? ORDER BY updated_at DESC LIMIT ?",
        [user_id, limit_sessions * 8],
    )
    out: dict[str, list] = {}
    for r in rows:
        lst = out.setdefault(r["char_id"], [])
        if len(lst) >= limit_sessions:
            continue
        msgs = s.q(
            "SELECT role, narr, text, created_at FROM sh_chat_msgs WHERE session_id=? "
            "ORDER BY created_at DESC LIMIT ?", [r["id"], limit_msgs],
        )
        msgs = list(reversed(msgs))
        lst.append({
            "id": r["id"], "ts": _ts(r["created_at"]), "title": r["title"] or "대화",
            "scenario": int(r["scenario"] or 0), "beat": int(r["beat"] or 0), "done": bool(r["done"]),
            "msgs": [{"r": m["role"], "n": m["narr"] or "", "t": m["text"], "ts": _ts(m["created_at"])} for m in msgs],
        })
    for k in out:
        out[k] = out[k][:limit_sessions]
    return out


def _ts(iso: str | None) -> int:
    try:
        return int(datetime.fromisoformat(iso).timestamp() * 1000)
    except Exception:
        return int(time.time() * 1000)


def me_payload(user: dict) -> dict:
    s = store()
    uid = user["id"]
    st = _state_of(uid)
    att = s.q("SELECT day, coins FROM sh_attendance WHERE user_id=? ORDER BY day DESC LIMIT 60", [uid])
    days = sorted([r["day"] for r in att])
    likes = [r["target"] for r in s.q("SELECT target FROM sh_likes WHERE user_id=? AND kind='toon'", [uid])]
    follows = [r["creator_id"] for r in s.q("SELECT creator_id FROM sh_follows WHERE user_id=?", [uid])]
    shorts = [r["short_id"] for r in s.q("SELECT short_id FROM sh_shorts_likes WHERE user_id=?", [uid])]
    unlocks = {}
    for r in s.q("SELECT work_id, ep_no FROM sh_unlocks WHERE user_id=?", [uid]):
        unlocks[f"{r['work_id']}:{r['ep_no']}"] = True
    affinity = {r["char_id"]: int(r["value"]) for r in
                s.q("SELECT char_id, value FROM sh_char_affinity WHERE user_id=?", [uid])}
    unlocked: dict[str, dict] = {}
    for r in s.q("SELECT char_id, card_idx FROM sh_char_unlocks WHERE user_id=?", [uid]):
        unlocked.setdefault(r["char_id"], {})[str(r["card_idx"])] = True
    fav = [r["char_id"] for r in s.q("SELECT char_id FROM sh_char_favs WHERE user_id=?", [uid])]
    custom = []
    for r in s.q("SELECT * FROM sh_characters WHERE user_id=? ORDER BY created_at DESC", [uid]):
        custom.append({
            "id": r["id"], "name": r["name"], "rel": r["rel"] or "나만의 캐릭터",
            "role": r["role"] or r["rel"] or "나만의 캐릭터", "greeting": r["greeting"] or "",
            "prompt": r["prompt"] or "", "genre": r["genre"] or "healing", "theme": r["theme"] or "rain",
            "themeName": r["theme_name"] or "조용한 곳",
            "tags": [t for t in (r["tags"] or "").split(",") if t],
            "voiceId": r.get("voice_id") or "" if isinstance(r, dict) else "",
            "art": (r.get("art") if isinstance(r, dict) else "") or "",
            "tone": (r.get("tone") if isinstance(r, dict) else "") or "",
            "quote": (r.get("quote") if isinstance(r, dict) else "") or "",
            "intro": (r.get("intro") if isinstance(r, dict) else "") or "",
            "createdAt": _ts(r["created_at"]),
        })
    persona = {"name": "", "role": ""}
    prow = s.one("SELECT name, role FROM sh_persona WHERE user_id=?", [uid])
    if prow:
        persona = {"name": prow["name"] or "", "role": prow["role"] or ""}
    notes = {r["char_id"]: r["note"] or "" for r in
             s.q("SELECT char_id, note FROM sh_memory WHERE user_id=?", [uid])}
    reviews: dict[str, list] = {}
    rows = s.q(
        "SELECT r.*, u.name AS user_name FROM sh_reviews r JOIN sh_users u ON u.id=r.user_id "
        "ORDER BY r.created_at DESC LIMIT 300", [])
    adult_ids = {w["id"] for w in official_adult()}
    adult_ids |= {r["work_id"] for r in s.q("SELECT work_id FROM sh_adult_works")}
    viewer_adult = _adult_ok(user)
    for r in rows:
        if r["work_id"] in adult_ids and not viewer_adult:
            continue
        reviews.setdefault(r["work_id"], []).append({
            "id": r["id"], "name": r["user_name"], "stars": int(r["stars"]), "text": r["body"],
            "date": (r["created_at"] or "")[:10], "mine": r["user_id"] == uid,
        })
    comments: dict[str, list] = {}
    crows = s.q(
        "SELECT c.id, c.char_id, c.user_id, c.name, c.body, c.likes, "
        "EXISTS(SELECT 1 FROM sh_comment_likes l WHERE l.comment_id=c.id AND l.user_id=?) AS liked "
        "FROM sh_char_comments c ORDER BY c.created_at DESC LIMIT 400", [uid])
    for r in crows:
        comments.setdefault(r["char_id"], []).append({
            "id": r["id"], "n": r["name"], "t": r["body"], "l": int(r["likes"]),
            "mine": r["user_id"] == uid, "liked": bool(r["liked"]),
        })
    used_coupons = [r["code"] for r in s.q("SELECT code FROM sh_coupon_uses WHERE user_id=?", [uid])]
    events = _events(uid)
    return {
        "user": {"id": uid, "name": user["name"], "avatar": user["avatar"] or "byeolbam",
                 "coins": _coins_of(uid), "email": user["email"], "guest": bool(user["is_guest"]),
                 "adult": _adult_state(user)},
        "attendance": {"last": days[-1] if days else None, "streak": _streak(days), "days": days},
        "likes": likes, "follows": follows, "shortsLikes": shorts, "unlocks": unlocks,
        "reviews": reviews, "comments": comments,
        "chat": {"affinity": affinity, "unlocked": unlocked, "fav": fav, "custom": custom,
                 "sessions": _sessions_payload(uid),
                 "persona": persona, "notes": notes,
                 "settings": (st.get("chat") or {}).get("settings") or {},
                 "commentLikes": {}},
        "gifts": _gifts(uid), "events": events, "usedCoupons": used_coupons,
        "artistWorks": _user_works(uid, viewer_adult),
        "stats": {
            "messages": int((s.one("SELECT COUNT(*) AS n FROM sh_chat_msgs WHERE user_id=?", [uid]) or {"n": 0})["n"]),
            "sessions": int((s.one("SELECT COUNT(*) AS n FROM sh_chat_sessions WHERE user_id=?", [uid]) or {"n": 0})["n"]),
        },
    }


def _events(uid: str) -> list[dict]:
    s = store()
    joined = {r["event_id"] for r in s.q("SELECT event_id FROM sh_event_joins WHERE user_id=?", [uid])}
    rows = s.q("SELECT * FROM sh_events ORDER BY id")
    out = []
    for r in rows:
        out.append({"id": r["id"], "title": r["title"], "summary": r["summary"] or "",
                    "reward": int(r["reward"] or 0), "kind": r["kind"] or "", "joined": r["id"] in joined})
    return out


def _user_works(uid: str, adult_ok: bool = False) -> list[dict]:
    """내가 올린 작품. 19+ 작품은 인증이 없으면 본문(body)을 비워서 돌려줍니다(관리용 메타만)."""
    s = store()
    rows = s.q("SELECT w.*, CASE WHEN a.work_id IS NULL THEN 0 ELSE 1 END AS is_adult "
               "FROM sh_works w LEFT JOIN sh_adult_works a ON a.work_id=w.id "
               "WHERE w.user_id=? ORDER BY w.created_at DESC", [uid])
    out = []
    for r in rows:
        adult = bool(int(r.get("is_adult") or 0))
        hide = adult and not adult_ok
        eps = s.q("SELECT n, title, body, minutes FROM sh_episodes WHERE work_id=? ORDER BY n", [r["id"]])
        media = s.q("SELECT id, kind, ep_no, name, mime, size FROM sh_media WHERE work_id=? ORDER BY ep_no, kind", [r["id"]])
        out.append({
            "id": r["id"], "title": r["title"], "genre": r["genre"] or "asmr",
            "media": [{"id": m["id"], "kind": m["kind"], "ep": int(m["ep_no"] or 1), "name": m["name"] or "",
                       "mime": m["mime"] or "", "size": int(m["size"] or 0), "url": f"/api/media/{m['id']}"} for m in media],
            "desc": "" if hide else (r["summary"] or ""),
            "cover": r["cover"] or "after-spring-rain", "author": r["author"] or "",
            "adult": adult, "locked": hide,
            "createdAt": _ts(r["created_at"]),
            "episodes": [{"n": e["n"], "title": e["title"],
                          "body": "" if hide else (e["body"] or ""),
                          "minutes": int(e["minutes"] or 10)} for e in eps],
        })
    return out


# ---------------------------------------------------------------- static + health
@app.on_event("startup")
def _startup():
    store().init()
    content.seed()
    ai.warm()
    _warm_tts_later()


def _warm_tts_later():
    """19+ 전용관 대표작은 저장소에 음성을 둘 수 없어(공개 저장소) 켜질 때 조용히 미리 합성합니다.

    부팅 직후 트래픽을 방해하지 않도록 10초 뒤에, 한 줄씩 친천히 합니다. SH_TTS_WARM=0 이면 하지 않습니다.
    """
    if os.environ.get("SH_TTS_WARM", "1") == "0":
        return

    async def run():
        await asyncio.sleep(10)
        try:
            items = tts.warm_plan(adult_media.catalog())
            await tts.warm(items)
        except Exception as e:
            try:
                print(f"[tts] warm 실패: {type(e).__name__}: {e}", flush=True)
            except Exception:
                pass

    try:
        asyncio.get_running_loop().create_task(run())
    except RuntimeError:
        pass


@app.get("/api/health")
def health():
    s = store()
    try:
        n = (s.one("SELECT COUNT(*) AS n FROM sh_users") or {"n": 0})["n"]
        db_ok = True
    except Exception:
        n, db_ok = 0, False
    return {"ok": True, "db": "postgres" if s.is_pg else "sqlite", "db_ok": db_ok, "users": int(n),
            "build": BUILD, "adult": {"age": ADULT_AGE, "validDays": ADULT_VALID_DAYS,
                                     "provider": _adult_provider_name()},
            "ai": {"enabled": ai.enabled(), "model": ai.model_name(),
                   "relay": ai.base_url() != ai.GEMINI_BASE},
            "tts": tts.stats()}


# ---------------------------------------------------------------- 음성(신경망 TTS)
@app.get("/api/tts/voices")
def api_tts_voices():
    """고를 수 있는 AI 성우와 분위기(톤). 재생 화면의 목소리 선택이 이 목록을 씁니다."""
    return {"ok": True,
            "voices": [{"id": k, "label": v.get("label", k), "gender": v.get("gender", ""),
                        "default": bool(v.get("default")), "toneHint": TONE_HINT.get(k, "")}
                       for k, v in tts.VOICES.items()],
            "tones": [{"id": k, "label": v.get("label", k)} for k, v in tts.TONES.items()],
            "presets": tts.stats().get("presets", 0)}


TONE_HINT = {
    "ko-KR-SunHiNeural": "차분한 심야톤",
    "ko-KR-InJoonNeural": "낮게 깔리는 서사톤",
    "ko-KR-HyunsuMultilingualNeural": "깊고 느린 낭독톤",
}


@app.get("/api/tts")
async def api_tts(request: Request, text: str, voice: str = "", tone: str = "warm", rate: str = "",
                  pitch: str = "", engine: str = ""):
    """낭독 MP3. 오디오툰·쇼츠·보이스톡이 모두 이 길로 소리를 받습니다.

    지문(*...*)은 읽지 않고, 한 줄을 통째로 자연스러운 속도·음높이로 읽습니다.
    대표작은 저장소에 미리 만든 음성(preset)을, 나머지는 서버 캐시를 돌려줍니다.
    남용을 막기 위해 IP별 요청 한도와 19+ 표현 거름을 함께 둡니다.
    """
    _tts_limit(request)
    sentence = tts.clean_text(text)
    if not sentence:
        raise HTTPException(400, "읽을 문장이 없어요")
    if _blocked_text(sentence):
        raise HTTPException(400, "노골적인 성적 표현은 읽어 드릴 수 없어요")
    data, used, nseg = await tts.synth(sentence, voice, tone, rate, pitch, engine)
    if not data:
        raise HTTPException(503, "음성을 만들지 못했어요",
                            headers={"Retry-After": "5"} if used == "busy" else None)
    v, _preset = tts.params(voice, tone)
    tone_id = tone if tone in tts.TONES else "warm"
    etag = '"%s"' % hashlib.sha1(data).hexdigest()[:24]
    headers = {
        # 응답이 사용자가 넣은 문장으로 만들어지므로 공용 캐시(CDN)에는 남기지 않습니다.
        "Cache-Control": "private, max-age=604800",
        "ETag": etag,
        "X-TTS-Voice": v,
        "X-TTS-Tone": tone_id,
        "X-TTS-Engine": used,
        "X-TTS-Segments": str(nseg),
        "Access-Control-Expose-Headers": "X-TTS-Engine, X-TTS-Voice, X-TTS-Segments, X-TTS-Tone",
    }
    return Response(content=data, media_type="audio/mpeg", headers=headers)


# 분당 요청 한도 — 캐시 조회는 싸지만 합성은 비싸서 IP 단위로 막습니다.
_TTS_HITS: dict[str, list[float]] = {}
_TTS_PER_MIN = 90


def _tts_limit(request: Request):
    now = time.time()
    ip = client_ip(request)
    hits = [t for t in _TTS_HITS.get(ip, []) if now - t < 60]
    if len(hits) >= _TTS_PER_MIN:
        _TTS_HITS[ip] = hits
        raise HTTPException(429, "음성 요청이 너무 많아요. 잠시 뒤에 다시 시도해 주세요",
                            headers={"Retry-After": "20"})
    hits.append(now)
    _TTS_HITS[ip] = hits
    if len(_TTS_HITS) > 4000:
        for k in list(_TTS_HITS)[:1000]:
            if all(now - t >= 60 for t in _TTS_HITS.get(k, [])):
                _TTS_HITS.pop(k, None)


VOICE_LABELS = {k: v.get("label", k) for k, v in tts.VOICES.items()}

@app.post("/api/tts/report")
async def api_tts_report(request: Request):
    """화면이 실제로 울린 경로(신경망 MP3 / 기기 음성)를 알려 줍니다.

    휴대폰 브라우저가 자동재생을 막아 기계음으로 내려가는 일을 놓치지 않으려고 둡니다.
    개인정보는 남기지 않고 횟수만 셉니다.
    """
    try:
        raw = await request.body()
        if len(raw) > 2000:
            raise HTTPException(413, "too_large")
        body = json.loads(raw.decode("utf-8")) if raw else {}
    except HTTPException:
        raise
    except Exception:
        body = {}
    if not isinstance(body, dict):
        raise HTTPException(400, "알 수 없는 요청이에요")
    path = _clean(body.get("path"), 20)
    if path not in ("neural", "browser"):
        raise HTTPException(400, "알 수 없는 경로예요")
    return {"ok": True, **tts.note_play(path, body.get("ok", True) is not False,
                                        _clean(body.get("err"), 120))}


@app.get("/api/tts/diag")
def api_tts_diag(text: str = "", voice: str = "", tone: str = "warm"):
    """Gemini TTS 한 문장 진단(릴레이 통과 여부·지연)."""
    return {"ok": True, **tts.diag_gemini(text, voice, tone)}


@app.get("/api/tts/preview")
async def api_tts_preview(text: str = "", voice: str = "", tone: str = "warm", engine: str = ""):
    """음성 진단용 — 길이·크기·엔진을 함께 돌려줍니다(운영 점검)."""
    sentence = tts.clean_text(text or "오늘 밤은 유난히 별이 많이 떨어져서, 혼자 심기엔 조금 외로웠어요.")
    data, used, nseg = await tts.synth(sentence, voice, tone, "", "", engine)
    if not data:
        return {"ok": False, "engine": used, "segments": nseg}
    return {"ok": True, "engine": used, "segments": nseg, "bytes": len(data),
            "duration": round(tts.duration_of(data), 2), "text": sentence}


# ---------------------------------------------------------------- auth
@app.get("/api/me")
def api_me(sh_sid: str | None = Cookie(default=None)):
    u = user_of(sh_sid)
    if not u:
        return {"ok": True, "loggedIn": False}
    store().x("UPDATE sh_users SET last_seen=? WHERE id=?", [now_iso(), u["id"]])
    data = me_payload(u)
    data["ok"] = True
    data["loggedIn"] = True
    return JSONResponse(data, headers={"Cache-Control": "private, no-store"})


@app.post("/api/auth/guest")
def api_guest(request: Request, response: Response, body: dict | None = None):
    body = body or {}
    if _auth_limit("guest:" + client_ip(request), 10, 3600):
        raise HTTPException(429, "잠시 뒤에 다시 시도해 주세요", headers={"Retry-After": "600"})
    uid = new_id()
    name = _clean(body.get("name"), 12) or "게스트"
    store().insert("sh_users", {
        "id": uid, "email": None, "pw": None, "name": name, "avatar": "byeolbam",
        "coins": GUEST_COINS, "is_guest": 1, "created_at": now_iso(), "last_seen": now_iso(),
    })
    _set_session(response, uid)
    data = me_payload(store().one("SELECT * FROM sh_users WHERE id=?", [uid]))
    data.update({"ok": True, "loggedIn": True})
    return data


@app.post("/api/auth/register")
def api_register(request: Request, response: Response, body: dict):
    if _auth_limit("register:" + client_ip(request), 10, 3600):
        raise HTTPException(429, "잠시 뒤에 다시 시도해 주세요", headers={"Retry-After": "600"})
    email = _clean(body.get("email"), 120).lower()
    pw = str(body.get("password") or "")
    name = _clean(body.get("name"), 12) or "밤하늘"
    if not _email_ok(email):
        raise HTTPException(400, "이메일 주소를 확인해 주세요")
    if len(pw) < 6:
        raise HTTPException(400, "비밀번호는 6자 이상으로 정해 주세요")
    s = store()
    if s.one("SELECT id FROM sh_users WHERE email=?", [email]):
        raise HTTPException(409, "이미 가입된 이메일이에요. 로그인해 주세요")
    uid = new_id()
    s.x("INSERT INTO sh_users (id,email,pw,name,avatar,coins,is_guest,created_at,last_seen) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        [uid, email, _hash_pw(pw), name, "byeolbam", START_COINS, 0, now_iso(), now_iso()])
    s.insert("sh_coins", {"id": new_id(), "user_id": uid, "delta": START_COINS, "reason": "signup",
                          "ref": "", "created_at": now_iso()})
    _set_session(response, uid)
    data = me_payload(s.one("SELECT * FROM sh_users WHERE id=?", [uid]))
    data.update({"ok": True, "loggedIn": True})
    return data


@app.post("/api/auth/login")
def api_login(request: Request, response: Response, body: dict):
    email = _clean(body.get("email"), 120).lower()
    pw = str(body.get("password") or "")
    ip = client_ip(request)
    key = f"{ip}|{email}"
    now = time.time()
    fails = [t for t in _LOGIN_FAILS.get(key, []) if now - t < 600]
    _LOGIN_FAILS[key] = fails
    ip_fails = [t for t in _LOGIN_FAILS.get("ip:" + ip, []) if now - t < 600]
    _LOGIN_FAILS["ip:" + ip] = ip_fails
    if len(fails) >= 5 or len(ip_fails) >= 20:
        raise HTTPException(429, "로그인 시도가 너무 많아요. 10분 뒤에 다시 시도해 주세요",
                            headers={"Retry-After": "600"})
    u = store().one("SELECT * FROM sh_users WHERE email=?", [email])
    if not u or not u["pw"] or not _check_pw(pw, u["pw"]):
        fails.append(now)
        _LOGIN_FAILS[key] = fails
        ip_fails.append(now)
        _LOGIN_FAILS["ip:" + ip] = ip_fails
        raise HTTPException(401, "이메일 또는 비밀번호가 맞지 않아요")
    _LOGIN_FAILS.pop(key, None)
    _set_session(response, u["id"])
    data = me_payload(u)
    data.update({"ok": True, "loggedIn": True})
    return data


@app.post("/api/auth/demo")
def api_demo(request: Request, response: Response, body: dict | None = None):
    """1클릭 체험 로그인 — 새 체험 계정을 만들어 바로 시작합니다.

    같은 인터넷 주소에서 시간당 10개까지만 — 코인·계정 양산을 막는다(2026-12-20 보안 점검).
    """
    body = body or {}
    if _auth_limit("demo:" + client_ip(request), 10, 3600):
        raise HTTPException(429, "체험 계정을 너무 많이 만들었어요. 잠시 뒤에 다시 시도해 주세요",
                            headers={"Retry-After": "600"})
    names = ["별빛여행자", "밤의산책자", "새벽라디오", "안개정원", "달빛서점"]
    name = _clean(body.get("name"), 12) or secrets.choice(names)
    uid = new_id()
    s = store()
    s.insert("sh_users", {"id": uid, "email": None, "pw": None, "name": name, "avatar": "dalbit",
                          "coins": 500, "is_guest": 1, "created_at": now_iso(), "last_seen": now_iso()})
    s.insert("sh_coins", {"id": new_id(), "user_id": uid, "delta": 500, "reason": "demo",
                          "ref": "", "created_at": now_iso()})
    _set_session(response, uid)
    data = me_payload(s.one("SELECT * FROM sh_users WHERE id=?", [uid]))
    data.update({"ok": True, "loggedIn": True, "demo": True})
    return data


@app.post("/api/auth/logout")
def api_logout(response: Response, sh_sid: str | None = Cookie(default=None)):
    if sh_sid:
        store().x("DELETE FROM sh_sessions WHERE token=?", [sh_sid])
    response.delete_cookie(COOKIE)
    return {"ok": True}


# ---------------------------------------------------------------- 성인인증 (19+ 게이트)
@app.get("/api/adult/status")
def api_adult_status(sh_sid: str | None = Cookie(default=None)):
    """지금 세션의 19+ 인증 상태. 로그인 전이면 미인증입니다."""
    u = user_of(sh_sid)
    return JSONResponse({"ok": True, "loggedIn": bool(u), "adult": _adult_state(u),
                         "provider": _adult_provider_name(), "age": ADULT_AGE},
                        headers={"Cache-Control": "private, no-store"})


@app.post("/api/adult/verify")
def api_adult_verify(body: dict, sh_sid: str | None = Cookie(default=None)):
    """생년월일 + 약관 동의로 만 19세 이상을 확인하고 세션·DB에 남깁니다.

    - 만 19세 미만이면 403과 함께 거절하고, 시도 기록을 sh_adult_verify 에 남깁니다.
    - DB에는 생년월일의 '일'을 가린 값만 남깁니다(1991.03.**).
    """
    u = require_user(sh_sid)
    if not _rate_ok(u["id"], limit=8, window=600):
        raise HTTPException(429, "성인인증 시도가 너무 많아요. 10분 뒤에 다시 시도해 주세요")
    if _require_provider():
        raise HTTPException(403, "이 서비스는 본인인증사를 통한 성인인증만 지원합니다")
    agree = body.get("agree") is True          # 문자열 "false" 등을 참으로 읽지 않습니다
    terms = body.get("terms") is True
    if not agree or not terms:
        raise HTTPException(400, "만 19세 이상 확인과 이용약관·개인정보 동의가 필요합니다")
    birth = _parse_birth(body.get("birth"))
    if not birth:
        raise HTTPException(400, "생년월일을 정확히 입력해 주세요")
    age = _age_of(birth)
    s = store()
    rec = {"id": new_id(), "user_id": u["id"], "birth": _mask_birth(birth), "age": age,
           "method": "birth", "result": "ok", "provider": "birth", "created_at": now_iso()}
    if age < ADULT_AGE:
        rec["result"] = "denied"
        s.insert("sh_adult_verify", rec)
        raise HTTPException(403, f"만 {ADULT_AGE}세 미만은 19+ 전용 콘텐츠를 이용할 수 없습니다")
    s.insert("sh_adult_verify", rec)
    # 생년월일 원본은 남기지 않습니다 — 감사 로그에 가린 값과 인증 시점의 만 나이만 남깁니다.
    return JSONResponse({"ok": True, "adult": _adult_state(u)},
                        headers={"Cache-Control": "private, no-store"})


@app.post("/api/adult/provider")
def api_adult_provider(body: dict, sh_sid: str | None = Cookie(default=None)):
    """실제 서비스용 본인인증(PASS·NICE·KCB 등) 결과를 받는 연동 자리.

    인증사가 `SH_ADULT_PROVIDER_SECRET` 으로 서명한 결과를 넘기면 인증을 완료합니다.
    payload = {"birth": "1991-03-14", "name": "홍길동", "di": "...", "ci": "...", "result": "success", "txid": "..."}
    signature = HMAC-SHA256(secret, JSON(payload, sort_keys=True, separators=(',',':')))
    """
    u = require_user(sh_sid)
    secret = os.environ.get("SH_ADULT_PROVIDER_SECRET") or ""
    if not secret:
        raise HTTPException(503, "본인인증사 연동이 아직 설정되지 않았습니다(SH_ADULT_PROVIDER_SECRET)")
    payload = body.get("payload") or {}
    sig = str(body.get("signature") or "").lower()
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    calc = hmac.new(secret.encode("utf-8"), raw.encode("utf-8"), hashlib.sha256).hexdigest()
    if not sig or not hmac.compare_digest(calc, sig):
        raise HTTPException(401, "본인인증 서명이 올바르지 않습니다")
    if payload.get("result") != "success":
        raise HTTPException(400, "본인인증이 완료되지 않았습니다")
    # 이 계정이 발급받은 일회용 ticket 인지 확인(재사용·타계정 사용 차단)
    ticket = str(payload.get("ticket") or "")
    trow = store().one("SELECT * FROM sh_adult_ticket WHERE ticket=? AND user_id=?", [ticket, u["id"]]) if ticket else None
    if not trow or int(trow.get("used") or 0):
        raise HTTPException(400, "본인인증 요청이 올바르지 않거나 이미 사용되었습니다")
    try:
        issued = datetime.fromisoformat(trow["created_at"])
        if datetime.now(KST) - issued > timedelta(minutes=15):
            raise HTTPException(400, "본인인증 요청이 만료되었습니다. 다시 시도해 주세요")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400, "본인인증 요청 시각을 확인할 수 없습니다")
    # 동시 요청에도 1회만 — 조건부 UPDATE 로 원자적으로 소비
    if store().x("UPDATE sh_adult_ticket SET used=1 WHERE ticket=? AND used=0", [ticket]) != 1:
        raise HTTPException(400, "본인인증 요청이 올바르지 않거나 이미 사용되었습니다")
    birth = _parse_birth(payload.get("birth"))
    if not birth:
        raise HTTPException(400, "본인인증 결과에 생년월일이 없습니다")
    age = _age_of(birth)
    s = store()
    s.insert("sh_adult_verify", {"id": new_id(), "user_id": u["id"], "birth": _mask_birth(birth),
                                 "age": age, "method": "provider", "result": "ok" if age >= ADULT_AGE else "denied",
                                 "provider": str(payload.get("provider") or "external")[:20],
                                 "created_at": now_iso()})
    if age < ADULT_AGE:
        raise HTTPException(403, f"만 {ADULT_AGE}세 미만은 19+ 전용 콘텐츠를 이용할 수 없습니다")
    return JSONResponse({"ok": True, "adult": _adult_state(u)},
                        headers={"Cache-Control": "private, no-store"})


@app.post("/api/adult/revoke")
def api_adult_revoke(sh_sid: str | None = Cookie(default=None)):
    """19+ 인증을 해제합니다(계정 전체 — 다음에 보려면 다시 인증)."""
    u = require_user(sh_sid)
    s = store()
    s.x("UPDATE sh_adult_ticket SET used=1 WHERE user_id=? AND used=0", [u["id"]])
    s.insert("sh_adult_verify", {"id": new_id(), "user_id": u["id"], "birth": "", "age": None,
                                 "method": "revoke", "result": "revoked", "provider": "",
                                 "created_at": now_iso()})
    return JSONResponse({"ok": True, "adult": _adult_state(None)},
                        headers={"Cache-Control": "private, no-store"})


@app.post("/api/adult/challenge")
def api_adult_challenge(sh_sid: str | None = Cookie(default=None)):
    """본인인증사로 넘길 일회용 ticket 을 발급합니다(15분 유효, 계정에 묶임).

    실제 연동 순서: 이 ticket 을 인증사 요청에 실어 보내고, 인증사가 서명해 돌려준 결과를
    `POST /api/adult/provider` 로 받습니다.
    """
    u = require_user(sh_sid)
    ticket = secrets.token_urlsafe(18)
    store().insert("sh_adult_ticket", {"ticket": ticket, "user_id": u["id"],
                                       "created_at": now_iso(), "used": 0})
    return JSONResponse({"ok": True, "ticket": ticket, "expiresIn": 900,
                         "provider": _adult_provider_name()},
                        headers={"Cache-Control": "private, no-store"})


@app.get("/api/adult/works")
def api_adult_works(sh_sid: str | None = Cookie(default=None)):
    """19+ 전용 작품 목록 — 성인인증을 마친 세션에만 내려줍니다.

    정적 번들에는 이 작품들의 제목·소개·대사가 없습니다. 미인증 세션에는 표지 이름만 준다.
    """
    u = user_of(sh_sid)
    if not _adult_ok(u):
        return JSONResponse({"ok": True, "works": [], "locked": True, "teasers": content_teasers()},
                            headers={"Cache-Control": "private, no-store"})
    return JSONResponse({"ok": True, "works": official_adult(), "locked": False},
                        headers={"Cache-Control": "private, no-store"})


def official_adult() -> list[dict]:
    return adult_media.catalog()


def content_teasers() -> list[dict]:
    return adult_media.teasers()


def _adult_provider_name() -> str:
    return "external" if (os.environ.get("SH_ADULT_PROVIDER_SECRET") or "") else "birth"


# ---------------------------------------------------------------- state sync
@app.put("/api/state")
def api_put_state(body: dict, sh_sid: str | None = Cookie(default=None)):
    """화면이 바꾼 상태를 받아 저장합니다. 코인은 서버가 정하므로 받지 않습니다."""
    u = require_user(sh_sid)
    uid = u["id"]
    s = store()
    chat = body.get("chat") or {}
    clean = {
        "chat": {"settings": chat.get("settings") or {}, "fav": chat.get("fav") or [],
                 "persona": chat.get("persona") or {}, "notes": chat.get("notes") or {}},
        "loggedIn": True,
        "name": _clean(body.get("name"), 12) or u["name"],
        "avatar": _clean(body.get("avatar"), 30) or (u["avatar"] or "byeolbam"),
    }
    data = json.dumps(clean, ensure_ascii=False)
    s.upsert("sh_state", {"user_id": uid, "data": data, "updated_at": now_iso()}, ["user_id"])
    if clean["name"] != u["name"] or clean["avatar"] != (u["avatar"] or ""):
        s.x("UPDATE sh_users SET name=?, avatar=? WHERE id=?", [clean["name"], clean["avatar"], uid])

    # 목록류는 표로 옮겨 다시 열었을 때·다른 기기에서도 그대로 보이게 합니다.
    for target in body.get("likes") or []:
        s.upsert("sh_likes", {"user_id": uid, "kind": "toon", "target": str(target),
                              "created_at": now_iso()}, ["user_id", "kind", "target"], [])
    for target in body.get("shortsLikes") or []:
        s.upsert("sh_shorts_likes", {"user_id": uid, "short_id": str(target),
                                     "created_at": now_iso()}, ["user_id", "short_id"], [])
    for creator in body.get("follows") or []:
        s.upsert("sh_follows", {"user_id": uid, "creator_id": str(creator),
                                "created_at": now_iso()}, ["user_id", "creator_id"], [])
    for key in (body.get("unlocks") or {}):
        if ":" not in str(key):
            continue
        wid, ep = str(key).rsplit(":", 1)
        s.upsert("sh_unlocks", {"user_id": uid, "work_id": wid, "ep_no": int(ep or 1),
                                "created_at": now_iso()}, ["user_id", "work_id", "ep_no"], [])
    for cid, val in (chat.get("affinity") or {}).items():
        try:
            v = int(val)
        except Exception:
            continue
        row = s.one("SELECT value FROM sh_char_affinity WHERE user_id=? AND char_id=?", [uid, cid])
        top = max(v, int(row["value"]) if row else 0)
        s.upsert("sh_char_affinity", {"user_id": uid, "char_id": cid, "value": top},
                 ["user_id", "char_id"], ["value"])
    for cid, cards in (chat.get("unlocked") or {}).items():
        for idx in (cards or {}):
            s.upsert("sh_char_unlocks", {"user_id": uid, "char_id": cid, "card_idx": int(idx),
                                         "created_at": now_iso()}, ["user_id", "char_id", "card_idx"], [])
    for cid in chat.get("fav") or []:
        s.upsert("sh_char_favs", {"user_id": uid, "char_id": str(cid), "created_at": now_iso()},
                 ["user_id", "char_id"], [])
    persona = chat.get("persona") or {}
    if isinstance(persona, dict) and (persona.get("name") or persona.get("role")):
        s.upsert("sh_persona", {"user_id": uid, "name": _clean(persona.get("name"), 16),
                                "role": _clean(persona.get("role"), 60), "updated_at": now_iso()},
                 ["user_id"], ["name", "role", "updated_at"])
    notes = chat.get("notes") or {}
    if isinstance(notes, dict):
        for cid, note in notes.items():
            s.upsert("sh_memory", {"user_id": uid, "char_id": str(cid)[:40],
                                   "note": _clean(note, 600), "updated_at": now_iso()},
                     ["user_id", "char_id"], ["note", "updated_at"])
    for item in chat.get("custom") or []:
        if not isinstance(item, dict) or not item.get("id"):
            continue
        s.upsert("sh_characters", {
            "id": str(item["id"])[:32], "user_id": uid, "name": _clean(item.get("name"), 20),
            "rel": _clean(item.get("rel"), 40), "role": _clean(item.get("role"), 40),
            "greeting": _clean(item.get("greeting"), 120), "prompt": _clean(item.get("prompt"), 300),
            "genre": _clean(item.get("genre"), 20), "theme": _clean(item.get("theme"), 20),
            "theme_name": _clean(item.get("themeName"), 30),
            "tags": ",".join(_clean(t, 20) for t in (item.get("tags") or [])[:5]),
            "voice_id": _clean(item.get("voiceId"), 40),
            "art": _clean(item.get("art"), 40), "tone": _clean(item.get("tone"), 40),
            "quote": _clean(item.get("quote"), 60), "intro": _clean(item.get("intro"), 160),
            "created_at": now_iso(),
        }, ["id"], ["name", "rel", "role", "greeting", "prompt", "genre", "theme", "theme_name",
                    "tags", "voice_id", "art", "tone", "quote", "intro"])
    return {"ok": True}


# ---------------------------------------------------------------- rewards
@app.post("/api/attendance")
def api_attendance(sh_sid: str | None = Cookie(default=None)):
    u = require_user(sh_sid)
    uid = u["id"]
    day = today_kst()
    s = store()
    if s.one("SELECT day FROM sh_attendance WHERE user_id=? AND day=?", [uid, day]):
        days = [r["day"] for r in s.q("SELECT day FROM sh_attendance WHERE user_id=? ORDER BY day", [uid])]
        return {"ok": True, "already": True, "coins": _coins_of(uid), "streak": _streak(days), "days": days}
    days = [r["day"] for r in s.q("SELECT day FROM sh_attendance WHERE user_id=? ORDER BY day", [uid])]
    y = (datetime.now(KST).date() - timedelta(days=1)).isoformat()
    got = 30 + (100 if y in days and (_streak(days) + 1) % 7 == 0 else 0)
    s.insert("sh_attendance", {"user_id": uid, "day": day, "coins": got, "created_at": now_iso()})
    coins = _add_coins(uid, got, "attendance", day)
    days = sorted(days + [day])
    return {"ok": True, "already": False, "got": got, "coins": coins, "streak": _streak(days), "days": days}


@app.post("/api/coupons/redeem")
def api_coupon(body: dict, sh_sid: str | None = Cookie(default=None)):
    u = require_user(sh_sid)
    code = _clean(body.get("code"), 30).upper()
    if not code:
        raise HTTPException(400, "쿠폰 코드를 입력해 주세요")
    s = store()
    c = s.one("SELECT * FROM sh_coupons WHERE code=?", [code])
    if not c:
        raise HTTPException(404, "없는 쿠폰 코드예요")
    if c["max_uses"] and int(c["uses"]) >= int(c["max_uses"]):
        raise HTTPException(409, "쿠폰 사용 한도가 끝났어요")
    if s.one("SELECT code FROM sh_coupon_uses WHERE user_id=? AND code=?", [u["id"], code]):
        raise HTTPException(409, "이미 사용한 쿠폰이에요")
    s.insert("sh_coupon_uses", {"user_id": u["id"], "code": code, "created_at": now_iso()})
    s.x("UPDATE sh_coupons SET uses=uses+1 WHERE code=?", [code])
    coins = _add_coins(u["id"], int(c["amount"]), "coupon", code)
    return {"ok": True, "amount": int(c["amount"]), "label": c["label"] or code, "coins": coins}


@app.post("/api/gifts/{gift_id}/claim")
def api_claim_gift(gift_id: str, sh_sid: str | None = Cookie(default=None)):
    u = require_user(sh_sid)
    s = store()
    g = s.one("SELECT * FROM sh_gifts WHERE id=? AND user_id=?", [gift_id, u["id"]])
    if not g:
        raise HTTPException(404, "선물을 찾을 수 없어요")
    if g["claimed"]:
        return {"ok": True, "already": True, "coins": _coins_of(u["id"]), "amount": int(g["amount"])}
    s.x("UPDATE sh_gifts SET claimed=1 WHERE id=?", [gift_id])
    coins = _add_coins(u["id"], int(g["amount"]), "gift", g["label"])
    return {"ok": True, "amount": int(g["amount"]), "coins": coins}


@app.post("/api/events/{event_id}/join")
def api_join_event(event_id: str, sh_sid: str | None = Cookie(default=None)):
    u = require_user(sh_sid)
    s = store()
    e = s.one("SELECT * FROM sh_events WHERE id=?", [event_id])
    if not e:
        raise HTTPException(404, "이벤트를 찾을 수 없어요")
    if s.one("SELECT event_id FROM sh_event_joins WHERE user_id=? AND event_id=?", [u["id"], event_id]):
        return {"ok": True, "already": True, "coins": _coins_of(u["id"]), "reward": int(e["reward"])}
    s.insert("sh_event_joins", {"user_id": u["id"], "event_id": event_id, "created_at": now_iso()})
    coins = _add_coins(u["id"], int(e["reward"]), "event", event_id)
    return {"ok": True, "reward": int(e["reward"]), "coins": coins}


@app.post("/api/spend")
def api_spend(body: dict, sh_sid: str | None = Cookie(default=None)):
    """코인 쓰기 — 회차 해금·장면 해금·할인관 구매. 서버가 잔액을 확인하고 차감합니다."""
    u = require_user(sh_sid)
    try:
        amount = int(body.get("amount") or 0)
    except Exception:
        raise HTTPException(400, "금액이 올바르지 않아요")
    kind = _clean(body.get("kind"), 20) or "etc"
    ref = _clean(body.get("ref"), 60)
    if amount <= 0:
        raise HTTPException(400, "금액이 올바르지 않아요")
    s = store()
    if kind == "episode" and ref:
        wid, ep = (ref.rsplit(":", 1) + ["1"])[:2] if ":" in ref else (ref, "1")
        if s.one("SELECT work_id FROM sh_unlocks WHERE user_id=? AND work_id=? AND ep_no=?",
                 [u["id"], wid, int(ep or 1)]):
            return {"ok": True, "already": True, "coins": _coins_of(u["id"])}
    coins = _coins_of(u["id"])
    if coins < amount:
        raise HTTPException(402, "코인이 부족해요")
    # 19+ 전용 작품의 해금·구매는 성인인증을 마친 계정만
    if kind in ("episode", "work") and ref:
        wid = ref.split(":")[0]
        if _work_is_adult(wid) and not _adult_ok(u):
            raise HTTPException(403, "19+ 전용 작품은 성인인증 후 이용할 수 있습니다")
    coins = _add_coins(u["id"], -amount, kind, ref)
    if kind == "episode" and ref:
        wid, ep = (ref.rsplit(":", 1) + ["1"])[:2] if ":" in ref else (ref, "1")
        s.upsert("sh_unlocks", {"user_id": u["id"], "work_id": wid, "ep_no": int(ep or 1),
                                "created_at": now_iso()}, ["user_id", "work_id", "ep_no"], [])
    return {"ok": True, "coins": coins}


# ---------------------------------------------------------------- reviews / comments
@app.get("/api/works/{work_id}/reviews")
def api_reviews(work_id: str, sh_sid: str | None = Cookie(default=None)):
    u = user_of(sh_sid)
    if _work_is_adult(work_id) and not _adult_ok(u):
        raise HTTPException(403, "19+ 전용 작품은 성인인증 후 이용할 수 있습니다")
    uid = u["id"] if u else ""
    rows = store().q(
        "SELECT r.*, u.name AS user_name FROM sh_reviews r JOIN sh_users u ON u.id=r.user_id "
        "WHERE r.work_id=? ORDER BY r.created_at DESC LIMIT 100", [work_id])
    return {"ok": True, "reviews": [
        {"id": r["id"], "name": r["user_name"], "stars": int(r["stars"]), "text": r["body"],
         "date": (r["created_at"] or "")[:10], "mine": r["user_id"] == uid} for r in rows]}


@app.post("/api/works/{work_id}/reviews")
def api_add_review(work_id: str, body: dict, sh_sid: str | None = Cookie(default=None)):
    u = require_user(sh_sid)
    if _work_is_adult(work_id) and not _adult_ok(u):
        raise HTTPException(403, "19+ 전용 작품은 성인인증 후 이용할 수 있습니다")
    text = _clean(body.get("body"), 400)
    if len(text) < 2:
        raise HTTPException(400, "리뷰 내용을 조금 더 적어 주세요")
    try:
        stars = max(1, min(5, int(body.get("stars") or 5)))
    except Exception:
        stars = 5
    s = store()
    s.insert("sh_reviews", {"id": new_id(), "user_id": u["id"], "work_id": work_id,
                            "stars": stars, "body": text, "created_at": now_iso()})
    return api_reviews(work_id, sh_sid)


@app.delete("/api/reviews/{review_id}")
def api_del_review(review_id: str, sh_sid: str | None = Cookie(default=None)):
    u = require_user(sh_sid)
    store().x("DELETE FROM sh_reviews WHERE id=? AND user_id=?", [review_id, u["id"]])
    return {"ok": True}


@app.get("/api/chars/{char_id}/comments")
def api_comments(char_id: str, sh_sid: str | None = Cookie(default=None)):
    u = user_of(sh_sid)
    uid = u["id"] if u else ""
    rows = store().q(
        "SELECT c.*, EXISTS(SELECT 1 FROM sh_comment_likes l WHERE l.comment_id=c.id AND l.user_id=?) AS liked "
        "FROM sh_char_comments c WHERE c.char_id=? ORDER BY c.created_at DESC LIMIT 100", [uid, char_id])
    return {"ok": True, "comments": [
        {"id": r["id"], "n": r["name"], "t": r["body"], "l": int(r["likes"]),
         "mine": r["user_id"] == uid, "liked": bool(r["liked"])} for r in rows]}


@app.post("/api/chars/{char_id}/comments")
def api_add_comment(char_id: str, body: dict, sh_sid: str | None = Cookie(default=None)):
    u = require_user(sh_sid)
    text = _clean(body.get("body"), 200)
    if not text:
        raise HTTPException(400, "댓글 내용을 입력해 주세요")
    store().insert("sh_char_comments", {
        "id": new_id(), "user_id": u["id"], "char_id": char_id, "name": _clean(body.get("name"), 12) or u["name"],
        "body": text, "likes": 0, "created_at": now_iso(),
    })
    return api_comments(char_id, sh_sid)


@app.post("/api/comments/{comment_id}/like")
def api_like_comment(comment_id: str, sh_sid: str | None = Cookie(default=None)):
    u = require_user(sh_sid)
    s = store()
    row = s.one("SELECT 1 AS x FROM sh_comment_likes WHERE user_id=? AND comment_id=?", [u["id"], comment_id])
    if row:
        s.x("DELETE FROM sh_comment_likes WHERE user_id=? AND comment_id=?", [u["id"], comment_id])
        s.x("UPDATE sh_char_comments SET likes=CASE WHEN likes>0 THEN likes-1 ELSE 0 END WHERE id=?", [comment_id])
        liked = False
    else:
        s.insert("sh_comment_likes", {"user_id": u["id"], "comment_id": comment_id, "created_at": now_iso()})
        s.x("UPDATE sh_char_comments SET likes=likes+1 WHERE id=?", [comment_id])
        liked = True
    n = s.one("SELECT likes FROM sh_char_comments WHERE id=?", [comment_id])
    return {"ok": True, "liked": liked, "likes": int(n["likes"]) if n else 0}


# ---------------------------------------------------------------- chat
_rl: dict[str, list[float]] = {}


def _rate_ok(uid: str, limit=40, window=60) -> bool:
    now = time.time()
    arr = [t for t in _rl.get(uid, []) if now - t < window]
    if len(arr) >= limit:
        _rl[uid] = arr
        return False
    arr.append(now)
    _rl[uid] = arr
    return True


@app.delete("/api/admin/characters/{char_id}")
def api_admin_delete_character(char_id: str, request: Request):
    """운영자: 시험·부적절 캐릭터 내리기(SH_ADMIN_TOKEN 필요)."""
    token = os.environ.get("SH_ADMIN_TOKEN") or ""
    given = request.headers.get("x-admin-token") or ""
    if not token or not hmac.compare_digest(token, given):
        raise HTTPException(401, "권한이 없어요")
    s = store()
    if not s.one("SELECT id FROM sh_characters WHERE id=?", [char_id]):
        raise HTTPException(404, "없는 캐릭터예요")
    for t in ("sh_characters", "sh_chat_msgs", "sh_chat_sessions", "sh_char_affinity", "sh_char_unlocks", "sh_char_favs"):
        s.x(f"DELETE FROM {t} WHERE " + ("id=?" if t == "sh_characters" else "char_id=?"), [char_id])
    return {"ok": True}


@app.get("/api/chat/ranking")
def api_chat_ranking(days: int = 7, limit: int = 10):
    """요즘 가장 많이 대화한 캐릭터 — DB(sh_chat_msgs) 집계."""
    s = store()
    since = (datetime.now(KST) - timedelta(days=max(1, min(90, days)))).replace(microsecond=0).isoformat()
    rows = s.q(
        "SELECT char_id, char_name, COUNT(*) AS n FROM sh_chat_msgs "
        "WHERE role='c' AND created_at>=? GROUP BY char_id, char_name ORDER BY n DESC LIMIT ?",
        [since, max(1, min(50, limit))])
    total = s.one("SELECT COUNT(*) AS n FROM sh_chat_msgs WHERE role='c' AND created_at>=?", [since])
    return {"ok": True, "days": days, "total": int((total or {"n": 0})["n"]),
            "ranking": [{"charId": r["char_id"], "name": r["char_name"] or r["char_id"],
                         "messages": int(r["n"])} for r in rows]}


@app.get("/api/chat/live")
def api_chat_live(limit: int = 12):
    """캐릭터들이 방금 나눈 대사 — 로비의 실시간 대화 피드."""
    rows = store().q(
        "SELECT char_id, char_name, narr, text, created_at FROM sh_chat_msgs "
        "WHERE role='c' ORDER BY created_at DESC LIMIT ?", [max(1, min(40, limit))])
    return {"ok": True, "live": [
        {"charId": r["char_id"], "name": r["char_name"] or r["char_id"], "narr": r["narr"] or "",
         "text": r["text"], "ts": _ts(r["created_at"])} for r in rows]}


@app.post("/api/chat/send")
def api_chat_send(body: dict, sh_sid: str | None = Cookie(default=None)):
    u = require_user(sh_sid)
    uid = u["id"]
    text = _clean(body.get("text"), 400)
    if not text:
        raise HTTPException(400, "메시지를 입력해 주세요")
    if not _rate_ok(uid):
        raise HTTPException(429, "잠시 후 다시 말을 걸어 주세요")
    char = body.get("char") or {}
    cid = _clean(char.get("id"), 40) or "seoha"
    cname = _clean(char.get("name"), 20) or cid
    sess = body.get("session") or {}
    sid = _clean(sess.get("id"), 40) or new_id()
    tone = _clean(body.get("tone"), 12)
    s = store()
    s.upsert("sh_chat_sessions", {
        "id": sid, "user_id": uid, "char_id": cid, "title": _clean(sess.get("title"), 40) or "대화",
        "scenario": int(sess.get("scenario") or 0), "beat": int(sess.get("beat") or 0),
        "done": 1 if sess.get("done") else 0, "created_at": now_iso(), "updated_at": now_iso(),
        "char_name": cname,
    }, ["id"], ["title", "scenario", "beat", "done", "updated_at", "char_name"])
    s.insert("sh_chat_msgs", {"id": new_id(), "session_id": sid, "user_id": uid, "char_id": cid,
                              "char_name": cname, "role": "u", "narr": "", "text": text,
                              "source": "user", "created_at": now_iso()})
    history = sess.get("msgs") if isinstance(sess.get("msgs"), list) else []
    persona = body.get("persona") if isinstance(body.get("persona"), dict) else {}
    if not (persona or {}).get("name"):
        prow = s.one("SELECT name, role FROM sh_persona WHERE user_id=?", [uid])
        if prow:
            persona = {"name": prow["name"] or "", "role": prow["role"] or ""}
    memory = _clean(body.get("memory"), 600)
    if not memory:
        mrow = s.one("SELECT note FROM sh_memory WHERE user_id=? AND char_id=?", [uid, cid])
        memory = (mrow or {}).get("note") or ""
    try:
        aff = int(body.get("affinity") or 0)
    except Exception:
        aff = 0
    out = ai.reply(char, body.get("scenario") or {}, text, history, tone,
                   persona=persona, memory=memory, affinity=aff)
    if out:
        s.insert("sh_chat_msgs", {"id": new_id(), "session_id": sid, "user_id": uid, "char_id": cid,
                                  "char_name": cname, "role": "c", "narr": out.get("n", ""),
                                  "text": out["t"], "source": out.get("source", "gemini"),
                                  "created_at": now_iso()})
        s.x("UPDATE sh_char_affinity SET value = CASE WHEN value+4 > 100 THEN 100 ELSE value+4 END "
            "WHERE user_id=? AND char_id=?", [uid, cid])
        return {"ok": True, "reply": {"n": out.get("n", ""), "t": out["t"]},
                "chips": out.get("chips") or [], "source": out.get("source", "gemini")}
    return {"ok": True, "reply": None, "source": "fallback"}


@app.get("/api/chat/sessions")
def api_sessions(char: str | None = None, sh_sid: str | None = Cookie(default=None)):
    u = require_user(sh_sid)
    payload = _sessions_payload(u["id"])
    if char:
        return {"ok": True, "sessions": payload.get(char, [])}
    return {"ok": True, "sessions": payload}


@app.post("/api/chat/sessions")
def api_new_session(body: dict, sh_sid: str | None = Cookie(default=None)):
    u = require_user(sh_sid)
    sid = _clean(body.get("id"), 40) or new_id()
    store().upsert("sh_chat_sessions", {
        "id": sid, "user_id": u["id"], "char_id": _clean(body.get("char_id"), 40),
        "title": _clean(body.get("title"), 40) or "대화", "scenario": int(body.get("scenario") or 0),
        "beat": 0, "done": 0, "created_at": now_iso(), "updated_at": now_iso(),
        "char_name": _clean(body.get("char_name"), 20),
    }, ["id"], ["updated_at"])
    intro = body.get("intro") or {}
    if intro.get("t"):
        store().insert("sh_chat_msgs", {
            "id": new_id(), "session_id": sid, "user_id": u["id"],
            "char_id": _clean(body.get("char_id"), 40), "char_name": _clean(body.get("char_name"), 20),
            "role": "c", "narr": _clean(intro.get("n"), 160), "text": _clean(intro.get("t"), 400),
            "source": "intro", "created_at": now_iso(),
        })
    return {"ok": True, "id": sid}


# ---------------------------------------------------------------- creator studio
@app.post("/api/works")
def api_create_work(body: dict, sh_sid: str | None = Cookie(default=None)):
    u = require_user(sh_sid)
    title = _clean(body.get("title"), 40)
    if len(title) < 2:
        raise HTTPException(400, "작품 제목을 입력해 주세요")
    episodes = body.get("episodes") or []
    if not isinstance(episodes, list) or not episodes:
        raise HTTPException(400, "1화 이상 등록해 주세요")
    adult = body.get("adult") is True
    if adult and not _adult_ok(u):
        raise HTTPException(403, "19+ 전용 작품을 올리려면 먼저 성인인증을 마쳐 주세요")
    if _blocked_text(title, body.get("desc"), *[e.get("body") for e in episodes if isinstance(e, dict)]):
        raise HTTPException(400, "노골적인 성적 표현이 포함된 작품은 올릴 수 없습니다")
    s = store()
    wid = "u" + new_id()[:12]
    s.insert("sh_works", {"id": wid, "user_id": u["id"], "title": title,
                          "genre": _clean(body.get("genre"), 20) or "asmr",
                          "summary": _clean(body.get("desc"), 300),
                          "cover": _clean(body.get("cover"), 40) or "after-spring-rain",
                          "author": _clean(body.get("author"), 20) or u["name"],
                          "created_at": now_iso()})
    if adult:
        s.insert("sh_adult_works", {"work_id": wid, "user_id": u["id"], "created_at": now_iso()})
    for i, ep in enumerate(episodes[:20], start=1):
        t = _clean(ep.get("title"), 40)
        if not t:
            continue
        s.insert("sh_episodes", {"id": new_id(), "work_id": wid, "n": i, "title": t,
                                 "body": _clean(ep.get("body"), 4000),
                                 "minutes": max(1, min(60, int(ep.get("minutes") or 8))),
                                 "created_at": now_iso()})
    return {"ok": True, "work": [w for w in _user_works(u["id"], _adult_ok(u)) if w["id"] == wid][0]}


@app.delete("/api/works/{work_id}")
def api_delete_work(work_id: str, sh_sid: str | None = Cookie(default=None)):
    """내가 올린 작품 내리기."""
    u = require_user(sh_sid)
    s = store()
    w = s.one("SELECT id FROM sh_works WHERE id=? AND user_id=?", [work_id, u["id"]])
    if not w:
        raise HTTPException(404, "내가 올린 작품이 아니에요")
    s.x("DELETE FROM sh_episodes WHERE work_id=?", [work_id])
    s.x("DELETE FROM sh_adult_works WHERE work_id=?", [work_id])
    s.x("DELETE FROM sh_media WHERE work_id=?", [work_id])
    s.x("DELETE FROM sh_works WHERE id=?", [work_id])
    return {"ok": True}


@app.delete("/api/admin/works/{work_id}")
def api_admin_delete_work(work_id: str, request: Request):
    """운영자 작품 내리기 — SH_ADMIN_TOKEN 과 같은 값이 머리글에 있어야 합니다."""
    token = os.environ.get("SH_ADMIN_TOKEN") or ""
    given = request.headers.get("x-admin-token") or ""
    if not token or not hmac.compare_digest(token, given):
        raise HTTPException(401, "권한이 없어요")
    s = store()
    if not s.one("SELECT id FROM sh_works WHERE id=?", [work_id]):
        raise HTTPException(404, "없는 작품이에요")
    s.x("DELETE FROM sh_episodes WHERE work_id=?", [work_id])
    s.x("DELETE FROM sh_adult_works WHERE work_id=?", [work_id])
    s.x("DELETE FROM sh_media WHERE work_id=?", [work_id])
    s.x("DELETE FROM sh_works WHERE id=?", [work_id])
    return {"ok": True}


@app.get("/api/works")
def api_works_list(sh_sid: str | None = Cookie(default=None)):
    """스튜디오 작품 목록. 19+ 작품은 성인인증을 마친 세션에만 내려줍니다."""
    adult_ok = _adult_ok(user_of(sh_sid))
    s = store()
    where = "" if adult_ok else "WHERE a.work_id IS NULL "
    rows = s.q("SELECT w.*, u.name AS user_name, CASE WHEN a.work_id IS NULL THEN 0 ELSE 1 END AS is_adult "
               "FROM sh_works w JOIN sh_users u ON u.id=w.user_id "
               "LEFT JOIN sh_adult_works a ON a.work_id=w.id "
               + where + "ORDER BY w.created_at DESC LIMIT 60")
    out = []
    for r in rows:
        eps = s.q("SELECT n, title, body, minutes FROM sh_episodes WHERE work_id=? ORDER BY n", [r["id"]])
        media = s.q("SELECT id, kind, ep_no, name, mime, size FROM sh_media WHERE work_id=? ORDER BY ep_no, kind", [r["id"]])
        out.append({"id": r["id"], "title": r["title"], "genre": r["genre"] or "asmr",
                    "media": [{"id": m["id"], "kind": m["kind"], "ep": int(m["ep_no"] or 1), "name": m["name"] or "",
                               "mime": m["mime"] or "", "size": int(m["size"] or 0), "url": f"/api/media/{m['id']}"} for m in media],
                    "desc": r["summary"] or "", "cover": r["cover"], "author": r["user_name"],
                    "adult": bool(int(r.get("is_adult") or 0)),
                    "createdAt": _ts(r["created_at"]),
                    "episodes": [{"n": e["n"], "title": e["title"], "body": e["body"] or "",
                                  "minutes": int(e["minutes"] or 10)} for e in eps]})
    return {"ok": True, "works": out}




# ---------------------------------------------------------------- 작품 미디어(음원·이미지)
MEDIA_MAX = 5 * 1024 * 1024          # 5MB
MEDIA_IMAGE = ("image/jpeg", "image/png", "image/webp", "image/gif")
MEDIA_AUDIO = ("audio/mpeg", "audio/mp4", "audio/aac", "audio/wav", "audio/x-wav", "audio/ogg")


@app.post("/api/works/{work_id}/media")
def api_add_media(work_id: str, body: dict, sh_sid: str | None = Cookie(default=None)):
    """크리에이터·관리자가 작품의 표지 이미지와 회차 음원을 직접 등록합니다.

    - 내가 올린 작품만(또는 `x-admin-token` 운영자). 19+ 작품은 성인인증 계정만.
    - 파일은 base64 로 받아 DB(sh_media)에 보관하고 `GET /api/media/{id}` 로 내려줍니다.
    - 5MB 이하, 이미지(jpeg/png/webp/gif)와 음원(mp3/m4a/aac/wav/ogg)만.
    """
    u = require_user(sh_sid)
    s = store()
    w = s.one("SELECT * FROM sh_works WHERE id=?", [work_id])
    if not w:
        raise HTTPException(404, "없는 작품이에요")
    if w["user_id"] != u["id"]:
        raise HTTPException(403, "내가 올린 작품만 등록할 수 있어요")
    if _work_is_adult(work_id) and not _adult_ok(u):
        raise HTTPException(403, "19+ 작품의 미디어는 성인인증 후 등록할 수 있습니다")
    kind = _clean(body.get("kind"), 10)
    if kind not in ("image", "audio"):
        raise HTTPException(400, "kind 는 image 또는 audio 입니다")
    try:
        ep_no = max(1, min(50, int(body.get("ep") or 1)))
    except Exception:
        ep_no = 1
    mime = _clean(body.get("mime"), 40).lower()
    allowed = MEDIA_IMAGE if kind == "image" else MEDIA_AUDIO
    if mime not in allowed:
        raise HTTPException(400, f"지원하지 않는 형식입니다 ({kind})")
    raw = str(body.get("data") or "")
    if raw.startswith("data:"):
        raw = raw.split(",", 1)[-1]
    try:
        blob = base64.b64decode(raw, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(400, "파일 데이터를 읽을 수 없습니다")
    if not blob:
        raise HTTPException(400, "빈 파일입니다")
    if len(blob) > MEDIA_MAX:
        raise HTTPException(413, "파일은 5MB 이하만 올릴 수 있습니다")
    mid = "m" + new_id()
    s.insert("sh_media", {"id": mid, "work_id": work_id, "user_id": u["id"], "kind": kind,
                          "ep_no": ep_no, "name": _clean(body.get("name"), 80) or f"{kind}-{ep_no}",
                          "mime": mime, "size": len(blob), "data": base64.b64encode(blob).decode(),
                          "created_at": now_iso()})
    return {"ok": True, "media": {"id": mid, "kind": kind, "ep": ep_no, "name": _clean(body.get("name"), 80),
                                  "mime": mime, "size": len(blob), "url": f"/api/media/{mid}"}}


@app.get("/api/media/{media_id}")
def api_media(media_id: str, sh_sid: str | None = Cookie(default=None)):
    """미디어 파일. 19+ 작품의 미디어는 성인인증 세션에만 내려줍니다."""
    row = store().one("SELECT * FROM sh_media WHERE id=?", [media_id])
    if not row:
        raise HTTPException(404, "없는 파일이에요")
    if _work_is_adult(row["work_id"]) and not _adult_ok(user_of(sh_sid)):
        raise HTTPException(403, "19+ 전용 미디어입니다. 성인인증 후 이용해 주세요")
    try:
        blob = base64.b64decode(row["data"] or "")
    except Exception:
        raise HTTPException(500, "파일을 읽을 수 없어요")
    headers = {"Cache-Control": "private, no-store"} if _work_is_adult(row["work_id"]) else {"Cache-Control": "public, max-age=3600"}
    if row["kind"] == "image":
        headers["Content-Disposition"] = "inline"
    return Response(content=blob, media_type=row["mime"] or "application/octet-stream", headers=headers)


@app.delete("/api/media/{media_id}")
def api_del_media(media_id: str, sh_sid: str | None = Cookie(default=None)):
    u = require_user(sh_sid)
    s = store()
    row = s.one("SELECT * FROM sh_media WHERE id=?", [media_id])
    if not row:
        raise HTTPException(404, "없는 파일이에요")
    if row["user_id"] != u["id"]:
        raise HTTPException(403, "내가 올린 파일만 지울 수 있어요")
    s.x("DELETE FROM sh_media WHERE id=?", [media_id])
    return {"ok": True}


# ---------------------------------------------------------------- static files
@app.get("/")
def index():
    return FileResponse(os.path.join(ROOT, "index.html"))


app.mount("/assets", StaticFiles(directory=os.path.join(ROOT, "assets")), name="assets")


@app.exception_handler(HTTPException)
def _http_error(request: Request, exc: HTTPException):
    return JSONResponse({"ok": False, "error": exc.detail}, status_code=exc.status_code,
                        headers=getattr(exc, "headers", None) or {})
