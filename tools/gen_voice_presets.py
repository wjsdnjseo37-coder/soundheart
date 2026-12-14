"""대표작 AI 성우 음성 미리 만들기 — 저장소의 voice/ 폴더에 MP3 로 남깁니다.

왜: 서버(무료 인스턴스)에서 처음 합성하면 한 줄에 2~4초가 걸립니다. 홈 상단 인기작·심야 전용관
대표작처럼 먼저 눌리는 작품은 미리 만들어 두어 **첫 클릭에 바로** 소리가 나게 합니다.
이 파일들은 배포해도 사라지지 않고(저장소에 함께 올라감) 서버는 /api/tts 에서 preset 으로
바로 돌려줍니다.

  python3 tools/gen_voice_presets.py            # 없는 것만 만듭니다
  python3 tools/gen_voice_presets.py --force    # 전부 다시 만듭니다
  python3 tools/gen_voice_presets.py --dry-run  # 몇 개가 필요한지만 확인
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from server import tts  # noqa: E402

DATA_JS = os.path.join(HERE, "assets", "js", "data.js")
OUT = os.path.join(HERE, "voice")

# 화면(app.js)과 같은 규칙 — 작품마다 목소리와 톤이 정해집니다.
NARRATOR_VOICES = ["ko-KR-SunHiNeural", "ko-KR-SunHiNeural", "ko-KR-InJoonNeural"]
TONE_BY_SCENE = {"rain": "sleepy", "night": "sleepy", "snow": "sleepy", "library": "calm",
                 "fire": "calm", "ocean": "calm", "forest": "warm", "aurora": "calm",
                 "cafe": "warm", "city": "calm", "room": "warm", "garden": "warm"}


VOICE_BY_GENRE = {"asmr": "ko-KR-SunHiNeural", "drama": "ko-KR-SunHiNeural",
                  "romance": "ko-KR-InJoonNeural", "noir": "ko-KR-InJoonNeural",
                  "thriller": "ko-KR-InJoonNeural"}


def voice_for(work_id: str, genre: str) -> str:
    return VOICE_BY_GENRE.get(genre or "", NARRATOR_VOICES[0])


def read_catalog() -> tuple[list[dict], dict[str, list[str]]]:
    js = open(DATA_JS, encoding="utf-8").read()
    works = [{"id": m.group(1), "title": m.group(2), "genre": m.group(3), "scene": m.group(4)}
             for m in re.finditer(r"W\(\{ id:'(\w+)', title:'([^']*)', genre:'(\w+)'[^}]*?scene:'(\w+)'", js)]
    lib_block = re.search(r"const SCRIPT_LIB = \{(.*?)\n  \};", js, re.S)
    if not lib_block:
        raise SystemExit("SCRIPT_LIB 를 data.js 에서 찾지 못했습니다")
    genres: dict[str, list[str]] = {}
    for gm in re.finditer(r"(\w+): \[(.*?)\n    \],", lib_block.group(1), re.S):
        genres[gm.group(1)] = re.findall(r"'([^']*)'", gm.group(2))
    return works, genres


def plan() -> list[dict]:
    works, genres = read_catalog()
    wanted = []
    for w in works:
        lines = genres.get(w["genre"]) or []
        if not lines:
            continue
        voice = voice_for(w["id"], w["genre"])
        tone = TONE_BY_SCENE.get(w["scene"], "calm")
        for text in lines:
            wanted.append((voice, tone, text))
    return tts.preview_plan(wanted)


async def build(items: list[dict], force: bool) -> dict:
    os.makedirs(OUT, exist_ok=True)
    done, skipped, failed = 0, 0, []
    for i, item in enumerate(items, 1):
        path = os.path.join(OUT, item["key"] + ".mp3")
        if not force and os.path.exists(path) and os.path.getsize(path) > 800:
            skipped += 1
            continue
        data, used, _ = await tts.synth(item["text"], item["voice"], item["tone"], "", "", "edge")
        if not data:
            failed.append(item)
            print(f"[{i}/{len(items)}] 실패 {item['tone']} {item['text'][:24]}", flush=True)
            continue
        with open(path, "wb") as f:
            f.write(data)
        done += 1
        print(f"[{i}/{len(items)}] {used:12s} {len(data)//1024:3d}KB {item['voice'].split('-')[1]:22s} "
              f"{item['tone']:7s} {item['text'][:26]}", flush=True)
    return {"made": done, "skipped": skipped, "failed": [[f["voice"], f["tone"], f["text"]] for f in failed]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    items = plan()
    print(f"필요한 대표작 음성 {len(items)}개 (목소리·톤·줄 조합)")
    if args.dry_run:
        for it in items[:10]:
            print(" -", it["voice"], it["tone"], it["text"][:30])
        return
    res = asyncio.run(build(items, args.force))
    total = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT) if f.endswith(".mp3"))
    print(json.dumps({**res, "files": len(os.listdir(OUT)), "mb": round(total / 1024 / 1024, 2)},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
