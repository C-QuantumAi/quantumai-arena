#!/usr/bin/env python3
"""
QuantumAI Arena — motifforge
Generates the screenpack art (system.sff) and three stages in the Vault's
visual language (deep navy, one electric-blue accent, hairline borders).
Everything is drawn procedurally so the repo carries no third-party art.

  python3 tools/motifforge.py data/arena stages/
"""
import os, sys, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
from charforge import write_sffv2

NAVY = (4, 7, 13, 255); PANEL = (12, 16, 24, 255); BLUE = (0, 198, 255, 255); BLUE2 = (0, 114, 255, 255)
GOLD = (255, 213, 79, 255); WHITE = (234, 244, 255, 255); MUTED = (120, 150, 190, 255); GREEN = (48, 209, 88, 255)


class LDraw:
    """ImageDraw that honours alpha: every primitive is drawn on its own layer and composited."""
    def __init__(self, img): self.img = img
    def _do(self, fn):
        layer = Image.new("RGBA", self.img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer); fn(d); self.img.alpha_composite(layer)
    def line(self, *a, **k): self._do(lambda d: d.line(*a, **k))
    def rectangle(self, *a, **k): self._do(lambda d: d.rectangle(*a, **k))
    def rounded_rectangle(self, *a, **k): self._do(lambda d: d.rounded_rectangle(*a, **k))
    def ellipse(self, *a, **k): self._do(lambda d: d.ellipse(*a, **k))
    def point(self, *a, **k): self._do(lambda d: d.point(*a, **k))
    def text(self, *a, **k): self._do(lambda d: d.text(*a, **k))
    def textlength(self, *a, **k): return ImageDraw.Draw(self.img).textlength(*a, **k)

FONT_DIR = os.path.join(os.path.dirname(__file__), "..", "font", "Open_Sans")
def font(size, weight="Bold"):
    try: return ImageFont.truetype(os.path.join(FONT_DIR, f"OpenSans-{weight}.ttf"), size)
    except Exception: return ImageFont.load_default()

def glow_bg(w, h, seed=1):
    img = Image.new("RGBA", (w, h), NAVY); d = LDraw(img)
    # radial glow at the top (the app's body gradient)
    g = Image.new("RGBA", (w, h), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    for i in range(18, 0, -1):
        a = int(10 * (18 - i) / 18) + 2
        gd.ellipse([w / 2 - i * w / 22, -h * 0.5 - i * 4, w / 2 + i * w / 22, h * 0.45 + i * 2], fill=(0, 114, 255, a))
    img.alpha_composite(g)
    # faint grid
    rnd = random.Random(seed)
    for x in range(0, w, 16): d.line([(x, 0), (x, h)], fill=(255, 255, 255, 6))
    for y in range(0, h, 16): d.line([(0, y), (w, y)], fill=(255, 255, 255, 6))
    for _ in range(40):
        x, y = rnd.randrange(w), rnd.randrange(h); d.point((x, y), fill=(0, 198, 255, rnd.randrange(40, 120)))
    return img

def hairline_box(d, box, fill=(255, 255, 255, 8), outline=(255, 255, 255, 22), r=6):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=1)

def logo(w=300, h=64):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = LDraw(img)
    f1 = font(30, "ExtraBold"); f2 = font(12, "SemiBold")
    d.text((0, 2), "QUANTUMAI", font=f1, fill=WHITE)
    tw = d.textlength("QUANTUMAI", font=f1)
    d.text((0, 40), "ARENA", font=font(20, "ExtraBold"), fill=BLUE)
    d.text((tw + 10, 46), "$QAI · CARDANO", font=f2, fill=MUTED)
    d.line([(0, 38), (tw, 38)], fill=(0, 198, 255, 120), width=1)
    return img

def chip(text, w=120, h=16, col=BLUE):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = LDraw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=8, fill=(255, 255, 255, 12), outline=(col[0], col[1], col[2], 90), width=1)
    f = font(8, "SemiBold"); tw = d.textlength(text, font=f)
    d.text(((w - tw) / 2, 2), text, font=f, fill=col)
    return img

def build_system(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    spr = []
    # 0,0 title background 320x240 ; 0,1 select bg ; 0,2 versus bg ; 0,3 option/generic bg
    for n, seed in ((0, 1), (1, 2), (2, 3), (3, 4)):
        spr.append((0, n, glow_bg(320, 240, seed), 0, 0))
    spr.append((1, 0, logo(), 0, 0))                        # logo
    spr.append((2, 0, chip("LOCAL · NOTHING LEAVES THIS DEVICE", 150, 14, GREEN), 0, 0))
    spr.append((2, 1, chip("FREE TO PLAY", 70, 14, GOLD), 0, 0))
    # 10,0 select cell bg 27x27 ; 10,1 cursor p1 ; 10,2 cursor p2 ; 10,3 random cell
    cell = Image.new("RGBA", (27, 27), (0, 0, 0, 0)); LDraw(cell).rounded_rectangle([0, 0, 26, 26], radius=4, fill=(255, 255, 255, 10), outline=(255, 255, 255, 30))
    spr.append((10, 0, cell, 0, 0))
    for n, col in ((1, BLUE), (2, GOLD)):
        c = Image.new("RGBA", (29, 29), (0, 0, 0, 0)); ImageDraw.Draw(c).rounded_rectangle([0, 0, 28, 28], radius=5, outline=col, width=2)
        spr.append((10, n, c, 1, 1))
    rnd = Image.new("RGBA", (27, 27), (0, 0, 0, 0)); rd = LDraw(rnd); rd.rounded_rectangle([0, 0, 26, 26], radius=4, fill=(0, 198, 255, 30)); rd.text((9, 5), "?", font=font(14, "Bold"), fill=WHITE)
    spr.append((10, 3, rnd, 0, 0))
    # 10,4 slot badge: this cell holds several fighters (Throw button cycles them)
    badge = Image.new("RGBA", (10, 10), (0, 0, 0, 0)); bd = ImageDraw.Draw(badge)
    bd.rounded_rectangle([0, 0, 9, 9], radius=2, fill=(255, 213, 79, 235)); bd.line([(5, 2), (5, 7)], fill=(4, 7, 13, 255), width=2); bd.line([(2, 5), (7, 5)], fill=(4, 7, 13, 255), width=2)
    spr.append((10, 4, badge, 0, 0))
    # 20,0 versus "VS" ; 20,1 p1 name plate ; 20,2 p2 name plate
    vs = Image.new("RGBA", (64, 40), (0, 0, 0, 0)); ImageDraw.Draw(vs).text((6, -2), "VS", font=font(30, "ExtraBold"), fill=BLUE)
    spr.append((20, 0, vs, 32, 20))
    plate = Image.new("RGBA", (120, 18), (0, 0, 0, 0)); LDraw(plate).rounded_rectangle([0, 0, 119, 17], radius=4, fill=(0, 0, 0, 120), outline=(255, 255, 255, 40))
    spr.append((20, 1, plate, 0, 0)); spr.append((20, 2, plate.copy(), 0, 0))
    # 30,0 menu panel 150x90
    panel = Image.new("RGBA", (150, 96), (0, 0, 0, 0)); hairline_box(LDraw(panel), [0, 0, 149, 95], fill=(12, 16, 24, 200), r=10)
    spr.append((30, 0, panel, 75, 0))
    # 40,0 portrait frame 120x140 (big portrait border)
    pf = Image.new("RGBA", (124, 144), (0, 0, 0, 0)); hairline_box(LDraw(pf), [0, 0, 123, 143], fill=(255, 255, 255, 6), outline=(0, 198, 255, 70), r=8)
    spr.append((40, 0, pf, 2, 2))
    # 100,0 icon for the window / 100,1 AXIS badge
    icon = Image.new("RGBA", (32, 32), (0, 0, 0, 0)); ImageDraw.Draw(icon).rounded_rectangle([0, 0, 31, 31], radius=8, fill=BLUE2); ImageDraw.Draw(icon).text((5, 2), "Q", font=font(22, "ExtraBold"), fill=WHITE)
    spr.append((100, 0, icon, 0, 0))
    # the "volcanic ruins" interface (uiforge, 4x art shown at scale .25) replaces
    # the matching sprites above; the hexagon menu buttons go to menu.sff
    import uiforge
    new = uiforge.sprites()
    keys = {(g, n) for g, n, *_ in new}
    spr = [x for x in spr if (x[0], x[1]) not in keys] + new
    # the metal and neon interface (neonforge, 4.5 pixels per unit) replaces those in turn: logo, cells, cursors, Versus screen
    import neonforge
    new = neonforge.system_sprites(); keys = {(g, n) for g, n, *_ in new}
    spr = [x for x in spr if (x[0], x[1]) not in keys] + new
    # HD painted menu backgrounds (art/menus-hd/): 0,0 main menu, 0,1 fighter select, 0,3 every other menu.
    # Kept at their own resolution; system.def shows them with scalestart = 240 / height, so they fill the screen to the bottom row.
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    for n, name in ((0, "title.jpg"), (1, "select.jpg"), (3, "menus.jpg")):
        pth = os.path.join(root, "art", "menus-hd", name)
        if os.path.exists(pth):
            spr = [x for x in spr if (x[0], x[1]) != (0, n)] + [(0, n, Image.open(pth).convert("RGBA"), 0, 0)]
    write_sffv2(os.path.join(out_dir, "menu.sff"), neonforge.menu_sprites())
    write_sffv2(os.path.join(out_dir, "system.sff"), spr)
    icon.resize((256, 256), Image.LANCZOS).save(os.path.join(out_dir, "icon.png"))
    return len(spr)

# ── Stages ───────────────────────────────────────────────────────────────
def stage_art(kind, w=640, h=240, seed=7):
    rnd = random.Random(seed)
    img = Image.new("RGBA", (w, h), NAVY); d = LDraw(img)
    if kind == "vault":          # inside the Vault: server racks, blue hairlines
        for i in range(0, w, 40):
            hairline_box(d, [i + 4, 60, i + 34, 200], fill=(255, 255, 255, 5), outline=(255, 255, 255, 18), r=3)
            for y in range(70, 200, 12):
                d.rectangle([i + 8, y, i + 30, y + 6], fill=(10, 14, 22, 255)); d.point((i + 11, y + 3), fill=(0, 198, 255, 255 if rnd.random() < 0.5 else 90)); d.point((i + 14, y + 3), fill=GREEN if rnd.random() < 0.3 else (48, 209, 88, 60))
        d.rectangle([0, 200, w, h], fill=(8, 11, 18, 255)); d.line([(0, 200), (w, 200)], fill=(0, 198, 255, 110))
        for x in range(0, w, 32): d.line([(x, 200), (x - 40, h)], fill=(255, 255, 255, 10))
    elif kind == "chain":        # on the ledger: blocks linked across the horizon
        for i in range(-2, 22):
            x = i * 36 + 10; y = 120 + 10 * math.sin(i * 0.9)
            hairline_box(d, [x, y, x + 26, y + 26], fill=(0, 114, 255, 40), outline=(0, 198, 255, 140), r=4)
            d.line([(x + 26, y + 13), (x + 36, y + 13)], fill=(0, 198, 255, 160), width=1)
            d.text((x + 5, y + 6), f"{(i * 7919) % 997:03d}", font=font(7, "SemiBold"), fill=(234, 244, 255, 150))
        d.rectangle([0, 190, w, h], fill=(6, 9, 15, 255)); d.line([(0, 190), (w, 190)], fill=(255, 213, 79, 120))
        for x in range(0, w, 24): d.line([(x, 190), (x, h)], fill=(255, 255, 255, 8))
    else:                         # rooftop at night over the city, gold skyline
        for i in range(0, w, rnd.randrange(14, 26)):
            bh = rnd.randrange(40, 150); d.rectangle([i, 190 - bh, i + rnd.randrange(10, 24), 190], fill=(10, 14, 24, 255), outline=(255, 255, 255, 14))
            for _ in range(rnd.randrange(3, 14)): d.point((i + rnd.randrange(2, 12), 190 - rnd.randrange(4, bh)), fill=(255, 213, 79, rnd.randrange(60, 200)))
        d.ellipse([w - 110, 20, w - 70, 60], fill=(234, 244, 255, 220))
        d.rectangle([0, 190, w, h], fill=(14, 16, 22, 255)); d.line([(0, 190), (w, 190)], fill=(255, 255, 255, 60))
        for x in range(0, w, 40): d.rectangle([x, 196, x + 20, 200], fill=(255, 255, 255, 12))
    # vignette
    v = Image.new("RGBA", (w, h), (0, 0, 0, 0)); vd = LDraw(v)
    for i in range(10): vd.rectangle([i * 3, i * 3, w - i * 3, h - i * 3], outline=(0, 0, 0, 12))
    img.alpha_composite(v)
    return img

STAGE_DEF = """; {title} — QuantumAI Arena stage (motifforge)
[Info]
name = "{title}"
displayname = "{title}"
versiondate = 11,17,2026
mugenversion = 1.1
author = "QuantumAI"

[Camera]
startx = 0
starty = 0
boundleft = -160
boundright = 160
boundhigh = -40
boundlow = 0
tension = 50
floortension = 0
verticalfollow = .2
overdrawhigh = 0
overdrawlow = 0
cuthigh = 35
cutlow = 0

[PlayerInfo]
p1startx = -70
p1starty = 0
p1facing = 1
p2startx = 70
p2starty = 0
p2facing = -1
leftbound = -1000
rightbound = 1000

[Scaling]
topz = 0
botz = 50
topscale = 1
botscale = 1.2

[Bound]
screenleft = 15
screenright = 15

[StageInfo]
zoffset = 200
zoffsetlink =
autoturn = 1
resetBG = 1
localcoord = 320, 240
xscale = 1
yscale = 1

[Shadow]
intensity = 96
color = 0,0,0
yscale = .3
fade.range = 0, 0

[Music]
bgmusic =
bgmvolume = 100

[BGdef]
spr = {id}.sff
debugbg = 0

[BG main]
type = normal
spriteno = 0, 0
start = 0, 0
delta = .8, .8
mask = 0
layerno = 0
"""

def build_stages(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for sid, title, kind, seed in (("vault", "The Vault", "vault", 11), ("ledger", "On the Ledger", "chain", 12), ("rooftop", "Rooftop, 3 AM", "roof", 13)):
        art = stage_art(kind, seed=seed)
        # headroom for the camera (boundhigh) so a high jump never shows the void
        tall = glow_bg(640, 300, seed); tall.paste(art, (0, 60)); tall.alpha_composite(art, (0, 60))
        write_sffv2(os.path.join(out_dir, sid + ".sff"), [(0, 0, tall, 320, 60)])
        open(os.path.join(out_dir, sid + ".def"), "w").write(STAGE_DEF.format(title=title, id=sid))
    return 3

if __name__ == "__main__":
    # stages are built by stageforge (layered + animated); build_stages() above is the old single-layer version
    import stageforge
    n = build_system(sys.argv[1]); s = stageforge.build(sys.argv[2]); print(f"system.sff: {n} sprites; stages: {s}")
