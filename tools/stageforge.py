#!/usr/bin/env python3
"""
QuantumAI Arena — stageforge
Layered, animated stages in the Vault's visual language, drawn procedurally
(no third-party art). Each stage is 4–7 parallax layers plus animated
elements (blinking LEDs, travelling packets, a passing train, a rotating
ring), drifting strips (clouds, rain, particles) and a reflective floor.

  python3 tools/stageforge.py stages/

Coordinates: every layer is a 900x330-unit canvas (16:9 view plus camera
travel) whose axis (380, 60) sits at stage (0, 0); the ground line
(zoffset 200) is canvas y = 260. Layers are drawn at HD.S px per unit
(tools/hdraw.py, 1080p) and shown at 1/HD.S through "scalestart".
"""
import os, sys, math, random
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
from charforge import write_sffv2
from motifforge import LDraw, font, NAVY, BLUE, BLUE2, GOLD, WHITE, GREEN
from hdraw import HD

# canvases are described in game units and rendered at HD.S px per unit (1080p);
# 760 units wide covers the 16:9 view (427 units) plus the camera's travel
W, H, AX, AY, GROUND = 900, 330, 450, 70, 270
LDraw.polygon = lambda self, *a, **k: self._do(lambda d: d.polygon(*a, **k))
LDraw.arc = lambda self, *a, **k: self._do(lambda d: d.arc(*a, **k))

def canvas(fill=(0, 0, 0, 0)): return HD.new(W, H, fill)

def vgrad(top, bottom, h=H, w=W):
    img = HD.new(w, h); d = ImageDraw.Draw(img); ph = img.size[1]
    for y in range(ph):
        t = y / (ph - 1)
        d.line([(0, y), (img.size[0], y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)) + (255,))
    return img

def glow(img, cx, cy, rx, ry, col, steps=14, amax=40):
    g = Image.new("RGBA", img.size, (0, 0, 0, 0)); gd = HD.draw(g)
    for i in range(steps, 0, -1):
        a = int(amax * (steps - i + 1) / steps / 3)
        gd.ellipse([cx - rx * i / steps, cy - ry * i / steps, cx + rx * i / steps, cy + ry * i / steps], fill=col[:3] + (a,))
    img.alpha_composite(g.filter(HD.blur(6)))

def stars(img, n, seed, ymax=GROUND, col=(234, 244, 255)):
    rnd = random.Random(seed); d = HD.ldraw(img)
    for _ in range(n):
        x, y = rnd.randrange(W), rnd.randrange(ymax)
        d.point((x, y), fill=col + (rnd.randrange(50, 220),))

def floor(img, top, base_col, line_col, gloss=True, persp=True):
    d = HD.ldraw(img)
    d.rectangle([0, top, W, H], fill=base_col)
    d.line([(0, top), (W, top)], fill=line_col, width=1)
    if persp:   # perspective lines converging on the centre
        for x in range(-320, W + 320, 40):
            d.line([(W / 2 + (x - W / 2) * 0.35, top), (x, H)], fill=(255, 255, 255, 14))
        for k, y in enumerate((top + 8, top + 19, top + 33)):
            d.line([(0, y), (W, y)], fill=(255, 255, 255, 10 + 3 * k))
    if gloss:
        g = canvas(); gd = HD.draw(g)
        gd.rectangle([0, top + 1, W, top + 10], fill=line_col[:3] + (26,))
        img.alpha_composite(g.filter(HD.blur(3)))

# ─────────────────────────────────────────────────────────────────────────
# Stage art. Each builder returns (layers, anims) where
#   layers = [(name, image, delta, extra_bg_params)]
#   anims  = [(name, [frames], ticks, delta, extra)]
# ─────────────────────────────────────────────────────────────────────────
def vault(seed):
    rnd = random.Random(seed)
    sky = vgrad((3, 6, 14), (8, 14, 28)); glow(sky, W / 2, 40, 340, 120, BLUE2, amax=60)
    far = canvas(); d = HD.ldraw(far)   # distant rows of racks, dim
    for i in range(0, W, 26):
        d.rectangle([i + 2, 120, i + 22, GROUND - 6], fill=(14, 22, 38, 255), outline=(40, 70, 110, 70))
    mid = canvas(); d = HD.ldraw(mid)
    leds = []
    for i in range(0, W, 46):
        d.rounded_rectangle([i + 4, 70, i + 40, GROUND], radius=3, fill=(10, 15, 25, 255), outline=(0, 198, 255, 60))
        for y in range(80, GROUND - 8, 11):
            d.rectangle([i + 8, y, i + 36, y + 6], fill=(6, 9, 16, 255))
            leds.append((i + 12, y + 3)); leds.append((i + 16, y + 3))
    blink = []
    for f in range(3):
        img = canvas(); dd = HD.ldraw(img); r = random.Random(seed * 10 + f)
        for (x, y) in leds:
            c = (0, 198, 255) if r.random() < 0.55 else ((48, 209, 88) if r.random() < 0.3 else None)
            if c: dd.rectangle([x, y, x + 1, y], fill=c + (220,))
        blink.append(img)
    flo = canvas(); floor(flo, GROUND, (6, 9, 16, 255), (0, 198, 255, 160))
    dust = canvas(); dd = HD.ldraw(dust); r = random.Random(seed + 3)
    for _ in range(60):
        x, y = r.randrange(W), r.randrange(40, GROUND)
        dd.ellipse([x, y, x + 1.6, y + 1.6], fill=(120, 200, 255, r.randrange(40, 110)))
    return ([("sky", sky, (.2, .5), ""), ("far", far, (.45, .7), ""), ("mid", mid, (.75, .9), ""), ("floor", flo, (1, 1), "")],
            [("leds", blink, 9, (.75, .9), "")],
            [("dust", dust, (1.15, 1), "tile = 1,1\nvelocity = .1, -.25\ntrans = add\nlayerno = 1")])

def ledger(seed):
    rnd = random.Random(seed)
    sky = vgrad((6, 6, 16), (16, 12, 30)); glow(sky, W / 2, 80, 360, 90, GOLD, amax=24); stars(sky, 90, seed, 200)
    far = canvas(); d = HD.ldraw(far)   # faint hexagon lattice on the horizon
    for row in range(3):
        for i in range(-1, 21):
            cx, cy = i * 40 + (20 if row % 2 else 0), 150 + row * 22
            pts = [(cx + 12 * math.cos(a), cy + 12 * math.sin(a)) for a in [k * math.pi / 3 for k in range(6)]]
            d.line(pts + [pts[0]], fill=(255, 213, 79, 30), width=1)
    mid = canvas(); d = HD.ldraw(mid)
    cy = 168
    d.line([(0, cy + 13), (W, cy + 13)], fill=(0, 198, 255, 120), width=1)
    blocks = []
    for i in range(-1, 22):
        x = i * 36 + 10
        d.rounded_rectangle([x, cy, x + 26, cy + 26], radius=4, fill=(0, 60, 140, 120), outline=(0, 198, 255, 110))
        d.text((x + 4, cy + 7), f"{(i * 7919 + 13) % 997:03d}", font=font(7, "SemiBold"), fill=(234, 244, 255, 110))
        blocks.append(x)
    hi = []
    for f in range(4):   # a gold "confirmation" sweeping along the chain
        img = canvas(); dd = HD.ldraw(img)
        for j, x in enumerate(blocks):
            if j % 4 == f:
                dd.rounded_rectangle([x - 1, cy - 1, x + 27, cy + 27], radius=5, outline=(255, 213, 79, 220), width=1)
        hi.append(img)
    packets = canvas(); dd = HD.ldraw(packets)
    for x in range(0, W, 80):
        dd.ellipse([x, cy + 10, x + 6, cy + 16], fill=(255, 213, 79, 230))
        dd.ellipse([x - 4, cy + 11, x + 1, cy + 15], fill=(255, 213, 79, 90))
    flo = canvas(); floor(flo, GROUND, (8, 8, 14, 255), (255, 213, 79, 150))
    return ([("sky", sky, (.2, .5), ""), ("far", far, (.4, .7), ""), ("mid", mid, (.7, .9), ""), ("floor", flo, (1, 1), "")],
            [("confirm", hi, 10, (.7, .9), "")],
            [("packets", packets, (.7, .9), "tile = 1,0\nvelocity = 1.2, 0")])

def rooftop(seed):
    rnd = random.Random(seed)
    sky = vgrad((4, 6, 16), (22, 20, 40)); stars(sky, 120, seed, 170)
    d = HD.ldraw(sky); d.ellipse([500, 26, 540, 66], fill=(234, 244, 255, 230)); glow(sky, 520, 46, 60, 60, WHITE, amax=30)
    far = canvas(); d = HD.ldraw(far)
    x = 0
    while x < W:
        w, h = rnd.randrange(12, 26), rnd.randrange(30, 90)
        d.rectangle([x, GROUND - 40 - h, x + w, GROUND - 40], fill=(16, 22, 42, 255))
        x += w + rnd.randrange(0, 4)
    mid = canvas(); d = HD.ldraw(mid)
    wins = []; x = 0; ant = None
    while x < W:
        w, h = rnd.randrange(20, 40), rnd.randrange(60, 150)
        top = GROUND - 30 - h
        d.rectangle([x, top, x + w, GROUND - 30], fill=(9, 12, 22, 255), outline=(255, 255, 255, 12))
        for wy in range(top + 6, GROUND - 36, 8):
            for wx in range(x + 4, x + w - 4, 6):
                if rnd.random() < 0.45: wins.append((wx, wy))
        if ant is None and h > 120: ant = (x + w // 2, top); d.line([(x + w // 2, top), (x + w // 2, top - 18)], fill=(80, 90, 110, 255))
        x += w + rnd.randrange(2, 8)
    flick = []
    for f in range(3):
        img = canvas(); dd = HD.ldraw(img); r = random.Random(seed * 7 + f)
        for (wx, wy) in wins:
            if r.random() < 0.8: dd.rectangle([wx, wy, wx + 2, wy + 2], fill=(255, 213, 79, r.randrange(90, 210)))
        if ant and f == 0: dd.ellipse([ant[0] - 2, ant[1] - 21, ant[0] + 2, ant[1] - 17], fill=(255, 60, 60, 255))
        flick.append(img)
    clouds = canvas(); cd = HD.draw(clouds); r = random.Random(seed + 5)
    for _ in range(9):
        cx, cy = r.randrange(W), r.randrange(30, 110)
        for k in range(5): cd.ellipse([cx + k * 14 - 30, cy - 8 + r.randrange(-4, 4), cx + k * 14 + 10, cy + 8], fill=(60, 66, 100, 40))
    clouds = clouds.filter(HD.blur(4))
    rain = canvas(); rd = HD.draw(rain); r = random.Random(seed + 9)
    for _ in range(140):
        x, y = r.randrange(W), r.randrange(H)
        rd.line([(x, y), (x - 2, y + 9)], fill=(170, 190, 230, r.randrange(30, 80)), width=1)
    flo = canvas(); d = HD.ldraw(flo)
    d.rectangle([0, GROUND - 4, W, H], fill=(18, 20, 28, 255)); d.rectangle([0, GROUND - 8, W, GROUND - 4], fill=(40, 44, 56, 255))
    for x in range(0, W, 40): d.rectangle([x, GROUND + 6, x + 20, GROUND + 9], fill=(255, 255, 255, 14))
    for x in range(10, W, 90): d.rectangle([x, GROUND + 18, x + 30, GROUND + 26], fill=(60, 70, 100, 90))   # puddles
    return ([("sky", sky, (.1, .4), ""), ("far", far, (.35, .7), ""), ("mid", mid, (.65, .85), ""), ("floor", flo, (1, 1), "")],
            [("windows", flick, 14, (.65, .85), "")],
            [("clouds", clouds, (.15, .4), "tile = 1,0\nvelocity = .12, 0"), ("rain", rain, (1.1, 1), "tile = 1,1\nvelocity = -.6, 5\ntrans = add\nlayerno = 1")])

def mempool(seed):
    rnd = random.Random(seed)
    sky = vgrad((6, 8, 14), (14, 18, 28))
    d = HD.ldraw(sky)
    for x in range(-40, W + 40, 120):   # tunnel arches
        d.arc([x, 20, x + 160, 260], 180, 360, fill=(40, 60, 90, 120), width=3)
    far = canvas(); d = HD.ldraw(far)
    d.rectangle([0, 150, W, 214], fill=(10, 14, 22, 255)); d.line([(0, 214), (W, 214)], fill=(90, 100, 120, 160))   # track bed
    for x in range(0, W, 14): d.rectangle([x, 210, x + 8, 213], fill=(50, 50, 60, 255))
    train = canvas(); td = HD.ldraw(train)   # one 2-car train in a 640-wide strip (gap = the rest)
    for car in range(2):
        x0 = 20 + car * 150
        td.rounded_rectangle([x0, 140, x0 + 140, 208], radius=8, fill=(20, 40, 70, 255), outline=(0, 198, 255, 200))
        for wx in range(x0 + 10, x0 + 130, 22): td.rectangle([wx, 152, wx + 14, 170], fill=(170, 220, 255, 200))
        td.rectangle([x0, 186, x0 + 140, 189], fill=(255, 213, 79, 220))
        td.text((x0 + 10, 174), f"BLOCK {8402117 + car}", font=font(7, "SemiBold"), fill=(234, 244, 255, 220))
    mid = canvas(); d = HD.ldraw(mid)
    for x in range(30, W, 150):   # pillars
        d.rectangle([x, 60, x + 16, GROUND], fill=(16, 20, 30, 255), outline=(255, 255, 255, 18))
    d.rounded_rectangle([W / 2 - 90, 112, W / 2 + 90, 140], radius=4, fill=(4, 8, 14, 255), outline=(0, 198, 255, 160))
    d.text((W / 2 - 80, 116), "NEXT BLOCK  ~20s", font=font(9), fill=(255, 213, 79, 255))
    d.text((W / 2 - 80, 128), "MEMPOOL 1,204 TX  ·  FEE 0.17 ADA", font=font(7, "SemiBold"), fill=(120, 200, 255, 230))
    dot = []
    for f in range(2):
        img = canvas(); dd = HD.ldraw(img)
        if f == 0: dd.ellipse([W / 2 + 66, 117, W / 2 + 72, 123], fill=(48, 209, 88, 255))
        dot.append(img)
    flo = canvas(); floor(flo, GROUND, (12, 14, 20, 255), (255, 213, 79, 200))
    d = HD.ldraw(flo)
    for x in range(0, W, 12): d.rectangle([x, GROUND + 2, x + 6, GROUND + 5], fill=(255, 213, 79, 120))   # safety line
    return ([("sky", sky, (.25, .6), ""), ("far", far, (.5, .8), ""), ("mid", mid, (.8, .95), ""), ("floor", flo, (1, 1), "")],
            [("board", dot, 30, (.8, .95), "")],
            [("train", train, (.5, .8), "tile = 1,0\ntilespacing = 900, 0\nvelocity = -7, 0")])

def genesis(seed):
    sky = vgrad((2, 2, 8), (8, 6, 22)); stars(sky, 260, seed)
    glow(sky, 240, 100, 220, 90, (120, 60, 255), amax=50); glow(sky, 530, 70, 180, 70, BLUE2, amax=45)
    far = canvas(); stars(far, 120, seed + 1)   # second star layer drifts
    mid = canvas(); d = HD.ldraw(mid)
    # the genesis block: a wireframe cube in the middle distance
    cx, cy, s = W / 2, 126, 30
    pts = [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
    def proj(p, ang):
        x, y, z = p; ca, sa = math.cos(ang), math.sin(ang)
        x, z = x * ca - z * sa, x * sa + z * ca
        y2, z2 = y * math.cos(0.5) - z * math.sin(0.5), y * math.sin(0.5) + z * math.cos(0.5)
        f = 3 / (4 + z2); return (cx + x * s * f, cy + y2 * s * f)
    edges = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)]
    cube = []
    for f in range(12):
        img = canvas(); dd = HD.ldraw(img); a = f * math.pi / 24
        P = [proj(p, a) for p in pts]
        for e in edges: dd.line([P[e[0]], P[e[1]]], fill=(0, 198, 255, 220), width=2)
        rr = 60; tilt = 0.32   # ring
        ring = [(cx + rr * math.cos(t + a * 2), cy + rr * tilt * math.sin(t + a * 2)) for t in [k * math.pi / 24 for k in range(49)]]
        dd.line(ring, fill=(155, 140, 255, 150), width=1)
        for k in range(0, 48, 8):
            x, y = ring[k]; dd.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 213, 79, 230))
        cube.append(img)
    glow(mid, cx, cy, 70, 55, BLUE, amax=34)
    flo = canvas(); d = HD.ldraw(flo)   # floating glass platform
    d.polygon([(40, GROUND), (W - 40, GROUND), (W, H), (0, H)], fill=(10, 20, 44, 230))
    for x in range(-200, W + 220, 30): d.line([(W / 2 + (x - W / 2) * 0.7, GROUND), (x, H)], fill=(0, 198, 255, 40))
    for y in (GROUND + 10, GROUND + 22, GROUND + 36): d.line([(0, y), (W, y)], fill=(0, 198, 255, 34))
    d.line([(40, GROUND), (W - 40, GROUND)], fill=(0, 198, 255, 220), width=1)
    return ([("sky", sky, (.08, .3), ""), ("mid", mid, (.35, .6), ""), ("floor", flo, (1, 1), "")],
            [("block", cube, 5, (.35, .6), "")],
            [("stars2", far, (.15, .35), "tile = 1,1\nvelocity = -.08, 0")])

STAGES = [  # id, title, builder, seed, reflection intensity
    ("vault", "The Vault", vault, 11, 34),
    ("ledger", "On the Ledger", ledger, 12, 26),
    ("rooftop", "Rooftop, 3 AM", rooftop, 13, 18),
    ("mempool", "Mempool Station", mempool, 14, 22),
    ("genesis", "Genesis Block", genesis, 15, 40),
]

HEAD = """; {title} — QuantumAI Arena stage (stageforge: layered, animated)
[Info]
name = "{title}"
displayname = "{title}"
versiondate = 11,18,2026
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
zoomout = .85
zoomin = .85

[PlayerInfo]
p1startx = -95
p1starty = 0
p1facing = 1
p2startx = 95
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
localcoord = 427, 240
xscale = 1
yscale = 1

[Shadow]
intensity = 96
color = 0,0,0
yscale = .3
fade.range = 0, 0

[Reflection]
intensity = {refl}

[Music]
bgmusic =
bgmvolume = 100

[BGdef]
spr = {id}.sff
debugbg = 0
"""

SC = round(1 / HD.S, 6)

def build(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for sid, title, fn, seed, refl in STAGES:
        layers, anims, strips = fn(seed)
        sprites, bgs, actions = [], [], []
        # draw order: sky, far, strips at <= their delta, mids, anims, floor, front strips
        order = []
        for i, (name, img, delta, extra) in enumerate(layers):
            order.append(("layer", i, name, img, delta, extra))
        for i, (name, img, delta, extra) in enumerate(strips):
            order.append(("strip", i, name, img, delta, extra))
        for i, (name, frames, ticks, delta, extra) in enumerate(anims):
            order.append(("anim", i, name, frames, delta, extra, ticks))
        def zkey(o):
            kind, delta, extra = o[0], o[4], o[5]
            if "layerno = 1" in extra: return 99
            if o[2] == "floor": return 50
            return delta[0] * 10 + (0.5 if kind == "anim" else (0.2 if kind == "strip" else 0))
        order.sort(key=zkey)
        g_layer, g_anim = 0, 100
        for o in order:
            kind, name, delta, extra = o[0], o[2], o[4], o[5]
            if kind in ("layer", "strip"):
                sprites.append((g_layer, 0, o[3], HD.px(AX), HD.px(AY)))
                bgs.append(f"[BG {name}]\ntype = normal\nspriteno = {g_layer}, 0\nstart = 0, 0\ndelta = {delta[0]}, {delta[1]}\nscalestart = {SC}, {SC}\nmask = 1\n" + (extra + "\n" if extra else "layerno = 0\n"))
                if "layerno" not in extra and extra: bgs[-1] += "layerno = 0\n"
                g_layer += 1
            else:
                frames, ticks = o[3], o[6]
                for n, img in enumerate(frames): sprites.append((g_anim, n, img, HD.px(AX), HD.px(AY)))
                bgs.append(f"[BG {name}]\ntype = anim\nactionno = {g_anim}\nstart = 0, 0\ndelta = {delta[0]}, {delta[1]}\nscalestart = {SC}, {SC}\nmask = 1\nlayerno = 0\n" + (extra + "\n" if extra else ""))
                actions.append(f"[Begin Action {g_anim}]\n" + "".join(f"{g_anim},{n}, 0,0, {ticks}\n" for n in range(len(frames))))
                g_anim += 1
        write_sffv2(os.path.join(out_dir, sid + ".sff"), sprites)
        open(os.path.join(out_dir, sid + ".def"), "w").write(HEAD.format(title=title, id=sid, refl=refl) + "\n" + "\n".join(bgs) + "\n" + "\n".join(actions))
        print(f"{sid}: {len(sprites)} sprites, {len(bgs)} layers")
    return len(STAGES)

if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "stages")
