#!/usr/bin/env python3
"""Generate SoundHeart chat character art with the `images` CLI.

- assets/chars/<id>.jpg             character portraits (4:5)
- assets/chars/scenes/<id>-<n>.jpg  unlockable scene cards (16:10 x3)
- assets/chat/theme-<id>.jpg        background themes for user-made characters
- assets/chat/portrait-<theme>.jpg  default portraits for user-made characters

Usage: python3 tools/gen_chat_art.py [portraits|scenes|themes|custom|all] [start] [end]
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STYLE = ("Soft anime webtoon illustration, painterly, cinematic lighting, muted pastel palette, "
         "soft rim light, wholesome and family-friendly, no text, no watermark, no logos.")

PORTRAITS = {
    "seoha": "head and shoulders portrait of a gentle young man with silver-lavender hair and warm grey eyes, linen gardener apron over a dark shirt, holding a small glowing star-shaped seed, night garden with tiny floating stars and dark green leaves behind him, calm soft smile",
    "haru": "head and shoulders portrait of a calm woman in her late twenties with a dark wavy bob, headphones resting around her neck, oversized knit cardigan, small radio booth with a warm desk lamp and microphone behind her, gentle tired smile",
    "doyun": "head and shoulders portrait of a quiet man in his late twenties with black hair, beige trench coat, holding a transparent umbrella, rainy alley at night with soft neon reflections behind him, careful warm expression",
    "arin": "head and shoulders portrait of a bright young woman with copper-brown hair tied back, a jeweler's loupe pushed up on her forehead, leather work apron, tiny brass gears on her desk, warm clockmaker workshop behind her, curious smile",
    "taeyo": "head and shoulders portrait of a weathered man in his thirties, grey knit sweater under a heavy coat, holding a lantern, foggy harbor at dawn behind him, quiet watchful eyes",
    "eunchae": "head and shoulders portrait of a warm woman in her early thirties with long dark hair and round glasses, cream cardigan, holding an old book and a cup of tea, cozy small bookshop with a rain-streaked window behind her, soft smile",
    "iseul": "portrait of a small fairy-like young woman with mint green hair, a crown of tiny white flowers, translucent glowing wings, sitting on a mossy branch in an enchanted forest with fireflies, playful grin",
    "mido": "head and shoulders portrait of a witty woman in her late twenties with deep purple hair and large headphones, oversized hoodie, dim late-night radio studio with a glowing ON AIR light and city lights behind her, half smile",
    "reo": "head and shoulders portrait of an earnest young man in his early twenties with messy brown hair, trench coat, holding a small notebook and a magnifying glass, dim detective office with window blinds and desk lamp behind him, energetic expression",
    "moa": "head and shoulders portrait of a cheerful barista woman in her mid twenties with hair in a bun, denim cafe apron, holding a latte with leaf latte art, warm cozy cafe with hanging plants behind her, bright smile",
    "seojin": "head and shoulders portrait of a calm man in his thirties, dark green jacket and scarf, holding a small lantern, night sea with gentle waves and stars behind him, quiet gentle expression",
    "haram": "head and shoulders portrait of a bright young man in his early twenties, blue postal uniform and cap, satchel full of letters, paper stars floating around him, rooftop post office under a starry night sky, cheerful smile",
    "sion": "head and shoulders portrait of a reserved man in his thirties in a black turtleneck, seated at a grand piano, warm amber jazz bar light, brass instruments blurred in the background, calm intense gaze",
    "jun": "head and shoulders portrait of a friendly young man in his early twenties, convenience store vest with a name tag, tired but playful grin, fluorescent-lit store aisle at 2am behind him, comedic energy",
    "deokbae": "head and shoulders portrait of a warm middle-aged man in his fifties, round glasses, knitted vest, stacks of comic books around him in a tiny rooftop comic room, fond grumpy smile",
}

SCENES = {
    "seoha": [
        "a small stone table in a moonlit garden with a tiny glowing lantern and two cups of tea, flowers and soft mist around it",
        "a wooden bench in a garden at night with a basket and a blanket, glowing flowers and stars above",
        "a wide night garden full of small glowing flowers, a stone path leading to a wooden gate",
    ],
    "haru": [
        "a small radio studio at night, warm desk lamp, microphone and headphones on the table, city darkness through the window",
        "two chairs in an empty radio booth after a show, two warm cups, headphones on the table, sunrise outside",
        "a stack of handwritten letters tied with a ribbon on a wooden desk beside a microphone, soft morning light",
    ],
    "doyun": [
        "a narrow rainy alley at night, one clear umbrella leaning on a wall, neon reflections on the wet pavement",
        "a window seat in a small cafe on a rainy afternoon, two cups and an open book, raindrops on the glass",
        "a clear evening alley after rain, wet pavement reflecting warm street lamps, a folded umbrella by the wall",
    ],
    "arin": [
        "a tiny clockmaker workshop at night, many round clocks on the wall, a brass lamp, tools on the desk",
        "a workbench with an open pocket watch, brass gears and a small tool set under a warm lamp",
        "a pocket watch on a velvet cloth with a handwritten note beside it, morning light through a workshop window",
    ],
    "taeyo": [
        "a lighthouse on a foggy harbor at night, a warm beam of light through the mist, wooden railing in front",
        "a small boat slipping into thick fog at dawn, a faint lighthouse beam, seen from a wooden pier",
        "a misty harbor at sunrise with the fog lifting, a long wooden pier and calm water",
    ],
    "eunchae": [
        "a cozy small bookshop window seat on a rainy day, stacked books, a cup of tea, warm lamp and rain on the glass",
        "an open book with a handwritten bookmark on a wooden counter, a cup of tea and round glasses beside it",
        "a bookshop interior at closing time, lights half off, one warm lamp over the counter and full bookshelves",
    ],
    "iseul": [
        "a sunlit forest path with glowing fireflies, a mossy branch and small white flowers, whimsical and bright",
        "a small forest clearing at night full of fireflies, glowing mushrooms and a tiny wooden bridge",
        "a forest festival at night with paper lanterns hanging between trees and flower petals in the air",
    ],
    "mido": [
        "a late-night radio studio at 2am with a glowing microphone, headphones and a cup of warm milk, city lights outside",
        "a 24-hour convenience store at 3am, bright fluorescent light, two cup noodles on the window counter",
        "a darkened radio booth with the microphone switched off, one desk lamp and a record sleeve against the wall",
    ],
    "reo": [
        "a dusty detective office with a corkboard of notes, a desk lamp, a notebook and a magnifying glass, window blinds",
        "a city map on a desk with three places circled in red thread, coffee cups and late night lamp light",
        "a corkboard with all the clues connected by red thread, morning light through the blinds",
    ],
    "moa": [
        "a latte with leaf latte art on a wooden cafe counter, warm morning light and small plants",
        "a sunny cafe window seat with two cups and a slice of cake, plants and soft light",
        "a small cafe after closing, chairs up on tables, one warm lamp and an apron folded on the counter",
    ],
    "seojin": [
        "a night beach with a wooden walkway, a lantern glowing on the sand and gentle waves under the stars",
        "a quiet sandy beach at night with a small lantern between two blankets, calm waves and starlight",
        "a calm night sea with one bright star reflected on the water, footprints on wet sand",
    ],
    "haram": [
        "a rooftop postal desk at night with a canvas satchel, paper envelopes and a bicycle, paper stars hanging above",
        "a rooftop at night with a blanket and two cups under a sky full of stars, city lights far below",
        "a glowing paper letter floating up into a starry sky above rooftops, a soft trail of light",
    ],
    "sion": [
        "an empty jazz bar at closing time, a grand piano with the lid open, one warm spotlight and empty chairs",
        "rain running down a jazz bar window with two glasses on the sill, warm light inside",
        "sheet music on a piano with handwritten notes and a single white flower under amber light",
    ],
    "jun": [
        "a convenience store counter at 2am, fluorescent light, a scanner and a cup of instant coffee, empty aisles",
        "a convenience store window counter with two cup noodles and steam, a dark street outside",
        "a convenience store at dawn with the night shift ending, soft blue light outside, an apron on a hook",
    ],
    "deokbae": [
        "a tiny rooftop comic room with stacks of comic books, a fan and a low table under warm evening light",
        "a rooftop room on a rainy day with a bucket catching drips, comics and instant noodles, cozy and messy",
        "a rooftop at night with stacked comic books and a wide starry sky above the city, a folding chair",
    ],
}

THEMES = {
    "rain": "a rainy window seat with blurred city lights, raindrops on glass, a warm cup, cinematic and quiet, no people",
    "forest": "a moonlit forest clearing with fireflies, moss and ferns, soft magical light, no people",
    "cafe": "a warm cozy cafe interior in the evening, wooden tables, hanging lamps and plants, no people",
    "night": "a deep night sky full of stars above a quiet hill, soft horizon glow, no people",
    "library": "an old library with tall bookshelves, a warm reading lamp and a wooden ladder, dust motes in light, no people",
    "ocean": "a calm night sea with gentle waves and starlight reflected on the water, no people",
    "snow": "a quiet snowy alley at night with warm street lamps and falling snow, no people",
    "garden": "a moonlit garden with pale flowers and a stone bench, soft glow and petals in the air, no people",
}

CUSTOM_PORTRAITS = {
    "rain": "head and shoulders portrait of a gentle androgynous young person with soft dark hair and a light coat, holding a paper umbrella, rainy window light, calm expression",
    "forest": "head and shoulders portrait of a serene young person with moss-green hair and a leafy mantle, forest fireflies around them, gentle smile",
    "cafe": "head and shoulders portrait of a friendly young person in a knit sweater holding a warm mug, cozy cafe light, warm smile",
    "night": "head and shoulders portrait of a quiet young person with dark hair and a star-patterned scarf, starlit night sky behind, soft gaze",
    "library": "head and shoulders portrait of a thoughtful young person with glasses and a wool cardigan, holding an old book, library shelves behind, small smile",
    "ocean": "head and shoulders portrait of a calm young person with windblown hair and a sailor collar, night sea behind them, gentle expression",
    "snow": "head and shoulders portrait of a warm young person in a white winter coat and scarf, falling snow and warm street lamps behind, soft smile",
    "garden": "head and shoulders portrait of a gentle young person with a flower tucked behind the ear, moonlit garden behind, serene expression",
}


WS = os.path.dirname(os.path.dirname(ROOT))


def run(prompt, out, aspect):
    # "no people" 문구가 들어가면 생성기가 기본 풍경으로 대체하는 경우가 있어 완곡하게 바꾼다.
    prompt = prompt.replace(", no people", "").replace(" no people.", ".")
    prompt = prompt + ", quiet empty scene, soft atmosphere"
    extra = " Rendered as a calm, cozy SoundHeart illustration."
    full = f"{STYLE} {prompt}. Vertical portrait 4:5 composition.{extra}" if aspect == "4:5" else (
        f"{STYLE} Wide landscape orientation, cinematic establishing shot.{extra}")
    import uuid
    rel_out = os.path.relpath(out, WS)
    tmp = rel_out.replace(".jpg", "_" + uuid.uuid4().hex[:8] + ".png")
    os.makedirs(os.path.dirname(os.path.join(WS, tmp)), exist_ok=True)
    r = subprocess.run(["images", full, "--out", tmp], capture_output=True, text=True, cwd=WS)
    if r.returncode != 0:
        print("FAIL", os.path.basename(out), r.stderr[-300:])
        return False
    from PIL import Image
    im = Image.open(os.path.join(WS, tmp)).convert("RGB")
    if aspect == "4:5":
        w, h = 640, 800
    elif aspect == "16:10":
        w, h = 800, 500
    else:
        w, h = 1200, 675
    # center crop to target aspect, then resize
    tw, th = w / h, im.width / im.height
    if th > tw:
        nw = int(im.height * tw)
        im = im.crop(((im.width - nw) // 2, 0, (im.width + nw) // 2, im.height))
    elif th < tw:
        nh = int(im.width / tw)
        im = im.crop((0, max(0, (im.height - nh) // 2), im.width, max(0, (im.height - nh) // 2) + nh))
    im = im.resize((w, h), Image.LANCZOS)
    im.save(out, "JPEG", quality=83, optimize=True, progressive=True)
    os.remove(os.path.join(WS, tmp))
    print("ok", os.path.basename(out), os.path.getsize(out) // 1024, "KB")
    return True


def jobs(kind):
    out = []
    if kind in ("portraits", "all"):
        for cid, p in PORTRAITS.items():
            out.append((p, f"assets/chars/{cid}.jpg", "4:5"))
    if kind in ("scenes", "all"):
        for cid, arr in SCENES.items():
            for i, p in enumerate(arr):
                out.append((p, f"assets/chars/scenes/{cid}-{i+1}.jpg", "16:10"))
    if kind in ("themes", "all"):
        for tid, p in THEMES.items():
            out.append((p, f"assets/chat/theme-{tid}.jpg", "16:9"))
    if kind in ("custom", "all"):
        for tid, p in CUSTOM_PORTRAITS.items():
            out.append((p, f"assets/chat/portrait-{tid}.jpg", "4:5"))
    return out


def main():
    kind = sys.argv[1] if len(sys.argv) > 1 else "all"
    start = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    end = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 6
    todo = jobs(kind)[start:end]
    ok = 0
    for p, path, aspect in todo:
        if run(p, os.path.join(ROOT, path), aspect):
            ok += 1
    print(f"done {ok}/{len(todo)} ({kind} {start}:{start+len(todo)})")


if __name__ == "__main__":
    main()


# ---- 장면 카드·테마 배경 SVG (사이트 기존 아트와 같은 결) ----
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_art  # noqa: E402

SCENE_SVG = {
    "seoha": [("garden", "violet", False), ("night", "indigo", True), ("garden", "plum", True)],
    "haru": [("room", "plum", False), ("cafe", "violet", False), ("library", "amber", True)],
    "doyun": [("cafe", "blue", False), ("cafe", "rose", False), ("city", "blue", True)],
    "arin": [("library", "amber", False), ("library", "rose", False), ("room", "amber", True)],
    "taeyo": [("ocean", "slate", False), ("night", "slate", False), ("ocean", "blue", True)],
    "eunchae": [("cafe", "rose", False), ("library", "amber", False), ("library", "rose", True)],
    "iseul": [("forest", "mint", False), ("forest", "sage", True), ("garden", "mint", True)],
    "mido": [("room", "violet", False), ("city", "plum", False), ("room", "indigo", True)],
    "reo": [("city", "amber", False), ("library", "slate", False), ("library", "amber", True)],
    "moa": [("cafe", "peach", False), ("cafe", "amber", False), ("room", "peach", True)],
    "seojin": [("ocean", "teal", False), ("ocean", "blue", False), ("night", "teal", True)],
    "haram": [("night", "blue", False), ("night", "indigo", False), ("aurora", "violet", True)],
    "sion": [("room", "amber", False), ("cafe", "plum", False), ("room", "amber", True)],
    "jun": [("city", "teal", False), ("city", "mint", False), ("room", "teal", True)],
    "deokbae": [("room", "amber", False), ("room", "sage", False), ("city", "amber", True)],
}

THEME_SVG = {
    "rain": ("cafe", "indigo"), "forest": ("forest", "sage"), "cafe": ("cafe", "amber"),
    "night": ("night", "indigo"), "library": ("library", "amber"), "ocean": ("ocean", "teal"),
    "snow": ("snow", "blue"), "garden": ("garden", "mint"),
}


def build_svgs():
    n = 0
    sc_dir = os.path.join(ROOT, "assets", "chars", "scenes")
    os.makedirs(sc_dir, exist_ok=True)
    for cid, arr in SCENE_SVG.items():
        for i, (kind, pal, ch) in enumerate(arr):
            slug = "sc-" + cid + "-" + str(i + 1)
            svg = gen_art.build(slug, kind, pal, 800, 500, char=ch,
                                cx=800 * (0.72 if i == 1 else 0.5), scale=0.9 if ch else 1.0)
            open(os.path.join(sc_dir, cid + "-" + str(i + 1) + ".svg"), "w", encoding="utf-8").write(svg)
            n += 1
    th_dir = os.path.join(ROOT, "assets", "chat")
    os.makedirs(th_dir, exist_ok=True)
    for tid, (kind, pal) in THEME_SVG.items():
        svg = gen_art.build("theme-" + tid, kind, pal, 1200, 675, char=False)
        open(os.path.join(th_dir, "theme-" + tid + ".svg"), "w", encoding="utf-8").write(svg)
        n += 1
    print("svg art", n)
