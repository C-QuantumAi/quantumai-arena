#!/usr/bin/env python3
"""
QuantumAI Arena — the Brawl Room stages (art and layouts), built by tools/brawlforge.py.

Twelve original arenas. Each is a stage background (parallax layers drawn here) plus
a layout the stage character builds at run time: platforms (static, drifting,
bobbing, orbiting, vanishing, linked scale lifts) and a hazard.

Coordinates are stage units (240 units = screen height): x = 0 is the middle,
y = 0 is the pit floor (below the screen); surfaces are negative (the main floor
is usually y = -96). Everything is drawn through tools/hdraw.py at 4.5 px per
unit (native 1080p).

Background canvases are CW x CH units with the axis at (AX, AY): a stage point
(x, y) is at canvas column x + AX and row y + ROW0 when the camera is at rest.
"""
import math, os, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageChops
sys.path.insert(0, os.path.dirname(__file__))
from hdraw import HD

CW, CH = 1280, 600          # background canvas, units
AX, AY = 640, 200           # canvas axis
ZOFF = 290
ROW0 = AY + ZOFF            # canvas row of stage y = 0

def R(y):                   # stage y -> canvas row
    return y + ROW0

def C(x):                   # stage x -> canvas column
    return x + AX

# ─────────────────────────────────────────────────────────────────────────
# drawing helpers (all in units)
# ─────────────────────────────────────────────────────────────────────────
def vgrad(stops, w=CW, h=CH):
    """vertical gradient, drawn at 1x and scaled up (smooth)"""
    img = Image.new("RGBA", (w, h)); d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / (h - 1)
        for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
            if p0 <= t <= p1:
                u = (t - p0) / max(1e-6, p1 - p0)
                col = tuple(int(c0[j] + (c1[j] - c0[j]) * u) for j in range(3)) + (255,)
                d.line([(0, y), (w, y)], fill=col)
                break
    return img.resize((HD.px(w), HD.px(h)), Image.BICUBIC)

def layer():
    return HD.new(CW, CH)

def stars(img, n, seed, y1=CH * .6, col=(234, 244, 255), big=0.04):
    d = HD.ldraw(img); rnd = random.Random(seed)
    for _ in range(n):
        x, y = rnd.uniform(0, CW), rnd.uniform(0, y1)
        a = rnd.randrange(60, 235)
        r = .55 if rnd.random() > big else 1.1
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (a,))

def soft(img, shapes, blur):
    """shapes: [(kind, box, fill)] drawn on a layer, blurred, composited"""
    g = layer(); d = HD.draw(g)
    for kind, box, fill in shapes:
        getattr(d, kind)(box, fill=fill)
    img.alpha_composite(g.filter(HD.blur(blur)))

def clouds(img, seed, y0, y1, n, col, a, blur=4, rx=(30, 90), ry=(10, 26), x0=-40, x1=CW + 40):
    g = layer(); d = HD.draw(g); rnd = random.Random(seed)
    for _ in range(n):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        w, h = rnd.uniform(*rx), rnd.uniform(*ry)
        d.ellipse([x - w, y - h, x + w, y + h], fill=col + (a,))
    img.alpha_composite(g.filter(HD.blur(blur)))

def ridge(img, seed, base, amp, col, step=40, freq=1 / 210, jag=30, top=None):
    d = HD.draw(img); rnd = random.Random(seed)
    pts = [(0, CH)]
    for x in range(0, CW + step, step):
        pts.append((x, base - amp * abs(math.sin(x * freq + seed)) - rnd.uniform(0, jag)))
    pts.append((CW, CH))
    d.polygon(pts, fill=col)
    return pts

def disc(img, cx, cy, r, col, halo=None, halo_r=2.2, halo_blur=24):
    if halo:
        soft(img, [("ellipse", [cx - r * halo_r, cy - r * halo_r, cx + r * halo_r, cy + r * halo_r], halo)], halo_blur)
    HD.draw(img).ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)

def blur(img, r):
    return img.filter(HD.blur(r))

# ─────────────────────────────────────────────────────────────────────────
# platform art: (img, axis_x_px, axis_y_px); axis = the walking surface, centre
# ─────────────────────────────────────────────────────────────────────────
PAD = 8   # units around the art

def _canvas(hw, below, above=10):
    w, h = 2 * hw + 2 * PAD, below + above + PAD
    img = HD.new(w, h)
    return img, w / 2, above          # centre x, surface row (units)

def _done(img, cx, top):
    return img, HD.px(cx), HD.px(top)

def underside(d, cx, top, hw, depth, col, shape="taper", seed=1, inset=0.0):
    rnd = random.Random(seed)
    if shape == "taper":
        pts = [(cx - hw, top)]
        for i in range(1, 12):
            t = i / 12
            pts.append((cx - hw + 2 * hw * t, top + depth * math.sin(math.pi * t) ** 0.8 * (0.72 + 0.28 * rnd.random())))
        pts.append((cx + hw, top))
    elif shape == "box":
        pts = [(cx - hw + inset, top), (cx + hw - inset, top), (cx + hw - inset, top + depth), (cx - hw + inset, top + depth)]
    elif shape == "spiky":
        pts = [(cx - hw, top)]
        n = int(hw / 9)
        for i in range(n + 1):
            x = cx - hw + 2 * hw * i / n
            k = math.sin(math.pi * i / n)
            pts.append((x, top + 8 + (depth * k * (0.5 + 0.5 * rnd.random())) * (1 if i % 2 else 0.35)))
        pts.append((cx + hw, top))
    elif shape == "invert":     # inverted step pyramid
        pts = [(cx - hw, top), (cx + hw, top), (cx + hw * .82, top + depth * .25), (cx + hw * .5, top + depth * .55),
               (cx + hw * .18, top + depth), (cx - hw * .18, top + depth), (cx - hw * .5, top + depth * .55), (cx - hw * .82, top + depth * .25)]
    d.polygon(pts, fill=col)
    return pts

def plat_tech(hw, depth=12, island=False, seed=1):
    below = (70 if island else depth) + 26
    img, cx, top = _canvas(hw, below)
    d = HD.draw(img); rnd = random.Random(seed)
    if island:
        underside(d, cx, top, hw, 70, (56, 40, 62, 255), "taper", seed=hw)
        for i in range(14):
            y = top + (i + 1) * 70 / 16
            d.line([(cx - hw * (1 - i / 16), y), (cx + hw * (1 - i / 16), y)], fill=(70, 52, 78, 255), width=1)
        for i in range(5):
            x = cx + rnd.uniform(-.6, .6) * hw
            d.line([(x, top + 4), (x + rnd.uniform(-8, 8), top + 70 * rnd.uniform(.4, .8))], fill=(0, 210, 255, 200), width=1)
        d.rounded_rectangle([cx - hw, top - 2, cx + hw, top + 7], radius=2, fill=(40, 46, 62, 255))
        d.rectangle([cx - hw, top - 2, cx + hw, top], fill=(130, 150, 180, 255))
        x = cx - hw + 8
        while x < cx + hw - 4:
            d.rectangle([x, top + 2, x + 8, top + 4], fill=(0, 200, 255, 220)); x += 18
    else:
        g = HD.new(*(v / HD.S for v in img.size)); gd = HD.draw(g)
        gd.ellipse([cx - hw * .8, top + 6, cx + hw * .8, top + 18], fill=(0, 200, 255, 110))
        img.alpha_composite(g.filter(HD.blur(4)))
        d.rounded_rectangle([cx - hw, top - 2, cx + hw, top + 6], radius=3, fill=(44, 50, 70, 255), outline=(140, 160, 190, 255), width=1)
        d.line([(cx - hw + 3, top), (cx + hw - 3, top)], fill=(0, 220, 255, 255), width=1)
    return _done(img, cx, top)

def plat_stone(hw, depth=10, mass=0, windows=False, seed=2, tone=(120, 124, 136), glow=(255, 190, 90)):
    """stone ledge; mass > 0 adds a fortress block below (windows, turrets)"""
    below = max(depth, mass) + 20
    img, cx, top = _canvas(hw + 6, below)
    d = HD.draw(img); rnd = random.Random(seed)
    dark = tuple(int(c * .45) for c in tone) + (255,)
    mid = tuple(int(c * .7) for c in tone) + (255,)
    if mass:
        underside(d, cx, top, hw - 6, mass, dark, "box", inset=0)
        for t in (-1, 1):   # corner turrets
            tx = cx + t * (hw - 10)
            d.rectangle([tx - 12, top, tx + 12, top + mass + 10], fill=mid)
            d.polygon([(tx - 13, top + mass + 10), (tx + 13, top + mass + 10), (tx, top + mass + 34)], fill=dark)
        for row in range(int(mass / 26)):   # block joints + windows
            y = top + 14 + row * 26
            d.line([(cx - hw + 6, y), (cx + hw - 6, y)], fill=tuple(int(c * .35) for c in tone) + (255,), width=1)
            if windows:
                for k in range(-int(hw / 40), int(hw / 40) + 1):
                    if rnd.random() < .75:
                        wx = cx + k * 36 + rnd.uniform(-4, 4)
                        d.rounded_rectangle([wx - 4, y + 5, wx + 4, y + 17], radius=3, fill=glow + (230,))
        g = HD.new(*(v / HD.S for v in img.size)); gd = HD.draw(g)
        if windows:
            for row in range(int(mass / 26)):
                y = top + 14 + row * 26
                gd.rectangle([cx - hw, y + 4, cx + hw, y + 18], fill=glow + (40,))
        img.alpha_composite(g.filter(HD.blur(6)))
    else:
        underside(d, cx, top, hw, depth + 6, dark, "taper", seed=seed)
    d.rectangle([cx - hw, top - 1, cx + hw, top + depth * .6], fill=mid)
    d.rectangle([cx - hw, top - 2, cx + hw, top], fill=tone + (255,))
    x = cx - hw + 3
    while x < cx + hw - 8:      # slab joints
        w = rnd.uniform(14, 26)
        d.line([(x + w, top), (x + w, top + depth * .6)], fill=dark, width=1); x += w
    return _done(img, cx, top)

def plat_tower(hw, height, seed=3):
    """a tower top whose body reaches down `height` units (behind the fighters)"""
    img, cx, top = _canvas(hw + 10, height + 10, above=56)
    d = HD.draw(img)
    d.rectangle([cx - hw * .78, top, cx + hw * .78, top + height], fill=(70, 78, 92, 255))
    for row in range(int(height / 16)):
        y = top + 8 + row * 16
        d.line([(cx - hw * .78, y), (cx + hw * .78, y)], fill=(46, 52, 64, 255), width=1)
    d.rounded_rectangle([cx - 5, top + 24, cx + 5, top + 44], radius=4, fill=(120, 230, 255, 220))
    d.polygon([(cx - hw - 4, top - 2), (cx + hw + 4, top - 2), (cx, top - 52)], fill=(40, 92, 110, 255))      # spire roof (behind)
    d.polygon([(cx - hw - 4, top - 2), (cx, top - 52), (cx - 4, top - 2)], fill=(60, 130, 150, 255))
    d.rectangle([cx - hw, top - 2, cx + hw, top + 5], fill=(130, 136, 150, 255))
    return _done(img, cx, top)

def plat_wood(hw, depth=8, deck=False, seed=4):
    below = (110 if deck else depth) + 16
    img, cx, top = _canvas(hw, below)
    d = HD.draw(img); rnd = random.Random(seed)
    if deck:
        for k in range(-2, 3):      # stilts and cross-braces
            x = cx + k * hw * .42
            d.rectangle([x - 4, top + 6, x + 4, top + 110], fill=(70, 42, 26, 255))
        for k in range(-2, 2):
            x1, x2 = cx + k * hw * .42, cx + (k + 1) * hw * .42
            d.line([(x1, top + 20), (x2, top + 70)], fill=(88, 54, 32, 255), width=3)
            d.line([(x2, top + 20), (x1, top + 70)], fill=(88, 54, 32, 255), width=3)
        for k in (-1, 1):   # hanging vines
            for j in range(4):
                x = cx + k * hw * rnd.uniform(.1, .9)
                d.line([(x, top + 8), (x + rnd.uniform(-6, 6), top + rnd.uniform(30, 80))], fill=(40, 110, 60, 220), width=1)
    d.rounded_rectangle([cx - hw, top - 2, cx + hw, top + 8], radius=2, fill=(150, 96, 52, 255))
    x = cx - hw
    while x < cx + hw:
        d.line([(x, top - 1), (x, top + 7)], fill=(96, 58, 30, 255), width=1); x += 11
    d.line([(cx - hw, top - 2), (cx + hw, top - 2)], fill=(214, 156, 96, 255), width=1)
    for k in (-1, 1):
        d.ellipse([cx + k * (hw - 4) - 4, top - 1, cx + k * (hw - 4) + 4, top + 7], fill=(110, 66, 36, 255))
    return _done(img, cx, top)

def plat_rock(hw, depth=26, seed=5, base=False):
    below = (60 if base else depth) + 16
    img, cx, top = _canvas(hw, below)
    d = HD.draw(img); rnd = random.Random(seed)
    underside(d, cx, top, hw, 60 if base else depth, (44, 30, 30, 255), "spiky", seed=seed)
    for _ in range(int(hw / 6)):
        x = cx + rnd.uniform(-hw * .8, hw * .8)
        d.line([(x, top + 3), (x + rnd.uniform(-6, 6), top + rnd.uniform(8, (60 if base else depth) * .7))], fill=(255, 110, 40, 200), width=1)
    d.polygon([(cx - hw, top + 4), (cx - hw + 6, top - 2), (cx + hw - 6, top - 2), (cx + hw, top + 4)], fill=(84, 62, 58, 255))
    d.line([(cx - hw + 6, top - 2), (cx + hw - 6, top - 2)], fill=(255, 150, 90, 200), width=1)
    return _done(img, cx, top)

def plat_paper(hw, island=False, seed=6):
    below = (70 if island else 12) + 14
    img, cx, top = _canvas(hw, below)
    d = HD.draw(img); rnd = random.Random(seed)
    sh = HD.new(*(v / HD.S for v in img.size)); sd = HD.draw(sh)
    if island:
        bands = [(236, 206, 160), (214, 176, 128), (190, 148, 104)]
        for i, col in enumerate(bands):   # layered cut-paper underside, with shadows
            k = 1 - i * .18
            pts = [(cx - hw * k, top + i * 18), (cx + hw * k, top + i * 18), (cx + hw * k * .8, top + i * 18 + 30), (cx - hw * k * .8, top + i * 18 + 30)]
            sd.polygon([(x + 3, y + 4) for x, y in pts], fill=(60, 40, 30, 90))
            d.polygon(pts, fill=col + (255,))
    else:
        sd.rounded_rectangle([cx - hw + 3, top + 2, cx + hw + 3, top + 12], radius=4, fill=(60, 40, 30, 90))
        d.rounded_rectangle([cx - hw, top - 1, cx + hw, top + 9], radius=4, fill=(244, 228, 196, 255), outline=(255, 255, 255, 255), width=1)
    out = HD.new(*(v / HD.S for v in img.size)); out.alpha_composite(sh.filter(HD.blur(2))); out.alpha_composite(img)
    d = HD.draw(out)
    # grass edge: scalloped cut paper
    pts = [(cx - hw, top + 4)]
    x = cx - hw
    while x < cx + hw:
        pts += [(x + 4, top - 3), (x + 8, top + 4)]; x += 8
    pts += [(cx + hw, top + 6), (cx - hw, top + 6)]
    d.polygon(pts, fill=(110, 196, 96, 255), outline=(255, 255, 255, 255))
    return _done(out, cx, top)

def plat_cloud(hw, seed=7, ghost=False):
    img, cx, top = _canvas(hw + 6, 18, above=12)
    d = HD.draw(img); rnd = random.Random(seed)
    sh = HD.new(*(v / HD.S for v in img.size)); sd = HD.draw(sh)
    n = max(6, int(hw / 7))
    for i in range(n + 1):   # puffs, overlapping
        x = cx - hw + 2 * hw * i / n
        r = 10 + 5 * math.sin(math.pi * i / n) + rnd.uniform(0, 3)
        sd.ellipse([x - r + 2, top - r * .6 + 4, x + r + 2, top + r * .6 + 4], fill=(120, 110, 150, 80))
        d.ellipse([x - r, top - r * .6, x + r, top + r * .6], fill=(255, 255, 255, 255), outline=(220, 214, 232, 255), width=1)
    out = HD.new(*(v / HD.S for v in img.size)); out.alpha_composite(sh.filter(HD.blur(2))); out.alpha_composite(img)
    return _done(out, cx, top)

def plat_grass(hw, island=False, seed=8):
    below = (80 if island else 14) + 16
    img, cx, top = _canvas(hw, below)
    d = HD.draw(img); rnd = random.Random(seed)
    if island:
        underside(d, cx, top, hw, 80, (96, 64, 44, 255), "taper", seed=seed)
        for i in range(8):     # roots
            x = cx + rnd.uniform(-.7, .7) * hw
            pts = [(x, top + 6)]
            for _ in range(5):
                x += rnd.uniform(-7, 7); pts.append((x, pts[-1][1] + rnd.uniform(8, 14)))
            d.line(pts, fill=(70, 46, 30, 255), width=2)
        for i in range(6):
            y = top + 10 + i * 11
            d.line([(cx - hw * (1 - i / 9), y), (cx + hw * (1 - i / 9), y)], fill=(80, 54, 38, 255), width=1)
    else:
        underside(d, cx, top, hw, 14, (96, 64, 44, 255), "taper", seed=seed)
    d.rounded_rectangle([cx - hw, top - 3, cx + hw, top + 6], radius=4, fill=(70, 170, 80, 255))
    for _ in range(int(hw * 1.2)):   # blades
        x = cx + rnd.uniform(-hw + 2, hw - 2)
        d.line([(x, top), (x + rnd.uniform(-1.5, 1.5), top - rnd.uniform(2, 5))], fill=(120, 214, 110, 255), width=1)
    return _done(img, cx, top)

def plat_hull(hw, main=False, seed=9):
    below = (60 if main else 10) + 20
    img, cx, top = _canvas(hw + 40 if main else hw, below)
    d = HD.draw(img)
    if main:
        # hull: long body, nose to the right, engines to the left
        body = [(cx - hw - 20, top), (cx + hw, top), (cx + hw + 36, top + 18), (cx + hw - 10, top + 40), (cx - hw + 10, top + 52), (cx - hw - 26, top + 40)]
        d.polygon(body, fill=(170, 178, 196, 255))
        d.polygon([(cx - hw - 20, top + 24), (cx + hw + 20, top + 22), (cx + hw - 10, top + 40), (cx - hw + 10, top + 52), (cx - hw - 26, top + 40)], fill=(110, 116, 136, 255))
        d.line([(cx - hw, top + 14), (cx + hw + 14, top + 14)], fill=(0, 198, 255, 255), width=2)
        for k in range(-5, 6):
            x = cx + k * hw / 6
            d.line([(x, top + 2), (x, top + 12)], fill=(130, 138, 156, 255), width=1)
        for k in range(10):
            x = cx - hw + 30 + k * hw / 5.5
            d.rounded_rectangle([x, top + 4, x + 7, top + 9], radius=2, fill=(120, 220, 255, 230))
        g = HD.new(*(v / HD.S for v in img.size)); gd = HD.draw(g)
        for j in (18, 36):   # engine glow at the tail
            gd.ellipse([cx - hw - 70, top + j - 8, cx - hw - 16, top + j + 8], fill=(80, 170, 255, 220))
        img.alpha_composite(g.filter(HD.blur(5)))
        for j in (18, 36):
            d.ellipse([cx - hw - 34, top + j - 6, cx - hw - 20, top + j + 6], fill=(220, 245, 255, 255))
        pass
    else:
        d.polygon([(cx - hw, top), (cx + hw, top), (cx + hw - 8, top + 8), (cx - hw + 8, top + 8)], fill=(150, 158, 178, 255))
        d.line([(cx - hw + 2, top), (cx + hw - 2, top)], fill=(0, 198, 255, 255), width=1)
    d.line([(cx - hw - (20 if main else 0), top), (cx + hw, top)], fill=(230, 236, 246, 255), width=1)
    return _done(img, cx, top)

def plat_roof(hw, height=0, seed=10, neon=(255, 60, 170)):
    below = (height or 10) + 16
    img, cx, top = _canvas(hw + 4, below)
    d = HD.draw(img); rnd = random.Random(seed)
    if height:
        d.rectangle([cx - hw, top, cx + hw, top + height], fill=(28, 26, 44, 255))
        for row in range(int(height / 14)):
            for k in range(int(2 * hw / 12)):
                if rnd.random() < .55:
                    x, y = cx - hw + 5 + k * 12, top + 12 + row * 14
                    d.rectangle([x, y, x + 6, y + 7], fill=rnd.choice([(255, 214, 120), (120, 220, 255), (255, 140, 200)]) + (rnd.randrange(120, 230),))
        d.rectangle([cx + hw * .3, top - 16, cx + hw * .7, top], fill=(36, 34, 54, 255))     # hatch housing
        d.rectangle([cx + hw * .34, top - 12, cx + hw * .66, top - 4], fill=(255, 210, 60, 255))
    d.rectangle([cx - hw, top - 2, cx + hw, top + 5], fill=(60, 58, 80, 255))
    g = HD.new(*(v / HD.S for v in img.size)); HD.draw(g).rectangle([cx - hw, top - 3, cx + hw, top + 1], fill=neon + (255,))
    img.alpha_composite(g.filter(HD.blur(2.5)))
    d.line([(cx - hw, top - 1), (cx + hw, top - 1)], fill=(255, 220, 240, 255), width=1)
    return _done(img, cx, top)

BRICK = (54, 150, 160); BRICK_D = (30, 90, 100); BRICK_L = (140, 230, 230)

def plat_brick(hw, rows=1, seed=11, ground=False):
    below = (100 if ground else rows * 12) + 10
    img, cx, top = _canvas(hw, below)
    d = HD.draw(img)
    h = 100 if ground else rows * 12
    d.rectangle([cx - hw, top, cx + hw, top + h], fill=BRICK + (255,))
    for r in range(int(h / 12)):   # pixel bricks
        y = top + r * 12
        d.line([(cx - hw, y), (cx + hw, y)], fill=BRICK_D + (255,), width=1)
        off = 0 if r % 2 else 12
        x = cx - hw + off
        while x < cx + hw:
            d.line([(x, y), (x, y + 12)], fill=BRICK_D + (255,), width=1); x += 24
    d.rectangle([cx - hw, top - 2, cx + hw, top + 1], fill=BRICK_L + (255,))
    if ground:   # hex "ledger" studs
        for k in range(-int(hw / 40), int(hw / 40) + 1):
            x, y, r = cx + k * 40, top + 40, 6
            d.polygon([(x + r * math.cos(a), y + r * math.sin(a)) for a in [i * math.pi / 3 for i in range(6)]], fill=(255, 210, 80, 255))
    return _done(img, cx, top)

def plat_crystal(hw, island=False, seed=12):
    below = (70 if island else 22) + 16
    img, cx, top = _canvas(hw, below)
    d = HD.draw(img); rnd = random.Random(seed)
    underside(d, cx, top, hw, 70 if island else 22, (70, 40, 120, 235), "spiky", seed=seed)
    for _ in range(int(hw / 10)):
        x = cx + rnd.uniform(-hw * .8, hw * .8)
        d.polygon([(x, top + 4), (x + 5, top + rnd.uniform(14, (60 if island else 18))), (x - 5, top + 10)], fill=(160, 120, 255, 200))
    g = HD.new(*(v / HD.S for v in img.size)); HD.draw(g).rectangle([cx - hw, top - 2, cx + hw, top + 3], fill=(140, 220, 255, 255))
    img.alpha_composite(g.filter(HD.blur(3)))
    d.polygon([(cx - hw, top + 2), (cx - hw + 4, top - 2), (cx + hw - 4, top - 2), (cx + hw, top + 2)], fill=(200, 240, 255, 255))
    return _done(img, cx, top)

def plat_void(hw, seed=13):
    img, cx, top = _canvas(hw, 130)
    d = HD.draw(img)
    underside(d, cx, top, hw, 118, (16, 12, 30, 255), "invert")
    for k, col in ((0.25, (90, 60, 200)), (0.55, (60, 40, 150))):
        y = top + 118 * k
        d.line([(cx - hw * (1 - k * .6), y), (cx + hw * (1 - k * .6), y)], fill=col + (255,), width=1)
    g = HD.new(*(v / HD.S for v in img.size)); gd = HD.draw(g)
    gd.rectangle([cx - hw, top - 2, cx + hw, top + 3], fill=(150, 90, 255, 255))
    gd.ellipse([cx - 22, top + 70, cx + 22, top + 120], fill=(160, 100, 255, 200))
    img.alpha_composite(g.filter(HD.blur(4)))
    d.rectangle([cx - hw, top - 2, cx + hw, top + 4], fill=(36, 30, 56, 255))
    d.line([(cx - hw, top - 2), (cx + hw, top - 2)], fill=(220, 200, 255, 255), width=1)
    return _done(img, cx, top)

def ghost(img, a=.22):
    out = img.copy()
    out.putalpha(img.getchannel("A").point(lambda v: int(v * a)))
    return out

# ─────────────────────────────────────────────────────────────────────────
# hazard sprites: (img, ax_px, ay_px)
# ─────────────────────────────────────────────────────────────────────────
def spr_bumper(frame):
    img = HD.new(60, 60); d = HD.draw(img); c = 30
    g = HD.new(60, 60); HD.draw(g).ellipse([6, 6, 54, 54], fill=(255, 120, 200, 140 + 40 * (frame % 2)))
    img.alpha_composite(g.filter(HD.blur(5)))
    d.ellipse([12, 12, 48, 48], fill=(60, 20, 70, 255), outline=(255, 170, 230, 255), width=2)
    for k in range(6):
        a = k * math.pi / 3 + frame * .3
        d.line([(c + 8 * math.cos(a), c + 8 * math.sin(a)), (c + 16 * math.cos(a), c + 16 * math.sin(a))], fill=(255, 200, 240, 255), width=2)
    d.ellipse([c - 5, c - 5, c + 5, c + 5], fill=(255, 240, 250, 255))
    return img, HD.px(30), HD.px(30)

def spr_pod(frame):
    img = HD.new(56, 50); d = HD.draw(img); c = 28
    g = HD.new(56, 50); HD.draw(g).ellipse([6, 22, 50, 46], fill=(80, 255, 180, 120 + 50 * (frame % 2)))
    img.alpha_composite(g.filter(HD.blur(4)))
    d.rounded_rectangle([12, 8, 44, 36], radius=10, fill=(60, 70, 60, 255), outline=(170, 200, 150, 255), width=1)
    d.ellipse([16, 4, 40, 14], fill=(30, 36, 30, 255), outline=(120, 255, 190, 255), width=2)     # the mouth
    d.rectangle([12, 22, 44, 25], fill=(255, 190, 60, 255))
    return img, HD.px(28), HD.px(8)

def spr_cyclone(frame):
    img = HD.new(70, 130); d = HD.draw(img); rnd = random.Random(frame)
    for i in range(14):
        y = 125 - i * 9
        w = 10 + i * 2.2 + rnd.uniform(-2, 2)
        cx = 35 + 4 * math.sin(i * .7 + frame * .9)
        d.arc([cx - w, y - 5, cx + w, y + 5], (frame * 40 + i * 30) % 360, (frame * 40 + i * 30 + 260) % 360, fill=(200, 230, 240, 190), width=2)
    g = HD.new(70, 130); HD.draw(g).polygon([(26, 130), (44, 130), (66, 0), (4, 0)], fill=(160, 200, 220, 60))
    out = HD.new(70, 130); out.alpha_composite(g.filter(HD.blur(6))); out.alpha_composite(img)
    return out, HD.px(35), HD.px(128)

def spr_magma(frame, half=True):
    """the magma lake: 3000 units wide, drawn at half resolution (the AIR frame scales it 2x)"""
    W, H = 3000, 260
    if half:
        img = _half_magma(frame, W, H)
        return img, img.size[0] // 2, HD.px(6) // 2
    img = HD.new(W, H); d = HD.draw(img); rnd = random.Random(frame)
    d.rectangle([0, 6, W, H], fill=(190, 50, 16, 235))
    d.rectangle([0, 18, W, H], fill=(140, 30, 10, 245))
    pts = [(0, 8)]
    for x in range(0, W + 10, 10):
        pts.append((x, 6 + 3 * math.sin(x / 23 + frame * .8)))
    pts += [(W, 16), (0, 16)]
    d.polygon(pts, fill=(255, 150, 40, 255))
    for _ in range(26):
        x, y = rnd.uniform(0, W), rnd.uniform(24, 120)
        d.ellipse([x - 6, y - 2, x + 6, y + 2], fill=(255, 120, 30, 200))
    if frame >= 2:   # bubbling (about to rise)
        for _ in range(30):
            x = rnd.uniform(0, W); r = rnd.uniform(2, 5)
            d.ellipse([x - r, 4 - r, x + r, 4 + r], fill=(255, 220, 120, 255))
    return img, HD.px(W / 2), HD.px(6)

def _half_magma(frame, W, H):
    k = HD.S / 2
    img = Image.new("RGBA", (int(W * k), int(H * k)), (0, 0, 0, 0)); d = ImageDraw.Draw(img); rnd = random.Random(frame)
    d.rectangle([0, 6 * k, W * k, H * k], fill=(190, 50, 16, 235))
    d.rectangle([0, 18 * k, W * k, H * k], fill=(140, 30, 10, 245))
    pts = [(0, 8 * k)] + [(x * k, (6 + 3 * math.sin(x / 23 + frame * .8)) * k) for x in range(0, W + 10, 10)] + [(W * k, 16 * k), (0, 16 * k)]
    d.polygon(pts, fill=(255, 150, 40, 255))
    for _ in range(70):
        x, y = rnd.uniform(0, W), rnd.uniform(24, 120)
        d.ellipse([(x - 6) * k, (y - 2) * k, (x + 6) * k, (y + 2) * k], fill=(255, 120, 30, 200))
    if frame >= 2:
        for _ in range(80):
            x = rnd.uniform(0, W); r = rnd.uniform(2, 5)
            d.ellipse([(x - r) * k, (4 - r) * k, (x + r) * k, (4 + r) * k], fill=(255, 220, 120, 255))
    return img

def spr_gust(frame):
    W, H = 1100, 170
    img = HD.new(W, H); d = HD.draw(img); rnd = random.Random(20)
    for i in range(52):
        y = rnd.uniform(5, H - 5); x = (rnd.uniform(0, W) + frame * 40) % W; L = rnd.uniform(30, 80)
        d.line([(x, y), (x + L, y)], fill=(230, 255, 240, 120), width=1)
        if i % 3 == 0:
            d.ellipse([x + L - 3, y - 2, x + L + 3, y + 2], fill=(120, 230, 160, 200))   # leaves
    return img, HD.px(W / 2), HD.px(H / 2)

def spr_laser(kind, frame):
    if kind == "warn":
        img = HD.new(20, 420); d = HD.draw(img)
        a = 140 if frame % 2 == 0 else 60
        d.rectangle([9, 0, 11, 420], fill=(255, 60, 60, a))
        for y in range(0, 420, 30):
            d.polygon([(4, y), (16, y), (10, y + 10)], fill=(255, 90, 90, a))
        return img, HD.px(10), HD.px(420)
    img = HD.new(70, 420)
    g = HD.new(70, 420); HD.draw(g).rectangle([12, 0, 58, 420], fill=(255, 60, 90, 200))
    img.alpha_composite(g.filter(HD.blur(6)))
    d = HD.draw(img)
    w = 14 + 3 * (frame % 2)
    d.rectangle([35 - w, 0, 35 + w, 420], fill=(255, 120, 150, 230))
    d.rectangle([35 - w / 2.5, 0, 35 + w / 2.5, 420], fill=(255, 240, 245, 255))
    return img, HD.px(35), HD.px(420)

def spr_drone(frame):
    img = HD.new(44, 26); d = HD.draw(img)
    g = HD.new(44, 26); HD.draw(g).ellipse([0, 4, 22, 22], fill=(255, 80, 200, 150))
    img.alpha_composite(g.filter(HD.blur(3)))
    d.polygon([(8, 13), (30, 4), (42, 13), (30, 22)], fill=(40, 40, 60, 255), outline=(255, 120, 220, 255))
    d.ellipse([28, 9, 36, 17], fill=(255, 230, 120, 255))
    d.line([(14, 4 + frame % 2 * 2), (26, 2)], fill=(200, 200, 220, 255), width=1)
    return img, HD.px(22), HD.px(13)

def spr_flash(frame):
    r = 10 + frame * 7
    img = HD.new(2 * r + 10, 2 * r + 10); c = r + 5
    g = HD.new(2 * r + 10, 2 * r + 10); HD.draw(g).ellipse([c - r, c - r, c + r, c + r], fill=(255, 255, 220, max(0, 230 - frame * 45)))
    img.alpha_composite(g.filter(HD.blur(3)))
    return img, HD.px(c), HD.px(c)

# ─────────────────────────────────────────────────────────────────────────
# stage backgrounds: list of (img, delta(x, y), extra BG lines)
# ─────────────────────────────────────────────────────────────────────────
def bg_skyledger():
    sky = vgrad([(0, (8, 10, 28)), (.13, (8, 10, 28)), (.52, (40, 22, 70)), (.75, (150, 60, 90)), (.86, (255, 140, 80)), (1, (255, 190, 120))])
    stars(sky, 300, 3, CH * .6)
    disc(sky, 900, 230, 46, (255, 226, 190, 255), halo=(255, 200, 150, 40))
    isl = layer(); d = HD.draw(isl); rnd = random.Random(8)
    for (cx, cy, w) in ((150, 350, 90), (420, 315, 55), (1060, 355, 110), (820, 380, 60), (640, 330, 40)):
        d.polygon([(cx - w, cy), (cx + w, cy), (cx + w * .7, cy + w * .35), (cx + w * .2, cy + w * .8), (cx - w * .3, cy + w * .55), (cx - w * .8, cy + w * .3)], fill=(34, 22, 52, 255))
        d.line([(cx - w, cy), (cx + w, cy)], fill=(255, 150, 110, 200), width=2)
        for i in range(int(w / 12)):
            x = cx - w + 8 + i * 12 + rnd.randrange(4); hh = rnd.randrange(6, 22)
            d.rectangle([x, cy - hh, x + 5, cy], fill=(40, 28, 64, 255))
    cl = layer(); clouds(cl, 5, 180, 380, 44, (255, 200, 210), 70, blur=5)
    sea = layer(); clouds(sea, 12, 420, CH, 130, (255, 226, 205), 150, blur=4, rx=(30, 75), ry=(12, 30))
    return [(sky, (.05, .15), ""), (blur(isl, .4), (.2, .3), ""), (cl, (.35, .45), "velocity = -0.12, 0"), (sea, (.7, .8), "velocity = -0.25, 0")], (8, 10, 28)

def bg_bastion():
    sky = vgrad([(0, (40, 90, 170)), (.45, (110, 170, 230)), (.72, (214, 226, 240)), (1, (250, 236, 226))])
    disc(sky, 300, 170, 30, (255, 252, 230, 255), halo=(255, 240, 200, 90), halo_r=3)
    far = layer(); d = HD.draw(far); rnd = random.Random(21)
    for x, h, w in ((120, 150, 30), (330, 90, 22), (900, 170, 34), (1120, 110, 26), (720, 70, 18)):   # far spires on cloud banks
        base = 400
        d.rectangle([x - w / 2, base - h, x + w / 2, base], fill=(150, 170, 205, 255))
        d.polygon([(x - w * .7, base - h), (x + w * .7, base - h), (x, base - h - w * 1.6)], fill=(120, 140, 185, 255))
        for k in range(3):
            d.rectangle([x - 2, base - h + 14 + k * 22, x + 2, base - h + 22 + k * 22], fill=(255, 236, 170, 200))
    clouds(far, 22, 390, 430, 40, (240, 244, 252), 255, blur=3, rx=(40, 110), ry=(12, 22))
    mid = layer(); clouds(mid, 23, 160, 300, 18, (255, 255, 255), 150, blur=6, rx=(60, 140), ry=(14, 26))
    sea = layer(); clouds(sea, 24, 450, CH, 140, (255, 250, 246), 230, blur=3, rx=(30, 90), ry=(12, 34))
    clouds(sea, 25, 470, CH, 60, (230, 220, 240), 140, blur=6)
    return [(sky, (.05, .1), ""), (blur(far, .3), (.25, .35), ""), (mid, (.4, .5), "velocity = -0.15, 0"), (sea, (.75, .85), "velocity = -0.3, 0")], (40, 90, 170)

def _frond_tree(d, x, base, h, col, rnd):
    d.line([(x, base), (x + rnd.uniform(-10, 10), base - h)], fill=col, width=3)
    tx = x
    for k in range(7):
        a = -math.pi / 2 + (k - 3) * .45
        L = rnd.uniform(26, 40)
        pts = [(tx, base - h)]
        for j in range(1, 6):
            t = j / 5
            pts.append((tx + math.cos(a) * L * t, base - h + math.sin(a) * L * t + 14 * t * t))
        d.line(pts, fill=col, width=3)

def bg_canopy():
    sky = vgrad([(0, (36, 10, 44)), (.35, (130, 36, 60)), (.62, (236, 100, 50)), (.78, (255, 180, 80)), (1, (120, 50, 40))])
    disc(sky, 640, 420, 70, (255, 214, 120, 255), halo=(255, 160, 60, 90), halo_r=2.6, halo_blur=30)
    clouds(sky, 31, 200, 380, 24, (120, 40, 70), 120, blur=5, rx=(60, 160), ry=(6, 12))
    far = layer(); d = HD.draw(far); rnd = random.Random(32)
    ridge(far, 33, 470, 50, (60, 20, 40, 255), step=30, jag=20)
    for x in range(0, CW, 46):
        _frond_tree(d, x + rnd.uniform(-10, 10), 470, rnd.uniform(60, 110), (48, 16, 34, 255), rnd)
    mid = layer(); d = HD.draw(mid)
    ridge(mid, 34, 540, 30, (24, 8, 18, 255), step=24, jag=12)
    for x in range(0, CW, 70):
        _frond_tree(d, x + rnd.uniform(-14, 14), 540, rnd.uniform(110, 170), (20, 6, 14, 255), rnd)
    river = layer(); d = HD.draw(river)
    d.rectangle([0, 560, CW, CH], fill=(60, 30, 40, 255))
    for i in range(30):
        y = 562 + i * 1.3
        d.line([(0, y), (CW, y)], fill=(255, 170, 90, max(0, 90 - i * 3)), width=1)
    return [(sky, (.05, .1), ""), (far, (.3, .35), ""), (mid, (.55, .6), ""), (river, (.8, .85), "")], (36, 10, 44)

def bg_citadel():
    sky = vgrad([(0, (26, 34, 44)), (.4, (70, 88, 100)), (.7, (120, 136, 140)), (1, (60, 70, 76))])
    clouds(sky, 41, 60, 300, 40, (40, 48, 60), 160, blur=8, rx=(80, 200), ry=(16, 40))
    soft(sky, [("ellipse", [760, 120, 860, 200], (200, 230, 255, 70))], 18)   # lightning-lit cloud
    far = layer(); ridge(far, 42, 420, 110, (64, 76, 92, 255), step=36, freq=1 / 160)
    d = HD.draw(far)
    for x, h in ((280, 120), (980, 150)):   # distant keeps
        d.rectangle([x - 20, 420 - h, x + 20, 420], fill=(52, 62, 76, 255))
        d.polygon([(x - 26, 420 - h), (x + 26, 420 - h), (x, 420 - h - 48)], fill=(44, 92, 104, 255))
    mid = layer(); d = HD.draw(mid)
    d.rectangle([0, 470, CW, CH], fill=(44, 50, 60, 255))
    for x in range(0, CW, 22):
        d.rectangle([x, 460, x + 12, 470], fill=(44, 50, 60, 255))   # crenellations of the outer wall
    for x in range(60, CW, 230):
        d.rectangle([x - 16, 380, x + 16, 470], fill=(50, 56, 68, 255))
        d.polygon([(x - 22, 380), (x + 22, 380), (x, 330)], fill=(36, 80, 92, 255))
    fog = layer(); clouds(fog, 43, 470, CH, 40, (150, 166, 176), 110, blur=10, rx=(80, 200), ry=(14, 30))
    return [(sky, (.05, .1), ""), (blur(far, .5), (.25, .3), ""), (mid, (.55, .6), ""), (fog, (.8, .85), "velocity = -0.2, 0\ntrans = add")], (26, 34, 44)

def bg_magma():
    sky = vgrad([(0, (10, 4, 6)), (.5, (40, 10, 10)), (.85, (120, 30, 12)), (1, (200, 70, 20))])
    soft(sky, [("ellipse", [200, 480, 1080, 680], (255, 90, 20, 120))], 40)
    walls = layer(); d = HD.draw(walls); rnd = random.Random(51)
    for side in (0, 1):   # cavern walls
        pts = [(0 if side == 0 else CW, 0)]
        for y in range(0, CH + 20, 20):
            x = 120 + 60 * math.sin(y / 80 + side * 2) + rnd.uniform(-15, 15)
            pts.append((x if side == 0 else CW - x, y))
        pts.append((0 if side == 0 else CW, CH))
        d.polygon(pts, fill=(30, 14, 12, 255))
    for x in range(140, CW - 140, 38):   # stalactites
        L = rnd.uniform(30, 140)
        d.polygon([(x - 12, 0), (x + 12, 0), (x + rnd.uniform(-4, 4), L)], fill=(34, 16, 14, 255))
    for _ in range(40):
        x, y = rnd.uniform(0, CW), rnd.uniform(0, CH)
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 140, 40, rnd.randrange(80, 200)))
    rocks = layer(); d = HD.draw(rocks)
    for x, w, h in ((90, 140, 150), (1180, 160, 170), (380, 60, 50), (900, 70, 60)):
        d.polygon([(x - w, CH), (x - w * .4, CH - h), (x + w * .3, CH - h * .8), (x + w, CH)], fill=(24, 10, 10, 255))
    lake = layer(); soft(lake, [("rectangle", [0, R(-12), CW, CH], (255, 110, 30, 140))], 10)
    return [(sky, (.05, .1), ""), (walls, (.3, .35), ""), (rocks, (.65, .7), ""), (lake, (1, 1), "trans = add")], (10, 4, 6)

def bg_paper():
    sky = vgrad([(0, (255, 226, 190)), (.6, (255, 240, 214)), (1, (250, 230, 200))])
    tex = Image.effect_noise((CW, CH), 40).convert("L").point(lambda p: int(p * .08)).resize(sky.size)
    t = Image.new("RGBA", sky.size, (120, 90, 60, 255)); t.putalpha(tex); sky.alpha_composite(t)
    d = HD.draw(sky)
    cx, cy, r = 220, 170, 46   # cut-paper sun: disc, zig-zag ray ring
    ring = [(cx + (r + (18 if i % 2 else 6)) * math.cos(i * math.pi / 12), cy + (r + (18 if i % 2 else 6)) * math.sin(i * math.pi / 12)) for i in range(24)]
    d.polygon([(x + 4, y + 5) for x, y in ring], fill=(200, 120, 60, 120))
    d.polygon(ring, fill=(255, 190, 80, 255))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 150, 60, 255), outline=(255, 250, 240, 255), width=2)
    cl = layer(); d = HD.draw(cl); rnd = random.Random(61)
    for _ in range(9):
        x, y = rnd.uniform(0, CW), rnd.uniform(80, 300)
        for k in range(4):
            r = rnd.uniform(14, 24); ox = (k - 1.5) * 18
            d.ellipse([x + ox - r + 4, y - r * .8 + 5, x + ox + r + 4, y + r * .8 + 5], fill=(200, 160, 130, 110))
        for k in range(4):
            r = rnd.uniform(14, 24); ox = (k - 1.5) * 18
            d.ellipse([x + ox - r, y - r * .8, x + ox + r, y + r * .8], fill=(255, 255, 252, 255), outline=(240, 220, 200, 255), width=1)
    hills = layer(); d = HD.draw(hills)
    for i, (base, col) in enumerate(((420, (160, 210, 140)), (470, (110, 180, 120)), (530, (80, 150, 110)))):
        pts = [(0, CH)]
        for x in range(0, CW + 30, 30):
            pts.append((x, base - 40 * abs(math.sin(x / (140 + i * 40) + i))))
        pts.append((CW, CH))
        d.polygon([(x + 5, y + 6) for x, y in pts], fill=(90, 70, 50, 90))
        d.polygon(pts, fill=col + (255,), outline=(255, 255, 255, 255))
        for k in range(10):   # paper flowers
            x = rnd.uniform(0, CW); y = base - 40 * abs(math.sin(x / (140 + i * 40) + i)) + 10
            d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=rnd.choice([(255, 120, 120), (255, 220, 90), (150, 140, 255)]) + (255,))
    return [(sky, (.05, .1), ""), (cl, (.25, .3), "velocity = -0.08, 0"), (hills, (.5, .55), "")], (255, 226, 190)

def bg_grove():
    sky = vgrad([(0, (60, 140, 230)), (.55, (150, 210, 250)), (1, (230, 246, 255))])
    clouds(sky, 71, 120, 380, 22, (255, 255, 255), 200, blur=4, rx=(40, 110), ry=(12, 26))
    far = layer(); d = HD.draw(far)
    for cx, cy, w in ((180, 380, 80), (1080, 360, 100), (430, 420, 40), (860, 430, 46)):   # floating islets with waterfalls
        d.polygon([(cx - w, cy), (cx + w, cy), (cx + w * .5, cy + w * .5), (cx, cy + w * .8), (cx - w * .5, cy + w * .5)], fill=(110, 140, 120, 255))
        d.rectangle([cx - w, cy - 6, cx + w, cy + 2], fill=(110, 190, 110, 255))
        d.rectangle([cx + w * .3, cy, cx + w * .3 + 4, cy + 140], fill=(230, 245, 255, 180))
    tree = layer(); d = HD.draw(tree); rnd = random.Random(72)
    tx, base = 640, 430
    d.polygon([(tx - 40, base), (tx + 40, base), (tx + 22, base - 170), (tx - 22, base - 170)], fill=(96, 70, 52, 255))   # trunk
    for k in range(5):   # glowing runes
        y = base - 30 - k * 28
        d.line([(tx - 8, y), (tx + 4, y - 10), (tx + 10, y)], fill=(80, 240, 220, 255), width=2)
    g = layer(); gd = HD.draw(g)
    for _ in range(26):    # canopy
        x, y, r = tx + rnd.uniform(-170, 170), base - 200 + rnd.uniform(-70, 50), rnd.uniform(40, 70)
        gd.ellipse([x - r, y - r * .75, x + r, y + r * .75], fill=(60 + rnd.randrange(40), 150 + rnd.randrange(50), 80, 255))
    tree.alpha_composite(g.filter(HD.blur(.5)))
    d = HD.draw(tree)
    for _ in range(60):
        x, y = tx + rnd.uniform(-200, 200), base - 200 + rnd.uniform(-90, 60)
        d.polygon([(x, y - 4), (x + 2, y), (x, y + 4), (x - 2, y)], fill=(170, 255, 240, 230))
    sea = layer(); clouds(sea, 73, 470, CH, 120, (255, 255, 255), 220, blur=3, rx=(30, 80), ry=(10, 28))
    return [(sky, (.05, .1), ""), (blur(far, .4), (.2, .25), ""), (tree, (.45, .5), ""), (sea, (.75, .85), "velocity = -0.2, 0")], (60, 140, 230)

def bg_starhull():
    sky = vgrad([(0, (2, 2, 10)), (.5, (8, 6, 24)), (1, (16, 8, 30))])
    soft(sky, [("ellipse", [700, 60, 1260, 360], (120, 40, 160, 90)), ("ellipse", [80, 300, 520, 560], (30, 80, 160, 80))], 50)
    disc(sky, 1000, 430, 90, (60, 110, 170, 255), halo=(90, 160, 255, 50))
    d = HD.draw(sky)
    d.ellipse([1000 - 150, 430 - 20, 1000 + 150, 430 + 20], outline=(180, 200, 240, 160), width=3)
    st1 = layer(); stars(st1, 260, 81, CH)
    st2 = layer(); d = HD.draw(st2); rnd = random.Random(82)
    for _ in range(90):   # streaking near stars (the ship flies right)
        x, y = rnd.uniform(0, CW), rnd.uniform(0, CH); L = rnd.uniform(10, 30)
        d.line([(x, y), (x + L, y)], fill=(200, 220, 255, rnd.randrange(80, 200)), width=1)
    rocks = layer(); d = HD.draw(rocks)
    for _ in range(14):
        x, y, r = rnd.uniform(0, CW), rnd.uniform(60, CH - 40), rnd.uniform(5, 16)
        d.polygon([(x + r * math.cos(a) * rnd.uniform(.7, 1.2), y + r * math.sin(a) * rnd.uniform(.7, 1.2)) for a in [k * math.pi / 4 for k in range(8)]], fill=(60, 56, 70, 255))
    return [(sky, (.02, .05), ""), (st1, (.1, .15), "velocity = -1.2, 0"), (st2, (.3, .35), "velocity = -5, 0"), (rocks, (.5, .55), "velocity = -3, 0")], (2, 2, 10)

def bg_neon():
    sky = vgrad([(0, (14, 8, 30)), (.5, (50, 16, 70)), (.8, (150, 40, 110)), (1, (60, 20, 60))])
    stars(sky, 80, 91, CH * .4)
    far = layer(); d = HD.draw(far); rnd = random.Random(92)
    x = 0
    while x < CW:
        w, h = rnd.uniform(30, 70), rnd.uniform(100, 260)
        d.rectangle([x, 520 - h, x + w, CH], fill=(30, 18, 50, 255))
        for yy in range(int(520 - h + 8), CH, 10):
            for xx in range(int(x + 4), int(x + w - 4), 8):
                if rnd.random() < .28:
                    d.rectangle([xx, yy, xx + 3, yy + 4], fill=(255, 200, 140, rnd.randrange(80, 190)))
        x += w + rnd.uniform(4, 14)
    mid = layer(); d = HD.draw(mid)
    signs = (("QAI", (0, 220, 255)), ("SWAP", (255, 60, 170)), ("LEDGER", (255, 210, 60)), ("24/7", (120, 255, 160)), ("MINT", (190, 120, 255)))
    fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "font", "Open_Sans", "OpenSans-Bold.ttf")
    have_font = os.path.exists(fp)
    x = 20
    for i in range(9):
        w, h = rnd.uniform(70, 120), rnd.uniform(220, 330)
        d.rectangle([x, 560 - h, x + w, CH], fill=(22, 14, 36, 255))
        for yy in range(int(560 - h + 10), CH, 12):
            for xx in range(int(x + 5), int(x + w - 5), 10):
                if rnd.random() < .35:
                    d.rectangle([xx, yy, xx + 5, yy + 6], fill=rnd.choice([(255, 214, 120), (120, 220, 255)]) + (rnd.randrange(90, 210),))
        if have_font and i % 2 == 0:
            txt, col = signs[(i // 2) % len(signs)]
            g = layer(); gd = HD.draw(g); f = HD.font(fp, 14)
            gd.text((x + w / 2, 560 - h + 30), txt, font=f, fill=col + (255,), anchor="mm")
            mid.alpha_composite(g.filter(HD.blur(2.5))); mid.alpha_composite(g)
            d = HD.draw(mid)
        x += w + rnd.uniform(30, 70)
    haze = layer(); clouds(haze, 93, 500, CH, 30, (255, 80, 170), 60, blur=14, rx=(100, 240), ry=(20, 40))
    return [(sky, (.05, .1), ""), (blur(far, .3), (.25, .3), ""), (mid, (.5, .55), ""), (haze, (.8, .85), "trans = add")], (14, 8, 30)

def bg_block():
    stops = [(0, (40, 120, 160)), (1, (140, 220, 220))]
    sky = HD.new(CW, CH); d = HD.draw(sky)
    for i in range(12):   # banded pixel sky
        t = i / 11
        col = tuple(int(stops[0][1][j] + (stops[1][1][j] - stops[0][1][j]) * t) for j in range(3))
        d.rectangle([0, i * CH / 12, CW, (i + 1) * CH / 12 + 1], fill=col + (255,))
    cl = layer(); d = HD.draw(cl); rnd = random.Random(101)
    for _ in range(10):   # blocky clouds
        x, y = int(rnd.uniform(0, CW) / 8) * 8, int(rnd.uniform(100, 320) / 8) * 8
        for bx, by, bw in ((0, 8, 64), (8, 0, 24), (32, 0, 24), (16, -8, 16)):
            d.rectangle([x + bx, y + by, x + bx + bw, y + by + 8], fill=(255, 255, 255, 255))
        d.rectangle([x, y + 16, x + 64, y + 18], fill=(200, 230, 240, 255))
    hills = layer(); d = HD.draw(hills)
    for i, (base, col) in enumerate(((440, (40, 150, 110)), (500, (30, 110, 90)))):
        x = 0
        while x < CW:   # stepped pixel hills
            w = rnd.choice([48, 64, 80, 96]); h = rnd.choice([24, 40, 56, 72])
            for s in range(0, int(min(h, w / 2 - 8)), 8):
                d.rectangle([x + s, base - h + s, x + w - s, CH], fill=col + (255,))
            x += w
    towers = layer(); d = HD.draw(towers)
    for x in (120, 520, 980, 1180):
        d.rectangle([x, 380, x + 40, CH], fill=BRICK_D + (255,))
        for yy in range(380, CH, 12):
            d.line([(x, yy), (x + 40, yy)], fill=(20, 60, 70, 255), width=1)
        for k in range(3):
            d.rectangle([x + k * 16, 370, x + k * 16 + 8, 380], fill=BRICK_D + (255,))
    return [(sky, (.03, .05), ""), (cl, (.2, .25), "velocity = -0.1, 0"), (hills, (.4, .45), ""), (towers, (.6, .65), "")], (40, 120, 160)

def bg_crystal():
    sky = vgrad([(0, (6, 6, 20)), (.5, (20, 14, 50)), (1, (10, 20, 40))])
    soft(sky, [("ellipse", [400, 200, 900, 520], (90, 60, 200, 100))], 50)
    far = layer(); d = HD.draw(far); rnd = random.Random(111)
    def crystal(dr, x, base, h, w, col, tilt=0):
        dr.polygon([(x - w, base), (x - w * .8 + tilt, base - h * .8), (x + tilt, base - h), (x + w * .8 + tilt, base - h * .8), (x + w, base)], fill=col)
        dr.polygon([(x + tilt, base - h), (x + w * .8 + tilt, base - h * .8), (x + w, base), (x, base)], fill=tuple(min(255, int(c * 1.3)) for c in col[:3]) + (col[3],))
    for _ in range(24):
        crystal(d, rnd.uniform(0, CW), CH, rnd.uniform(80, 260), rnd.uniform(14, 34), (50, 40, 110, 255), rnd.uniform(-20, 20))
    for x in range(0, CW, 30):   # ceiling crystals
        crystal(d, x, 0, -rnd.uniform(20, 90), rnd.uniform(8, 16), (40, 30, 90, 255))
    mid = layer(); d = HD.draw(mid)
    for x, h in ((80, 330), (180, 220), (1100, 360), (1220, 240), (300, 140), (980, 160)):
        crystal(d, x, CH, h, h * .14, (90, 70, 190, 230), rnd.uniform(-30, 30))
    g = layer(); soft(g, [("ellipse", [40, 260, 300, 600], (150, 120, 255, 70)), ("ellipse", [980, 240, 1280, 600], (100, 200, 255, 60))], 30)
    mid.alpha_composite(g)
    motes = layer(); stars(motes, 90, 112, CH, col=(170, 220, 255))
    return [(sky, (.05, .1), ""), (blur(far, .4), (.25, .3), ""), (mid, (.55, .6), ""), (motes, (.8, .85), "velocity = 0, -0.15\ntile = 1, 1\ntrans = add")], (6, 6, 20)

def bg_void():
    sky = vgrad([(0, (2, 0, 8)), (.6, (10, 4, 26)), (1, (24, 8, 50))])
    stars(sky, 360, 121, CH)
    gal = layer(); d = HD.draw(gal); rnd = random.Random(122)
    cx, cy = 640, 250
    for arm in range(3):
        for i in range(260):
            t = i / 260
            a = arm * 2 * math.pi / 3 + t * 4.2
            r = 10 + t * 260
            x, y = cx + r * math.cos(a) + rnd.uniform(-8, 8), cy + r * .42 * math.sin(a) + rnd.uniform(-5, 5)
            col = (int(180 + 70 * (1 - t)), int(120 + 60 * (1 - t)), 255)
            d.ellipse([x - 1.2, y - 1.2, x + 1.2, y + 1.2], fill=col + (int(220 * (1 - t * .6)),))
    soft(gal, [("ellipse", [cx - 60, cy - 30, cx + 60, cy + 30], (255, 220, 255, 220))], 14)
    gal = blur(gal, .3)
    grid = layer(); d = HD.draw(grid)
    for i in range(14):   # perspective grid far below
        y = 500 + i * i * .9
        d.line([(0, y), (CW, y)], fill=(120, 60, 220, max(30, 140 - i * 8)), width=1)
    for k in range(-20, 21):
        d.line([(640 + k * 10, 500), (640 + k * 90, CH + 40)], fill=(120, 60, 220, 90), width=1)
    return [(sky, (.02, .05), ""), (gal, (.1, .15), ""), (grid, (.6, .7), "")], (2, 0, 8)

# ─────────────────────────────────────────────────────────────────────────
# the twelve stages
# ─────────────────────────────────────────────────────────────────────────
# platform: dict(art=callable -> (img, ax, ay), x, y, hw, depth, motion)
#   motion: None | ("osc", ax_amp, ay_amp, period_ticks, phase) | ("orbit", r, period, phase, cx, cy)
#           | ("vanish",) | ("lift", group, side)
# hazard: ("bumper", ...), ("pod", ...), ("cyclone", ...), ("magma", ...), ("wind",), ("laser",), ("drone",)
def P(art, x, y, hw, depth=12, motion=None, main=False):
    return dict(art=art, x=x, y=y, hw=hw, depth=depth, motion=motion, main=main)

STAGES = [
    dict(id="skyledger", name="Sky Ledger", folder="skyledger",
         blurb="A floating island above a sea of clouds. Two side pads and a drifting top pad.",
         hazard_text="No hazards.", bg=bg_skyledger,
         platforms=[P(lambda hw: plat_tech(hw, island=True), 0, -96, 165, 60, main=True),
                    P(lambda hw: plat_tech(hw), -130, -166, 58), P(lambda hw: plat_tech(hw), 130, -166, 58),
                    P(lambda hw: plat_tech(hw), 0, -236, 62, motion=("osc", 52, 0, 600, 0))],
         hazards=[], cam=110, starts=(-95, 95, -35, 35), items=130),
    dict(id="bastion", name="Bastion Spire", folder="bastion",
         blurb="The roof of a sky fortress above the clouds, with two balconies.",
         hazard_text="Hazard: a repulsor node drifts over the roof and blasts away anyone who touches it.", bg=bg_bastion,
         platforms=[P(lambda hw: plat_stone(hw, mass=120, windows=True), 0, -96, 170, 60, main=True),
                    P(lambda hw: plat_stone(hw, tone=(140, 146, 160)), -128, -162, 42), P(lambda hw: plat_stone(hw, tone=(140, 146, 160)), 128, -162, 42)],
         hazards=[("bumper", -196, 80, 480)], cam=110, starts=(-95, 95, -35, 35), items=140),
    dict(id="canopy", name="Canopy Rig", folder="canopy",
         blurb="A jungle research deck at sunset. Two platforms rise and sink.",
         hazard_text="Hazard: a launch pod patrols below the deck and fires falling fighters back up.", bg=bg_canopy,
         platforms=[P(lambda hw: plat_wood(hw, deck=True), 0, -96, 150, 50, main=True),
                    P(lambda hw: plat_wood(hw), -96, -166, 38, motion=("osc", 0, 22, 300, 0)),
                    P(lambda hw: plat_wood(hw), 96, -166, 38, motion=("osc", 0, 22, 300, math.pi))],
         hazards=[("pod", -18, 135, 480)], cam=105, starts=(-95, 95, -35, 35), items=130),
    dict(id="citadel", name="Storm Citadel", folder="citadel",
         blurb="Long ramparts and a central tower on a mountain fortress.",
         hazard_text="Hazard: a cyclone wanders the ramparts and carries fighters skyward.", bg=bg_citadel,
         platforms=[P(lambda hw: plat_stone(hw, mass=130, tone=(112, 120, 132)), 0, -96, 200, 60, main=True),
                    P(lambda hw: plat_tower(hw, 104), 0, -200, 44),
                    P(lambda hw: plat_stone(hw), -132, -152, 36), P(lambda hw: plat_stone(hw), 132, -152, 36)],
         hazards=[("cyclone", -96, 170, 840, 1320, 600)], cam=135, starts=(-110, 110, -55, 55), items=170),
    dict(id="magmacore", name="Magma Core", folder="magmacore",
         blurb="Rock islands in a volcanic cavern.",
         hazard_text="Hazard: the magma lake rises over the lower rocks every 25 seconds. Get up high.", bg=bg_magma,
         platforms=[P(lambda hw: plat_rock(hw, base=True), 0, -70, 150, 50, main=True),
                    P(lambda hw: plat_rock(hw), -112, -142, 44), P(lambda hw: plat_rock(hw), 112, -142, 44),
                    P(lambda hw: plat_rock(hw), 0, -208, 50)],
         hazards=[("magma", -8, -112, 1500)], cam=105, starts=(-95, 95, -35, 35), items=130),
    dict(id="paperisle", name="Paper Isle", folder="paperisle",
         blurb="A cut-paper island with three cloud platforms.",
         hazard_text="Hazard: clouds fade away after you stand on them, and come back later.", bg=bg_paper,
         platforms=[P(lambda hw: plat_paper(hw, island=True), 0, -96, 150, 50, main=True),
                    P(lambda hw: plat_cloud(hw, seed=1), -108, -164, 42, motion=("vanish",)),
                    P(lambda hw: plat_cloud(hw, seed=2), 108, -164, 42, motion=("vanish",)),
                    P(lambda hw: plat_cloud(hw, seed=3), 0, -228, 46, motion=("vanish",))],
         hazards=[], cam=105, starts=(-95, 95, -35, 35), items=130),
    dict(id="eldergrove", name="Elder Grove", folder="eldergrove",
         blurb="A grassy floating isle beneath an ancient data-tree. Three platforms.",
         hazard_text="Hazard: the tree exhales gusts that push everyone left or right.", bg=bg_grove,
         platforms=[P(lambda hw: plat_grass(hw, island=True), 0, -96, 160, 60, main=True),
                    P(lambda hw: plat_grass(hw), -96, -160, 40), P(lambda hw: plat_grass(hw), 96, -160, 40),
                    P(lambda hw: plat_grass(hw), 0, -224, 40)],
         hazards=[("wind", 1200, 840, 240, .9)], cam=110, starts=(-95, 95, -35, 35), items=140),
    dict(id="starhull", name="Starhull", folder="starhull",
         blurb="The hull of a cruiser racing through deep space, with a dorsal deck and two fins.",
         hazard_text="Hazard: an unseen gunship strafes the hull. Watch for the red marker, then the beam.", bg=bg_starhull,
         platforms=[P(lambda hw: plat_hull(hw, main=True), 0, -96, 210, 50, main=True),
                    P(lambda hw: plat_hull(hw), 0, -176, 46), P(lambda hw: plat_hull(hw), -150, -146, 34), P(lambda hw: plat_hull(hw), 150, -146, 34)],
         hazards=[("laser", 720, 420, 510, 570, 200)], cam=145, starts=(-110, 110, -55, 55), items=180),
    dict(id="neonexchange", name="Neon Exchange", folder="neonexchange",
         blurb="Two skyscraper roofs over a neon city, and a lift between them. Mind the gap.",
         hazard_text="Hazard: roof hatches open and launch security drones across the rooftops.", bg=bg_neon,
         platforms=[P(lambda hw: plat_roof(hw, height=180, neon=(255, 60, 170)), -122, -96, 78, 40, main=True),
                    P(lambda hw: plat_roof(hw, height=180, neon=(0, 220, 255)), 122, -96, 78, 40),
                    P(lambda hw: plat_roof(hw, neon=(255, 210, 60)), 0, -136, 36, motion=("osc", 0, 30, 420, 0))],
         hazards=[("drone", 600, -120, (-83, 161))], cam=110, starts=(-150, 150, -80, 80), items=180, edge=200),
    dict(id="blockrun", name="Block Run", folder="blockrun",
         blurb="A retro block world. The two lifts are linked: weigh one down and the other rises.",
         hazard_text="Hazard: the balance lifts move with the fighters standing on them.", bg=bg_block,
         platforms=[P(lambda hw: plat_brick(hw, ground=True), 0, -80, 180, 50, main=True),
                    P(lambda hw: plat_brick(hw), -140, -150, 30, motion=("lift", 0, 0)),
                    P(lambda hw: plat_brick(hw), 140, -150, 30, motion=("lift", 0, 1)),
                    P(lambda hw: plat_brick(hw, rows=2), 0, -205, 44)],
         hazards=[], cam=120, starts=(-100, 100, -40, 40), items=160),
    dict(id="crystalrift", name="Crystal Rift", folder="crystalrift",
         blurb="A crystal cavern where three shards orbit above the floor.",
         hazard_text="Hazard: the orbiting shards never stop moving.", bg=bg_crystal,
         platforms=[P(lambda hw: plat_crystal(hw, island=True), 0, -96, 150, 50, main=True)] +
                   [P(lambda hw: plat_crystal(hw), 0, 0, 32, motion=("orbit", 62, 840, k * 2 * math.pi / 3, 0, -194)) for k in range(3)],
         hazards=[], cam=105, starts=(-95, 95, -35, 35), items=130),
    dict(id="voidterminal", name="Void Terminal", folder="voidterminal",
         blurb="One flat platform at the edge of the universe. No platforms, no hazards.",
         hazard_text="No hazards.", bg=bg_void,
         platforms=[P(lambda hw: plat_void(hw), 0, -96, 170, 50, main=True)],
         hazards=[], cam=110, starts=(-95, 95, -35, 35), items=140),
]


# ─────────────────────────────────────────────────────────────────────────
# proportions: the layouts above were sketched small; the fighters are about
# 100-112 units tall, so every stage is widened by WIDEN (main floors become
# 6-7 fighter heights across, like the platform fighters these are modelled on).
# Heights stay as they are: every platform must stay in reach of a jump and a
# double jump.
# ─────────────────────────────────────────────────────────────────────────
WIDEN = 2.2

def _widen(st, F=WIDEN):
    for p in st["platforms"]:
        p["x"] *= F
        p["hw"] = round(p["hw"] * F)
        m = p["motion"]
        if m and m[0] == "osc":
            p["motion"] = ("osc", m[1] * F, m[2], m[3], m[4])
        elif m and m[0] == "orbit":   # an ellipse: wide, but no lower than before
            _, r, per, ph, cx, cy = m
            p["motion"] = ("orbit", r, per, ph, cx * F, cy, r * F)
    hz = []
    for h in st["hazards"]:
        k = h[0]
        if k in ("bumper", "pod"):
            h = (k, h[1], h[2] * F, h[3])
        elif k == "cyclone":
            h = (k, h[1], h[2] * F, h[3], h[4], h[5])
        elif k == "laser":
            h = (k, h[1], h[2], h[3], h[4], round(h[5] * F))
        hz.append(h)
    st["hazards"] = hz
    st["cam"] = round(st["cam"] * F * .95)
    st["items"] = round(st["items"] * F)
    main = next(p for p in st["platforms"] if p["main"])
    if "edge" in st:
        st["edge"] = round(st["edge"] * F)
    # starting places spread over the main floor (a third of it apart)
    H = main["hw"]
    st.setdefault("starts", None)
    st["starts"] = (round(main["x"] - H * .7), round(main["x"] + H * .7), round(main["x"] - H * .25), round(main["x"] + H * .25))

for _st in STAGES:
    _widen(_st)

# Neon Exchange: the two roofs are separate floors; start on the roofs, drones leave the hatches
_ne = next(s for s in STAGES if s["id"] == "neonexchange")
_l, _r = _ne["platforms"][0], _ne["platforms"][1]
_ne["starts"] = (round(_l["x"] - _l["hw"] * .45), round(_r["x"] + _r["hw"] * .45), round(_l["x"] + _l["hw"] * .35), round(_r["x"] - _r["hw"] * .35))
_ne["edge"] = round(_r["x"] + _r["hw"])
_ne["hazards"] = [("drone", 600, -120, (round(_l["x"] + _l["hw"] * .5), round(_r["x"] + _r["hw"] * .5)))]
