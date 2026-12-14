# 3자 교차 검수 요청 — 사운드하트 19+ 성인인증 게이트 · 심야 다크무드 개편

당신은 한국 실서비스(오디오툰·AI 캐릭터 채팅, FastAPI + 정적 JS)의 **보안·UX 검수자**입니다.
아래 개편의 실제 코드 조각과 실측 결과를 보고, **지금 배포하면 문제가 되는 것**만 우선순위로 짚어 주세요.

## 요구사항(전원대 님 지시)
1. 20~40대 성인 타겟(심야 로맨스·스릴러·느와르·감성 ASMR) 컨셉 + 다크 무드로 전체 테마·장르·카피 개편.
2. **실제로 동작하는** 성인인증 게이트(생년월일/약관 확인 + 실제 서비스용 본인인증 연동 자리, 세션/DB 반영),
   19+ 전용 카테고리/접근 제어, 크리에이터 스튜디오에서 19+ 플래그로 작품 등록·관리.
3. 노골적 성인물(NSFW) 생성·노출 금지. 기본 시드/AI 캐릭터 대사는 건전한 성숙 로맨스·스릴러·느와르 범위 유지.
4. 390px 모바일 가로 넘침 0, 가독성·터치 영역 확보. Render 라이브(https://soundheart.onrender.com) 반영.

## 구현 요약
- DB: `sh_users`에 birth/adult_ok/adult_at/adult_method 추가, `sh_works.adult` 추가, `sh_adult_verify` 감사 로그.
- 인증: `POST /api/adult/verify` (생년월일+약관 동의, 만 19세 미만 403, 1년 유효), `POST /api/adult/provider`
  (외부 본인인증사 HMAC-SHA256 서명 결과 수신 자리), `POST /api/adult/revoke`, `GET /api/adult/status`.
- 접근 제어: `GET /api/works`는 미인증 세션에 adult=0만 반환, 19+ 작품 리뷰/해금(spend) 차단,
  스튜디오 19+ 등록은 인증 계정만. 프론트는 `state.adult`(서버 응답 사본)로 목록 필터·잠금 표시.
- 프론트: 상단 19 토글 → 게이트 모달(년/월/일 select + 2개 동의 체크), `#/adult` 전용관,
  홈 '심야 전용관' 섹션(미인증 시 블러+자물쇠), 19+ 카드 잠금/직접 URL 차단, 스튜디오 19+ 스위치.
- 콘텐츠: 장르 5종(심야 로맨스/스릴러/느와르/힐링 ASMR/오디오 드라마), 작품 30편(그중 19+ 6편, 노골적 묘사 없음).

## 실측(390px, Playwright, 로컬 서버)
- 미인증 홈: 19+ 섹션 카드 4장 잠금, `#/play/w25` 직접 접근 시 게이트 화면, 19 토글 → 게이트 모달 정상.
- 만 19세 미만 입력 → "만 19세 미만은 19+ 전용 콘텐츠를 이용할 수 없습니다" 거절.
- 1990-05-12 인증 → 서버 응답 {verified:true, age:36, birth:"1990.05.**", expiresAt:"2027-12-15"},
  홈 19+ 카드 4장 열림·자물쇠 0, 전용관 카드 6장, 19+ 작품 재생 정상, 스튜디오 19+ 작품 등록 성공.
- 인증 해제 → 서버 verified:false, 전용관 다시 잠김.
- 가로 넘침 0(documentElement.scrollWidth 390 = innerWidth), 콘솔 오류 0.
- pytest 26건 통과(성인인증 7건 신규: 미성년 거절/동의 누락/날짜 형식/작품 필터/리뷰 차단/서명 검증/해제).

## 검수 질문
1. **보안**: 서버측 강제가 충분한가? 우회 경로(정적 data.js의 19+ 작품 본문이 인증 없이도 내려가는 점 포함)를 어떻게 닫아야 하는가?
   생년월일 검증·나이 계산·만료·감사로그·개인정보(마스킹)에서 실제 결함은?
2. **게이트 UX/모바일**: 19세 미만/오입력/서버 오류/로그아웃 상태에서 흐름이 끊기는 곳, 터치·가독성 문제.
3. **콘텐츠 규정**: 19+ 시드 카피가 국내 기준(청소년보호법·정보통신망법)에서 문제 될 표현이 있는지, 등급표시·고지가 충분한지.
4. **배포 리스크**: SQLite/PostgreSQL 양쪽 마이그레이션, Render 재배포 시 기존 데이터 영향, 캐시 버전.

출력 형식(한국어, 짧게):
- `[치명] / [높음] / [보통]` 태그를 붙인 지적 목록. 각 항목: 문제 → 근거(코드 위치) → 고칠 방법 1~3줄.
- 마지막에 "지금 배포 가능/보류" 한 줄 판정.

---

## 코드 (발췌)

### server/app.py — 성인인증 헬퍼
```
# ---------------------------------------------------------------- 성인인증(19+)
ADULT_AGE = 19
ADULT_VALID_DAYS = 365  # 본인인증 유효기간 1년 — 만료되면 다시 인증


def _parse_birth(v) -> str | None:
    """'1991-03-14' · '19910314' · '1991.03.14' 를 모두 받아 ISO 날짜로 돌려줍니다."""
    raw = re.sub(r"[^0-9]", "", str(v or ""))
    if len(raw) != 8:
        return None
    try:
        d = datetime.strptime(raw, "%Y%m%d").date()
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


def _adult_state(user: dict | None) -> dict:
    """사용자의 19+ 인증 상태. 인증일로부터 1년이 지나면 만료로 봅니다."""
    if not user:
        return {"verified": False, "age": None, "birth": "", "method": "",
                "verifiedAt": "", "expiresAt": ""}
    ok = bool(user.get("adult_ok"))
    at = user.get("adult_at") or ""
    valid, expires = False, ""
    if ok and at:
        try:
            exp = datetime.fromisoformat(at) + timedelta(days=ADULT_VALID_DAYS)
            expires = exp.date().isoformat()
            valid = datetime.now(KST) <= exp
        except Exception:
            valid = False
    birth = user.get("birth") or ""
    age = _age_of(birth) if re.match(r"^\d{4}-\d{2}-\d{2}$", birth) else None
    return {"verified": valid, "age": age, "birth": _mask_birth(birth),
            "method": (user.get("adult_method") or "") if valid else "",
            "verifiedAt": (at or "")[:10] if valid else "", "expiresAt": expires if valid else ""}


def _adult_ok(user: dict | None) -> bool:
    return bool(_adult_state(user).get("verified"))


def _work_is_adult(work_id: str) -> bool:
    row = store().one("SELECT adult FROM sh_works WHERE id=?", [work_id])
    return bool(row and int(row.get("adult") or 0))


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
    for r in rows:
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
        "artistWorks": _user_works(uid),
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


def _user_works(uid: str) -> list[dict]:
    s = store()
    rows = s.q("SELECT * FROM sh_works WHERE user_id=? ORDER BY created_at DESC", [uid])
    out = []
    for r in rows:
        eps = s.q("SELECT n, title, body, minutes FROM sh_episodes WHERE work_id=? ORDER BY n", [r["id"]])
        out.append({
            "id": r["id"], "title": r["title"], "genre": r["genre"] or "healing", "desc": r["summary"] or "",
            "cover": r["cover"] or "after-spring-rain", "author": r["author"] or "",
            "adult": bool(int(r.get("adult") or 0)),
            "createdAt": _ts(r["created_at"]),
            "episodes": [{"n": e["n"], "title": e["title"], "body": e["body"] or "",
                          "minutes": int(e["minutes"] or 10)} for e in eps],
        })
    return out



```

### server/app.py — 성인인증 API
```
# ---------------------------------------------------------------- 성인인증 (19+ 게이트)
@app.get("/api/adult/status")
def api_adult_status(sh_sid: str | None = Cookie(default=None)):
    """지금 세션의 19+ 인증 상태. 로그인 전이면 미인증입니다."""
    u = user_of(sh_sid)
    return {"ok": True, "loggedIn": bool(u), "adult": _adult_state(u),
            "provider": _adult_provider_name(), "age": ADULT_AGE}


@app.post("/api/adult/verify")
def api_adult_verify(body: dict, sh_sid: str | None = Cookie(default=None)):
    """생년월일 + 약관 동의로 만 19세 이상을 확인하고 세션·DB에 남깁니다.

    - 만 19세 미만이면 403과 함께 거절하고, 시도 기록을 sh_adult_verify 에 남깁니다.
    - DB에는 생년월일의 '일'을 가린 값만 남깁니다(1991.03.**).
    """
    u = require_user(sh_sid)
    agree = bool(body.get("agree"))
    terms = bool(body.get("terms", body.get("agree")))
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
    s.x("UPDATE sh_users SET birth=?, adult_ok=1, adult_at=?, adult_method=? WHERE id=?",
        [birth, datetime.now(KST).isoformat(timespec="seconds"), "birth", u["id"]])
    row = s.one("SELECT * FROM sh_users WHERE id=?", [u["id"]])
    return {"ok": True, "adult": _adult_state(row)}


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
    if (payload.get("result") or "success") != "success":
        raise HTTPException(400, "본인인증이 완료되지 않았습니다")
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
    s.x("UPDATE sh_users SET birth=?, adult_ok=1, adult_at=?, adult_method=? WHERE id=?",
        [birth, datetime.now(KST).isoformat(timespec="seconds"), "provider", u["id"]])
    row = s.one("SELECT * FROM sh_users WHERE id=?", [u["id"]])
    return {"ok": True, "adult": _adult_state(row)}


@app.post("/api/adult/revoke")
def api_adult_revoke(sh_sid: str | None = Cookie(default=None)):
    """이 기기에서 19+ 인증을 해제합니다(다음에 보려면 다시 인증)."""
    u = require_user(sh_sid)
    store().x("UPDATE sh_users SET adult_ok=0, adult_at=NULL, adult_method=NULL WHERE id=?", [u["id"]])
    return {"ok": True, "adult": _adult_state(None)}


def _adult_provider_name() -> str:
    return "external" if (os.environ.get("SH_ADULT_PROVIDER_SECRET") or "") else "birth"



```

### server/app.py — 작품 등록/목록/리뷰/해금
```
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
    adult = bool(body.get("adult"))
    if adult and not _adult_ok(u):
        raise HTTPException(403, "19+ 전용 작품을 올리려면 먼저 성인인증을 마쳐 주세요")
    s = store()
    wid = "u" + new_id()[:12]
    s.insert("sh_works", {"id": wid, "user_id": u["id"], "title": title,
                          "genre": _clean(body.get("genre"), 20) or "asmr",
                          "summary": _clean(body.get("desc"), 300),
                          "cover": _clean(body.get("cover"), 40) or "after-spring-rain",
                          "author": _clean(body.get("author"), 20) or u["name"],
                          "adult": 1 if adult else 0,
                          "created_at": now_iso()})
    for i, ep in enumerate(episodes[:20], start=1):
        t = _clean(ep.get("title"), 40)
        if not t:
            continue
        s.insert("sh_episodes", {"id": new_id(), "work_id": wid, "n": i, "title": t,
                                 "body": _clean(ep.get("body"), 4000),
                                 "minutes": max(1, min(60, int(ep.get("minutes") or 8))),
                                 "created_at": now_iso()})
    return {"ok": True, "work": [w for w in _user_works(u["id"]) if w["id"] == wid][0]}


@app.delete("/api/works/{work_id}")
def api_delete_work(work_id: str, sh_sid: str | None = Cookie(default=None)):
    """내가 올린 작품 내리기."""
    u = require_user(sh_sid)
    s = store()
    w = s.one("SELECT id FROM sh_works WHERE id=? AND user_id=?", [work_id, u["id"]])
    if not w:
        raise HTTPException(404, "내가 올린 작품이 아니에요")
    s.x("DELETE FROM sh_episodes WHERE work_id=?", [work_id])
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
    s.x("DELETE FROM sh_works WHERE id=?", [work_id])
    return {"ok": True}


@app.get("/api/works")
def api_works_list(sh_sid: str | None = Cookie(default=None)):
    """스튜디오 작품 목록. 19+ 작품은 성인인증을 마친 세션에만 내려줍니다."""
    adult_ok = _adult_ok(user_of(sh_sid))
    s = store()
    where = "" if adult_ok else "WHERE COALESCE(w.adult,0)=0 "
    rows = s.q("SELECT w.*, u.name AS user_name FROM sh_works w JOIN sh_users u ON u.id=w.user_id "
               + where + "ORDER BY w.created_at DESC LIMIT 60")
    out = []
    for r in rows:
        eps = s.q("SELECT n, title, body, minutes FROM sh_episodes WHERE work_id=? ORDER BY n", [r["id"]])
        out.append({"id": r["id"], "title": r["title"], "genre": r["genre"] or "asmr",
                    "desc": r["summary"] or "", "cover": r["cover"], "author": r["user_name"],
                    "adult": bool(int(r.get("adult") or 0)),
                    "createdAt": _ts(r["created_at"]),
                    "episodes": [{"n": e["n"], "title": e["title"], "body": e["body"] or "",
                                  "minutes": int(e["minutes"] or 10)} for e in eps]})
    return {"ok": True, "works": out}



```

### assets/js/app.js — 게이트/전용관
```
  // ---------------- 19+ 전용관 & 성인인증 게이트 ----------------
  function ageText(a) {
    const bits = [];
    if (a.birth) bits.push(`생년월일 ${a.birth}`);
    if (a.age) bits.push(`만 ${a.age}세`);
    return bits.join(' · ');
  }

  function gateFormHTML() {
    return `<div class="gate">
      <div class="gate-badge">19<span>+</span></div>
      <h2 class="gate-title">성인인증이 필요합니다</h2>
      <p class="gate-desc">심야 전용관은 만 19세 이상 이용자만 볼 수 있습니다.<br>생년월일을 확인하고 아래 항목에 동의해 주세요.</p>
      <div class="field"><label>생년월일</label>
        <div class="gate-dob">
          <select id="adultY" aria-label="출생 연도"><option value="">년</option>${Array.from({ length: 92 }, (_, i) => new Date().getFullYear() - i).map((y) => `<option value="${y}">${y}</option>`).join('')}</select>
          <select id="adultM" aria-label="출생 월"><option value="">월</option>${Array.from({ length: 12 }, (_, i) => `<option value="${i + 1}">${i + 1}</option>`).join('')}</select>
          <select id="adultD" aria-label="출생 일"><option value="">일</option>${Array.from({ length: 31 }, (_, i) => `<option value="${i + 1}">${i + 1}</option>`).join('')}</select>
        </div>
        <span class="gate-hint">만 나이 기준으로 확인합니다. 만 19세 미만은 인증할 수 없습니다.</span>
      </div>
      <label class="gate-check"><input type="checkbox" id="adultAge"><span>본인은 <b>만 19세 이상</b>이며, 타인의 정보를 도용하지 않았습니다.</span></label>
      <label class="gate-check"><input type="checkbox" id="adultTerms"><span>성인인증 및 19+ 콘텐츠 이용을 위한 <b>이용약관·개인정보 처리</b>에 동의합니다.</span></label>
      <div class="gate-err" id="adultErr"></div>
      <button class="btn-pink gate-submit" id="adultSubmit">성인인증하고 열기</button>
      <p class="gate-note">인증 정보는 생년월일의 일(day)을 가린 형태로만 보관하며, 유효기간은 1년입니다. 만 19세 미만은 19+ 콘텐츠를 이용할 수 없습니다.</p>
    </div>`;
  }

  function gateStatusHTML(a) {
    return `<div class="gate gate-ok">
      <div class="gate-badge ok">${icon('check', 22)}</div>
      <h2 class="gate-title">성인인증 완료</h2>
      <p class="gate-desc">${esc(ageText(a) || '만 19세 이상 확인')}</p>
      <dl class="gate-info">
        <div><dt>인증 방식</dt><dd>${a.method === 'provider' ? '본인인증사 연동' : '생년월일 확인'}</dd></div>
        <div><dt>인증일</dt><dd>${esc(a.verifiedAt || '-')}</dd></div>
        <div><dt>유효기간</dt><dd>${esc(a.expiresAt || '-')} 까지</dd></div>
      </dl>
      <div class="gate-actions">
        <a class="btn-pink" href="#/adult" data-close>19+ 전용관 들어가기</a>
        <button class="btn-line" id="adultRevoke">이 기기에서 인증 해제</button>
      </div>
      <p class="gate-note">성인인증은 계정에 저장됩니다. 공용 기기라면 사용 후 인증을 해제하세요.</p>
    </div>`;
  }

  function openAdultGate(nextHash) {
    const a = adult();
    openModal(`<button class="modal-close" data-close>${icon('close', 18)}</button>${a.verified ? gateStatusHTML(a) : gateFormHTML()}`, 'modal-gate');
    const rev = document.getElementById('adultRevoke');
    if (rev) rev.addEventListener('click', async () => {
      rev.disabled = true;
      try { if (window.SH_API && SH_API.online()) await SH_API.adultRevoke(); } catch (e) {}
      setAdult(null);
      closeModal(); render();
      toast('성인인증을 해제했어요');
    });
    const btn = document.getElementById('adultSubmit');
    if (btn) bindGateSubmit(btn, nextHash);
    const b = document.getElementById('adultY');
    if (b) setTimeout(() => { try { b.focus(); } catch (e) {} }, 80);
  }

  function ageFromBirth(iso) {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || '');
    if (!m) return -1;
    const d = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
    if (isNaN(d.getTime())) return -1;
    const t = new Date();
    let age = t.getFullYear() - d.getFullYear();
    if (t.getMonth() < d.getMonth() || (t.getMonth() === d.getMonth() && t.getDate() < d.getDate())) age -= 1;
    return age;
  }

  function bindGateSubmit(btn, nextHash) {
    btn.addEventListener('click', async () => {
      const y = ($('#adultY') || {}).value || '';
      const mo = ($('#adultM') || {}).value || '';
      const dy = ($('#adultD') || {}).value || '';
      const birth = (y && mo && dy) ? `${y}-${String(mo).padStart(2, '0')}-${String(dy).padStart(2, '0')}` : '';
      const okAge = !!($('#adultAge') || {}).checked;
      const okTerms = !!($('#adultTerms') || {}).checked;
      const err = $('#adultErr');
      const fail = (msg) => { if (err) { err.textContent = msg; err.classList.add('on'); } toast(msg); };
      if (!birth) return fail('생년월일을 입력해 주세요');
      const age = ageFromBirth(birth);
      if (age < 0 || age > 120) return fail('생년월일을 정확히 입력해 주세요');
      if (!okAge || !okTerms) return fail('만 19세 이상 확인과 약관 동의에 체크해 주세요');
      if (age < 19) return fail('만 19세 미만은 19+ 전용 콘텐츠를 이용할 수 없습니다');
      btn.disabled = true; btn.textContent = '확인 중…';
      try {
        if (!window.SH_API || !SH_API.online()) {
          setAdult({ verified: true, age, birth: birth.slice(0, 8) + '.**', method: 'local', verifiedAt: todayISO(), expiresAt: '' });
          toast('서버 연결 없이 이 브라우저에서만 인증했어요');
        } else {
          const r = await SH_API.adultVerify(birth, true);
          setAdult(r.adult);
          toast('성인인증이 완료됐어요');
        }
        closeModal();
        if (nextHash && nextHash !== location.hash) location.hash = nextHash;
        render();
      } catch (e) {
        btn.disabled = false; btn.textContent = '성인인증하고 열기';
        const msg = (e && e.message) || '성인인증에 실패했어요';
        fail(msg === 'login_required' ? '로그인 후 성인인증할 수 있어요' : msg);
      }
    });
  }

  function viewAdult() {
    const a = adult();
    const list = D.adultWorks();
    const head = pageHead('19+ 심야 전용관', '만 19세 이상 성인인증을 마친 계정에만 열리는 심야 로맨스 · 느와르 · 스릴러 컬렉션입니다.', '19+');
    const policy = `<div class="adult-policy">
      <b>19+ 전용관 운영 기준</b>
      <ul>
        <li>성인인증을 마치면 목록·재생·리뷰가 모두 열립니다.</li>
        <li>인증 유효기간은 1년이며, 만료되면 다시 인증해야 합니다.</li>
        <li>19+ 작품은 노골적인 성적 묘사 없이 분위기·서사 중심으로 제작됩니다.</li>
        <li>인증 정보는 생년월일의 일(day)을 가린 형태로만 보관합니다.</li>
      </ul>
    </div>`;
    if (!a.verified) {
      return `${head}
      <div class="adult-gate-wrap">
        <div class="gate">
          <div class="gate-badge">19<span>+</span></div>
          <h2 class="gate-title">아직 성인인증을 하지 않았어요</h2>
          <p class="gate-desc">생년월일 확인과 약관 동의 한 번이면<br>${list.length}편의 심야 전용 작품이 열립니다.</p>
          <button class="btn-pink gate-submit" id="adultStart">성인인증 시작</button>
          <p class="gate-note">만 19세 미만은 이용할 수 없습니다. 인증 없이는 19+ 목록도 보이지 않습니다.</p>
        </div>
        <div class="adult-locked-grid">
          ${list.slice(0, 6).map((w) => `<div class="adult-locked"><img src="${COVER(w)}${ASSET_V}" alt=""><span class="lk">${icon('lock', 16)} 19+</span></div>`).join('')}
        </div>
      </div>
      ${policy}${footerHTML()}`;
    }
    return `${head}
      <div class="adult-status">
        <span class="as-dot"></span>
        <span>성인인증 완료 · ${esc(ageText(a) || '만 19세 이상')}${a.expiresAt ? ` · ${esc(a.expiresAt)} 까지` : ''}</span>
        <button class="as-revoke" id="adultRevoke">인증 해제</button>
      </div>
      <div class="hp-grid adult-grid">${list.map(cardHTML).join('')}</div>
      ${policy}${footerHTML()}`;
  }

  function initAdult() {
    const start = $('#adultStart');
    if (start) start.addEventListener('click', () => openAdultGate('#/adult'));
    const blocked = $('#adultStartBlocked');
    if (blocked) blocked.addEventListener('click', () => openAdultGate(location.hash));
    const rev = $('#adultRevoke');
    if (rev) rev.addEventListener('click', async () => {
      if (!confirm('성인인증을 해제할까요? 19+ 작품이 다시 잠깁니다.')) return;
      rev.disabled = true;
      try { if (window.SH_API && SH_API.online()) await SH_API.adultRevoke(); } catch (e) {}
      setAdult(null); render(); toast('성인인증을 해제했어요');
    });
  }


```

### assets/js/app.js — 카드 잠금
```
  function cardHTML(w) {
    const c = D.creatorById(w.creator);
    const locked = D.isAdult(w) && !adultOn();
    const href = locked ? '#/adult' : `#/play/${w.id}`;
    return `<a class="hp-card${D.isAdult(w) ? ' is-adult' : ''}${locked ? ' is-locked' : ''}" href="${href}">
      <div class="hp-thumb">
        <img src="${COVER(w)}${ASSET_V}" alt="${esc(w.title)} 표지" loading="lazy">
        ${D.isAdult(w) ? '<span class="badge adult">19+</span>' : ''}
        ${locked ? `<span class="adult-lock">${icon('lock', 18)}<em>성인인증 후 열람</em></span>` : ''}
        ${badge(w)}
        ${w.badge && w.badge !== '19' ? `<span class="badge new">${w.badge}</span>` : ''}
        <span class="hp-dur">${fmtTime(w.dur)}</span>
      </div>
      <div class="hp-title2">${esc(w.title)}</div>
      <div class="hp-meta2"><span>${esc(c ? c.name : '')}</span><span>·</span><span>${locked ? '19+ 전용' : '조회 ' + fmtViews(w.views)}</span></div>
    </a>`;
  }

```

### assets/js/app.js — 19 토글 처리
```
    // 19 토글 — 실제 성인인증 게이트(생년월일 + 약관 동의, 서버 세션·DB 반영)
    const age = $('#ageToggle');
    if (age) age.addEventListener('click', () => openAdultGate(adultOn() ? '' : '#/adult'));
    paintAgeUI();

```

### assets/js/data.js — 19+ 시드 작품
```
    /* ───────── 19+ 전용 (성인인증 후 열람) — 성숙한 분위기의 로맨스·느와르·스릴러 ───────── */
    W({ id:'w25', title:'미드나잇 콜', genre:'romance', type:'음성', creator:'midnight', cover:'midnight-call', scene:'night', adult:true,
        desc:'2년 만에 걸려온 새벽 두 시의 전화. 헤어진 사람의 목소리는 여전히 같은 자리에서 시작됩니다. "지금, 창밖 봐." 끊지 못하는 통화 사이로, 두 사람의 마지막 밤이 다시 흐릅니다. 성인의 감정으로 듣는 심야 로맨스.',
        tags:['심야','로맨스','이별','전화','어른'], views:88420, likes:2640, dur:252, price:20, createdAt:'2026-12-12', badge:'19', adultOnly:true }),
    W({ id:'w26', title:'벨벳 느와르', genre:'noir', type:'음성', creator:'noirhouse', cover:'velvet-noir', scene:'city', adult:true,
        desc:'비 내리는 골목 끝, 문에 불이 꺼진 재즈바. 형사와 한 여자가 같은 잔을 사이에 두고 앉습니다. 서로가 무엇을 숨기고 있는지 알면서도, 아무도 먼저 말하지 않습니다.',
        tags:['느와르','재즈바','형사','밀회','밤'], views:64130, likes:1980, dur:268, price:20, createdAt:'2026-12-11', badge:'19', adultOnly:true }),
    W({ id:'w27', title:'마지막 열차', genre:'thriller', type:'음성', creator:'noirhouse', cover:'last-train', scene:'city', adult:true,
        desc:'새벽 3시, 막차가 떠난 지하철역. 플랫폼 끝에 서 있는 한 사람이 나와 같은 열차를 기다리고 있었습니다. 어제도, 그제도. 스릴러의 긴장을 끝까지 끌고 가는 19+ 전용작.',
        tags:['스릴러','지하철','추적','새벽','긴장'], views:52980, likes:1540, dur:238, price:20, createdAt:'2026-12-10', badge:'19', adultOnly:true }),
    W({ id:'w28', title:'느린 연소', genre:'romance', type:'음성', creator:'velvetroom', cover:'slow-burn', scene:'rain', adult:true,
        desc:'촛불 하나, 비 내리는 창, 마주 놓인 두 손. 말하지 않아도 오래 걸리는 사람들 사이의 거리. 서두르지 않는 어른의 로맨스를 담았습니다.',
        tags:['로맨스','어른','촛불','비','감정'], views:71240, likes:2310, dur:276, price:20, createdAt:'2026-12-09', badge:'19', adultOnly:true }),
    W({ id:'w29', title:'창문 너머의 목격자', genre:'thriller', type:'음성', creator:'midnight', cover:'silent-witness', scene:'city', adult:true,
        desc:'비가 내리는 밤, 맞은편 건물의 창문이 열려 있었습니다. 다음 날 아침, 그 방의 사람은 사라졌습니다. 목격자는 하나뿐이고, 그 목격자는 아무에게도 말하지 못합니다.',
        tags:['스릴러','목격','비','도시','미스터리'], views:44610, likes:1210, dur:244, price:20, createdAt:'2026-12-08', badge:'19', adultOnly:true }),
    W({ id:'w30', title:'심야 방송국', genre:'drama', type:'음성', creator:'velvetroom', cover:'night-studio', scene:'night', adult:true,
        desc:'자정부터 새벽 두 시까지, 아무도 듣지 않는 방송을 하는 남자. 어느 밤, 단 한 명의 청취자가 사연을 보내옵니다. 두 사람만 아는 주파수 위의 드라마.',
        tags:['드라마','라디오','심야','청취자','어른'], views:38220, likes:980, dur:258, price:20, createdAt:'2026-12-07', badge:'19', adultOnly:true }),

```

### server/db.py — 스키마
```
CREATE TABLE IF NOT EXISTS sh_adult_verify (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  birth TEXT,
  age INTEGER,
  method TEXT,
  result TEXT,
  provider TEXT,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS sh_adult_user_idx ON sh_adult_verify (user_id, created_at);

```

### server/db.py — 마이그레이션
```
MIGRATIONS = [
    "ALTER TABLE sh_characters ADD COLUMN art TEXT",
    "ALTER TABLE sh_characters ADD COLUMN tone TEXT",
    "ALTER TABLE sh_characters ADD COLUMN quote TEXT",
    "ALTER TABLE sh_characters ADD COLUMN intro TEXT",
    # 성인인증 — 생년월일(마스킹 저장)·인증 시각·방식·만료
    "ALTER TABLE sh_users ADD COLUMN birth TEXT",
    "ALTER TABLE sh_users ADD COLUMN adult_ok INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE sh_users ADD COLUMN adult_at TEXT",
    "ALTER TABLE sh_users ADD COLUMN adult_method TEXT",
    # 작품의 19+ 전용 표시
    "ALTER TABLE sh_works ADD COLUMN adult INTEGER NOT NULL DEFAULT 0",

```
