"""19+ 성인인증 게이트 · 심야 전용관 390px 실측.

실행: python3 tools/check_adult.py [--base https://soundheart.onrender.com]
서버를 스스로 띄우고(임시 SQLite) 끝나면 내립니다.

확인 항목
  1. 홈에서 19+ 섹션이 잠겨 있고, 표지가 흐리게 가려진다
  2. 19 토글 → 성인인증 게이트(생년월일·약관) 모달
  3. 만 19세 미만 입력은 거절된다
  4. 만 19세 이상 인증 → 서버(쿠키 세션·DB)에 저장되고 19+ 섹션이 열린다
  5. #/adult 전용관 목록·재생·스튜디오 19+ 등록
  6. 인증 해제하면 다시 잠긴다
  7. 390px 가로 넘침 0, 콘솔 오류 0
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from playwright.sync_api import sync_playwright  # noqa: E402


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def wait_up(base: str, timeout=60):
    end = time.time() + timeout
    while time.time() < end:
        try:
            with urllib.request.urlopen(base + "/api/health", timeout=3) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.4)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--base", default="")
    ap.add_argument("--shots", default=os.path.join(ROOT, "downloads", "soundheart-adult"))
    args = ap.parse_args()

    port = args.port or free_port()
    base = args.base or f"http://127.0.0.1:{port}"
    proc = None
    if not args.base:
        env = dict(os.environ)
        env["SH_DB"] = os.path.join(ROOT, ".data", "adult-check.db")
        env.setdefault("SH_COOKIE_SECURE", "0")
        if os.path.exists(env["SH_DB"]):
            os.remove(env["SH_DB"])
        proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "server.app:app",
                                 "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"],
                                cwd=ROOT, env=env)
        if not wait_up(base):
            proc.terminate()
            raise SystemExit("서버가 뜨지 않았습니다")
    else:
        if not wait_up(base, timeout=180):
            raise SystemExit("라이브 서비스가 응답하지 않습니다")

    os.makedirs(args.shots, exist_ok=True)
    out = {"base": base, "steps": [], "overflow": {}, "errors": [], "checks": {}}

    def shot(page, name):
        path = os.path.join(args.shots, name + ".png")
        page.screenshot(path=path, full_page=False)
        out["steps"].append(name)

    def overflow(page, key):
        v = page.evaluate("""() => ({doc: document.documentElement.scrollWidth,
                                     win: window.innerWidth,
                                     bad: Array.from(document.querySelectorAll('body *'))
                                       .filter(e => e.getBoundingClientRect().right > window.innerWidth + 1)
                                       .slice(0, 6)
                                       .map(e => (e.className && String(e.className).slice(0, 40)) || e.tagName)})""")
        out["overflow"][key] = v
        return v

    try:
        with sync_playwright() as pw:
            benv = dict(os.environ)
            libs = os.environ.get("SH_CHROMIUM_LIBS", "/workspace/work/.libs/usr/lib/x86_64-linux-gnu:/workspace/work/.libs/lib/x86_64-linux-gnu")
            benv["LD_LIBRARY_PATH"] = libs + (":" + benv["LD_LIBRARY_PATH"] if benv.get("LD_LIBRARY_PATH") else "")
            browser = pw.chromium.launch(env=benv)
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                      is_mobile=True, has_touch=True, locale="ko-KR")
            page = ctx.new_page()
            page.set_default_timeout(60000)
            page.on("console", lambda m: out["errors"].append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
            page.on("pageerror", lambda e: out["errors"].append(f"pageerror: {e} | stack: {getattr(e, 'stack', '')}"))

            page.goto(base + "/#/home", wait_until="networkidle")
            page.wait_for_timeout(900)
            shot(page, "01-home-locked")
            ov = overflow(page, "home-locked")
            out["checks"]["home_locked"] = page.evaluate("document.querySelectorAll('.hp-adultsec .adult-lock').length")

            # 19+ 작품 직접 링크 → 게이트
            page.goto(base + "/#/play/w25", wait_until="networkidle")
            page.wait_for_timeout(700)
            shot(page, "02-play-blocked")
            out["checks"]["play_blocked"] = page.locator("#adultStartBlocked").count()

            # 19 토글 → 게이트 모달
            page.goto(base + "/#/home", wait_until="networkidle")
            page.wait_for_timeout(700)
            page.click("#ageToggle")
            page.wait_for_timeout(500)
            shot(page, "03-gate-modal")
            out["checks"]["gate_modal"] = page.locator("#adultY").count()
            overflow(page, "gate-modal")

            # 만 19세 미만 → 거절
            page.select_option("#adultY", "2015")
            page.select_option("#adultM", "1")
            page.select_option("#adultD", "1")
            page.check("#adultAge")
            page.check("#adultTerms")
            page.click("#adultSubmit")
            page.wait_for_timeout(900)
            shot(page, "04-underage-reject")
            out["checks"]["underage_error"] = page.inner_text("#adultErr")

            # 만 19세 이상 → 인증
            page.select_option("#adultY", "1990")
            page.select_option("#adultM", "5")
            page.select_option("#adultD", "12")
            page.click("#adultSubmit")
            page.wait_for_timeout(1600)
            me = page.evaluate("fetch('/api/me').then(r=>r.json())")
            out["checks"]["server_adult"] = (me.get("user") or {}).get("adult")
            page.goto(base + "/#/home", wait_until="networkidle")
            page.wait_for_timeout(900)
            shot(page, "05-verified-home")
            out["checks"]["home_unlocked"] = page.evaluate("document.querySelectorAll('.hp-adultsec .hp-card.is-adult').length")
            out["checks"]["home_locks_left"] = page.evaluate("document.querySelectorAll('.hp-adultsec .adult-lock').length")
            overflow(page, "home-unlocked")

            # 전용관
            page.goto(base + "/#/adult", wait_until="networkidle")
            page.wait_for_timeout(800)
            shot(page, "06-adult-hall")
            out["checks"]["adult_cards"] = page.evaluate("document.querySelectorAll('#view .hp-card.is-adult').length")
            overflow(page, "adult-hall")

            # 19+ 작품 재생
            page.goto(base + "/#/play/w25", wait_until="networkidle")
            page.wait_for_timeout(900)
            shot(page, "07-adult-play")
            out["checks"]["adult_play_title"] = page.inner_text("#view h1") if page.locator("#view h1").count() else ""

            # 스튜디오 19+ 등록
            page.goto(base + "/#/studio", wait_until="networkidle")
            page.wait_for_timeout(700)
            shot(page, "08-studio")
            out["checks"]["studio_toggle_enabled"] = page.is_enabled("#stAdult")
            # 표지 이미지·1화 음원 업로드(선택)
            fx = os.path.join(args.shots, "_fixtures")
            os.makedirs(fx, exist_ok=True)
            png = os.path.join(fx, "cover.png")
            if not os.path.exists(png):
                import base64
                open(png, "wb").write(base64.b64decode(
                    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="))
            mp3 = os.path.join(fx, "voice.mp3")
            if not os.path.exists(mp3):
                try:
                    import imageio_ffmpeg
                    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-f", "lavfi", "-i",
                                    "sine=frequency=440:duration=1", "-q:a", "9", mp3],
                                   check=True, capture_output=True, timeout=60)
                except Exception:
                    pass
            if os.path.exists(png):
                page.set_input_files("#stCoverFile", png)
            if os.path.exists(mp3):
                page.set_input_files("#stAudioFile", mp3)
            page.fill("#stTitle", "시험작 · 자정의 대화")
            page.fill("#stDesc", "19+ 전용 등록 시험용 작품입니다.")
            page.select_option("#stGenre", "noir")
            page.fill("#stEp1", "1화 · 첫 번째 밤")
            page.fill("#stBody1", "시험용 본문입니다. 자정의 대화가 시작됩니다.")
            page.check("#stAdult")
            page.click("#stPublish")
            page.wait_for_timeout(2200)
            shot(page, "09-studio-published")
            me2 = page.evaluate("fetch('/api/me').then(r=>r.json())")
            adult_works = [w for w in (me2.get("artistWorks") or []) if w.get("adult")]
            out["checks"]["studio_adult_work"] = adult_works[0]["title"] if adult_works else None
            out["checks"]["uploaded_media"] = len(adult_works[0].get("media") or []) if adult_works else 0
            if adult_works and adult_works[0].get("media"):
                page.goto(base + "/#/play/" + adult_works[0]["id"], wait_until="networkidle")
                page.wait_for_timeout(1200)
                out["checks"]["file_player"] = page.locator("#fileAudio").count()
                out["checks"]["file_audio_src"] = page.evaluate("(document.querySelector('#fileAudio')||{}).src || ''")
                page.wait_for_timeout(600)
                shot(page, "09b-file-player")

            # 시험용 19+ 작품 정리(라이브 DB 에 남기지 않음)
            if adult_works:
                page.evaluate("async (id) => { await fetch('/api/works/' + encodeURIComponent(id), {method:'DELETE'}); }", adult_works[0]["id"])

            # 인증 해제 → 다시 잠김
            page.goto(base + "/#/adult", wait_until="networkidle")
            page.wait_for_timeout(600)
            page.on("dialog", lambda d: d.accept())
            page.click("#adultRevoke")
            page.wait_for_timeout(1800)
            shot(page, "10-after-revoke")
            out["checks"]["revoked"] = page.locator("#adultStart").count() > 0
            me3 = page.evaluate("fetch('/api/me').then(r=>r.json())")
            out["checks"]["server_after_revoke"] = (me3.get("user") or {}).get("adult")

            browser.close()
    finally:
        if proc:
            proc.terminate()

    out["summary"] = {
        "overflow_ok": all(v["doc"] <= v["win"] + 1 for v in out["overflow"].values()),
        "console_errors": len(out["errors"]),
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
