# 2차 검수 — 지적 반영 확인 (사운드하트 19+ 게이트)

1차에서 ChatGPT·Gemini가 공통으로 지적한 항목을 아래처럼 고쳤습니다. **아직 남은 구멍**만 짧게 지적해 주세요.

| 지적 | 반영 |
|---|---|
| 정적 번들에 19+ 본문 노출 | 6편(제목·소개·대사)을 `server/adult_content.py` 로 이동. `GET /api/adult/works` 가 인증 세션에만 내려주고 `Cache-Control: private, no-store`. `data.js` 에는 표지 파일명·id만 남김(미인증 잠금 카드는 제목 없이 '19+ 전용 작품'). pytest로 번들에 제목이 없음을 검사. |
| 개별 API 권한 누락 | `/api/adult/works`, 19+ 리뷰 GET/POST, `/api/spend`, `/api/me` 리뷰 묶음, `_user_works`(미인증 시 body 공백) 모두 서버 검사. 서버 전용 w25~w30 도 `_work_is_adult` 에 포함. |
| 생년월일 원본 저장(고지 불일치) | 원본 저장 안 함 — `1990.05.**` 마스킹 + `adult_age`(인증 시점 만 나이)만. 감사 로그도 연월+나이. |
| 문자열 "false" 참 처리 | `body.get("agree") is True`, `terms` 도 명시적 True만. 날짜는 정규식 `YYYY-MM-DD/./` 3형식만, 실제 달력 검증. |
| 본인인증 결과 계정 바인딩 없음 | `POST /api/adult/challenge` 일회용 ticket(15분, 계정 귀속, 1회 사용) + `result=="success"` 필수 + HMAC. |
| 해제 실패를 성공 표시 | 서버 성공 후에만 로컬 상태 해제, 실패 시 토스트+재시도. 해제 감사 로그 추가. 문구를 '계정 전체'로 수정. |
| 19+ 게시물 검수 없음 | 제목·소개·본문에 금지어 목록 검사(400). |
| 로그인 유도 부족 | 401 이면 오류 영역에 '로그인하기' 링크. |
| 마이그레이션 반복 실행 | 기존 러너가 각 ALTER 를 try/except 로 감싸 재실행 안전(1차 지적은 오해). PostgreSQL `ADD COLUMN ... DEFAULT` 사용. |
| 시도 제한 | `/api/adult/verify` 10분 8회 제한(429). |

추가 확인: 정적 호스팅(GitHub Pages)처럼 서버가 없을 때는 게이트가 '이 브라우저에만' 인증으로 내려가는데,
이는 실서비스(Render)에서만 서버 검증이 강제됩니다. 이 폴백을 없애는 게 맞는지도 판단해 주세요.

출력: `[치명]/[높음]/[보통]` 남은 지적만, 항목당 2줄 이내. 마지막에 배포 가능/보류 한 줄.

### 성인인증 API(현재)
```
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
    agree = body.get("agree") is True          # 문자열 "false" 등을 참으로 읽지 않습니다
    terms = body.get("terms", body.get("agree")) is True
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
    # 생년월일 원본은 남기지 않습니다 — 가린 값과 인증 시점의 만 나이만 보관(고지와 일치).
    s.x("UPDATE sh_users SET birth=?, adult_ok=1, adult_at=?, adult_method=?, adult_age=? WHERE id=?",
        [_mask_birth(birth), datetime.now(KST).isoformat(timespec="seconds"), "birth", age, u["id"]])
    row = s.one("SELECT * FROM sh_users WHERE id=?", [u["id"]])
    return JSONResponse({"ok": True, "adult": _adult_state(row)},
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
    s.x("UPDATE sh_users SET birth=?, adult_ok=1, adult_at=?, adult_method=?, adult_age=? WHERE id=?",
        [_mask_birth(birth), datetime.now(KST).isoformat(timespec="seconds"), "provider", age, u["id"]])
    s.x("UPDATE sh_adult_ticket SET used=1 WHERE ticket=?", [ticket])
    row = s.one("SELECT * FROM sh_users WHERE id=?", [u["id"]])
    return JSONResponse({"ok": True, "adult": _adult_state(row)},
                        headers={"Cache-Control": "private, no-store"})


@app.post("/api/adult/revoke")
def api_adult_revoke(sh_sid: str | None = Cookie(default=None)):
    """19+ 인증을 해제합니다(계정 전체 — 다음에 보려면 다시 인증)."""
    u = require_user(sh_sid)
    s = store()
    s.x("UPDATE sh_users SET adult_ok=0, adult_at=NULL, adult_method=NULL WHERE id=?", [u["id"]])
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



```

### _user_works(현재)
```
def _user_works(uid: str, adult_ok: bool = False) -> list[dict]:
    """내가 올린 작품. 19+ 작품은 인증이 없으면 본문(body)을 비워서 돌려줍니다(관리용 메타만)."""
    s = store()
    rows = s.q("SELECT * FROM sh_works WHERE user_id=? ORDER BY created_at DESC", [uid])
    out = []
    for r in rows:
        adult = bool(int(r.get("adult") or 0))
        hide = adult and not adult_ok
        eps = s.q("SELECT n, title, body, minutes FROM sh_episodes WHERE work_id=? ORDER BY n", [r["id"]])
        out.append({
            "id": r["id"], "title": r["title"], "genre": r["genre"] or "healing", "desc": r["summary"] or "",
            "cover": r["cover"] or "after-spring-rain", "author": r["author"] or "",
            "adult": adult, "locked": hide,
            "createdAt": _ts(r["created_at"]),
            "episodes": [{"n": e["n"], "title": e["title"],
                          "body": "" if hide else (e["body"] or ""),
                          "minutes": int(e["minutes"] or 10)} for e in eps],
        })
    return out



```
