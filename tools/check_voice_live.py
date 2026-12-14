"""라이브 음성 확인 — 390px 에서 재생·목소리 선택·배속이 실제로 서버 음성으로 도는지.

  python3 tools/check_voice_live.py [--base https://soundheart.onrender.com]
"""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.parse
import urllib.request

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def api(base: str, path: str) -> dict:
    with urllib.request.urlopen(base + path, timeout=120) as r:
        body = r.read()
        return {"status": r.status, "headers": {k.lower(): v for k, v in r.headers.items()}, "bytes": len(body)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://soundheart.onrender.com")
    ap.add_argument("--shots", default=os.path.join(ROOT, "downloads", "voice-live"))
    args = ap.parse_args()
    os.makedirs(args.shots, exist_ok=True)
    base = args.base.rstrip("/")
    out: dict = {"base": base, "shots": []}

    # 1) 서버 응답 — 대표작(preset) / 일반(edge+master)
    line = "비는 세 시간째 그치지 않았습니다. 골목의 간판 불빛만 젖은 아스팔트 위에서 흔들렸죠."
    t0 = time.time()
    preset = api(base, "/api/tts?text=" + urllib.parse.quote(line) + "&voice=ko-KR-InJoonNeural&tone=calm")
    preset["ms"] = int((time.time() - t0) * 1000)
    preset["engine"] = preset["headers"].get("x-tts-engine")
    preset["type"] = preset["headers"].get("content-type")
    out["preset"] = {k: preset[k] for k in ("status", "bytes", "ms", "engine", "type")}

    other = api(base, "/api/tts?text=" + urllib.parse.quote("오늘 밤은 유난히 별이 많이 떨어져서 혼자 심기엔 조금 외로웠어요.")
                + "&voice=ko-KR-SunHiNeural&tone=warm")
    other["engine"] = other["headers"].get("x-tts-engine")
    out["synth"] = {k: other[k] for k in ("status", "bytes", "engine")}
    out["health"] = json.loads(urllib.request.urlopen(base + "/api/health", timeout=120).read())["tts"]

    # 2) 390px 실제 재생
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
        page.goto(base + "/#/play/w13", wait_until="networkidle")
        page.wait_for_timeout(1500)
        page.screenshot(path=os.path.join(args.shots, "01-player.png"))
        out["shots"].append("01-player.png")

        chip = page.inner_text("#voiceChip")
        page.click("#bigPlay")
        page.wait_for_timeout(4000)
        st = page.evaluate("""() => {
          const el = window.SH_AUDIO.neural.el;
          return el ? {paused: el.paused, t: Math.round(el.currentTime*10)/10,
                       dur: Math.round((el.duration||0)*10)/10, src: el.src,
                       volume: el.volume} : null;
        }""")
        out["player"] = {"chip": chip, "audio": st}

        # 1.25배속 — 다시 받지 않고 재생 속도만 바뀌는지
        before = page.evaluate("() => { const el = window.SH_AUDIO.neural.el; return el ? {t: el.currentTime, rate: el.playbackRate} : null; }")
        page.click('#speedGroup [data-rate="1.25"]')
        page.wait_for_timeout(1200)
        st25 = page.evaluate("() => { const el = window.SH_AUDIO.neural.el; return el ? {t: Math.round(el.currentTime*10)/10, rate: el.playbackRate, paused: el.paused, src: el.src} : null; }")
        out["rate125"] = {"before": before, "after": st25}

        page.click("#voiceChip")
        page.wait_for_timeout(600)
        page.screenshot(path=os.path.join(args.shots, "02-voice-picker.png"))
        out["shots"].append("02-voice-picker.png")
        page.click('#vpVoices [data-voice="ko-KR-InJoonNeural"]')
        page.wait_for_timeout(2500)
        page.screenshot(path=os.path.join(args.shots, "03-voice-picked.png"))
        out["shots"].append("03-voice-picked.png")
        page.click("#vpDone")
        page.wait_for_timeout(1200)
        out["chip_after"] = page.inner_text("#voiceChip")
        page.screenshot(path=os.path.join(args.shots, "04-player-after.png"))
        out["shots"].append("04-player-after.png")
        page.evaluate("() => localStorage.removeItem('soundheart.voice.v1')")
        out["page_errors"] = errs
        browser.close()

    txt = json.dumps(out, ensure_ascii=False, indent=2)
    open(os.path.join(args.shots, "result.json"), "w", encoding="utf-8").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
