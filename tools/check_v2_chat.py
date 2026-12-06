"""채팅 기능 실동작 점검 — 대화·다시생성·페르소나·기억노트·캐릭터 만들기·19 안내."""
import os, socket, subprocess, sys, time, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from playwright.sync_api import sync_playwright

def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

def wait_up(base, timeout=60):
    import urllib.request
    end = time.time() + timeout
    while time.time() < end:
        try:
            with urllib.request.urlopen(base + "/api/health", timeout=3) as r:
                if r.status == 200: return True
        except Exception:
            time.sleep(0.3)
    return False

port = free_port(); base = f"http://127.0.0.1:{port}"
env = dict(os.environ); env["SH_DB"] = os.path.join(ROOT, ".data", "v2-chat.db"); env["SH_COOKIE_SECURE"] = "0"
for f in (".db", ".db-wal", ".db-shm"):
    try: os.remove(env["SH_DB"] + f.replace(".db", ""))
    except Exception: pass
proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "server.app:app", "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"], cwd=ROOT, env=env)
try:
    if not wait_up(base): raise SystemExit("server down")
    rep = {}
    with sync_playwright() as p:
        e = dict(os.environ); e["LD_LIBRARY_PATH"] = "/workspace/work/.libs/usr/lib/x86_64-linux-gnu:/workspace/work/.libs/lib/x86_64-linux-gnu:" + e.get("LD_LIBRARY_PATH", "")
        b = p.chromium.launch(env=e)
        c = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True)
        pg = c.new_page()
        errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("pageerror " + str(e)))
        # 데모 로그인(서버 저장 확인)
        pg.goto(base + "/#/home"); pg.wait_for_timeout(1200)
        pg.evaluate("fetch('/api/auth/demo',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'}).then(r=>r.json())")
        pg.wait_for_timeout(600)
        # 대화
        pg.goto(base + "/#/chatroom/seoha"); pg.wait_for_timeout(1200)
        before = pg.evaluate("document.querySelectorAll('#chatScroll .msg.c').length")
        pg.fill("#chatInput", "오늘은 유난히 별이 많이 보이네요")
        pg.click("#chatSend"); pg.wait_for_timeout(2500)
        after = pg.evaluate("document.querySelectorAll('#chatScroll .msg.c').length")
        rep["reply_added"] = after > before
        rep["affinity_after_send"] = pg.evaluate("JSON.parse(localStorage.getItem('sh_state_v3')||localStorage.getItem('sh_state')||'{}').chat?.affinity?.seoha || null")
        # 다시 생성
        pg.click(".msg-re"); pg.wait_for_timeout(2500)
        rep["reroll_msgs"] = pg.evaluate("document.querySelectorAll('#chatScroll .msg.c:not(.typing)').length")
        # 페르소나
        pg.click("#cnPersona"); pg.wait_for_timeout(400)
        pg.fill("#psName", "지우"); pg.fill("#psRole", "별을 좋아하는 단골")
        pg.click("#psSave"); pg.wait_for_timeout(800)
        rep["persona_local"] = pg.evaluate("JSON.parse(localStorage.getItem('sh_state_v3')||localStorage.getItem('sh_state')||'{}').chat?.persona || null")
        # 기억 노트
        pg.click("#cnNotes"); pg.wait_for_timeout(400)
        pg.fill("#ntBody", "매주 금요일 밤에 정원에 온다\n지난주에 함께 별 이름을 지었다")
        pg.click("#ntSave"); pg.wait_for_timeout(800)
        rep["notes_local"] = pg.evaluate("JSON.parse(localStorage.getItem('sh_state_v3')||localStorage.getItem('sh_state')||'{}').chat?.notes?.seoha || null")
        # 서버 저장(1.2초 디바운스)
        pg.wait_for_timeout(1800)
        me = pg.evaluate("fetch('/api/me').then(r=>r.json())")
        rep["server_persona"] = (me or {}).get("chat", {}).get("persona")
        rep["server_notes"] = (me or {}).get("chat", {}).get("notes")
        # 캐릭터 만들기
        pg.goto(base + "/#/chat"); pg.wait_for_timeout(1200)
        pg.click("#chCreate"); pg.wait_for_timeout(500)
        pg.fill("#ccName", "하늘")
        pg.fill("#ccQuote", "옥상에서 별을 보는 이웃")
        pg.fill("#ccRel", "같은 건물 옥상 이웃")
        pg.fill("#ccTone", "낮게, 천천히")
        pg.fill("#ccIntro", "옥상 문이 열리고, 별을 보던 사람이 고개를 돌린다.")
        pg.fill("#ccGreet", "또 왔네요. 오늘은 바람이 좋아요.")
        pg.click("[data-art='galaxy-train']")
        pg.click("#ccSave"); pg.wait_for_timeout(2200)
        rep["custom_url"] = pg.evaluate("location.hash")
        rep["custom_saved"] = pg.evaluate("(JSON.parse(localStorage.getItem('sh_state_v3')||localStorage.getItem('sh_state')||'{}').chat?.custom||[]).length")
        pg.screenshot(path=os.path.join(ROOT, "downloads/soundheart-v2/09-custom-chat-390.png"))
        # 서버 custom
        pg.wait_for_timeout(1500)
        me2 = pg.evaluate("fetch('/api/me').then(r=>r.json())")
        rep["server_custom"] = [(x.get("name"), x.get("art"), x.get("tone")) for x in (me2 or {}).get("chat", {}).get("custom", [])][:3]
        # 19 안내
        pg.goto(base + "/#/home"); pg.wait_for_timeout(1000)
        pg.click("#ageToggle"); pg.wait_for_timeout(400)
        rep["age_modal"] = pg.evaluate("document.querySelector('#modal').innerText.includes('전연령')")
        pg.screenshot(path=os.path.join(ROOT, "downloads/soundheart-v2/10-age-modal-390.png"))
        pg.click("#ageOk"); pg.wait_for_timeout(300)
        rep["age_ack"] = pg.evaluate("localStorage.getItem('sh_age_ack')")
        rep["errors"] = errs[:8]
        c.close(); b.close()
    print(json.dumps(rep, ensure_ascii=False, indent=1))
finally:
    proc.terminate()
