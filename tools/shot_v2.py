"""390x844 실제 브라우저 점검 — 홈·HOT·채팅 로비·채팅방·플레이어."""
from __future__ import annotations
import argparse, os, socket, subprocess, sys, time, json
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

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="")
    ap.add_argument("--out", default=os.path.join(ROOT, "downloads", "soundheart-v2"))
    args = ap.parse_args()
    base = args.base
    proc = None
    if not base:
        port = free_port(); base = f"http://127.0.0.1:{port}"
        env = dict(os.environ); env["SH_DB"] = os.path.join(ROOT, ".data", "v2-check.db"); env["SH_COOKIE_SECURE"] = "0"
        env["SH_TTS_ENGINE"] = env.get("SH_TTS_ENGINE", "edge")
        if os.path.exists(env["SH_DB"]): os.remove(env["SH_DB"])
        proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "server.app:app", "--host", "127.0.0.1",
                                 "--port", str(port), "--log-level", "warning"], cwd=ROOT, env=env)
        if not wait_up(base):
            proc.terminate(); raise SystemExit("서버가 뜨지 않았습니다")
    os.makedirs(args.out, exist_ok=True)
    errors, bad_imgs, overflow, notes = [], [], [], {}
    with sync_playwright() as p:
        _env = dict(os.environ)
        _env['LD_LIBRARY_PATH'] = '/workspace/work/.libs/usr/lib/x86_64-linux-gnu:/workspace/work/.libs/lib/x86_64-linux-gnu:' + _env.get('LD_LIBRARY_PATH', '')
        b = p.chromium.launch(env=_env)
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True,
                            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
        pg = ctx.new_page()
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))

        def norm(route):
            pg.goto(base + "/" + route, wait_until="domcontentloaded", timeout=90000)
            pg.wait_for_timeout(2200)

        def check(name):
            h = pg.evaluate("document.body.scrollHeight")
            w = pg.evaluate("Math.max(document.documentElement.scrollWidth, document.body.scrollWidth)")
            bad = pg.evaluate("Array.from(document.images).filter(i=>i.complete && i.naturalWidth===0).map(i=>i.currentSrc||i.src).slice(0,8)")
            bad_imgs.extend([(name, x) for x in bad])
            if w > 392: overflow.append((name, w))
            notes[name] = {"height": h, "width": w}
            pg.screenshot(path=os.path.join(args.out, name + ".png"))
            pg.screenshot(path=os.path.join(args.out, name + "-full.png"), full_page=True)

        norm("#/home"); check("01-home-390")
        norm("#/hot"); check("02-hot-390")
        norm("#/chat"); check("03-chat-390")
        norm("#/char/seoha"); check("04-char-390")
        norm("#/chatroom/seoha"); pg.wait_for_timeout(1200); check("05-chatroom-390")
        norm("#/play/w01"); check("06-player-390")
        norm("#/new"); check("07-new-390")
        norm("#/genres"); check("08-genres-390")
        ctx.close(); b.close()
    if proc: proc.terminate()
    print(json.dumps({"errors": errors[:15], "bad_images": bad_imgs[:10], "overflow": overflow, "sizes": notes}, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
