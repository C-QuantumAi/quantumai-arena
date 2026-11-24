#!/usr/bin/env python3
"""
QuantumAI Arena — uiforge
The "volcanic ruins" interface: stone hexagon menu buttons with glowing
cracks, lava-lit ruins backgrounds, carved Cinzel lettering. Everything is
drawn procedurally at 4x and shown at scale .25 (sharp at 1280x720).

Used by motifforge.build_system(); can also preview:
  python3 tools/uiforge.py /tmp/ui-preview
"""
import os, sys, math, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

S = 4                              # art scale (sprites are drawn with scale .25)
HERE = os.path.dirname(os.path.abspath(__file__))
CINZEL = os.path.join(HERE, "..", "font", "Cinzel")

def cinzel(px, weight="Black"):
    return ImageFont.truetype(os.path.join(CINZEL, f"Cinzel-{weight}.ttf"), int(px))

TEAL = (40, 225, 200); BLUE = (70, 140, 255); EMBER = (255, 120, 40); STONE = (58, 60, 66)

# ─────────────────────────────────────────────────────────────────────────
# helpers
# ─────────────────────────────────────────────────────────────────────────
def vgrad(w, h, stops):
    """stops: [(t, (r,g,b)), ...] top→bottom"""
    img = Image.new("RGBA", (w, h)); d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / (h - 1)
        for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
            if t0 <= t <= t1:
                k = (t - t0) / max(1e-6, t1 - t0)
                d.line([(0, y), (w, y)], fill=tuple(int(c0[i] + (c1[i] - c0[i]) * k) for i in range(3)) + (255,))
                break
    return img

def noise(w, h, sigma=60, blur=1.2, seed=0):
    random.seed(seed)
    n = Image.effect_noise((w, h), sigma).filter(ImageFilter.GaussianBlur(blur))
    return n

def glow(img, layer, radius, strength=1):
    """add a blurred copy of layer (RGBA) under/over img: light bloom"""
    g = layer.filter(ImageFilter.GaussianBlur(radius))
    for _ in range(strength):
        img.alpha_composite(g)
    img.alpha_composite(layer)

def crack_path(rnd, x, y, ang, length, step=6):
    pts = [(x, y)]
    for _ in range(int(length / step)):
        ang += rnd.uniform(-0.55, 0.55)
        x += math.cos(ang) * step; y += math.sin(ang) * step
        pts.append((x, y))
    return pts

def fissures(w, h, rnd, n, y0, y1, col, width=3, pools=0):
    """bright cracks (lava or energy): a few long tapered fissures with branches"""
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for _ in range(n):
        x, y = rnd.uniform(0, w), rnd.uniform(y0, y1)
        ang = rnd.uniform(-0.25, 0.25) + (math.pi if rnd.random() < 0.5 else 0)
        pts = crack_path(rnd, x, y, ang, rnd.uniform(160, 420), step=14)
        for i, (a, b) in enumerate(zip(pts, pts[1:])):   # taper toward the end
            wd = max(1, int(width * (1 - i / len(pts)) + 1))
            d.line([a, b], fill=col + (255,), width=wd)
        for _ in range(rnd.randrange(0, 2)):
            k = rnd.randrange(1, len(pts))
            br = crack_path(rnd, *pts[k], ang + rnd.uniform(-1.0, 1.0), rnd.uniform(40, 110), step=10)
            d.line(br, fill=col + (200,), width=max(1, width // 2))
    for _ in range(pools):
        x, y, r = rnd.uniform(0, w), rnd.uniform(y0 + 20, y1), rnd.uniform(20, 60)
        d.ellipse([x - r * 1.8, y - r * 0.35, x + r * 1.8, y + r * 0.35], fill=col + (235,))
        d.ellipse([x - r * 1.0, y - r * 0.18, x + r * 1.0, y + r * 0.18], fill=(255, 220, 140, 255))
    return lay

def vignette(img, strength=200):
    w, h = img.size
    v = Image.new("L", (w, h), 0); d = ImageDraw.Draw(v)
    d.ellipse([-w * 0.25, -h * 0.25, w * 1.25, h * 1.25], fill=255)
    v = v.filter(ImageFilter.GaussianBlur(w // 8))
    dark = Image.new("RGBA", (w, h), (0, 0, 0, strength))
    dark.putalpha(ImageChops.invert(v).point(lambda p: p * strength // 255))
    img.alpha_composite(dark)

def smoke(img, rnd, n, y0, y1, col, a=(20, 60), r=(60, 220)):
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    w = img.size[0]
    for _ in range(n):
        cx, cy, rr = rnd.uniform(-50, w + 50), rnd.uniform(y0, y1), rnd.uniform(*r)
        d.ellipse([cx - rr * 1.6, cy - rr * 0.6, cx + rr * 1.6, cy + rr * 0.6], fill=col + (rnd.randrange(*a),))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(30)))

def column(d, x, base, h, w, col, rim, broken=0, rnd=None):
    """a fluted classical column silhouette with a warm rim light on one side"""
    top = base - h
    d.rectangle([x - w * 0.62, base - 18, x + w * 0.62, base], fill=col)              # plinth
    d.rectangle([x - w / 2, top + (broken or 0), x + w / 2, base - 18], fill=col)      # shaft
    if not broken:
        d.rectangle([x - w * 0.7, top - 14, x + w * 0.7, top], fill=col)                # capital
        d.rectangle([x - w * 0.8, top - 22, x + w * 0.8, top - 14], fill=col)
    else:   # jagged break
        pts = [(x - w / 2, top + broken)]
        for k in range(6):
            pts.append((x - w / 2 + w * (k + 1) / 6, top + broken + (rnd.uniform(-18, 18) if rnd else 0)))
        pts += [(x + w / 2, top + broken + 30), (x - w / 2, top + broken + 30)]
        d.polygon(pts, fill=col)
    for k in range(1, 4):   # flutes
        fx = x - w / 2 + w * k / 4
        d.line([(fx, top + (broken or 0) + 6), (fx, base - 22)], fill=tuple(max(0, c - 10) for c in col[:3]) + (255,), width=2)
    d.line([(x + w / 2 - 2, top + (broken or 0)), (x + w / 2 - 2, base - 18)], fill=rim, width=3)

# ─────────────────────────────────────────────────────────────────────────
# backgrounds (1708x960 = 427x240 at 4x: 16:9). The scenes were composed for a
# 1280-wide (4:3) frame; OX centres those fixed features in the wider frame.
# ─────────────────────────────────────────────────────────────────────────
MOTIF_W = 427                      # motif localcoord width (16:9 at 240 high)
W, H = MOTIF_W * S, 240 * S
OX = (W - 320 * S) // 2

def bg_volcano(seed=1, dim=0):
    rnd = random.Random(seed)
    img = vgrad(W, H, [(0, (14, 11, 13)), (0.42, (46, 26, 22)), (0.62, (92, 44, 24)), (0.7, (30, 20, 20)), (1, (14, 11, 12))])
    smoke(img, rnd, 40, 40, 520, (60, 40, 36), a=(30, 80))
    smoke(img, rnd, 18, 260, 560, (150, 70, 30), a=(12, 30))          # lava-lit underside of the smoke
    d = ImageDraw.Draw(img)
    # far volcano + range
    rng = [(0, 640)]
    for x in range(0, W + 40, 40):
        rng.append((x, 600 - 70 * abs(math.sin(x / 210 + seed)) - rnd.uniform(0, 30)))
    rng += [(W, 680), (0, 680)]
    d.polygon(rng, fill=(30, 22, 24, 255))
    vx = OX + 900 + rnd.uniform(-60, 60)
    d.polygon([(vx - 330, 680), (vx - 70, 330), (vx + 60, 330), (vx + 330, 680)], fill=(34, 24, 26, 255))
    lava = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lava)
    ld.ellipse([vx - 60, 318, vx + 50, 342], fill=EMBER + (255,))
    for k in range(3):   # lava streams down the flank
        pts = crack_path(rnd, vx - 20 + k * 15, 334, math.pi / 2 + rnd.uniform(-0.5, 0.5), 300, step=10)
        ld.line(pts, fill=(255, 110 + k * 20, 40, 230), width=4)
    glow(img, lava, 18, 2)
    plume = Image.new("RGBA", (W, H), (0, 0, 0, 0)); pd = ImageDraw.Draw(plume)
    for k in range(14):   # smoke plume from the crater, drifting left
        r = 40 + k * 14
        pd.ellipse([vx - 10 - k * 26 - r, 300 - k * 22 - r * 0.7, vx - 10 - k * 26 + r, 300 - k * 22 + r * 0.7], fill=(26, 20, 22, 150))
    img.alpha_composite(plume.filter(ImageFilter.GaussianBlur(18)))
    hg = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(hg).ellipse([-200, 520, W + 200, 760], fill=(255, 90, 30, 50))
    img.alpha_composite(hg.filter(ImageFilter.GaussianBlur(60)))
    # ruins: columns and an arch, mid distance
    mid = Image.new("RGBA", (W, H), (0, 0, 0, 0)); md = ImageDraw.Draw(mid)
    for k, (x, h, w, br) in enumerate(((90, 430, 64, 0), (250, 300, 58, 90), (W - 180, 470, 70, 0), (W - 60, 260, 54, 60), (OX + 430, 200, 46, 70),
                                        (W - 380, 180, 44, 50))):
        column(md, x, 760, h, w, (26, 20, 22, 255), (190, 90, 50, 200), broken=br, rnd=rnd)
    md.rectangle([W - 250, 280, W - 30, 300], fill=(26, 20, 22, 255))       # lintel across two columns
    img.alpha_composite(mid)
    # cracked ground with lava fissures
    d.polygon([(0, 700), (W, 680), (W, H), (0, H)], fill=(24, 18, 18, 255))
    tex = noise(W, H - 680, 50, 1.5, seed).convert("L").point(lambda p: int(p * 0.18))
    ground = Image.new("RGBA", (W, H - 680), (40, 30, 28, 255)); ground.putalpha(tex)
    img.alpha_composite(ground, (0, 680))
    # rock slabs
    for _ in range(14):
        x, y = rnd.uniform(0, W), rnd.uniform(740, H)
        r = rnd.uniform(60, 160)
        pts = [(x + r * math.cos(a) * rnd.uniform(.7, 1.2), y + r * 0.35 * math.sin(a) * rnd.uniform(.7, 1.2)) for a in [k * math.pi / 3 for k in range(6)]]
        d.polygon(pts, fill=(34, 26, 24, 255)); d.line(pts[3:5], fill=(80, 50, 36, 255), width=3)
    lava2 = fissures(W, H, rnd, 9, 730, H, (255, 110, 30), width=9, pools=3)
    img.alpha_composite(lava2.filter(ImageFilter.GaussianBlur(26)))
    glow(img, lava2, 9, 1)
    if dim:
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, dim)))
    vignette(img, 210)
    return img

def bg_temple(seed=2):
    rnd = random.Random(seed)
    img = vgrad(W, H, [(0, (10, 12, 18)), (0.5, (30, 30, 38)), (0.75, (22, 20, 24)), (1, (10, 10, 12))])
    smoke(img, rnd, 30, 100, 600, (70, 70, 84), a=(20, 50))
    d = ImageDraw.Draw(img)
    # stepped stone temple silhouette with a gate
    cx, base = W // 2, 720
    for k, (w, h) in enumerate(((760, 70), (620, 60), (500, 150), (560, 26), (420, 110), (480, 24), (300, 90))):
        top = base - sum(hh for _, hh in ((760, 70), (620, 60), (500, 150), (560, 26), (420, 110), (480, 24), (300, 90))[:k + 1])
        d.rectangle([cx - w / 2, top, cx + w / 2, top + h], fill=(24, 24, 30, 255))
    d.rectangle([cx - 70, base - 280, cx + 70, base - 70], fill=(10, 10, 14, 255))               # gate
    glow_l = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow_l)
    gd.rectangle([cx - 50, base - 250, cx + 50, base - 80], fill=(60, 120, 140, 70))             # faint teal light inside
    for tx in (cx - 300, cx + 300):   # torches
        d.rectangle([tx - 6, base - 230, tx + 6, base - 70], fill=(30, 26, 26, 255))
        gd.ellipse([tx - 16, base - 262, tx + 16, base - 226], fill=EMBER + (255,))
    glow(img, glow_l, 24, 2)
    side = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(side)
    for x, h, w, br in ((70, 640, 90, 0), (230, 520, 80, 0), (W - 70, 640, 90, 0), (W - 230, 420, 80, 110), (390, 300, 70, 80), (W - 390, 330, 70, 0)):
        column(sd, x, 900, h, w, (18, 18, 22, 255), (90, 110, 140, 180), broken=br, rnd=rnd)
    img.alpha_composite(side)
    d.rectangle([0, 860, W, H], fill=(14, 14, 16, 255))
    smoke(img, rnd, 20, 820, 940, (90, 90, 100), a=(20, 45))           # ground fog
    vignette(img, 220)
    return img

def bg_stone(seed=3):
    """dark stone wall with faint teal energy cracks (options / generic)"""
    rnd = random.Random(seed)
    base = Image.new("RGBA", (W, H), (22, 22, 26, 255))
    tex = noise(W, H, 70, 2, seed).convert("L").point(lambda p: int(p * 0.22))
    t = Image.new("RGBA", (W, H), (70, 70, 80, 255)); t.putalpha(tex); base.alpha_composite(t)
    d = ImageDraw.Draw(base)
    for y in range(0, H, 120):   # masonry joints
        off = 0 if (y // 120) % 2 else 110
        d.line([(0, y), (W, y)], fill=(10, 10, 12, 255), width=3)
        for x in range(off, W, 220): d.line([(x, y), (x, y + 120)], fill=(10, 10, 12, 255), width=3)
    cracks = fissures(W, H, rnd, 6, 0, H, TEAL, width=3)
    cracks.putalpha(cracks.getchannel('A').point(lambda a: a * 45 // 100))
    glow(base, cracks, 8, 1)
    vignette(base, 230)
    return base

def embers(seed=4):
    """transparent strip of rising embers (tiled, moves up)"""
    rnd = random.Random(seed)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for _ in range(140):
        x, y, r = rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(1.5, 4.5)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, rnd.randrange(110, 200), 60, rnd.randrange(120, 240)))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); glow(out, lay, 4, 1)
    return out

# ─────────────────────────────────────────────────────────────────────────
# stone hexagon buttons (flat-top) — 46 x 40 units
# ─────────────────────────────────────────────────────────────────────────
HEX_W, HEX_H = 48, 42
PAD = 14 * S // 4 * 2    # room for glow / aura

def hex_points(cx, cy, r, squash=1.0):
    return [(cx + r * math.cos(math.radians(a)), cy + r * squash * math.sin(math.radians(a))) for a in range(0, 360, 60)]

LABEL_SIZE = None   # one size for every hexagon, set by sprites()

def _fits(f, size, lab):
    """each line must fit the hexagon's width at that line's height (flat-top hex)"""
    face_r = HEX_W * S / 2 * 0.86
    lines = lab.split("\n"); lh = size * 1.0
    if lh * len(lines) > HEX_H * S * 0.66:
        return False
    for i, l in enumerate(lines):
        dy = abs((i + 0.5 - len(lines) / 2) * lh) + size * 0.45
        if f.getlength(l) > 2 * face_r - 1.155 * dy - 18:
            return False
    return True

def fit_size(labels):
    size = 34
    while size > 14:
        f = cinzel(size)
        if all(_fits(f, size, lab) for lab in labels if lab):
            return size
        size -= 1
    return size

def hex_button(label, active=False, seed=0):
    rnd = random.Random(seed * 31 + 7)
    w, h = HEX_W * S + 2 * PAD, HEX_H * S + 2 * PAD
    cx, cy = w / 2, h / 2
    r = HEX_W * S / 2
    sq = (HEX_H * S / 2) / (r * math.sin(math.radians(60)))
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    # drop shadow
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(sh).polygon(hex_points(cx + 6, cy + 10, r, sq), fill=(0, 0, 0, 170))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    # bevelled rim: lighter top-left, darker bottom-right
    rim = Image.new("RGBA", (w, h), (0, 0, 0, 0)); rd = ImageDraw.Draw(rim)
    rd.polygon(hex_points(cx, cy, r, sq), fill=(78, 80, 86, 255))
    grad = vgrad(w, h, [(0, (140, 142, 150)), (0.5, (78, 80, 86)), (1, (34, 34, 38))])
    mask = Image.new("L", (w, h), 0); ImageDraw.Draw(mask).polygon(hex_points(cx, cy, r, sq), fill=255)
    img.paste(grad, (0, 0), mask)
    # inner face: stone texture
    face_r = r * 0.86
    fmask = Image.new("L", (w, h), 0); ImageDraw.Draw(fmask).polygon(hex_points(cx, cy, face_r, sq), fill=255)
    stone = Image.new("RGBA", (w, h), (50, 52, 58, 255) if not active else (56, 60, 70, 255))
    tex = noise(w, h, 80, 1.0, seed).convert("L").point(lambda p: int(p * 0.28))
    t = Image.new("RGBA", (w, h), (120, 122, 130, 255)); t.putalpha(tex); stone.alpha_composite(t)
    shade = vgrad(w, h, [(0, (90, 92, 100)), (1, (20, 20, 24))]); shade.putalpha(90); stone.alpha_composite(shade)
    img.paste(stone, (0, 0), fmask)
    # inner bevel line
    ImageDraw.Draw(img).line(hex_points(cx, cy, face_r, sq) + [hex_points(cx, cy, face_r, sq)[0]], fill=(20, 20, 24, 255), width=3)
    # cracks: dark lines, some with teal glow
    cr = Image.new("RGBA", (w, h), (0, 0, 0, 0)); cd = ImageDraw.Draw(cr)
    glowc = Image.new("RGBA", (w, h), (0, 0, 0, 0)); gd = ImageDraw.Draw(glowc)
    edge = hex_points(cx, cy, face_r, sq)
    for k in range(rnd.randrange(3, 6)):
        a = rnd.randrange(6); b = (a + 1) % 6; t0 = rnd.random()
        x = edge[a][0] + (edge[b][0] - edge[a][0]) * t0; y = edge[a][1] + (edge[b][1] - edge[a][1]) * t0
        ang = math.atan2(cy - y, cx - x) + rnd.uniform(-0.6, 0.6)
        pts = crack_path(rnd, x, y, ang, rnd.uniform(25, 70), step=5)
        cd.line(pts, fill=(14, 14, 16, 255), width=3)
        if k % 2 == 0:
            gd.line(pts, fill=TEAL + (255 if active else 170,), width=2)
    def clip(layer):
        a = ImageChops.multiply(layer.getchannel("A"), fmask); layer.putalpha(a); return layer
    img.alpha_composite(clip(cr))
    gl = clip(glowc.filter(ImageFilter.GaussianBlur(5))); img.alpha_composite(gl); img.alpha_composite(clip(glowc))
    # little teal rune marks along the lower edges
    rn = Image.new("RGBA", (w, h), (0, 0, 0, 0)); rnd2 = ImageDraw.Draw(rn)
    for k in range(5):
        a = rnd.choice((1, 2, 3)); b = (a + 1) % 6; t0 = rnd.uniform(0.2, 0.8)
        x = edge[a][0] + (edge[b][0] - edge[a][0]) * t0; y = edge[a][1] + (edge[b][1] - edge[a][1]) * t0
        x += (cx - x) * 0.1; y += (cy - y) * 0.1
        rnd2.line([(x - 4, y), (x + 4, y - 3)], fill=TEAL + (200,), width=2)
    img.alpha_composite(rn.filter(ImageFilter.GaussianBlur(1)))
    # carved label
    lines = label.split("\n")
    size = LABEL_SIZE or fit_size([label])
    f = cinzel(size)
    lh = size * 1.0
    y0 = cy - lh * len(lines) / 2 + 2
    txt = Image.new("RGBA", (w, h), (0, 0, 0, 0)); td = ImageDraw.Draw(txt)
    for i, line in enumerate(lines):
        y = y0 + i * lh + lh / 2
        td.text((cx, y + 3), line, font=f, fill=(10, 10, 12, 230), anchor="mm")                       # carved shadow
        td.text((cx, y - 1), line, font=f, fill=(150, 152, 160, 160), anchor="mm")                    # top highlight
        td.text((cx, y + 1), line, font=f, fill=(222, 228, 236, 255) if active else (186, 190, 198, 255), anchor="mm")
    if active:
        bloom = Image.new("RGBA", (w, h), (0, 0, 0, 0)); bd = ImageDraw.Draw(bloom)
        for i, line in enumerate(lines):
            bd.text((cx, y0 + i * lh + lh / 2 + 1), line, font=f, fill=(140, 190, 255, 160), anchor="mm")
        img.alpha_composite(bloom.filter(ImageFilter.GaussianBlur(6)))
    img.alpha_composite(txt)
    return img

def hex_aura(frame):
    """electric blue ring around the active hexagon (3-frame loop)"""
    rnd = random.Random(900 + frame)
    w, h = HEX_W * S + 2 * PAD, HEX_H * S + 2 * PAD
    cx, cy = w / 2, h / 2; r = HEX_W * S / 2 + 6
    sq = (HEX_H * S / 2) / ((HEX_W * S / 2) * math.sin(math.radians(60)))
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    pts = hex_points(cx, cy, r, sq); pts.append(pts[0])
    path = []
    for a, b in zip(pts, pts[1:]):
        for k in range(8):
            t = k / 8
            path.append((a[0] + (b[0] - a[0]) * t + rnd.uniform(-5, 5), a[1] + (b[1] - a[1]) * t + rnd.uniform(-5, 5)))
    path.append(path[0])
    d.line(path, fill=(60, 110, 255, 255), width=9)
    for _ in range(7):   # sparks leaving the ring
        x, y = rnd.choice(path)
        ang = math.atan2(y - cy, x - cx) + rnd.uniform(-0.6, 0.6)
        d.line(crack_path(rnd, x, y, ang, rnd.uniform(10, 26), step=4), fill=(150, 190, 255, 230), width=2)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(lay.filter(ImageFilter.GaussianBlur(14)))
    out.alpha_composite(lay.filter(ImageFilter.GaussianBlur(14)))
    out.alpha_composite(lay.filter(ImageFilter.GaussianBlur(5)))
    core = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(core).line(path, fill=(220, 235, 255, 255), width=3)
    out.alpha_composite(core)
    return out

# ─────────────────────────────────────────────────────────────────────────
# logo, labels, select-screen pieces
# ─────────────────────────────────────────────────────────────────────────
def logo():
    w, h = 220 * S, 64 * S
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    f1, f2 = cinzel(30 * S), cinzel(17 * S, "Bold")
    # QUANTUMAI: stone-metal gradient fill
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).text((4 * S, 2 * S), "QUANTUMAI", font=f1, fill=255)
    fill = vgrad(w, h, [(0, (236, 238, 244)), (0.3, (170, 174, 186)), (0.55, (96, 98, 110)), (1, (60, 60, 70))])
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(sh).text((4 * S + 6, 2 * S + 8), "QUANTUMAI", font=f1, fill=(0, 0, 0, 220))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0)); out.paste(fill, (0, 0), m)
    edge = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(edge).text((4 * S, 2 * S), "QUANTUMAI", font=f1, fill=(0, 0, 0, 0), stroke_width=4, stroke_fill=(20, 20, 26, 255))
    img.alpha_composite(edge); img.alpha_composite(out)
    # ARENA: electric
    ar = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(ar).text((6 * S, 37 * S), "A R E N A", font=f2, fill=(110, 180, 255, 255))
    img.alpha_composite(ar.filter(ImageFilter.GaussianBlur(8))); img.alpha_composite(ar.filter(ImageFilter.GaussianBlur(3)))
    ImageDraw.Draw(img).text((6 * S, 37 * S), "A R E N A", font=f2, fill=(225, 240, 255, 255))
    # thin rule with an ember spark
    d = ImageDraw.Draw(img); d.line([(6 * S, 58 * S), (200 * S, 58 * S)], fill=(150, 80, 40, 200), width=3)
    return img

def text_sprite(txt, px, col, glow_col=None, weight="Black"):
    f = cinzel(px, weight)
    l, t, r, b = f.getbbox(txt)
    w, h = r - l + 40, b - t + 40
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if glow_col:
        g = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(g).text((20 - l, 20 - t), txt, font=f, fill=glow_col)
        img.alpha_composite(g.filter(ImageFilter.GaussianBlur(8)))
    ImageDraw.Draw(img).text((20 - l + 3, 20 - t + 5), txt, font=f, fill=(0, 0, 0, 200))
    ImageDraw.Draw(img).text((20 - l, 20 - t), txt, font=f, fill=col, stroke_width=2, stroke_fill=(10, 10, 12, 255))
    return img

def tab_plate(txt="FIGHTERS"):
    w, h = 96 * S, 13 * S
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    pts = [(10 * S, 0), (w - 10 * S, 0), (w, h), (0, h)]
    d.polygon(pts, fill=(36, 36, 42, 245), outline=(120, 124, 136, 255))
    d.line([(10 * S, 3), (w - 10 * S, 3)], fill=(160, 164, 176, 180), width=2)
    d.text((w / 2, h / 2 + 2), txt, font=cinzel(8 * S, "Bold"), fill=(214, 218, 226, 255), anchor="mm")
    return img

def cell_frame(kind="cell"):
    s = 27 * S
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, s - 1, s - 1], fill=(16, 16, 20, 235))
    d.rectangle([0, 0, s - 1, s - 1], outline=(96, 98, 108, 255), width=4)
    d.line([(4, 4), (s - 5, 4)], fill=(150, 152, 162, 200), width=2)
    if kind == "random":
        d.text((s / 2, s / 2 + 2), "?", font=cinzel(16 * S), fill=(200, 205, 215, 255), anchor="mm")
    return img

def cursor_frame(col):
    s = 31 * S
    lay = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rectangle([6, 6, s - 7, s - 7], outline=col + (255,), width=7)
    out = Image.new("RGBA", (s, s), (0, 0, 0, 0)); glow(out, lay, 8, 1)
    ImageDraw.Draw(out).rectangle([9, 9, s - 10, s - 10], outline=(255, 255, 255, 200), width=2)
    return out

def slot_badge():
    s = 10 * S
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.regular_polygon((s / 2, s / 2, s / 2 - 2), 6, fill=(255, 160, 60, 240), outline=(40, 20, 10, 255))
    d.line([(s / 2, 9), (s / 2, s - 9)], fill=(30, 14, 6, 255), width=5); d.line([(9, s / 2), (s - 9, s / 2)], fill=(30, 14, 6, 255), width=5)
    return img

# ─────────────────────────────────────────────────────────────────────────
# sprite table for system.sff  (group, number, image, axis_x, axis_y)
# ─────────────────────────────────────────────────────────────────────────
# title menu items → hexagon sprites (51/52,n). Unknown items fall back to a
# blank hexagon with live text (n = 0).
HEX_ITEMS = [("", ""), ("arcade", "ARCADE\nMODE"), ("menuversus", "VERSUS"), ("versus", "ONE VS\nONE"), ("teamversus", "TEAM\nVERSUS"),
             ("survival", "SURVIVAL"), ("training", "TRAINING\nMODE"), ("watch", "WATCH\nMODE"), ("addfighters", "ADD\nFIGHTERS"),
             ("menusettings", "SETTINGS"), ("controls", "CONTROLS"), ("options", "OPTIONS"), ("exit", "QUIT\nGAME"), ("back", "BACK"),
             ("storymode", "STORY\nTOWER"), ("tower", "THE\nTOWER"), ("vault", "THE\nVAULT"), ("extras", "EXTRAS"), ("brawl", "BRAWL\nROOM")]

def menu_sprites():
    """hexagon buttons + aura → data/arena/menu.sff (loaded by arena.lua)"""
    global LABEL_SIZE
    LABEL_SIZE = fit_size([lab for _, lab in HEX_ITEMS])
    hw, hh = (HEX_W * S + 2 * PAD) // 2, (HEX_H * S + 2 * PAD) // 2
    out = []
    for n, (item, lab) in enumerate(HEX_ITEMS):
        out.append((51, n, hex_button(lab, False, seed=n), hw, hh))
        out.append((52, n, hex_button(lab, True, seed=n), hw, hh))
    for f in range(3):
        out.append((53, f, hex_aura(f), hw, hh))
    return out

def sprites():
    out = []
    hw, hh = (HEX_W * S + 2 * PAD) // 2, (HEX_H * S + 2 * PAD) // 2
    out.append((0, 0, bg_volcano(1), 0, 0))
    out.append((0, 1, bg_temple(2), 0, 0))
    out.append((0, 2, bg_volcano(5, dim=90), 0, 0))
    out.append((0, 3, bg_stone(3), 0, 0))
    out.append((3, 0, embers(4), 0, 0))
    out.append((1, 0, logo(), 0, 0))
    out.append((10, 0, cell_frame(), 0, 0))
    out.append((10, 1, cursor_frame((70, 150, 255)), 2 * S, 2 * S))
    out.append((10, 2, cursor_frame((255, 140, 50)), 2 * S, 2 * S))
    out.append((10, 3, cell_frame("random"), 0, 0))
    out.append((10, 4, slot_badge(), 0, 0))
    out.append((60, 0, tab_plate("FIGHTERS"), 48 * S, 0))
    p1 = text_sprite("P1", 13 * S, (190, 215, 255, 255), (60, 120, 255, 200)); out.append((61, 0, p1, 0, 0))
    p2 = text_sprite("P2", 13 * S, (255, 215, 180, 255), (255, 110, 40, 200)); out.append((61, 1, p2, p2.size[0], 0))
    vs = text_sprite("VS", 40 * S, (230, 232, 240, 255), (255, 110, 40, 230)); out.append((20, 0, vs, vs.size[0] // 2, vs.size[1] // 2))
    return out

HEX_INDEX = {item: n for n, (item, _) in enumerate(HEX_ITEMS) if item}

if __name__ == "__main__":
    od = sys.argv[1] if len(sys.argv) > 1 else "/tmp/ui-preview"; os.makedirs(od, exist_ok=True)
    for g, n, img, ax, ay in sprites() + menu_sprites():
        img.save(os.path.join(od, f"{g}-{n}.png"))
    print("ok")
