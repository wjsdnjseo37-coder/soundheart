#!/usr/bin/env python3
"""Procedural SVG artwork generator for the SoundHeart site.

Every image is a self-contained SVG (no external URLs) so the site loads 100%.
Scene kinds: night, forest, cafe, fire, ocean, library, snow, city, aurora,
cloud, garden, stars, room.
"""
import math
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")

PALETTES = {
    "indigo": dict(sky=("#12132b", "#2b2350"), accent="#8b7bff", glow="#b9a7ff", ground="#0b0b18"),
    "rose": dict(sky=("#2a1020", "#5a1e3c"), accent="#ff5c93", glow="#ffb3c9", ground="#180810"),
    "teal": dict(sky=("#06222a", "#0e4a55"), accent="#4fd6c8", glow="#a9f2e6", ground="#04151a"),
    "amber": dict(sky=("#2a1a08", "#5d3410"), accent="#ffab4a", glow="#ffd8a3", ground="#180d04"),
    "violet": dict(sky=("#170f2e", "#3a2160"), accent="#b487ff", glow="#dbc8ff", ground="#0c0719"),
    "blue": dict(sky=("#081a33", "#123c66"), accent="#63b3ff", glow="#b7dcff", ground="#040d1a"),
    "mint": dict(sky=("#0a2020", "#1d4441"), accent="#63e0b0", glow="#c2f5df", ground="#051313"),
    "plum": dict(sky=("#20112a", "#4a2350"), accent="#e06cd6", glow="#f6c0ee", ground="#100816"),
    "slate": dict(sky=("#151a22", "#2b3644"), accent="#9fb4cc", glow="#dbe6f3", ground="#0a0e13"),
    "peach": dict(sky=("#2b1520", "#6b3038"), accent="#ff9e7a", glow="#ffd0bd", ground="#1a0b10"),
    "sage": dict(sky=("#0f1d16", "#2b4433"), accent="#8fd89a", glow="#d5f2d8", ground="#070f0a"),
    "night": dict(sky=("#0a0c1c", "#1b2350"), accent="#7f9dff", glow="#cfd9ff", ground="#05060f"),
}


def hdr(w, h, pid):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
            f'width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice" role="img" aria-hidden="true">'
            f'<defs><linearGradient id="sky{pid}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="__SKY0__"/><stop offset="1" stop-color="__SKY1__"/></linearGradient>'
            f'<radialGradient id="glow{pid}" cx="50%" cy="50%" r="50%">'
            f'<stop offset="0" stop-color="__GLOW__" stop-opacity=".85"/>'
            f'<stop offset="55%" stop-color="__GLOW__" stop-opacity=".28"/>'
            f'<stop offset="100%" stop-color="__GLOW__" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="fade{pid}" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="__GROUND__" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="__GROUND__" stop-opacity=".85"/></linearGradient>'
            f'<filter id="blur{pid}" x="-30%" y="-30%" width="160%" height="160%">'
            f'<feGaussianBlur stdDeviation="{max(w, h) * .035:.1f}"/></filter>'
            f'<filter id="soft{pid}" x="-30%" y="-30%" width="160%" height="160%">'
            f'<feGaussianBlur stdDeviation="{max(w, h) * .012:.1f}"/></filter>'
            f'<filter id="grain{pid}"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" result="n"/>'
            f'<feColorMatrix in="n" type="saturate" values="0"/>'
            f'<feComponentTransfer><feFuncA type="linear" slope=".055"/></feComponentTransfer></filter>'
            f'<clipPath id="clip{pid}"><rect width="{w}" height="{h}"/></clipPath></defs>'
            f'<g clip-path="url(#clip{pid})">')


def finish(w, h, pid):
    return (f'<rect width="{w}" height="{h}" filter="url(#grain{pid})" opacity=".55"/>'
            f'<rect width="{w}" height="{h}" fill="url(#fade{pid})" opacity=".35"/>'
            f'</g></svg>')


def fill(pid, pal):
    return (pid, pal["sky"][0], pal["sky"][1], pal["glow"], pal["ground"])


def scene_night(rng, w, h, pal, char=True, big=False):
    s = []
    # stars
    for _ in range(int(w * h / 5200)):
        x, y = rng.uniform(0, w), rng.uniform(0, h * .68)
        r = rng.choice([.7, .9, 1.1, 1.5, 2.0])
        s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#fff" opacity="{rng.uniform(.18,.85):.2f}"/>')
    # moon
    mx, my, mr = w * rng.uniform(.62, .8), h * rng.uniform(.18, .3), min(w, h) * rng.uniform(.09, .14)
    s.append(f'<circle cx="{mx:.0f}" cy="{my:.0f}" r="{mr*3.4:.0f}" fill="url(#glow__PID__)" opacity=".5"/>')
    s.append(f'<circle cx="{mx:.0f}" cy="{my:.0f}" r="{mr:.0f}" fill="{pal["glow"]}" opacity=".95"/>')
    s.append(f'<circle cx="{mx:.0f}" cy="{my:.0f}" r="{mr:.0f}" fill="#fff" opacity=".35"/>')
    # mountain layers
    base = h * .72
    for i in range(3):
        amp = h * (.12 - i * .025)
        y0 = base + i * h * .06
        pts = [f"0,{h}"]
        x = 0
        while x < w:
            px = x + w * rng.uniform(.08, .16)
            pts.append(f"{x:.0f},{y0 - rng.uniform(0, amp):.0f}")
            x = px
        pts.append(f"{w:.0f},{h}")
        op = .95 - i * .18
        s.append(f'<polygon points="{" ".join(pts)}" fill="{pal["ground"]}" opacity="{op:.2f}"/>')
    # lake
    s.append(f'<rect y="{h*.78:.0f}" width="{w}" height="{h*.22:.0f}" fill="{pal["ground"]}" opacity=".9"/>')
    for i in range(14):
        y = h * .8 + rng.uniform(0, h * .17)
        ww = rng.uniform(w * .05, w * .3)
        s.append(f'<rect x="{mx-ww/2:.0f}" y="{y:.0f}" width="{ww:.0f}" height="{max(1,h*.004):.1f}" rx="2" fill="{pal["glow"]}" opacity="{rng.uniform(.08,.3):.2f}"/>')
    return "".join(s)


def scene_forest(rng, w, h, pal, char=True, big=False):
    s = [f'<rect width="{w}" height="{h}" fill="url(#sky__PID__)"/>']
    s.append(f'<ellipse cx="{w*.5:.0f}" cy="{h*.62:.0f}" rx="{w*.5:.0f}" ry="{h*.4:.0f}" fill="url(#glow__PID__)" opacity=".35"/>')
    # far fog bands
    for i in range(4):
        y = h * (.42 + i * .09)
        s.append(f'<rect x="{-w*.1:.0f}" y="{y:.0f}" width="{w*1.2:.0f}" height="{h*.05:.0f}" fill="{pal["accent"]}" opacity=".06" filter="url(#soft__PID__)"/>')
    # tree layers
    for layer in range(3):
        op = .35 + layer * .3
        n = 7 + layer * 4
        for i in range(n):
            x = (i + rng.uniform(.1, .8)) / n * w
            th = h * (rng.uniform(.22, .5) + layer * .08)
            tw = th * rng.uniform(.28, .4)
            top = h * .85 - th
            s.append(f'<polygon points="{x:.0f},{top:.0f} {x-tw/2:.0f},{h:.0f} {x+tw/2:.0f},{h:.0f}" fill="{pal["ground"]}" opacity="{op:.2f}"/>')
    # fireflies
    for _ in range(18):
        x, y = rng.uniform(0, w), rng.uniform(h * .35, h * .9)
        s.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rng.uniform(1,2.4):.1f}" fill="{pal["glow"]}" opacity="{rng.uniform(.25,.8):.2f}"/>')
    s.append(f'<rect y="{h*.86:.0f}" width="{w}" height="{h*.14:.0f}" fill="{pal["ground"]}"/>')
    return "".join(s)


def scene_cafe(rng, w, h, pal, char=True, big=False):
    s = [f'<rect width="{w}" height="{h}" fill="url(#sky__PID__)"/>']
    # window
    wx, wy, ww, wh = w * .06, h * .08, w * .5, h * .58
    s.append(f'<rect x="{wx:.0f}" y="{wy:.0f}" width="{ww:.0f}" height="{wh:.0f}" rx="{w*.02:.0f}" fill="{pal["sky"][1]}" opacity=".9"/>')
    s.append(f'<rect x="{wx:.0f}" y="{wy:.0f}" width="{ww:.0f}" height="{wh:.0f}" rx="{w*.02:.0f}" fill="url(#glow__PID__)" opacity=".25"/>')
    # rain on glass
    for _ in range(int(ww / 9)):
        x = rng.uniform(wx + 6, wx + ww - 6)
        y = rng.uniform(wy, wy + wh * .9)
        ln = rng.uniform(wh * .05, wh * .25)
        s.append(f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x:.0f}" y2="{y+ln:.0f}" stroke="{pal["glow"]}" stroke-width="{rng.uniform(.7,1.6):.1f}" opacity="{rng.uniform(.12,.4):.2f}" stroke-linecap="round"/>')
    s.append(f'<rect x="{wx:.0f}" y="{wy:.0f}" width="{ww:.0f}" height="{wh:.0f}" rx="{w*.02:.0f}" fill="none" stroke="{pal["accent"]}" stroke-opacity=".35" stroke-width="2"/>')
    s.append(f'<line x1="{wx+ww/2:.0f}" y1="{wy:.0f}" x2="{wx+ww/2:.0f}" y2="{wy+wh:.0f}" stroke="{pal["accent"]}" stroke-opacity=".28" stroke-width="2"/>')
    # hanging lamp
    lx, ly = w * .74, h * .1
    s.append(f'<line x1="{lx:.0f}" y1="0" x2="{lx:.0f}" y2="{ly:.0f}" stroke="{pal["ground"]}" stroke-width="2" opacity=".7"/>')
    s.append(f'<path d="M{lx-18:.0f},{ly+26:.0f} L{lx-8:.0f},{ly:.0f} L{lx+8:.0f},{ly:.0f} L{lx+18:.0f},{ly+26:.0f} Z" fill="{pal["accent"]}" opacity=".9"/>')
    s.append(f'<circle cx="{lx:.0f}" cy="{ly+30:.0f}" r="{w*.16:.0f}" fill="url(#glow__PID__)" opacity=".55"/>')
    # table
    s.append(f'<rect x="0" y="{h*.78:.0f}" width="{w}" height="{h*.22:.0f}" fill="{pal["ground"]}"/>')
    # cup + steam
    cx, cy = w * .3, h * .79
    s.append(f'<path d="M{cx-26:.0f},{cy-34:.0f} h52 l-7,34 h-38 z" fill="{pal["glow"]}" opacity=".9"/>')
    s.append(f'<ellipse cx="{cx:.0f}" cy="{cy-34:.0f}" rx="26" ry="5" fill="#fff" opacity=".5"/>')
    s.append(f'<path d="M{cx+26:.0f},{cy-28:.0f} q18,4 10,18 q-4,8 -12,6" fill="none" stroke="{pal["glow"]}" stroke-width="4" opacity=".8"/>')
    for i in range(3):
        s.append(f'<path d="M{cx-10+i*10:.0f},{cy-48:.0f} q6,-14 0,-26 q-6,-10 2,-20" fill="none" stroke="#fff" stroke-width="2" opacity="{.22-i*.05:.2f}" stroke-linecap="round"/>')
    # plant
    px, py = w * .9, h * .8
    s.append(f'<path d="M{px-16:.0f},{py:.0f} h32 l-4,-34 h-24 z" fill="{pal["ground"]}" opacity=".9"/>')
    for a in range(-60, 61, 24):
        s.append(f'<path d="M{px:.0f},{py-34:.0f} q{math.sin(math.radians(a))*46:.0f},-{abs(math.cos(math.radians(a)))*60+20:.0f} {math.sin(math.radians(a))*20:.0f},-{abs(math.cos(math.radians(a)))*40:.0f}" stroke="{pal["accent"]}" stroke-width="3" fill="none" opacity=".55" stroke-linecap="round"/>')
    return "".join(s)


def scene_fire(rng, w, h, pal, char=True, big=False):
    s = [f'<rect width="{w}" height="{h}" fill="url(#sky__PID__)"/>']
    fx, fy = w * .5, h * .78
    s.append(f'<ellipse cx="{fx:.0f}" cy="{fy:.0f}" rx="{w*.34:.0f}" ry="{h*.4:.0f}" fill="url(#glow__PID__)" opacity=".8"/>')
    # logs
    s.append(f'<rect x="{fx-w*.18:.0f}" y="{fy-4:.0f}" width="{w*.36:.0f}" height="{h*.045:.0f}" rx="{h*.02:.0f}" fill="{pal["ground"]}" transform="rotate(-4 {fx:.0f} {fy:.0f})"/>')
    s.append(f'<rect x="{fx-w*.17:.0f}" y="{fy+2:.0f}" width="{w*.34:.0f}" height="{h*.04:.0f}" rx="{h*.02:.0f}" fill="{pal["ground"]}" transform="rotate(5 {fx:.0f} {fy:.0f})"/>')
    # flames
    for i in range(6):
        fw = w * rng.uniform(.035, .075)
        fh = h * rng.uniform(.12, .3)
        ox = fx + rng.uniform(-w * .1, w * .1)
        s.append(f'<path d="M{ox:.0f},{fy:.0f} q{fw:.0f},-{fh*.5:.0f} 0,-{fh:.0f} q{-fw:.0f},{fh*.5:.0f} 0,{fh:.0f}" fill="{pal["glow"]}" opacity="{rng.uniform(.18,.5):.2f}" filter="url(#soft__PID__)"/>')
    # embers
    for _ in range(26):
        x = fx + rng.uniform(-w * .2, w * .2)
        y = fy - rng.uniform(0, h * .55)
        s.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rng.uniform(.8,2.2):.1f}" fill="{pal["accent"]}" opacity="{rng.uniform(.2,.85):.2f}"/>')
    # floor
    s.append(f'<rect y="{h*.9:.0f}" width="{w}" height="{h*.1:.0f}" fill="{pal["ground"]}"/>')
    return "".join(s)


def scene_ocean(rng, w, h, pal, char=True, big=False):
    s = [f'<rect width="{w}" height="{h}" fill="url(#sky__PID__)"/>']
    hz = h * .5
    sx, sy, sr = w * rng.uniform(.3, .7), hz - h * .1, min(w, h) * .08
    s.append(f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="{sr*4:.0f}" fill="url(#glow__PID__)" opacity=".55"/>')
    s.append(f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="{sr:.0f}" fill="{pal["glow"]}" opacity=".9"/>')
    s.append(f'<rect y="{hz:.0f}" width="{w}" height="{h*.5:.0f}" fill="{pal["sky"][1]}" opacity=".55"/>')
    for i in range(9):
        y = hz + h * (.02 + i * .05)
        amp = h * .01 * (1 + i * .3)
        pts = []
        for k in range(0, 11):
            x = k / 10 * w
            pts.append(f"{x:.0f},{y + math.sin(k * 1.6 + i) * amp:.0f}")
        s.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{pal["glow"]}" stroke-width="{rng.uniform(1,2.6):.1f}" opacity="{rng.uniform(.12,.35):.2f}"/>')
    # reflection
    for i in range(16):
        y = hz + h * rng.uniform(.01, .4)
        ww = w * rng.uniform(.04, .12)
        s.append(f'<rect x="{sx-ww/2:.0f}" y="{y:.0f}" width="{ww:.0f}" height="{max(1,h*.005):.1f}" fill="{pal["glow"]}" opacity="{rng.uniform(.1,.45):.2f}" rx="2"/>')
    return "".join(s)


def scene_library(rng, w, h, pal, char=True, big=False):
    s = [f'<rect width="{w}" height="{h}" fill="url(#sky__PID__)"/>']
    # shelves
    rows = 4
    cols = 9
    for r in range(rows):
        y = h * (.18 + r * .17)
        s.append(f'<rect x="{w*.04:.0f}" y="{y:.0f}" width="{w*.55:.0f}" height="{h*.02:.0f}" fill="{pal["ground"]}"/>')
        x = w * .05
        while x < w * .58:
            bw = rng.uniform(w * .018, w * .032)
            bh = h * rng.uniform(.07, .14)
            col = rng.choice([pal["accent"], pal["glow"], pal["sky"][1]])
            s.append(f'<rect x="{x:.0f}" y="{y-bh:.0f}" width="{bw:.0f}" height="{bh:.0f}" fill="{col}" opacity="{rng.uniform(.25,.7):.2f}" rx="1"/>')
            x += bw + rng.uniform(1, 4)
    # lamp
    lx, ly = w * .7, h * .42
    s.append(f'<circle cx="{lx:.0f}" cy="{ly:.0f}" r="{w*.22:.0f}" fill="url(#glow__PID__)" opacity=".7"/>')
    s.append(f'<path d="M{lx-30:.0f},{ly:.0f} L{lx-14:.0f},{ly-34:.0f} L{lx+14:.0f},{ly-34:.0f} L{lx+30:.0f},{ly:.0f} Z" fill="{pal["accent"]}" opacity=".9"/>')
    s.append(f'<line x1="{lx:.0f}" y1="{ly-34:.0f}" x2="{lx:.0f}" y2="{ly-60:.0f}" stroke="{pal["glow"]}" stroke-width="2" opacity=".6"/>')
    # floor + open book
    s.append(f'<rect y="{h*.88:.0f}" width="{w}" height="{h*.12:.0f}" fill="{pal["ground"]}"/>')
    bx, by = w * .68, h * .9
    s.append(f'<path d="M{bx-40:.0f},{by:.0f} q20,-14 40,-4 q20,-10 40,4 l0,10 q-20,-8 -40,2 q-20,-10 -40,-2 z" fill="{pal["glow"]}" opacity=".8"/>')
    return "".join(s)


def scene_snow(rng, w, h, pal, char=True, big=False):
    s = [f'<rect width="{w}" height="{h}" fill="url(#sky__PID__)"/>']
    s.append(f'<circle cx="{w*.72:.0f}" cy="{h*.22:.0f}" r="{min(w,h)*.16:.0f}" fill="url(#glow__PID__)" opacity=".45"/>')
    for _ in range(80):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        s.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rng.uniform(.8,2.6):.1f}" fill="#fff" opacity="{rng.uniform(.15,.75):.2f}"/>')
    # hills
    for i in range(2):
        y = h * (.72 + i * .1)
        s.append(f'<path d="M0,{h} L0,{y:.0f} Q{w*.25:.0f},{y-h*.12:.0f} {w*.5:.0f},{y-h*.02:.0f} T{w:.0f},{y-h*.06:.0f} L{w:.0f},{h} Z" fill="{pal["ground"]}" opacity="{.95-i*.15:.2f}"/>')
    # pines
    for i in range(6):
        x = rng.uniform(w * .02, w * .98)
        th = h * rng.uniform(.16, .3)
        top = h * .8 - th
        s.append(f'<polygon points="{x:.0f},{top:.0f} {x-th*.32:.0f},{h*.86:.0f} {x+th*.32:.0f},{h*.86:.0f}" fill="{pal["ground"]}"/>')
        s.append(f'<polygon points="{x:.0f},{top+th*.35:.0f} {x-th*.4:.0f},{h*.88:.0f} {x+th*.4:.0f},{h*.88:.0f}" fill="{pal["ground"]}"/>')
    return "".join(s)


def scene_city(rng, w, h, pal, char=True, big=False):
    s = [f'<rect width="{w}" height="{h}" fill="url(#sky__PID__)"/>']
    s.append(f'<ellipse cx="{w*.5:.0f}" cy="{h*.55:.0f}" rx="{w*.55:.0f}" ry="{h*.35:.0f}" fill="url(#glow__PID__)" opacity=".28"/>')
    x = 0
    while x < w:
        bw = rng.uniform(w * .05, w * .1)
        bh = h * rng.uniform(.25, .58)
        y = h * .86 - bh
        s.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="{bw:.0f}" height="{h-y:.0f}" fill="{pal["ground"]}" opacity=".95"/>')
        for r in range(int(bh / (h * .07))):
            for c in range(int(bw / (w * .022))):
                if rng.random() < .45:
                    s.append(f'<rect x="{x+4+c*w*.022:.0f}" y="{y+6+r*h*.07:.0f}" width="{w*.01:.0f}" height="{h*.018:.0f}" fill="{pal["glow"]}" opacity="{rng.uniform(.25,.85):.2f}"/>')
        x += bw + rng.uniform(2, 8)
    # rain
    for _ in range(70):
        x, y = rng.uniform(0, w), rng.uniform(0, h * .85)
        s.append(f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x-4:.0f}" y2="{y+14:.0f}" stroke="#fff" stroke-width="1" opacity="{rng.uniform(.05,.22):.2f}"/>')
    s.append(f'<rect y="{h*.86:.0f}" width="{w}" height="{h*.14:.0f}" fill="{pal["ground"]}"/>')
    s.append(f'<rect y="{h*.88:.0f}" width="{w}" height="{h*.01:.0f}" fill="{pal["accent"]}" opacity=".25"/>')
    return "".join(s)


def scene_aurora(rng, w, h, pal, char=True, big=False):
    s = [f'<rect width="{w}" height="{h}" fill="url(#sky__PID__)"/>']
    for _ in range(40):
        s.append(f'<circle cx="{rng.uniform(0,w):.0f}" cy="{rng.uniform(0,h*.7):.0f}" r="{rng.choice([.8,1.2,1.6]):.1f}" fill="#fff" opacity="{rng.uniform(.2,.8):.2f}"/>')
    for i in range(4):
        y = h * (.2 + i * .07)
        s.append(f'<path d="M0,{y:.0f} C{w*.25:.0f},{y-h*.12:.0f} {w*.45:.0f},{y+h*.1:.0f} {w:.0f},{y-h*.05:.0f}" fill="none" stroke="{pal["accent"] if i%2 else pal["glow"]}" stroke-width="{h*.05:.0f}" opacity=".18" filter="url(#blur__PID__)"/>')
    for i in range(3):
        y = h * (.7 + i * .06)
        s.append(f'<path d="M0,{y:.0f} L{w*.2:.0f},{y-h*.14:.0f} L{w*.42:.0f},{y-h*.02:.0f} L{w*.66:.0f},{y-h*.18:.0f} L{w:.0f},{y-h*.04:.0f} L{w:.0f},{h} L0,{h} Z" fill="{pal["ground"]}" opacity="{.9-i*.2:.2f}"/>')
    return "".join(s)


def scene_cloud(rng, w, h, pal, char=True, big=False):
    s = [f'<rect width="{w}" height="{h}" fill="url(#sky__PID__)"/>']
    s.append(f'<circle cx="{w*.76:.0f}" cy="{h*.26:.0f}" r="{min(w,h)*.13:.0f}" fill="{pal["glow"]}" opacity=".85"/>')
    for i in range(9):
        cx, cy = rng.uniform(0, w), h * rng.uniform(.35, .95)
        rx, ry = w * rng.uniform(.1, .3), h * rng.uniform(.05, .16)
        s.append(f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{rx:.0f}" ry="{ry:.0f}" fill="{pal["glow"]}" opacity="{rng.uniform(.05,.16):.2f}" filter="url(#soft__PID__)"/>')
    for i in range(3):
        y = h * (.78 + i * .07)
        s.append(f'<path d="M0,{h} L0,{y:.0f} Q{w*.3:.0f},{y-h*.1:.0f} {w*.6:.0f},{y-h*.02:.0f} T{w:.0f},{y-h*.07:.0f} L{w},{h} Z" fill="{pal["ground"]}" opacity="{.85-i*.15:.2f}"/>')
    return "".join(s)


def scene_garden(rng, w, h, pal, char=True, big=False):
    s = [f'<rect width="{w}" height="{h}" fill="url(#sky__PID__)"/>']
    s.append(f'<circle cx="{w*.24:.0f}" cy="{h*.22:.0f}" r="{min(w,h)*.14:.0f}" fill="url(#glow__PID__)" opacity=".55"/>')
    s.append(f'<circle cx="{w*.24:.0f}" cy="{h*.22:.0f}" r="{min(w,h)*.07:.0f}" fill="{pal["glow"]}" opacity=".9"/>')
    for i in range(3):
        y = h * (.55 + i * .12)
        s.append(f'<path d="M0,{h} L0,{y:.0f} Q{w*.3:.0f},{y-h*.12:.0f} {w*.55:.0f},{y-h*.03:.0f} T{w:.0f},{y-h*.09:.0f} L{w},{h} Z" fill="{pal["ground"]}" opacity="{.9-i*.18:.2f}"/>')
    for _ in range(40):
        x, y = rng.uniform(0, w), rng.uniform(h * .55, h * .95)
        r = rng.uniform(1.4, 3.4)
        s.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" fill="{pal["accent"]}" opacity="{rng.uniform(.25,.8):.2f}"/>')
    return "".join(s)


def scene_room(rng, w, h, pal, char=True, big=False):
    s = [f'<rect width="{w}" height="{h}" fill="url(#sky__PID__)"/>']
    # window with night view
    wx, wy, ww, wh = w * .55, h * .12, w * .34, h * .4
    s.append(f'<rect x="{wx:.0f}" y="{wy:.0f}" width="{ww:.0f}" height="{wh:.0f}" fill="{pal["sky"][0]}"/>')
    s.append(f'<circle cx="{wx+ww*.65:.0f}" cy="{wy+wh*.3:.0f}" r="{wh*.12:.0f}" fill="{pal["glow"]}" opacity=".95"/>')
    for _ in range(12):
        s.append(f'<circle cx="{wx+rng.uniform(0,ww):.0f}" cy="{wy+rng.uniform(0,wh*.7):.0f}" r="{rng.uniform(.6,1.4):.1f}" fill="#fff" opacity="{rng.uniform(.3,.9):.2f}"/>')
    s.append(f'<rect x="{wx:.0f}" y="{wy:.0f}" width="{ww:.0f}" height="{wh:.0f}" fill="none" stroke="{pal["ground"]}" stroke-width="{w*.012:.0f}"/>')
    s.append(f'<line x1="{wx+ww/2:.0f}" y1="{wy:.0f}" x2="{wx+ww/2:.0f}" y2="{wy+wh:.0f}" stroke="{pal["ground"]}" stroke-width="{w*.008:.0f}"/>')
    # bed / lamp warm glow
    s.append(f'<circle cx="{w*.24:.0f}" cy="{h*.52:.0f}" r="{w*.2:.0f}" fill="url(#glow__PID__)" opacity=".6"/>')
    s.append(f'<path d="M{w*.12:.0f},{h*.62:.0f} L{w*.18:.0f},{h*.44:.0f} L{w*.3:.0f},{h*.44:.0f} L{w*.36:.0f},{h*.62:.0f} Z" fill="{pal["accent"]}" opacity=".8"/>')
    # bed shape
    s.append(f'<path d="M0,{h*.88:.0f} L0,{h*.78:.0f} Q{w*.18:.0f},{h*.7:.0f} {w*.38:.0f},{h*.78:.0f} L{w*.38:.0f},{h*.88:.0f} Z" fill="{pal["ground"]}"/>')
    s.append(f'<rect y="{h*.9:.0f}" width="{w}" height="{h*.1:.0f}" fill="{pal["ground"]}"/>')
    return "".join(s)


def avatar_art(slug, pal_name):
    """Round-ready portrait: calm listener with headphones."""
    w = h = 240
    rng = random.Random(sum(map(ord, slug)) + 7)
    pal = PALETTES[pal_name]
    pid = 'av' + slug
    body = hdr(w, h, pid)
    body += f'<rect width="{w}" height="{h}" fill="url(#sky{pid})"/>'
    # soft glow + concentric sound rings
    body += f'<circle cx="120" cy="96" r="96" fill="url(#glow{pid})" opacity=".55"/>'
    for i in range(3):
        rr = 74 + i * 20
        body += f'<circle cx="120" cy="120" r="{rr}" fill="none" stroke="{pal["accent"]}" stroke-opacity="{.16 - i*.04:.2f}" stroke-width="1.6"/>'
    # stars
    for _ in range(16):
        body += f'<circle cx="{rng.uniform(8,232):.0f}" cy="{rng.uniform(8,120):.0f}" r="{rng.choice([.7,1,1.4]):.1f}" fill="#fff" opacity="{rng.uniform(.25,.8):.2f}"/>'
    # shoulders
    body += (f'<path d="M18,240 Q40,158 120,152 Q200,158 222,240 Z" fill="{pal["ground"]}"/>')
    body += (f'<path d="M18,240 Q40,158 120,152" fill="none" stroke="{pal["glow"]}" stroke-opacity=".35" stroke-width="3"/>')
    # neck
    body += f'<rect x="104" y="132" width="32" height="30" rx="12" fill="{pal["ground"]}"/>'
    # hair back
    body += f'<path d="M76,104 Q76,52 120,50 Q164,52 164,104 L164,132 Q150,120 148,100 Q140,112 120,112 Q100,112 92,100 Q90,120 76,132 Z" fill="{pal["ground"]}"/>'
    # head
    body += f'<ellipse cx="120" cy="100" rx="41" ry="45" fill="{pal["ground"]}"/>'
    # hair fringe
    body += f'<path d="M79,98 Q82,54 120,52 Q158,54 161,98 Q150,76 128,74 Q106,72 79,98 Z" fill="{pal["ground"]}" opacity=".95"/>'
    # headphones
    body += f'<path d="M74,98 A46,50 0 0 1 166,98" fill="none" stroke="{pal["accent"]}" stroke-width="9" stroke-linecap="round"/>'
    body += f'<rect x="64" y="94" width="18" height="36" rx="9" fill="{pal["accent"]}"/>'
    body += f'<rect x="158" y="94" width="18" height="36" rx="9" fill="{pal["accent"]}"/>'
    # rim light + cheek glow
    body += f'<path d="M159,100 Q161,132 140,144" fill="none" stroke="{pal["glow"]}" stroke-opacity=".5" stroke-width="3" stroke-linecap="round"/>'
    body += f'<circle cx="120" cy="132" r="26" fill="{pal["glow"]}" opacity=".08" filter="url(#soft{pid})"/>'
    body += finish(w, h, pid)
    svg = body.replace("__SKY0__", pal["sky"][0]).replace("__SKY1__", pal["sky"][1]) \
               .replace("__GLOW__", pal["glow"]).replace("__GROUND__", pal["ground"]) \
               .replace("__PID__", pid)
    return svg


SCENES = dict(night=scene_night, forest=scene_forest, cafe=scene_cafe, fire=scene_fire,
              ocean=scene_ocean, library=scene_library, snow=scene_snow, city=scene_city,
              aurora=scene_aurora, cloud=scene_cloud, garden=scene_garden, room=scene_room)


def character(w, h, pal, rng, scale=1.0, cx=None, cy=None, phones=True):
    """A calm, fully-clothed listener silhouette with headphones (back view)."""
    cx = w * .5 if cx is None else cx
    cy = h * 1.02 if cy is None else cy
    r = min(w, h) * .13 * scale
    body_w = r * 3.4
    body_h = h * .42 * scale
    g = [f'<g opacity=".92">']
    # shoulders / body
    g.append(f'<path d="M{cx-body_w/2:.0f},{cy:.0f} Q{cx-body_w*.42:.0f},{cy-body_h*.72:.0f} {cx:.0f},{cy-body_h*.8:.0f} '
             f'Q{cx+body_w*.42:.0f},{cy-body_h*.72:.0f} {cx+body_w/2:.0f},{cy:.0f} Z" fill="{pal["ground"]}"/>')
    # head
    g.append(f'<ellipse cx="{cx:.0f}" cy="{cy-body_h*.95:.0f}" rx="{r:.0f}" ry="{r*1.08:.0f}" fill="{pal["ground"]}"/>')
    # hair mass
    g.append(f'<path d="M{cx-r:.0f},{cy-body_h*.98:.0f} q{r*.1:.0f},{-r*1.4:.0f} {r:.0f},{-r*1.45:.0f} q{r*.9:.0f},{r*.05:.0f} {r:.0f},{r*1.45:.0f} q{-r*.55:.0f},{r*.35:.0f} {-r:.0f},{r*.1:.0f} q{-r*.45:.0f},{r*.25:.0f} {-r:.0f},{-r*.1:.0f} Z" fill="{pal["ground"]}"/>')
    if phones:
        # headphone band + cups
        hy = cy - body_h * .98
        g.append(f'<path d="M{cx-r*1.05:.0f},{hy:.0f} a{r*1.05:.0f},{r*1.15:.0f} 0 0 1 {r*2.1:.0f},0" fill="none" stroke="{pal["accent"]}" stroke-width="{r*.17:.0f}" opacity=".95" stroke-linecap="round"/>')
        for sx in (-1, 1):
            g.append(f'<rect x="{cx+sx*r*1.02-r*.17:.0f}" y="{hy-r*.35:.0f}" width="{r*.34:.0f}" height="{r*.8:.0f}" rx="{r*.16:.0f}" fill="{pal["accent"]}" opacity=".95"/>')
    # rim light
    g.append(f'<path d="M{cx-body_w/2:.0f},{cy:.0f} Q{cx+body_w*.42:.0f},{cy-body_h*.72:.0f} {cx:.0f},{cy-body_h*.8:.0f}" fill="none" stroke="{pal["glow"]}" stroke-width="{max(2,r*.1):.0f}" opacity=".55" stroke-linecap="round"/>')
    g.append(f'<ellipse cx="{cx:.0f}" cy="{cy-body_h*.95-r*1.1:.0f}" rx="{r*1.05:.0f}" ry="{r*.4:.0f}" fill="{pal["glow"]}" opacity=".18" filter="url(#soft__PID__)"/>')
    g.append('</g>')
    return "".join(g)


def build(slug, kind, pal_name, w, h, char=True, seed=0, cx=None, scale=1.0):
    rng = random.Random(seed or sum(map(ord, slug)))
    pal = PALETTES[pal_name]
    pid = slug.replace("-", "")
    body = hdr(w, h, pid)
    body += f'<rect width="{w}" height="{h}" fill="url(#sky{pid})"/>'
    body += SCENES[kind](rng, w, h, pal, char, h > w)
    if char:
        body += character(w, h, pal, rng, scale=scale, cx=cx)
    body += finish(w, h, pid)
    svg = body.replace("__SKY0__", pal["sky"][0]).replace("__SKY1__", pal["sky"][1]) \
               .replace("__GLOW__", pal["glow"]).replace("__GROUND__", pal["ground"]) \
               .replace("__PID__", pid)
    return svg


# ---- assets manifest -------------------------------------------------------
COVERS = [
    ("rainy-bookshop", "cafe", "indigo"),
    ("star-gardener", "garden", "violet"),
    ("dawn-radio", "room", "plum"),
    ("campfire-stories", "fire", "amber"),
    ("moonlit-library", "library", "violet"),
    ("umbrella-promise", "city", "blue"),
    ("room-by-the-sea", "ocean", "teal"),
    ("missing-letter", "city", "slate"),
    ("cat-afternoon", "room", "peach"),
    ("winter-snowman", "snow", "blue"),
    ("clockmaker", "library", "amber"),
    ("first-snow", "snow", "plum"),
    ("midnight-store", "city", "teal"),
    ("sleepless-night", "night", "indigo"),
    ("foggy-harbor", "night", "slate"),
    ("cloud-post-office", "cloud", "peach"),
    ("bookmark-letter", "library", "rose"),
    ("forest-recorder", "forest", "sage"),
    ("old-camera", "city", "amber"),
    ("grandma-recipe", "garden", "sage"),
    ("galaxy-train", "aurora", "indigo"),
    ("after-spring-rain", "garden", "rose"),
    ("city-dawn-walk", "city", "blue"),
    ("herb-witch", "forest", "mint"),
]

SHORTS = [
    ("s01", "rain-window", "cafe", "indigo"),
    ("s02", "night-drive", "city", "violet"),
    ("s03", "campfire-crackle", "fire", "amber"),
    ("s04", "forest-birds", "forest", "sage"),
    ("s05", "ocean-wave", "ocean", "teal"),
    ("s06", "page-turn", "library", "amber"),
    ("s07", "snowfall", "snow", "blue"),
    ("s08", "aurora-train", "aurora", "violet"),
    ("s09", "cafe-morning", "cafe", "peach"),
    ("s10", "starry-night", "night", "indigo"),
    ("s11", "garden-breeze", "garden", "mint"),
    ("s12", "warm-room", "room", "rose"),
]

CREATORS = [
    ("dalbit", "달빛서점", "rose"),
    ("byeolbam", "별밤낭독", "violet"),
    ("saebyeok", "새벽라디오", "plum"),
    ("supstory", "숲속이야기꾼", "sage"),
    ("doseogwan", "도서관지기", "amber"),
    ("usan", "우산수집가", "blue"),
    ("pado", "파도소리", "teal"),
    ("angae", "안개탐정", "slate"),
    ("goyangi", "고양이집사", "peach"),
    ("nunsaram", "눈사람공방", "blue"),
    ("siyegong", "시간의시계공", "amber"),
    ("cheotnun", "첫눈", "plum"),
]

BANNERS = [
    ("hero1", "aurora", "violet"),
    ("hero2", "night", "rose"),
    ("hero3", "forest", "teal"),
    ("sub1", "cafe", "amber"),
    ("sub2", "ocean", "blue"),
    ("sub3", "garden", "rose"),
]


def main():
    for d in ("covers", "shorts", "avatars", "banners"):
        os.makedirs(os.path.join(OUT, d), exist_ok=True)
    manifest = {"covers": [], "shorts": [], "avatars": [], "banners": []}
    for slug, kind, pal in COVERS:
        svg = build(slug, kind, pal, 640, 360, char=True, cx=640 * .68, scale=.95)
        open(os.path.join(OUT, "covers", slug + ".svg"), "w").write(svg)
        manifest["covers"].append(slug)
    for sid, _name, kind, pal in SHORTS:
        svg = build(sid, kind, pal, 360, 640, char=True, cx=180, scale=1.5)
        open(os.path.join(OUT, "shorts", sid + ".svg"), "w").write(svg)
        manifest["shorts"].append(sid)
    for slug, name, pal in CREATORS:
        svg = avatar_art(slug, pal)
        open(os.path.join(OUT, "avatars", slug + ".svg"), "w").write(svg)
        manifest["avatars"].append(slug)
    for slug, kind, pal in BANNERS:
        w, h = (1200, 600) if slug.startswith("hero") else (600, 290)
        svg = build(slug, kind, pal, w, h, char=True, cx=w * .78, scale=1.0)
        open(os.path.join(OUT, "banners", slug + ".svg"), "w").write(svg)
        manifest["banners"].append(slug)
    print("generated", {k: len(v) for k, v in manifest.items()})


if __name__ == "__main__":
    main()
