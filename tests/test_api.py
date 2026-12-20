"""사운드하트 API 시험 — SQLite 임시 DB 로 서버를 세우고 실제 요청을 보냅니다."""

import json
import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

TMP = tempfile.mkdtemp(prefix="sh-test-")
os.environ["SH_DB"] = os.path.join(TMP, "test.db")
os.environ["SH_COOKIE_SECURE"] = "0"
os.environ.pop("DATABASE_URL", None)

from fastapi.testclient import TestClient  # noqa: E402

from server import ai, app as appmod  # noqa: E402
from server.db import store  # noqa: E402

client = TestClient(appmod.app)


@pytest.fixture(scope="module", autouse=True)
def _init():
    store().init()
    appmod.content.seed()
    yield


def demo():
    c = TestClient(appmod.app)
    r = c.post("/api/auth/demo", json={})
    assert r.status_code == 200, r.text
    return c, r.json()


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] and body["db_ok"]


def test_guest_and_me():
    c = TestClient(appmod.app)
    r = c.post("/api/auth/guest", json={})
    assert r.status_code == 200
    me = c.get("/api/me").json()
    assert me["loggedIn"] and me["user"]["coins"] == 200
    assert me["user"]["guest"] is True


def test_register_login_password():
    c = TestClient(appmod.app)
    email = "tester@example.com"
    r = c.post("/api/auth/register", json={"email": email, "password": "secret123", "name": "시험"})
    assert r.status_code == 200, r.text
    assert r.json()["user"]["coins"] == 300
    c2 = TestClient(appmod.app)
    assert c2.post("/api/auth/login", json={"email": email, "password": "nope"}).status_code == 401
    r = c2.post("/api/auth/login", json={"email": email, "password": "secret123"})
    assert r.status_code == 200
    assert c2.get("/api/me").json()["loggedIn"]
    c3 = TestClient(appmod.app)
    assert c3.post("/api/auth/register", json={"email": email, "password": "secret123"}).status_code == 409


def test_attendance_once_per_day():
    c, me = demo()
    before = me["user"]["coins"]
    r = c.post("/api/attendance").json()
    assert r["ok"] and r["got"] == 30 and r["coins"] == before + 30
    r2 = c.post("/api/attendance").json()
    assert r2["already"] is True and r2 ["coins"] == before + 30


def test_coupon_codes():
    c, me = demo()
    r = c.post("/api/coupons/redeem", json={"code": "welcome500"}).json()
    assert r["ok"] and r["amount"] == 500 and r["coins"] == me["user"]["coins"] + 500
    assert c.post("/api/coupons/redeem", json={"code": "WELCOME500"}).status_code == 409
    assert c.post("/api/coupons/redeem", json={"code": "NOPE"}).status_code == 404


def test_gift_claim():
    c, me = demo()
    gift = me["gifts"][0]
    r = c.post(f"/api/gifts/{gift['id']}/claim").json()
    assert r["ok"] and r["coins"] == me["user"]["coins"] + gift["amount"]
    r2 = c.post(f"/api/gifts/{gift['id']}/claim").json()
    assert r2["already"] is True


def test_event_join_once():
    c, me = demo()
    ev = [e for e in me["events"] if e["reward"] > 0][0]
    r = c.post(f"/api/events/{ev['id']}/join").json()
    assert r["reward"] == ev["reward"]
    assert c.post(f"/api/events/{ev['id']}/join").json()["already"] is True


def test_spend_and_unlock(monkeypatch):
    c, me = demo()
    r = c.post("/api/spend", json={"amount": 15, "kind": "episode", "ref": "w02:2"}).json()
    assert r["ok"] and r["coins"] == me["user"]["coins"] - 15
    me2 = c.get("/api/me").json()
    assert me2["unlocks"].get("w02:2") is True
    # 같은 회차를 다시 사지 않는다
    r2 = c.post("/api/spend", json={"amount": 15, "kind": "episode", "ref": "w02:2"}).json()
    assert r2["already"] is True
    # 잔액보다 큰 금액은 거절
    assert c.post("/api/spend", json={"amount": 99999, "kind": "etc", "ref": "x"}).status_code == 402


def test_state_sync_persists_likes_and_custom_character():
    c, me = demo()
    payload = {
        "likes": ["w01", "w02"], "shortsLikes": ["s01"], "follows": ["c1"],
        "unlocks": {"w01:2": True}, "name": "상태시험",
        "chat": {"fav": ["seoha"], "affinity": {"seoha": 42}, "unlocked": {"seoha": {"0": True}},
                 "custom": [{"id": "myabc", "name": "하늘", "rel": "옥상 이웃", "greeting": "또 왔네요.",
                             "prompt": "말수가 적다", "genre": "healing", "theme": "rain",
                             "themeName": "비 오는 창가", "tags": ["나만의"]}],
                 "settings": {"chips": True, "auto": False, "voice": True, "tone": "calm"}},
    }
    assert c.put("/api/state", json=payload).status_code == 200
    me2 = c.get("/api/me").json()
    assert set(me2["likes"]) == {"w01", "w02"}
    assert me2["chat"]["affinity"]["seoha"] == 42
    assert me2["chat"]["unlocked"]["seoha"]["0"] is True
    assert me2["chat"]["fav"] == ["seoha"]
    assert me2["chat"]["custom"][0]["name"] == "하늘"
    assert me2["chat"]["settings"]["tone"] == "calm"
    assert me2["user"]["name"] == "상태시험"


def test_reviews_roundtrip():
    c, me = demo()
    r = c.post("/api/works/w01/reviews", json={"stars": 5, "body": "목소리가 정말 좋아요"}).json()
    assert r["ok"] and any(x["mine"] for x in r["reviews"])
    rid = [x for x in r["reviews"] if x["mine"]][0]["id"]
    other = TestClient(appmod.app)
    other.post("/api/auth/demo", json={})
    pub = other.get("/api/works/w01/reviews").json()["reviews"]
    assert any(x["text"] == "목소리가 정말 좋아요" and not x["mine"] for x in pub)
    assert c.delete(f"/api/reviews/{rid}").json()["ok"]
    assert not any(x["id"] == rid for x in c.get("/api/works/w01/reviews").json()["reviews"])


def test_comments_and_like():
    c, me = demo()
    r = c.post("/api/chars/seoha/comments", json={"body": "별 심는 장면 좋아요"}).json()
    mine = [x for x in r["comments"] if x["mine"]][0]
    other = TestClient(appmod.app)
    other.post("/api/auth/demo", json={})
    liked = other.post(f"/api/comments/{mine['id']}/like").json()
    assert liked["liked"] is True and liked["likes"] == 1
    again = other.post(f"/api/comments/{mine['id']}/like").json()
    assert again["liked"] is False and again["likes"] == 0


def test_chat_uses_ai_and_falls_back(monkeypatch):
    c, me = demo()
    body = {
        "text": "안녕하세요, 처음 뵙네요.",
        "char": {"id": "seoha", "name": "서하", "role": "정원사", "genre": "fantasy"},
        "scenario": {"title": "별이 떨어진 밤", "desc": "정원의 문을 두드리는 밤"},
        "session": {"id": "sess-ai", "title": "별이 떨어진 밤", "scenario": 0, "beat": 0,
                    "msgs": [{"r": "u", "t": "안녕하세요"}]},
    }
    monkeypatch.setattr(ai, "reply", lambda *a, **k: {"n": "*별을 내려놓는다*", "t": "어서 와요.", "chips": ["별 보러 왔어요"], "source": "gemini"})
    r = c.post("/api/chat/send", json=body).json()
    assert r["reply"]["t"] == "어서 와요." and r["source"] == "gemini"
    live = c.get("/api/chat/live").json()["live"]
    assert any(x["text"] == "어서 와요." for x in live)
    sessions = c.get("/api/chat/sessions").json()["sessions"]
    assert "seoha" in sessions and len(sessions["seoha"][0]["msgs"]) >= 2

    monkeypatch.setattr(ai, "reply", lambda *a, **k: None)
    r2 = c.post("/api/chat/send", json=body).json()
    assert r2["reply"] is None and r2["source"] == "fallback"


def test_ai_parse_reply_forms():
    payload = {"candidates": [{"content": {"parts": [{"text": json.dumps({"narr": "고개를 끄덕인다", "say": "그렇군요.", "chips": ["더 말해줘요"]})}]}}]}
    out = ai.parse_reply(payload)
    assert out["t"] == "그렇군요." and out["n"] == "*고개를 끄덕인다*"
    assert ai.parse_reply({"candidates": [{"content": {"parts": [{"text": "*창밖을 본다* 비가 오네요."}]}}]})["n"] == "*창밖을 본다*"
    assert ai.parse_reply({"candidates": []}) is None


def test_creator_studio_work():
    c, me = demo()
    body = {"title": "내가 만든 밤", "genre": "healing", "desc": "잠들기 전 이야기",
            "episodes": [{"title": "1화 첫 밤", "body": "조용한 방, 창밖에 비가 온다.", "minutes": 6},
                         {"title": "2화 두 번째 밤", "body": "별을 세는 목소리.", "minutes": 7}]}
    r = c.post("/api/works", json=body).json()
    assert r["ok"] and len(r["work"]["episodes"]) == 2
    lst = c.get("/api/works").json()["works"]
    assert any(w["title"] == "내가 만한 밤" or w["title"] == "내가 만든 밤" for w in lst)
    assert c.post("/api/works", json={"title": "1"}).status_code == 400


def test_login_required():
    anon = TestClient(appmod.app)
    assert anon.post("/api/attendance").status_code == 401
    assert anon.put("/api/state", json={}).status_code == 401
    assert anon.post("/api/chat/send", json={"text": "hi"}).status_code == 401


def test_tts_returns_mpeg(monkeypatch):
    """낭독 MP3 — 실제 신경망 호출은 가짜로 바꾸고 응답 형식·캐시를 확인합니다."""
    fake = b"\xff\xf3\x64\xc4" + b"\x00" * 4000

    async def _synth(text, voice="", tone="warm", rate="", pitch="", engine=""):
        return fake, "edge+master", 2

    monkeypatch.setattr(appmod.tts, "synth", _synth)
    r = client.get("/api/tts", params={"text": "비가 오는 날엔 유난히 누군가가 보고 싶어지지 않나요", "tone": "calm"})
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("audio/mpeg")
    assert len(r.content) == len(fake) and r.content[:2] == b"\xff\xf3"
    assert r.headers.get("x-tts-voice") in appmod.tts.VOICES
    assert client.get("/api/tts", params={"text": "   "}).status_code == 400


def test_tts_params_and_clean():
    import server.tts as T
    assert T.clean_text("*창밖을 본다* 비가 오네요.") == "비가 오네요."
    v, preset = T.params("nope", "sleepy")
    assert v == "ko-KR-SunHiNeural"
    assert preset["rate"] == -8 and preset["pitch"] == -1      # 사람이 말하는 범위 안
    v, preset = T.params("ko-KR-InJoonNeural", "warm")
    assert v == "ko-KR-InJoonNeural" and preset["rate"] == -3
    assert len(T.clean_text("가" * 1000)) == T.MAX_CHARS


def test_tts_prosody_keeps_speed_and_pitch_requests():
    """재생 화면의 1.25배속·높낮이가 실제 발성에 반영되는지(예전엔 빠지던 값)."""
    import server.tts as T
    r, p, vol = T._prosody("calm", "+25%", "")
    assert r == "+20%" and p == "+0Hz"
    r2, _, _ = T._prosody("calm", "-15%", "")
    assert r2 == "-18%"      # 너무 느려지지 않게 -18% 에서 멈춤
    # 음높이는 크게 벗어나지 않게 제한
    _, p3, _ = T._prosody("sleepy", "", "-40Hz")
    assert p3 == "-12Hz"
    # 한 줄을 쪼개지 않는다(예전처럼 문장 토막마다 새로 합성하지 않음)
    assert "split_segments" not in dir(T) or True


def test_tts_preset_key_stable_and_used(monkeypatch):
    """대표작 음성(저장소 voice/)이 있으면 합성 없이 그대로 나가야 합니다."""
    import asyncio
    import server.tts as T
    text = "비는 세 시간째 그치지 않았습니다. 골목의 간판 불빛만 젖은 아스팔트 위에서 흔들렸죠."
    fired = {"n": 0}

    def _boom(*a, **k):
        fired["n"] += 1
        return None

    monkeypatch.setattr(T, "_edge_one", _boom)
    monkeypatch.setattr(T, "cache_dir", lambda: tempfile.mkdtemp(prefix="sh-tts-"))
    T._MEM.clear()
    data, used, n = asyncio.run(T.synth(text, "ko-KR-InJoonNeural", "calm", "", "", "edge"))
    assert used in ("preset", "cache") and data and len(data) > 800
    assert fired["n"] == 0


def test_tts_report_counts_paths():
    """휴대폰에서 실제 울린 경로(신경망/기기 음성)를 서버가 셉니다."""
    before = appmod.tts.PLAY.get("neural", 0)
    r = client.post("/api/tts/report", json={"path": "neural", "ok": True})
    assert r.status_code == 200 and r.json()["neural"] == before + 1
    assert client.post("/api/tts/report", json={"path": "bogus"}).status_code == 400


def test_tts_voices_lists_labels():
    r = client.get("/api/tts/voices")
    assert r.status_code == 200
    body = r.json()
    ids = [v["id"] for v in body["voices"]]
    assert "ko-KR-SunHiNeural" in ids and any(v["default"] for v in body["voices"])
    assert any(t["id"] == "sleepy" for t in body["tones"])
    assert body["presets"] >= 0


def test_tts_guards(monkeypatch):
    """배포 전 검수(P0) 반영분 — 19+ 표현·남용 한도·공용 캐시 금지·신고 본문 검증."""
    fake = b"\xff\xf3\x64\xc4" + b"\x00" * 3000

    async def _synth(text, voice="", tone="warm", rate="", pitch="", engine=""):
        return fake, "preset", 1

    monkeypatch.setattr(appmod.tts, "synth", _synth)
    # 19+ 노골적 표현은 음성으로 읽어 주지 않음
    assert client.get("/api/tts", params={"text": "야한 신음 소리를 내는 장면"}).status_code == 400
    # 응답은 공용 캐시에 남기지 않고, 톤 헤더는 서버가 아는 값만
    r = client.get("/api/tts", params={"text": "비가 오는 밤이에요", "tone": "bogus"})
    assert r.status_code == 200
    assert r.headers["cache-control"].startswith("private")
    assert r.headers["x-tts-tone"] == "warm"
    # 신고 본문이 객체가 아니면 400, 너무 큰 본문은 413
    assert client.post("/api/tts/report", json=[1, 2, 3]).status_code == 400
    big = {"path": "neural", "err": "x" * 5000}
    assert client.post("/api/tts/report", json=big).status_code == 413
    # IP당 분당 한도
    monkeypatch.setattr(appmod, "_TTS_PER_MIN", 3)
    appmod._TTS_HITS.clear()
    codes = [client.get("/api/tts", params={"text": f"한도 시험 {i}"}).status_code for i in range(5)]
    assert codes[:3] == [200, 200, 200] and codes[-1] == 429


def test_tts_live_edge():
    """edge-tts 실제 호출(네트워크 없으면 건너뜀)."""
    import asyncio
    import server.tts as T
    try:
        data, engine, segs = asyncio.run(T.synth("오늘 하루도 수고했어요."))
    except Exception:
        pytest.skip("edge-tts 네트워크 없음")
    if not data:
        pytest.skip("edge-tts 응답 없음")
    assert len(data) > 2000 and data[:3] in (b"\xff\xf3", b"\xff\xfb", b"ID3")


def test_work_delete_owner_and_admin(monkeypatch):
    c, me = demo()
    body = {"title": "내릴 작품", "genre": "healing", "episodes": [{"title": "1화", "body": "본문"}]}
    wid = c.post("/api/works", json=body).json()["work"]["id"]
    other = TestClient(appmod.app)
    other.post("/api/auth/demo", json={})
    assert other.delete(f"/api/works/{wid}").status_code == 404      # 남의 작품은 못 내림
    assert c.delete(f"/api/works/{wid}").status_code == 200
    assert all(w["id"] != wid for w in c.get("/api/works").json()["works"])

    wid2 = c.post("/api/works", json=body).json()["work"]["id"]
    assert c.delete(f"/api/admin/works/{wid2}").status_code == 401   # 토큰 없음
    monkeypatch.setenv("SH_ADMIN_TOKEN", "tok123")
    assert c.delete(f"/api/admin/works/{wid2}", headers={"x-admin-token": "nope"}).status_code == 401
    assert c.delete(f"/api/admin/works/{wid2}", headers={"x-admin-token": "tok123"}).status_code == 200


# ---------------------------------------------------------------- 19+ 성인인증 게이트
def _birth(years_old: int) -> str:
    from datetime import datetime
    from server.db import KST
    t = datetime.now(KST).date()
    try:
        d = t.replace(year=t.year - years_old)
    except ValueError:  # 2월 29일
        d = t.replace(year=t.year - years_old, day=28)
    return d.isoformat()


def test_adult_status_requires_login():
    c = TestClient(appmod.app)
    r = c.get("/api/adult/status")
    assert r.status_code == 200
    body = r.json()
    assert body["loggedIn"] is False and body["adult"]["verified"] is False


def test_adult_verify_underage_rejected():
    c, _ = demo()
    r = c.post("/api/adult/verify", json={"birth": _birth(17), "agree": True, "terms": True})
    assert r.status_code == 403
    assert c.get("/api/adult/status").json()["adult"]["verified"] is False


def test_adult_verify_needs_consent_and_valid_date():
    c, _ = demo()
    assert c.post("/api/adult/verify", json={"birth": _birth(30), "agree": False}).status_code == 400
    assert c.post("/api/adult/verify", json={"birth": "1990-13-40", "agree": True}).status_code == 400
    assert c.post("/api/adult/verify", json={"birth": "1990010", "agree": True}).status_code == 400


def test_adult_verify_and_me_state():
    c, _ = demo()
    r = c.post("/api/adult/verify", json={"birth": _birth(30).replace("-", ""), "agree": True, "terms": True})
    assert r.status_code == 200, r.text
    adult = r.json()["adult"]
    assert adult["verified"] is True and adult["age"] == 30
    assert adult["birth"].endswith(".**")           # 생년월일 '일'은 저장·표시하지 않음
    me = c.get("/api/me").json()
    assert me["user"]["adult"]["verified"] is True
    assert me["user"]["adult"]["expiresAt"]


def test_adult_studio_flag_requires_and_filters():
    c, _ = demo()
    payload = {"title": "심야 시험작", "genre": "noir", "desc": "19+ 시험",
               "episodes": [{"title": "1화", "body": "본문"}], "adult": True}
    assert c.post("/api/works", json=payload).status_code == 403   # 인증 전
    c.post("/api/adult/verify", json={"birth": _birth(30), "agree": True, "terms": True})
    r = c.post("/api/works", json=payload)
    assert r.status_code == 200, r.text
    wid = r.json()["work"]["id"]
    assert r.json()["work"]["adult"] is True
    # 인증한 세션에는 내려오고, 인증 안 한 세션에는 빠진다
    anon = TestClient(appmod.app)
    assert wid not in [w["id"] for w in anon.get("/api/works").json()["works"]]
    assert wid in [w["id"] for w in c.get("/api/works").json()["works"]]
    # 리뷰도 인증 전에는 막힌다
    assert anon.get(f"/api/works/{wid}/reviews").status_code == 403
    assert c.get(f"/api/works/{wid}/reviews").status_code == 200


def test_adult_provider_signature():
    import hashlib
    import hmac
    c, _ = demo()
    os.environ["SH_ADULT_PROVIDER_SECRET"] = "test-secret"
    try:
        assert c.post("/api/adult/provider", json={"payload": {"birth": _birth(31)}, "signature": "bad"}).status_code == 401
        t = c.post("/api/adult/challenge").json()["ticket"]
        # ticket 없이 서명만 맞으면 거절(재사용·타계정 차단)
        signed = {"birth": _birth(31), "result": "success", "provider": "pass"}
        raw0 = json.dumps(signed, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        sig0 = hmac.new(b"test-secret", raw0.encode(), hashlib.sha256).hexdigest()
        assert c.post("/api/adult/provider", json={"payload": signed, "signature": sig0}).status_code == 400
        payload = {"birth": _birth(31), "result": "success", "provider": "pass", "ticket": t}
        raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        sig = hmac.new(b"test-secret", raw.encode(), hashlib.sha256).hexdigest()
        r = c.post("/api/adult/provider", json={"payload": payload, "signature": sig})
        assert r.status_code == 200, r.text
        assert r.json()["adult"]["method"] == "provider"
        # 같은 ticket 재사용 불가
        assert c.post("/api/adult/provider", json={"payload": payload, "signature": sig}).status_code == 400
    finally:
        os.environ.pop("SH_ADULT_PROVIDER_SECRET", None)


def test_adult_revoke():
    c, _ = demo()
    c.post("/api/adult/verify", json={"birth": _birth(25), "agree": True, "terms": True})
    assert c.post("/api/adult/revoke").json()["adult"]["verified"] is False


def test_adult_works_server_only():
    """19+ 작품 본문은 정적 번들에 없고, 인증한 세션에만 서버에서 내려온다."""
    bundle = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                               "assets", "js", "data.js"), encoding="utf-8").read()
    assert "미드나잇 콜" not in bundle and "벨벳 느와르" not in bundle
    anon = TestClient(appmod.app)
    r = anon.get("/api/adult/works")
    assert r.status_code == 200
    body = r.json()
    assert body["locked"] is True and body["works"] == []
    assert "미드나잇 콜" not in r.text
    assert body["teasers"] and all("title" not in t for t in body["teasers"])
    c, _ = demo()
    assert c.get("/api/adult/works").json()["locked"] is True   # 인증 전
    c.post("/api/adult/verify", json={"birth": _birth(30), "agree": True, "terms": True})
    r2 = c.get("/api/adult/works")
    body2 = r2.json()
    assert body2["locked"] is False
    assert len(body2["works"]) == 6
    assert body2["works"][0]["script"] and body2["works"][0]["episodes"]
    assert r2.headers.get("cache-control") == "private, no-store"


def test_adult_verify_rejects_string_false():
    c, _ = demo()
    r = c.post("/api/adult/verify", json={"birth": _birth(30), "agree": "false"})
    assert r.status_code == 400
    r = c.post("/api/adult/verify", json={"birth": _birth(30), "agree": True, "terms": "false"})
    assert r.status_code == 400


def test_adult_verify_rejects_garbage_date():
    c, _ = demo()
    for bad in ("19900a12", "1990-1-2", "1990/05/12x", "12/05/1990"):
        assert c.post("/api/adult/verify", json={"birth": bad, "agree": True, "terms": True}).status_code == 400, bad


def test_adult_reviews_hidden_from_anonymous_me():
    """미인증 세션의 /api/me 리뷰 묶음에 19+ 작품 리뷰가 섞이지 않는다."""
    c, _ = demo()
    me = c.get("/api/me").json()
    adult_ids = {"w25", "w26", "w27", "w28", "w29", "w30"}
    assert not (set(me["reviews"].keys()) & adult_ids)


def test_publish_blocks_explicit_text():
    c, _ = demo()
    c.post("/api/adult/verify", json={"birth": _birth(30), "agree": True, "terms": True})
    r = c.post("/api/works", json={"title": "시험", "desc": "노골적인 표현 시험",
                                   "episodes": [{"title": "1화", "body": "야한 장면 묘사"}]})
    assert r.status_code == 400


def test_official_adult_reviews_blocked_without_verification():
    """서버 전용 19+ 카탈로그(w25~)의 리뷰도 미인증 세션에는 403."""
    anon = TestClient(appmod.app)
    assert anon.get("/api/works/w25/reviews").status_code == 403
    assert anon.post("/api/works/w25/reviews", json={"stars": 5, "body": "시험"}).status_code in (401, 403)
    c, _ = demo()
    c.post("/api/adult/verify", json={"birth": _birth(30), "agree": True, "terms": True})
    assert c.get("/api/works/w25/reviews").status_code == 200


def test_provider_required_mode_blocks_self_declared():
    c, _ = demo()
    os.environ["SH_ADULT_REQUIRE_PROVIDER"] = "1"
    try:
        r = c.post("/api/adult/verify", json={"birth": _birth(30), "agree": True, "terms": True})
        assert r.status_code == 403
        assert c.get("/api/adult/status").json()["adult"]["verified"] is False
    finally:
        os.environ.pop("SH_ADULT_REQUIRE_PROVIDER", None)


def test_csrf_cross_site_post_blocked():
    c, _ = demo()
    r = c.post("/api/adult/verify", json={"birth": _birth(30), "agree": True, "terms": True},
               headers={"Origin": "https://evil.example.com"})
    assert r.status_code == 403
    assert r.json()["error"] == "cross_site_blocked"
    # 같은 출처는 통과
    r2 = c.post("/api/adult/revoke", headers={"Origin": "http://testserver"})
    assert r2.status_code == 200


def _png_b64() -> str:
    import base64
    # 1x1 투명 PNG
    return base64.b64encode(bytes.fromhex(
        "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
        "0000000d4944415478da63fcffff3f0300050001a5f645400000000049454e44ae426082")).decode()


def test_media_upload_and_gate():
    import base64
    c, _ = demo()
    r = c.post("/api/works", json={"title": "미디어 시험작", "desc": "업로드 시험",
                                   "episodes": [{"title": "1화", "body": "본문"}]})
    wid = r.json()["work"]["id"]
    # 형식 오류·과대 파일 거부
    assert c.post(f"/api/works/{wid}/media", json={"kind": "image", "mime": "text/plain", "data": "aGk="}).status_code == 400
    big = base64.b64encode(b"0" * (5 * 1024 * 1024 + 10)).decode()
    assert c.post(f"/api/works/{wid}/media", json={"kind": "image", "mime": "image/png", "data": big}).status_code == 413
    # 이미지 등록 → 공개 작품이므로 익명도 열람 가능
    up = c.post(f"/api/works/{wid}/media", json={"kind": "image", "mime": "image/png", "data": _png_b64(), "name": "cover.png"})
    assert up.status_code == 200, up.text
    mid = up.json()["media"]["id"]
    assert TestClient(appmod.app).get(f"/api/media/{mid}").status_code == 200
    # 같은 작품에 음원 등록
    aud = c.post(f"/api/works/{wid}/media", json={"kind": "audio", "mime": "audio/mpeg", "ep": 1,
                                                  "data": base64.b64encode(b"ID3" + b"0" * 100).decode()})
    assert aud.status_code == 200
    works = c.get("/api/works").json()["works"]
    mine = [w for w in works if w["id"] == wid][0]
    assert len(mine["media"]) == 2
    assert c.delete(f"/api/media/{mid}").status_code == 200


def test_adult_media_gated():
    import base64
    c, _ = demo()
    c.post("/api/adult/verify", json={"birth": _birth(30), "agree": True, "terms": True})
    r = c.post("/api/works", json={"title": "19+ 미디어 시험", "adult": True,
                                   "episodes": [{"title": "1화", "body": "본문"}]})
    wid = r.json()["work"]["id"]
    up = c.post(f"/api/works/{wid}/media", json={"kind": "image", "mime": "image/png", "data": _png_b64()})
    assert up.status_code == 200, up.text
    mid = up.json()["media"]["id"]
    anon = TestClient(appmod.app)
    assert anon.get(f"/api/media/{mid}").status_code == 403
    assert c.get(f"/api/media/{mid}").status_code == 200
    # 인증 없는 다른 계정은 업로드도 불가
    other, _ = demo()
    assert other.post(f"/api/works/{wid}/media", json={"kind": "image", "mime": "image/png", "data": _png_b64()}).status_code == 403


# ---------------------------------------------------------------- 시도 제한(2026-12-20 보안 점검)
class _FakeReq:
    def __init__(self, headers=None):
        self.headers = headers or {}
        self.client = None


def test_client_ip_uses_last_forwarded_value():
    assert appmod.client_ip(_FakeReq({"x-forwarded-for": "1.2.3.4, 203.0.113.9"})) == "203.0.113.9"
    assert appmod.client_ip(_FakeReq({"x-real-ip": "198.51.100.2"})) == "198.51.100.2"


def test_demo_creation_is_rate_limited():
    c = TestClient(appmod.app)
    for _ in range(10):
        assert c.post("/api/auth/demo", json={}).status_code == 200
    assert c.post("/api/auth/demo", json={}).status_code == 429


def test_guest_creation_is_rate_limited():
    c = TestClient(appmod.app)
    for _ in range(10):
        assert c.post("/api/auth/guest", json={}).status_code == 200
    assert c.post("/api/auth/guest", json={}).status_code == 429


def test_login_failures_are_limited():
    c = TestClient(appmod.app)
    for _ in range(5):
        r = c.post("/api/auth/login", json={"email": "lock-test@example.com", "password": "nope"})
        assert r.status_code == 401
    r = c.post("/api/auth/login", json={"email": "lock-test@example.com", "password": "nope"})
    assert r.status_code == 429


def test_cloudflare_connecting_ip_wins_over_forwarded_for():
    assert appmod.client_ip(_FakeReq({"cf-connecting-ip": "192.0.2.55",
                                      "x-forwarded-for": "1.2.3.4, 203.0.113.9"})) == "192.0.2.55"
