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
        "a wooden garden table at dawn with one small glowing star-shaped lantern blooming from soil, two cups of tea, dew and soft golden mist, no people",
        "two people sitting on a stone bench in a moonlit star garden, seen from behind, warm blankets and a basket, floating stars, cozy and distant",
        "the whole night garden filled with hundreds of glowing star flowers, a small stone path and a wooden gate, magical and quiet, cinematic wide shot, no people",
    ],
    "haru": [
        "a radio studio at 4am, red on-air light, microphone and headphones on the desk, warm lamp, city darkness through the window, no people",
        "two chairs side by side in an empty radio booth after the show, two warm cups, headphones resting on the table, sunrise starting outside, no people",
        "a handwritten stack of listener letters tied with a ribbon on a wooden desk beside a microphone, soft morning light, no people",
    ],
    "doyun": [
        "a narrow rainy alley at night with two people walking under one transparent umbrella, seen from behind, neon reflections on wet pavement",
        "a window seat in a small cafe on a rainy afternoon, two cups and an open book, rain on the glass, no people",
        "a clear evening alley after the rain, wet pavement reflecting warm street lamps, a folded umbrella leaning on a wall, no people",
    ],
    "arin": [
        "a tiny clockmaker workshop at night, many ticking clocks on the wall, a small brass lamp, tools on the desk, no people",
        "two people leaning over a workbench looking at an open pocket watch, warm lamp light, brass gears, seen from the side, cozy",
        "a small pocket watch on a velvet cloth with a note beside it, morning light through a workshop window, no people",
    ],
    "taeyo": [
        "a lighthouse on a foggy harbor at night, warm beam of light cutting through mist, wooden railing in the foreground, no people",
        "a small boat slipping away silently at 4:20am into thick fog, faint lighthouse beam, seen from a pier, no people",
        "a misty harbor at sunrise with the fog lifting, long wooden pier, calm water, seagulls, no people",
    ],
    "eunchae": [
        "a cozy small bookshop window seat on a rainy day, stacked books, a cup of tea, warm lamp, rain on the glass, no people",
        "an open book with a handwritten bookmark note on a wooden counter, tea and glasses beside it, soft afternoon light, no people",
        "a bookshop interior at closing time, lights half off, one warm lamp over the counter, shelves full of books, no people",
    ],
    "iseul": [
        "a sunlit forest path with tiny glowing fireflies and a mossy branch, small flowers, whimsical and safe, no people",
        "a fairy-sized clearing at night filled with fireflies, glowing mushrooms and a tiny wooden bridge, magical, no people",
        "a forest festival at night with hanging paper lanterns between trees, flower petals in the air, joyful and bright, no people",
    ],
    "mido": [
        "a late-night radio studio at 2am with a glowing microphone, headphones, a cup of warm milk, city lights outside, no people",
        "the inside of a 24-hour convenience store at 3am, bright fluorescent light, two cup noodles on the window counter, no people",
        "a darkened radio booth with the microphone switched off, a single desk lamp, a record sleeve leaning on the wall, no people",
    ],
    "reo": [
        "a dusty detective office with a corkboard of notes, a desk lamp, a notebook and magnifying glass, window blinds, no people",
        "a city map on a desk with three locations circled in red string, coffee cups, late night lamp light, no people",
        "a corkboard with all the clues connected by red string, a solved case, morning light through blinds, no people",
    ],
    "moa": [
        "a latte with leaf latte art on a wooden cafe counter, warm morning light, plants, no people",
        "a sunny cafe window seat with two cups and a slice of cake, plants and soft light, no people",
        "a small cafe after closing, chairs up, one warm lamp, an apron folded on the counter, no people",
    ],
    "seojin": [
        "a night beach with a wooden walkway, a lantern glowing on the sand, gentle waves, stars, no people",
        "two people sitting on the sand at night seen from behind, watching the sea, a lantern between them, calm waves",
        "a calm sea at night with a single bright star reflected on the water, footprints on wet sand, no people",
    ],
    "haram": [
        "a rooftop postal desk at night with a canvas satchel, paper envelopes and a bicycle, paper stars hanging, no people",
        "a rooftop at night with a blanket, two cups and a sky full of stars, city lights far below, no people",
        "a glowing paper letter floating up into a starry sky above rooftops, soft magical light trail, no people",
    ],
    "sion": [
        "an empty jazz bar at closing time, a grand piano with the lid open, one warm spotlight, empty chairs, no people",
        "rain running down a jazz bar window with a piano and two glasses on top, warm interior light, no people",
        "sheet music on a piano with handwritten notes and a single white flower, warm amber light, no people",
    ],
    "jun": [
        "a convenience store counter at 2am, fluorescent light, a scanner and a cup of instant coffee, empty aisles, no people",
        "a convenience store window counter with two cup noodles and steam, night street outside, no people",
        "a convenience store at dawn with the night shift ending, soft blue light outside, an apron on a hook, no people",
    ],
    "deokbae": [
        "a tiny rooftop comic room with stacks of comic books, a fan, a low table, warm evening light, no people",
        "a rooftop room on a rainy day with a bucket catching drips, comics and instant noodles, cozy and messy, no people",
        "a rooftop at night with comic books stacked and a wide starry sky above the city, a folding chair, no people",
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


def run(prompt, out, aspect):
    full = f"{STYLE} {prompt}. Vertical portrait 4:5 composition." if aspect == "4:5" else (
        f"{STYLE} Wide 16:10 cinematic composition." if aspect == "16:10" else
        f"{STYLE} Wide 16:9 cinematic composition.")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out.replace(".jpg", "_raw.png")
    r = subprocess.run(["images", full, "--out", tmp], capture_output=True, text=True)
    if r.returncode != 0:
        print("FAIL", os.path.basename(out), r.stderr[-300:])
        return False
    from PIL import Image
    im = Image.open(tmp).convert("RGB")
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
    os.remove(tmp)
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
