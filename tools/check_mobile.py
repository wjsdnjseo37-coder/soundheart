"""390px 모바일 실측 — 로그인·출석·쿠폰·재생·AI 대화·캐릭터 제작·새로고침 유지.

실행: python3 tools/check_mobile.py [--port 8031] [--shots downloads/soundheart-live-screens]
서버를 스스로 띄우고(임시 SQLite) 끝나면 내립니다. 라이브 URL 검사는 --base 로 넘깁니다.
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
    ap.add_argument("--shots", default=os.path.join(ROOT, "downloads", "soundheart-live-screens"))
    ap.add_argument("--keep-open", action="store_true")
    args = ap.parse_args()

    port = args.port or free_port()
    base = args.base or f"http://127.0.0.1:{port}"
    proc = None
    if not args.base:
        env = dict(os.environ)
        env["SH_DB"] = os.path.join(ROOT, ".data", "mobile-check.db")
        env.setdefault("SH_COOKIE_SECURE", "0")
        if os.path.exists(env["SH_DB"]):
            os.remove(env["SH_DB"])
        proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "server.app:app",
                                 "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"],
                                cwd=ROOT, env=env)
        if not wait_up(base):
            proc.terminate()
            raise SystemExit("서버가 뜨지 않았습니다")
    os.makedirs(args.shots, exist_ok=True)
    if args.base:
        print(f"[live] {base} 준비 중…", flush=True)
        if not wait_up(base, timeout=180):
            raise SystemExit("라이브 서비스가 응답하지 않습니다")

    errors: list[str] = []
    netfails: list[str] = []
    steps: list[str] = []

    def shot(page, name):
        path = os.path.join(args.shots, name + ".png")
        page.screenshot(path=path, full_page=False)
        steps.append(name)
        return path

    try:
        with sync_playwright() as pw:
            benv = dict(os.environ)
            libs = os.environ.get("SH_CHROMIUM_LIBS", "/workspace/work/.libs/usr/lib/x86_64-linux-gnu:/workspace/work/.libs/lib/x86_64-linux-gnu")
            benv["LD_LIBRARY_PATH"] = libs + (":" + benv["LD_LIBRARY_PATH"] if benv.get("LD_LIBRARY_PATH") else "")
            browser = pw.chromium.launch(env=benv, args=["--autoplay-policy=no-user-gesture-required"])
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                      is_mobile=True, has_touch=True, locale="ko-KR")
            page = ctx.new_page()
            page.set_default_timeout(60000)
            page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append(f"pageerror: {e} | {getattr(e, 'stack', '')}"))
            page.on("requestfailed", lambda r: netfails.append(f"{r.method} {r.url} — {r.failure}"))

            page.goto(base + "/#/home", wait_until="networkidle")
            page.wait_for_timeout(900)
            shot(page, "01-home")

            # 로그인(1클릭 체험)
            page.goto(base + "/#/login", wait_until="networkidle")
            page.wait_for_timeout(400)
            shot(page, "02-login")
            page.click('[data-demo="fast"]')
            page.wait_for_function("window.SH_API && window.SH_API.loggedIn()", timeout=30000)
            page.wait_for_timeout(600)
            me = page.evaluate("fetch('/api/me').then(r=>r.json())")
            assert me.get("loggedIn"), me
            coins0 = me["user"]["coins"]

            # 출석체크
            page.goto(base + "/#/attendance", wait_until="networkidle")
            page.wait_for_timeout(400)
            page.click("#attendBtn")
            page.wait_for_timeout(1200)
            shot(page, "03-attendance")
            me = page.evaluate("fetch('/api/me').then(r=>r.json())")
            assert me["user"]["coins"] >= coins0 + 30, me["user"]["coins"]
            assert me["attendance"]["days"], me["attendance"]

            # 쿠폰
            page.goto(base + "/#/coupons", wait_until="networkidle")
            page.wait_for_timeout(400)
            page.fill("#couponCode", "WELCOME500")
            page.click("#couponSubmit")
            page.wait_for_timeout(1500)
            shot(page, "04-coupon")
            me = page.evaluate("fetch('/api/me').then(r=>r.json())")
            assert "WELCOME500" in me["usedCoupons"], me["usedCoupons"]
            coins_coupon = me["user"]["coins"]

            # 선물함 · 이벤트 · 할인관
            page.goto(base + "/#/gifts", wait_until="networkidle"); page.wait_for_timeout(500)
            shot(page, "05-gifts")
            page.goto(base + "/#/events", wait_until="networkidle"); page.wait_for_timeout(500)
            shot(page, "06-events")
            page.goto(base + "/#/discount", wait_until="networkidle"); page.wait_for_timeout(700)
            shot(page, "07-discount")

            # 신경망 음성(서버 TTS) — 실제 MP3 응답
            tts = page.evaluate("""async () => {
              const r = await fetch('/api/tts?text=' + encodeURIComponent('비가 오는 날엔 유난히 누군가가 보고 싶어지지 않나요') + '&voice=ko-KR-SunHiNeural&tone=calm');
              const b = await r.arrayBuffer();
              return {status: r.status, type: r.headers.get('content-type'), bytes: b.byteLength,
                      voice: r.headers.get('x-tts-voice'), engine: r.headers.get('x-tts-engine')};
            }""")
            # 대표작은 미리 만든 음성(preset)으로 즉시 나와야 합니다.
            tts_preset = page.evaluate("""async () => {
              const line = '비는 세 시간째 그치지 않았습니다. 골목의 간판 불빛만 젖은 아스팔트 위에서 흔들렸죠.';
              const t0 = performance.now();
              const r = await fetch('/api/tts?text=' + encodeURIComponent(line) + '&voice=ko-KR-InJoonNeural&tone=calm');
              const b = await r.arrayBuffer();
              return {ms: Math.round(performance.now() - t0), engine: r.headers.get('x-tts-engine'),
                      bytes: b.byteLength, type: r.headers.get('content-type')};
            }""")
            tts_play = page.evaluate("""async () => {
              window.SH_AUDIO.setNeural(true);
              const ok = await window.SH_AUDIO.neural.play('오늘 하루도 수고했어요. 여기 앉아서 잠시 쉬어가요.', {voice:'ko-KR-SunHiNeural', tone:'calm'});
              const el = window.SH_AUDIO.neural.el;
              await new Promise(r => setTimeout(r, 1200));
              const st = el ? {paused: el.paused, t: el.currentTime, dur: el.duration, src: el.src.slice(-40)} : null;
              return {ok, st};
            }""")

            # 오디오툰 재생 (낭독이 서버 음성으로 나가는지)
            page.goto(base + "/#/play/w13", wait_until="networkidle")
            page.wait_for_timeout(1200)
            page.click("#bigPlay")
            page.wait_for_timeout(3500)
            player_voice = page.evaluate("""() => {
              const el = window.SH_AUDIO.neural.el;
              return el ? {paused: el.paused, t: Math.round(el.currentTime*10)/10, dur: Math.round((el.duration||0)*10)/10, src: el.src.includes('/api/tts'), voice: el.src.match(/voice=([^&]+)/)?.[1] || null} : null;
            }""")
            chip = page.inner_text("#voiceChip")
            shot(page, "08-player")

            # AI 성우 목소리 바꾸기 (390px)
            page.click("#voiceChip")
            page.wait_for_timeout(500)
            shot(page, "08b-voice-picker")
            page.click('#vpVoices [data-voice="ko-KR-HyunsuMultilingualNeural"]')
            page.wait_for_timeout(2500)
            page.click('#vpTones [data-tone="narrate"]')
            page.wait_for_timeout(3000)
            shot(page, "08c-voice-picked")
            page.click("#vpDone")
            page.wait_for_timeout(900)
            chip_after = page.inner_text("#voiceChip")
            voice_pref = page.evaluate("() => localStorage.getItem('soundheart.voice.v1')")
            shot(page, "08d-voice-changed")
            page.evaluate("() => localStorage.removeItem('soundheart.voice.v1')")

            # AI 캐릭터 대화
            page.goto(base + "/#/chat", wait_until="networkidle")
            page.wait_for_timeout(1500)
            shot(page, "09-chat-lobby")

            page.goto(base + "/#/chatroom/seoha", wait_until="networkidle")
            page.wait_for_timeout(900)
            page.click("#tgVoice")
            page.wait_for_timeout(200)
            page.fill("#chatInput", "오늘 하루가 조금 힘들었어요. 이야기 좀 들어줄래요?")
            page.click("#chatSend")
            page.wait_for_function("""() => {
              const s = (window.SH_APP.state.chat.sessions['seoha'] || [])[0];
              return s && s.msgs.filter(m => m.r === 'c').length >= 2;
            }""", timeout=60000)
            page.wait_for_timeout(1500)
            page.wait_for_timeout(1200)
            chat_voice = page.evaluate("""() => {
              const el = window.SH_AUDIO.neural.el;
              return el ? {paused: el.paused, t: Math.round(el.currentTime*10)/10, dur: Math.round((el.duration||0)*10)/10, src: el.src.includes('/api/tts')} : null;
            }""")
            shot(page, "10-chatroom")
            # 로비의 실시간 대화 피드(방금 나눈 대화가 DB에서 보임)
            page.goto(base + "/#/chat", wait_until="networkidle")
            page.wait_for_timeout(1500)
            page.eval_on_selector("#chLiveFeed", "e=>e.scrollIntoView({block:'center'})")
            page.wait_for_timeout(800)
            shot(page, "10b-chat-live-after")
            feed = page.inner_text("#chLiveFeed")
            page.eval_on_selector("#chRanking", "e=>e.scrollIntoView({block:'center'})")
            page.wait_for_timeout(1200)
            shot(page, "10c-chat-ranking")
            ranking_text = page.inner_text("#chRanking")
            msgs = page.evaluate("() => window.SH_APP.state.chat.sessions['seoha'][0].msgs.map(m=>({r:m.r,t:m.t}))")
            replies = [m for m in msgs if m["r"] == "c"]
            assert len(replies) >= 2, msgs[-3:]
            ai_note = replies[-1]["t"]

            # 나만의 캐릭터 만들기
            page.goto(base + "/#/chat", wait_until="networkidle")
            page.wait_for_timeout(900)
            page.click("#chCreate")
            page.wait_for_timeout(500)
            page.fill("#ccName", "하늘")
            page.fill("#ccRel", "옥상 이웃")
            page.fill("#ccGreet", "또 왔네요. 오늘은 바람이 좋아요.")
            page.fill("#ccPrompt", "말수가 적지만 관찰이 세밀한 사람.")
            page.click("#ccSave")
            page.wait_for_timeout(2500)
            shot(page, "11-custom-chat")
            state = page.evaluate("() => ({custom: window.SH_APP.state.chat.custom.length})")
            assert state["custom"] >= 1, state

            # 새로고침 후 DB 유지
            page.reload(wait_until="networkidle")
            page.wait_for_timeout(2200)
            me2 = page.evaluate("fetch('/api/me').then(r=>r.json())")
            assert me2["user"]["coins"] == coins_coupon, (me2["user"]["coins"], coins_coupon)
            saved_reviews = page.evaluate("() => Object.keys(window.SH_APP.state.chat.sessions || {}).join(',')")
            shot(page, "12-after-reload")

            # 크리에이터 스튜디오에 작품 올리기
            page.goto(base + "/#/studio", wait_until="networkidle"); page.wait_for_timeout(700)
            page.fill("#stTitle", "새벽 두 시의 편지")
            page.fill("#stDesc", "잠 못 드는 밤에 읽는 짧은 편지 이야기.")
            page.fill("#stEp1", "1화 · 첫 번째 편지")
            page.fill("#stBody1", "창밖에 비가 내립니다. 오늘 하루도 수고했어요. 이 편지는 당신에게 닿기를 바라며 씁니다.")
            shot(page, "13-studio")
            page.click("#stPublish")
            page.wait_for_timeout(4000)
            studio_works = page.evaluate("fetch('/api/works').then(r=>r.json()).then(j=>j.works.map(w=>w.title))")
            # 시험으로 올린 작품은 실제 목록에서 내린다(라이브 목록을 깨끗하게)
            studio_cleanup = page.evaluate("""async () => {
              const mine = (window.SH_APP.state.artistWorks || []);
              if (!mine.length) return 'none';
              const r = await fetch('/api/works/' + encodeURIComponent(mine[0].id), {method:'DELETE', credentials:'same-origin'});
              return r.status;
            }""")
            shot(page, "13b-studio-work")

            # 라이트 모드 · 검색
            page.goto(base + "/#/home", wait_until="networkidle"); page.wait_for_timeout(600)
            page.click("#menuBtn"); page.wait_for_timeout(500)
            page.click("#drawer #themeToggle"); page.wait_for_timeout(700)
            shot(page, "14-light")
            page.goto(base + "/#/search?q=별", wait_until="networkidle"); page.wait_for_timeout(700)
            shot(page, "15-search")

            summary = {
                "base": base, "shots": steps,
                "coins": {"start": coins0, "after_coupon": coins_coupon, "after_reload": me2["user"]["coins"]},
                "attendance_days": me2["attendance"]["days"],
                "custom_chars": len(me2["chat"]["custom"]),
                "chat_sessions_chars": saved_reviews,
                "ai_reply": ai_note,
                "live_feed_excerpt": feed[:160],
                "ranking_excerpt": ranking_text[:200],
                "studio_works": studio_works, "studio_cleanup": studio_cleanup,
                "tts": tts, "tts_preset": tts_preset, "tts_play": tts_play, "player_voice": player_voice,
                "voice_chip": {"before": chip, "after": chip_after, "saved": voice_pref},
                "chat_voice": chat_voice,
                "console_errors": errors,
                "request_failures": [f for f in netfails if "favicon" not in f],
            }
            print(json.dumps(summary, ensure_ascii=False, indent=2))
            browser.close()
    finally:
        if proc and not args.keep_open:
            proc.terminate()


if __name__ == "__main__":
    main()
