"""심야 전용관(19+) 첫 클릭 재생 확인 — 성인인증 후 19+ 대표작 재생이 바로 되는지.

  python3 tools/check_adult_voice_live.py [--base https://soundheart.onrender.com]
"""

from __future__ import annotations

import argparse
import json
import os
import time

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://soundheart.onrender.com")
    ap.add_argument("--shots", default=os.path.join(ROOT, "downloads", "voice-live-adult"))
    args = ap.parse_args()
    os.makedirs(args.shots, exist_ok=True)
    base = args.base.rstrip("/")
    out: dict = {}
    with sync_playwright() as pw:
        benv = dict(os.environ)
        libs = os.environ.get("SH_CHROMIUM_LIBS",
                              "/workspace/work/.libs/usr/lib/x86_64-linux-gnu:/workspace/work/.libs/lib/x86_64-linux-gnu")
        benv["LD_LIBRARY_PATH"] = libs + (":" + benv["LD_LIBRARY_PATH"] if benv.get("LD_LIBRARY_PATH") else "")
        browser = pw.chromium.launch(env=benv, args=["--autoplay-policy=no-user-gesture-required"])
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, locale="ko-KR")
        page = ctx.new_page()
        page.set_default_timeout(90000)
        errs: list[str] = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(base + "/#/home", wait_until="networkidle")
        page.wait_for_timeout(1200)

        page.click("#ageToggle")
        page.wait_for_timeout(600)
        page.select_option("#adultY", "1980")
        page.select_option("#adultM", "6")
        page.select_option("#adultD", "20")
        page.check("#adultAge")
        page.check("#adultTerms")
        page.click("#adultSubmit")
        page.wait_for_timeout(2500)
        page.screenshot(path=os.path.join(args.shots, "01-adult-home.png"))

        works = page.evaluate("() => (window.SH_DATA && window.SH_DATA.adultWorks ? window.SH_DATA.adultWorks() : []).map(w=>({id:w.id,title:w.title}))")
        out["adult_works"] = works[:5]
        wid = (works[0]["id"] if works else "w28")
        page.goto(base + f"/#/play/{wid}?ep=0", wait_until="networkidle")
        page.wait_for_timeout(1200)
        page.screenshot(path=os.path.join(args.shots, "02-adult-player.png"))
        t0 = time.time()
        page.click("#bigPlay")
        # 첫 소리가 실제로 나기 시작할 때까지
        started = page.evaluate("""async () => {
          const el = window.SH_AUDIO && window.SH_AUDIO.neural && window.SH_AUDIO.neural.el;
          if (!el) return {ok:false, why:'no-el'};
          const t0 = performance.now();
          while (performance.now() - t0 < 20000) {
            if (!el.paused && el.currentTime > 0.15) {
              return {ok:true, ms: Math.round(performance.now()-t0), dur: Math.round((el.duration||0)*10)/10,
                      src: el.src.includes('/api/tts')};
            }
            await new Promise(r => setTimeout(r, 100));
          }
          return {ok:false, why:'timeout', paused: el.paused, t: el.currentTime};
        }""")
        out["first_sound"] = started
        out["wall_ms"] = int((time.time() - t0) * 1000)
        page.wait_for_timeout(2500)
        page.screenshot(path=os.path.join(args.shots, "03-adult-playing.png"))
        out["chip"] = page.inner_text("#voiceChip")
        tts_reqs = page.evaluate("""() => performance.getEntriesByType('resource')
            .filter(e => e.name.includes('/api/tts')).map(e => Math.round(e['duration']))""")
        out["tts_request_ms"] = tts_reqs
        out["page_errors"] = errs
        browser.close()
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
