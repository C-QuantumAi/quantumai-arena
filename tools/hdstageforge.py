#!/usr/bin/env python3
"""
QuantumAI Arena — hdstageforge
Turns a finished HD painting (art/stages-hd/<id>.jpg) into a living stage without
touching the painting: the picture is the backdrop at its own resolution (4.5 px per
unit, the game's 1080p scale, so nothing is resampled), and everything that moves is
an overlay made *from the picture itself* — its own glowing areas breathe, flicker or
flash (additive copies of those pixels), plus embers, ash, sparks, data rain, drifting
smoke and, for stages without a floor in the painting, a glass floor with reflections.

  python3 tools/hdstageforge.py            # all stages into stages/ and art/stage-previews/
  python3 tools/hdstageforge.py genesis    # one stage

Stage space: the painting's axis is its horizontal centre and its ground row GY (where
fighters stand). Background positions are measured from the top of the screen, so every
layer starts at (0, ZOFF): the painting's ground row lands on the ground line.
"""
import os, sys, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
import charforge
from charforge import write_sffv2
charforge.SPRITE_COLORS = 0    # the 256-colour saving is for fighters: paintings and shader data stay exact

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PX = 1438 / 262               # pixels per unit: the whole painting height is the view plus a little camera travel
                              # (at 1080p the painting is shown slightly smaller than its own size: never upscaled)
SC = round(1 / PX, 6)         # scalestart for every sprite
ZOFF = 205                    # ground line on screen (240-unit high screen)
BOUND = 115                   # camera travel each side
BG_DX = 0.17                  # the painting's parallax: BOUND*BG_DX must stay within its spare width (about 21 units)

# ── masks made from the painting ──
def arr(img): return np.asarray(img.convert("RGB")).astype(np.float32)

def hsv(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = a.max(2); mn = a.min(2)
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)
    h = np.zeros_like(mx)
    d = np.maximum(mx - mn, 1e-3)
    h = np.where(mx == r, ((g - b) / d) % 6, h)
    h = np.where(mx == g, (b - r) / d + 2, h)
    h = np.where(mx == b, (r - g) / d + 4, h)
    return h * 60, s, mx / 255.0

def smooth(m, lo, hi):
    return np.clip((m - lo) / max(1e-6, hi - lo), 0, 1)

def region(shape, box):
    """box = (x0, y0, x1, y1) as fractions of the picture: a soft-edged window"""
    H, W = shape
    m = np.zeros((H, W), np.float32)
    x0, y0, x1, y1 = int(box[0] * W), int(box[1] * H), int(box[2] * W), int(box[3] * H)
    m[y0:y1, x0:x1] = 1
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(40))).astype(np.float32) / 255

def mask_fire(a, lo=0.55):     # orange / yellow glowing areas (lava, flames)
    h, s, v = hsv(a)
    hue = smooth(h, 0, 8) * (1 - smooth(h, 52, 64))
    return hue * smooth(s, 0.35, 0.7) * smooth(v, lo, lo + 0.3)

def mask_cyan(a, lo=0.6):      # cyan / blue light (data, nodes)
    h, s, v = hsv(a)
    return smooth(h, 165, 180) * (1 - smooth(h, 215, 235)) * smooth(v, lo, lo + 0.3)

def mask_white(a, lo=0.82, smax=0.35):   # near-white cores (node cores, lightning, black-hole disc)
    h, s, v = hsv(a)
    return smooth(v, lo, lo + 0.12) * (1 - smooth(s, smax, smax + 0.2))

def mask_bright(a, lo=0.6):
    h, s, v = hsv(a)
    return smooth(v, lo, lo + 0.3)

def overlay(img, m, blur=0, gain=1.0):
    """an additive copy of the picture's own pixels where m > 0 (RGB = picture, alpha = mask)"""
    m = np.clip(m * gain, 0, 1)
    if blur:
        m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur))).astype(np.float32) / 255
        m = np.clip(m * 1.6, 0, 1)
    rgb = np.asarray(img.convert("RGB"))
    if blur:   # the glow spreads beyond the source pixels: use a blurred copy of the colours
        rgb = np.asarray(img.convert("RGB").filter(ImageFilter.GaussianBlur(blur * 0.6)))
    al = (m * 255).astype(np.uint8)
    rgb = np.where((al > 2)[..., None], rgb, 0).astype(np.uint8)    # nothing stored where it is invisible
    out = np.dstack([rgb, np.where(al > 2, al, 0).astype(np.uint8)])
    im = Image.fromarray(out, "RGBA")
    im.info["half"] = blur >= 8      # soft glows are stored at half size and drawn 2x (no visible difference)
    return im

def crop(img):
    """trim the transparent border; returns (image, x0, y0)"""
    bb = img.getchannel("A").point(lambda v: 255 if v > 3 else 0).getbbox()
    if not bb: return img.crop((0, 0, 1, 1)), 0, 0
    return img.crop(bb), bb[0], bb[1]

# ── generated layers (same colours as the picture) ──
def particles(w, h, n, col, seed, rmin=1.2, rmax=3.5, streak=0):
    rnd = random.Random(seed)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d, dg = ImageDraw.Draw(im), ImageDraw.Draw(glow)
    for _ in range(n):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        r = rnd.uniform(rmin, rmax)
        c = tuple(min(255, int(v * rnd.uniform(0.8, 1.15))) for v in col)
        a = rnd.randint(150, 255)
        if streak:
            d.line([(x, y), (x + rnd.uniform(-streak, streak) * 0.3, y + streak)], fill=c + (a,), width=max(1, int(r * 0.7)))
        else:
            d.ellipse([x - r, y - r, x + r, y + r], fill=c + (a,))
        dg.ellipse([x - r * 3.5, y - r * 3.5, x + r * 3.5, y + r * 3.5], fill=c + (a // 4,))
    glow = glow.filter(ImageFilter.GaussianBlur(4))
    glow.alpha_composite(im)
    return glow

def datarain(w, h, col, seed):
    rnd = random.Random(seed)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    try: f = ImageFont.load_default(size=22)
    except TypeError: f = ImageFont.load_default()
    for x in range(10, w, 46):
        if rnd.random() < 0.45: continue
        y = rnd.uniform(-h, 0)
        length = rnd.randint(8, 22)
        for k in range(length):
            yy = (y + k * 26) % h
            a = int(40 + 150 * (k / length))
            d.text((x, yy), rnd.choice("01"), fill=col + (a,), font=f)
    return im.filter(ImageFilter.GaussianBlur(0.6))

def smoke(w, h, seed, col=(60, 50, 48), amax=70):
    rnd = np.random.default_rng(seed)
    acc = np.zeros((h, w), np.float32)
    for octv, amp in ((8, 1.0), (16, 0.5), (32, 0.25)):
        g = rnd.random((octv, octv * 2)).astype(np.float32)
        g[:, -1] = g[:, 0]   # wraps left-right
        acc += amp * np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(np.float32) / 255
    acc = (acc - acc.min()) / max(1e-6, acc.max() - acc.min())
    a = np.clip((acc - 0.45) * 2.2, 0, 1) ** 1.5 * amax
    # tile seamlessly left-right: cross-fade the edges
    out = np.dstack([np.full((h, w), c, np.uint8) for c in col] + [a.astype(np.uint8)])
    return Image.fromarray(out, "RGBA").filter(ImageFilter.GaussianBlur(6))

def glass_floor(w, h, line, tint, seed):
    """a dark glass floor from the ground row down: horizon light, perspective lines"""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=tint + (int(90 + 120 * t),))
    cx = w / 2
    for k in range(-14, 15):
        x1 = cx + k * 260
        d.line([(cx + k * 60, 0), (x1, h)], fill=line + (34,), width=2)
    for k, y in enumerate([6, 16, 32, 56, 92, 140, 200]):
        if y < h: d.line([(0, y), (w, y)], fill=line + (40 - k * 4,), width=2)
    g = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(g).rectangle([0, 0, w, 5], fill=line + (220,))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(5)))
    ImageDraw.Draw(im).line([(0, 1), (w, 1)], fill=line + (255,), width=2)
    return im

def deck_floor(w, h, spec):
    """A solid platform for paintings with no ground at all (space, data worlds): a polished
    deck seen in perspective, panel seams running to a vanishing point, a glowing lip where
    the far edge meets the painting. Returns (image, top) like rock_floor: the surface starts
    `top` units above the fighters' feet, so they stand on it rather than on its edge."""
    rng = np.random.default_rng(spec.get("seed", 7))
    top = int(spec.get("top", 14) * PX)
    H2 = h + top
    base = np.array(spec.get("base", (30, 34, 46)), np.float32)
    line = np.array(spec.get("line", (90, 220, 255)), np.float32)
    yv = np.linspace(0, 1, H2, dtype=np.float32)[:, None]
    # surface: lit near the far edge by the scene, darker toward the viewer
    shade = (1.25 - 0.55 * yv)
    tex = np.ones((H2, w, 3), np.float32) * base * shade[:, :, None]
    # brushed-metal grain
    grain = rng.normal(0, 1, (H2, w // 4 + 1)).astype(np.float32)
    grain = np.repeat(grain, 4, axis=1)[:, :w]
    grain = np.asarray(Image.fromarray(((grain * 18) + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32) - 128
    tex += grain[:, :, None] * 0.35
    im = Image.fromarray(np.clip(tex, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(im)
    lc = tuple(int(v) for v in line)
    # seams across the deck, closer together toward the far edge (perspective)
    for k in range(1, 9):
        y = int(H2 * (k / 9.0) ** 1.8)
        d.line([(0, y), (w, y)], fill=lc + (int(28 + 7 * k),), width=2)
    # seams running to a vanishing point far above the deck
    cx, vy = w / 2, -H2 * 2.6
    for k in range(-22, 23):
        xb = cx + k * 150 * PX / 5.53
        xt = cx + (xb - cx) * (0 - vy) / (H2 - vy)
        d.line([(xt, 0), (xb, H2)], fill=lc + (40,), width=2)
    # glowing lip along the far edge
    g = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).rectangle([0, 0, w, 6], fill=lc + (230,))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(7)))
    ImageDraw.Draw(im).line([(0, 1), (w, 1)], fill=lc + (255,), width=3)
    # soft shadow just under the lip, so the deck reads as a raised surface
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([0, 8, w, 8 + int(1.2 * PX)], fill=(0, 0, 0, 70))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4)))
    return im, top

def rock_floor(img, w, h, spec):
    """A ground the fighters stand on, for paintings whose view has none (e.g. a far valley
    below the feet): the painting's own rock, re-laid as a near ledge (random overlapping
    blocks, flipped and blended), with a ragged top edge lit by the scene's glow."""
    rng = np.random.default_rng(spec.get("seed", 5))
    x0, y0, x1, y1 = spec["src"]
    src = np.asarray(img.convert("RGB"), np.float32)[y0:y1, x0:x1]
    top = int(spec.get("top", 10) * PX)
    B, O = 72, 18
    H2 = h + top
    acc = np.zeros((H2 + B, w + B, 3), np.float32); ws = np.zeros((H2 + B, w + B, 1), np.float32)
    ramp = np.minimum(np.minimum(np.arange(B) + 1, B - np.arange(B)), O).astype(np.float32) / O
    wb = (ramp[:, None] * ramp[None, :])[:, :, None]
    sh, sw = src.shape[:2]
    for by in range(0, H2, B - O):
        for bx in range(0, w, B - O):
            yy, xx = rng.integers(0, sh - B), rng.integers(0, sw - B)
            blk = src[yy:yy + B, xx:xx + B]
            if rng.random() < 0.5: blk = blk[:, ::-1]
            acc[by:by + B, bx:bx + B] += blk * wb; ws[by:by + B, bx:bx + B] += wb
    tex = (acc / np.maximum(ws, 1e-3))[:H2, :w]
    # shading: a touch lighter at the lip (lit by the scene), darker toward the viewer
    yv = np.linspace(0, 1, H2, dtype=np.float32)[:, None, None]
    tex *= (spec.get("dark", 0.8) * (1.08 - 0.45 * yv))
    # ragged top edge (smooth noise), soft
    nx = np.linspace(0, 1, w, dtype=np.float32)
    edge = np.zeros(w, np.float32)
    for f, amp in ((3, 0.5), (7, 0.3), (17, 0.15), (41, 0.05)):
        ph = rng.random() * 6.283
        edge += amp * np.sin(nx * f * 6.283 + ph)
    edge = top * (0.45 + 0.22 * edge)
    rows = np.arange(H2, dtype=np.float32)[:, None]
    alpha = np.clip((rows - edge[None, :]) / 6.0, 0, 1)
    # rim light along the lip
    rim = np.clip(1 - (rows - edge[None, :]) / (2.2 * PX), 0, 1) * (alpha > 0)
    rc = np.array(spec.get("rim", (255, 110, 40)), np.float32)
    tex = tex + rim[:, :, None] * rc * spec.get("rim_k", 0.35)
    out = np.dstack([np.clip(tex, 0, 255), alpha * 255]).astype(np.uint8)
    im = Image.fromarray(out, "RGBA")
    # a few glowing cracks
    gl = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(gl)
    for _ in range(spec.get("cracks", 0)):
        x = rng.integers(0, w); y = rng.integers(top + 10, H2 - 10); pts = [(x, y)]
        for _ in range(rng.integers(4, 9)):
            x += rng.integers(-90, 90); y += rng.integers(-10, 16); pts.append((x, y))
        d.line(pts, fill=tuple(int(v) for v in rc) + (170,), width=5)
    glow = gl.filter(ImageFilter.GaussianBlur(5))
    im.alpha_composite(Image.fromarray((np.asarray(glow).astype(np.float32) * [1, 1, 1, 0.8]).astype(np.uint8), "RGBA"))
    im.alpha_composite(gl)
    a_ = np.asarray(im).copy(); a_[:, :, 3] = (alpha * 255).astype(np.uint8)
    return Image.fromarray(a_, "RGBA"), top

def lens_streak(W, H, spots, col=(150, 205, 255), size=1.0):
    """anamorphic lens flare: a thin bright line across the picture with a small hot core (additive)"""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); I = np.zeros((H, W), np.float32); C = I.copy()
    for x, y, k in spots:
        dx, dy = np.abs(xx - x) / size, np.abs(yy - y) / size
        I += k * (.80 * np.exp(-dx / 330) * np.exp(-(dy / 3.2) ** 2) + .30 * np.exp(-dx / 210) * np.exp(-dy / 11)); C += k * np.exp(-(dx ** 2 + (dy * 1.6) ** 2) / 700)
    al = np.clip(I + C, 0, 1); hot = np.clip(C * 1.2 + (I > .6) * .3, 0, 1)[..., None]
    rgb = np.float32(col) * (1 - hot) + 255 * hot
    return Image.fromarray(np.dstack([np.where((al > .012)[..., None], rgb, 0), np.where(al > .012, al * 255, 0)]).astype(np.uint8), "RGBA")

# ── the stages ──
def spec_ledger(img, a):
    core = mask_white(a, 0.86, 0.45) * 1.0
    data = mask_cyan(a, 0.45)
    return dict(
        title="On the Ledger", gy=1228, floor=None, refl=40,
        deck=dict(base=(22, 34, 52), line=(80, 230, 255), top=14, seed=21),
        pulses=[("cores", overlay(img, core, blur=14, gain=1.3), 90, 30, 165),
                ("chains", overlay(img, data * 0.8, blur=0), 140, 0, 120)],
        drift=[("rain", datarain(2576, 1438, (90, 230, 255), 7), (0, 0.35), 0.6, 150),
               ("sparks", particles(2576, 1438, 110, (120, 235, 255), 8, 1.0, 2.6), (0.05, -0.25), 0.8, 220)],
        flashes=[],
    )

def spec_genesis(img, a):
    H, W = a.shape[:2]
    lava = mask_fire(a, 0.5)
    bolt = mask_white(a, 0.7, 0.3) * region((H, W), (0.52, 0.12, 0.86, 0.78))
    return dict(
        title="Genesis Eruption", gy=1240, floor=None, refl=0,
        rock=dict(src=(420, 1150, 1150, 1330), top=16, dark=0.95, rim=(255, 105, 35), rim_k=0.5, cracks=0, seed=11),
        pulses=[("lava", overlay(img, lava, blur=10, gain=1.2), 70, 30, 200),
                ("lavacore", overlay(img, lava, blur=0), 46, 0, 110)],
        flashes=[("bolt", overlay(img, bolt, blur=0, gain=1.5), "bolt"),
                 ("boltglow", overlay(img, bolt, blur=40, gain=2.0), "bolt")],
        drift=[("embers", particles(2576, 1438, 170, (255, 150, 50), 3, 1.0, 3.2), (0.08, -0.55), 0.75, 255),
               ("ash", particles(2576, 1438, 120, (150, 140, 135), 4, 0.8, 2.0), (0.25, 0.18), 0.85, 130)],
    )

def spec_temple(img, a):
    H, W = a.shape[:2]
    fire = mask_fire(a, 0.55) * region((H, W), (0.5, 0.0, 0.95, 0.82))
    return dict(
        title="The Temple", gy=1240, floor=None, refl=18,
        pulses=[("lion", overlay(img, fire, blur=12, gain=1.2), 26, 30, 150),
                ("flame", overlay(img, fire, blur=0), 17, 0, 90)],
        flashes=[],
        drift=[("embers", particles(2576, 1438, 120, (255, 175, 70), 11, 1.0, 3.0), (0.05, -0.5), 0.75, 255)],
    )

def spec_gates(img, a):
    fire = mask_fire(a, 0.5)
    return dict(
        title="Gates of Gehenna", gy=1240, floor=None, refl=0,
        pulses=[("rift", overlay(img, fire, blur=16, gain=1.3), 60, 40, 220),
                ("lava", overlay(img, fire, blur=0), 38, 0, 120)],
        flashes=[],
        drift=[("embers", particles(2576, 1438, 220, (255, 140, 45), 5, 1.0, 3.0), (0.1, -0.6), 0.75, 255),
               ("smoke", smoke(2576, 1438, 6), (-0.15, 0), 0.7, 255)],
    )

def spec_horizon(img, a):
    disc = mask_bright(a, 0.62) * (1 - mask_white(a, 0.97, 0.05) * 0)
    w = mask_white(a, 0.72, 0.35)
    big = np.asarray(Image.fromarray((w * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5))).astype(np.float32) / 255
    stars = np.clip(w - big * 1.6, 0, 1) * (big < 0.35)      # only small points of light: the stars
    return dict(
        title="Event Horizon", gy=1222, floor=None, refl=40,
        deck=dict(base=(40, 36, 44), line=(255, 170, 90), top=14, seed=22),
        pulses=[("disc", overlay(img, disc, blur=18, gain=1.2), 110, 25, 150),
                ("jets", overlay(img, mask_white(a, 0.8, 0.25), blur=4, gain=1.5), 64, 0, 170)],
        twinkle=("stars", img, stars),
        flashes=[],
        drift=[("dust", particles(2576, 1438, 90, (255, 200, 150), 9, 0.8, 2.0), (-0.3, 0.05), 0.9, 160)],
    )

def spec_heaven(img, a):
    H, W = a.shape[:2]
    rays = mask_white(a, 0.93, 0.2) * region((H, W), (0.2, 0.0, 0.8, 0.75))
    gold = mask_fire(a, 0.7) * region((H, W), (0.25, 0.05, 0.75, 0.8))
    return dict(
        title="Heaven's Gates", gy=1240, floor=None, refl=30,
        pulses=[("rays", overlay(img, rays, blur=24, gain=1.0), 140, 0, 55),
                ("gold", overlay(img, gold, blur=8, gain=1.2), 70, 0, 70)],
        flashes=[],
        drift=[("sparkles", particles(2576, 1438, 140, (255, 240, 200), 12, 0.8, 2.2), (0.04, -0.3), 0.75, 230),
               ("mist", smoke(2576, 1438, 13, col=(255, 245, 240), amax=22), (0.12, 0), 0.7, 255)],
    )

def spec_mempool(img, a):
    H, W = a.shape[:2]      # the last 83 rows of the picture are the same floor, continued towards the viewer
    signs = mask_cyan(a, 0.55) * region((H, W), (0.0, 0.0, 1.0, 0.27))
    lights = mask_white(a, 0.88, 0.3) * region((H, W), (0.0, 0.30, 1.0, 0.58))
    h, s, v = hsv(a); neon = smooth(v, 0.55, 0.85) * smooth(s, 0.18, 0.4) * smooth(h, 160, 175) * (1 - smooth(h, 290, 310))
    return dict(
        title="Mempool Station", gy=1220, floor=None, refl=35,
        pulses=[("signs", overlay(img, signs, blur=10, gain=1.3), 60, 20, 170),
                ("lights", overlay(img, lights, blur=14, gain=1.2), 11, 40, 150),
                ("network", overlay(img, mask_cyan(a, 0.6) * region((H, W), (0.52, 0.62, 0.83, 0.81)), blur=6, gain=1.4), 40, 0, 150),
                ("globe", overlay(img, neon * region((H, W), (0.915, 0.53, 0.97, 0.625)), blur=6, gain=1.5), 54, 0, 190),
                ("tracks", overlay(img, neon * region((H, W), (0.0, 0.80, 1.0, 0.945)), blur=6, gain=1.3), 84, 0, 160),
                ("sparks", overlay(img, mask_fire(a, 0.6) * (region((H, W), (0.195, 0.47, 0.245, 0.59)) + region((H, W), (0.785, 0.55, 0.825, 0.64)) + region((H, W), (0.215, 0.83, 0.235, 0.86)) + region((H, W), (0.855, 0.82, 0.90, 0.87))), blur=3, gain=1.3), 7, 0, 170)],
        flashes=[],
        drift=[("rain", datarain(W, H, (90, 255, 160), 41), (0, 0.4), 0.6, 110),
               ("dust", particles(W, H, 70, (170, 230, 255), 42, 0.8, 1.8), (0.1, -0.05), 0.8, 150)],
    )

def spec_prayer(img, a):
    H, W = a.shape[:2]
    fires = mask_fire(a, 0.55) * (region((H, W), (0.070, 0.565, 0.112, 0.67)) + region((H, W), (0.895, 0.565, 0.935, 0.67)) + region((H, W), (0.202, 0.195, 0.232, 0.26)) + region((H, W), (0.774, 0.20, 0.804, 0.262)) + region((H, W), (0.350, 0.485, 0.370, 0.53)) + region((H, W), (0.422, 0.46, 0.440, 0.515)) + region((H, W), (0.385, 0.47, 0.394, 0.495)) + region((H, W), (0.608, 0.485, 0.625, 0.54)) + region((H, W), (0.338, 0.28, 0.35, 0.315)) + region((H, W), (0.649, 0.28, 0.66, 0.315)))
    sky = mask_bright(a, 0.84) * region((H, W), (0.38, 0.0, 0.62, 0.06))
    return dict(
        title="Samson's Last Prayer", gy=1246, floor=None, refl=0,
        pulses=[("fires", overlay(img, fires, blur=0), 15, 0, 110),
                ("sky", overlay(img, sky, blur=30, gain=1.0), 200, 0, 70)],
        flashes=[],
        drift=[("dust", smoke(W, H, 321, col=(222, 196, 158), amax=38), (0.25, 0), 0.75, 255),
               ("motes", particles(W, H, 120, (255, 228, 176), 322, 0.8, 1.9), (0.1, 0.1), 0.85, 190)],
    )

def spec_desert(img, a):
    H, W = a.shape[:2]
    sun = mask_bright(a, 0.85) * region((H, W), (0.35, 0.0, 1.0, 0.4))
    return dict(
        title="Desert Storm", gy=1240, floor=None, refl=0,
        pulses=[("sun", overlay(img, sun, blur=24, gain=1.0), 160, 0, 70)],
        flashes=[],
        drift=[("dust", smoke(2576, 1438, 51, col=(200, 170, 120), amax=60), (0.9, 0), 0.75, 255),
               ("sand", particles(2576, 1438, 160, (215, 185, 135), 52, 0.7, 1.8, streak=6), (1.6, 0.1), 0.85, 200)],
    )

def spec_eden(img, a):
    H, W = a.shape[:2]
    gold = mask_fire(a, 0.62) * region((H, W), (0.0, 0.0, 1.0, 0.75))
    tree = mask_bright(a, 0.75) * region((H, W), (0.39, 0.02, 0.63, 0.4))
    water = mask_cyan(a, 0.6) * region((H, W), (0.4, 0.5, 0.8, 0.75))
    return dict(
        title="Garden of Eden", gy=650, floor=None, refl=25,
        pulses=[("vines", overlay(img, gold, blur=6, gain=1.3), 80, 0, 120),
                ("tree", overlay(img, tree, blur=12, gain=1.0), 120, 0, 45),
                ("lilies", overlay(img, water, blur=6, gain=1.2), 60, 0, 90)],
        flashes=[],
        drift=[("fireflies", particles(W, H, 70, (255, 240, 160), 61, 0.7, 1.6), (0.05, -0.12), 0.75, 230),
               ("petals", particles(W, H, 30, (255, 200, 220), 62, 1.0, 1.8, streak=4), (0.25, 0.2), 0.85, 200)],
    )

def spec_sinai(img, a):
    H, W = a.shape[:2]
    tablets = mask_cyan(a, 0.55) * region((H, W), (0.42, 0.05, 0.5, 0.15))
    peak = mask_fire(a, 0.55) * region((H, W), (0.35, 0.1, 0.65, 0.3))
    fires = mask_fire(a, 0.55) * region((H, W), (0.3, 0.55, 0.75, 0.9))
    return dict(
        title="Mount Sinai", gy=1240, floor=None, refl=0,
        pulses=[("tablets", overlay(img, tablets, blur=14, gain=1.4), 90, 0, 170),
                ("peak", overlay(img, peak, blur=8, gain=1.2), 40, 10, 120),
                ("fires", overlay(img, fires, blur=0), 17, 0, 100)],
        flashes=[],
        drift=[("smoke", smoke(W, H, 71, col=(70, 62, 58), amax=70), (-0.2, 0), 0.7, 255),
               ("embers", particles(W, H, 90, (255, 170, 70), 72, 1.0, 2.6), (0.05, -0.45), 0.8, 230)],
    )

def spec_babylon(img, a):
    H, W = a.shape[:2]
    fires = mask_fire(a, 0.55) * region((H, W), (0.0, 0.55, 1.0, 0.9))
    return dict(
        title="Tower of Babylon", gy=1240, floor=None, refl=0,
        pulses=[("fires", overlay(img, fires, blur=0), 17, 0, 110),
                ("glow", overlay(img, fires, blur=18, gain=1.2), 50, 20, 120)],
        flashes=[],
        drift=[("dust", smoke(W, H, 81, col=(215, 190, 150), amax=45), (0.5, 0), 0.75, 255),
               ("embers", particles(W, H, 60, (255, 175, 80), 82, 1.0, 2.4), (0.05, -0.4), 0.85, 220)],
    )

def spec_egypt(img, a):
    H, W = a.shape[:2]
    fires = mask_fire(a, 0.55) * region((H, W), (0.25, 0.5, 0.65, 0.8))
    return dict(
        title="Sands of Egypt", gy=1240, floor=None, refl=0,
        pulses=[("fires", overlay(img, fires, blur=0), 17, 0, 110),
                ("glow", overlay(img, fires, blur=18, gain=1.2), 50, 20, 120)],
        flashes=[],
        drift=[("sand", particles(W, H, 150, (225, 195, 140), 91, 0.7, 1.8, streak=6), (1.4, 0.05), 0.85, 190),
               ("dust", smoke(W, H, 92, col=(220, 195, 150), amax=40), (0.6, 0), 0.75, 255)],
    )

def spec_ayinsoph(img, a):
    H, W = a.shape[:2]
    core = mask_white(a, 0.9, 0.25) * region((H, W), (0.3, 0.1, 0.7, 0.75))
    glyphs = mask_fire(a, 0.6) * region((H, W), (0.15, 0.0, 0.85, 0.82))
    floor = mask_fire(a, 0.55) * region((H, W), (0.1, 0.8, 0.9, 0.95))
    return dict(
        title="Ayin Soph", gy=1250, floor=None, refl=30,
        pulses=[("light", overlay(img, core, blur=26, gain=1.1), 150, 0, 80),
                ("glyphs", overlay(img, glyphs, blur=6, gain=1.3), 90, 20, 110),
                ("floor", overlay(img, floor, blur=4, gain=1.2), 70, 35, 90)],
        flashes=[],
        drift=[("motes", particles(W, H, 120, (255, 228, 160), 101, 0.7, 2.0), (0.03, -0.25), 0.75, 230),
               ("stars", particles(W, H, 80, (210, 225, 255), 102, 0.5, 1.4), (0.08, 0), 0.6, 200)],
    )

def spec_sodom(img, a):
    H, W = a.shape[:2]
    city = mask_fire(a, 0.55) * region((H, W), (0.55, 0.38, 1.0, 0.72))
    braziers = mask_fire(a, 0.6) * (region((H, W), (0.04, 0.52, 0.13, 0.7)) + region((H, W), (0.86, 0.52, 0.96, 0.7)))
    angels = mask_white(a, 0.86, 0.3) * region((H, W), (0.47, 0.0, 0.96, 0.5))
    return dict(
        title="Sodom & Gomorrah", gy=1250, floor=None, refl=0,
        pulses=[("city", overlay(img, city, blur=10, gain=1.3), 23, 20, 150),
                ("braziers", overlay(img, braziers, blur=0), 13, 0, 120),
                ("angels", overlay(img, angels, blur=22, gain=1.1), 120, 0, 70)],
        flashes=[],
        drift=[("smoke", smoke(W, H, 111, col=(60, 48, 42), amax=70), (-0.3, 0), 0.7, 255),
               ("embers", particles(W, H, 110, (255, 160, 60), 112, 1.0, 2.6), (0.15, -0.5), 0.85, 230)],
    )

def spec_jericho(img, a):
    H, W = a.shape[:2]
    ark = mask_fire(a, 0.6) * region((H, W), (0.08, 0.5, 0.19, 0.63))
    fires = mask_fire(a, 0.6) * (region((H, W), (0.0, 0.45, 0.05, 0.57)) + region((H, W), (0.26, 0.25, 0.34, 0.34)))
    sun = mask_bright(a, 0.85) * region((H, W), (0.0, 0.0, 0.35, 0.35))
    return dict(
        title="The Walls of Jericho", gy=1240, floor=None, refl=0,
        pulses=[("ark", overlay(img, ark, blur=8, gain=1.3), 70, 20, 150),
                ("fires", overlay(img, fires, blur=0), 15, 0, 110),
                ("sun", overlay(img, sun, blur=26, gain=1.0), 160, 0, 60)],
        flashes=[],
        drift=[("dust", smoke(W, H, 121, col=(205, 180, 140), amax=60), (0.5, 0), 0.75, 255),
               ("debris", particles(W, H, 70, (150, 120, 90), 122, 1.4, 3.0, streak=3), (0.05, 0.6), 0.85, 210)],
    )

def spec_redsea(img, a):
    """The living sea: walls of water, storm and light moved on the graphics card (tools/stagefx.py)"""
    import stagefx as F, cv2
    H, W = a.shape[:2]; rgb = np.asarray(img.convert("RGB"))
    bolt = mask_white(a, 0.75, 0.35) * (region((H, W), (0.36, 0.1, 0.45, 0.22)) + region((H, W), (0.68, 0.16, 0.75, 0.26)))
    # the sky without its two painted bolts (they are drawn by the flashes instead, so they strike rather than hang)
    calm = cv2.inpaint(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), cv2.dilate((bolt > .10).astype(np.uint8), np.ones((7, 7), np.uint8)), 7, cv2.INPAINT_TELEA)
    P = lambda *pts: F.poly((H, W), pts)
    left = P((0,236),(180,205),(330,190),(560,185),(700,250),(800,330),(900,360),(1010,365),(1080,350),(1190,425),(1330,425),(1400,475),(1500,500),(1580,525),(1586,610),(1520,630),(1400,655),(1345,700),(1330,760),(1225,790),(1190,815),(1120,838),(1010,850),(880,868),(800,905),(765,945),(745,935),(748,880),(716,808),(560,822),(478,832),(330,868),(215,806),(150,792),(95,758),(0,752))
    right = P((1592,520),(1650,470),(1740,430),(1850,375),(1950,330),(2060,285),(2120,225),(2250,205),(2420,215),(2576,185),(2576,868),(2480,872),(2400,884),(2290,925),(2210,985),(2060,985),(1960,1000),(1800,985),(1850,945),(1760,912),(1660,893),(1720,865),(1850,842),(1800,805),(1745,785),(1735,755),(1640,705),(1585,680),(1566,650),(1600,620))
    moses = P((505,612),(560,628),(585,608),(628,606),(655,630),(688,556),(716,564),(706,662),(668,782),(656,780),(660,850),(552,856),(530,808),(492,776),(512,728),(544,690),(534,650))
    rock = P((1775,900),(1850,846),(1920,828),(2005,860),(2042,882),(1995,912),(1850,922))
    rock2 = P((1215,790),(1270,770),(1330,790),(1335,812),(1215,812))
    solid = cv2.dilate(np.clip(moses + rock + rock2, 0, 1), np.ones((7, 7), np.uint8))
    water = np.clip(left + right, 0, 1) * (1 - solid); water = cv2.GaussianBlur(cv2.erode(water, np.ones((3, 3), np.uint8)), (0, 0), 2.2) * (1 - solid)
    sky = P((0,0),(2576,0),(2576,175),(2420,190),(2250,175),(2110,200),(2050,262),(1940,308),(1850,350),(1740,405),(1650,445),(1590,490),(1500,475),(1410,450),(1330,400),(1200,395),(1090,320),(1010,335),(900,330),(810,300),(720,200),(570,130),(330,150),(180,175),(0,205))
    sky = cv2.GaussianBlur(cv2.erode(sky, np.ones((5, 5), np.uint8)), (0, 0), 7) * (1 - np.clip(water * 3, 0, 1))
    g = [(120,560,20,-42),(260,420,28,-46),(450,430,52,-34),(330,640,18,-30),(560,300,62,18),(300,255,46,10),(680,330,74,60),(790,440,34,118),(830,560,20,150),(940,470,26,168),(1000,600,22,172),(1070,560,16,150),(960,720,30,120),(1080,740,64,26),(1200,760,42,8),
         (650,560,-20,46),(730,680,-26,52),(600,740,22,14),(800,810,30,6),(1000,820,34,4),(1130,440,18,70),(1220,560,-10,-30),(1330,620,14,40),(1400,560,4,84),(1470,580,6,70),(250,790,6,-34),(60,680,16,-16)]
    h = [(2480,520,-20,-40),(2330,460,-34,-44),(2420,330,-46,-6),(2230,300,-58,22),(2120,360,-62,66),(2010,440,-26,128),(1900,520,-12,166),(1840,620,-8,160),(1950,640,-4,120),(1860,740,-50,30),(1760,740,-46,14),(2090,560,26,40),(2060,700,20,44),(2200,660,-14,-34),(2350,680,-18,-30),
         (1690,520,-4,96),(1640,560,-4,84),(1730,620,-10,60),(2100,860,-30,6),(1950,960,-26,10),(2250,850,-24,-10),(2420,840,-10,-32)]
    s_ = [(100,80,9,1),(500,90,12,-2),(800,60,14,2),(900,250,12,3),(1100,200,13,-3),(1250,130,16,-8),(1400,60,24,-8),(1600,40,26,2),(1800,90,20,16),(1840,200,2,22),(1720,300,-18,14),(1560,350,-22,2),(1380,320,-20,-10),(1280,240,-8,-20),(1560,200,4,2),(2050,120,12,4),(2350,100,10,2),(1150,350,10,4),(1550,440,8,0)]
    # what stands in front of the far vapor: Moses and the rocks he stands on
    front = np.clip(moses + P((0,752),(95,758),(215,806),(330,868),(478,832),(560,822),(716,808),(748,880),(745,960),(840,1020),(700,1060),(0,1100)), 0, 1)
    U, V = F.flow(rgb, [(left * (1 - solid), g, .85), (right * (1 - solid), h, .85), (sky * (1 - np.clip(water * 2, 0, 1)), s_, .55)])
    glow = cv2.resize(np.clip((np.asarray(img.convert("L")).astype(np.float32) / 255 - .34) / .4, 0, 1), (W // F.DS, H // F.DS), interpolation=cv2.INTER_AREA) * cv2.GaussianBlur(P((880,120),(1220,130),(1230,380),(900,360)), (0, 0), 16)
    enc = lambda x: .50196 + x / F.VMAX / 2
    data = [(900, 0, F.pack(enc(U), enc(V), water)), (900, 1, F.pack(sky, glow, cv2.GaussianBlur(front, (0, 0), .8))), (900, 2, F.tiling_noise())]
    spots = [(300,800,.9),(200,790,.6),(790,900,.55),(1100,790,.8),(960,800,.6),(1850,770,.75),(2330,900,.95),(2230,960,.6),(640,250,.75),(1130,400,.5),(2100,300,.75),(1480,610,.35),(1650,700,.35),(2480,870,.7)]
    em = np.zeros((1, 16, 4), np.uint8); em[..., 3] = 255
    for i, (x, y, pw) in enumerate(spots): em[0, i, :3] = round(x / W * 255), round(y / H * 255), round(pw * 255)
    data.append((900, 3, np.repeat(np.repeat(em, 8, 0), 8, 1)))
    light = (1062 / W, 205 / H)
    vapor = lambda dens, drift, mid, half, size, col, shade, behind=0: ("vapor", [W / H, dens, light[0], light[1], drift, mid, half, size, *col, shade, behind], (900, 2), (900, 1) if behind else None)
    return dict(
        title="Splitting The Red Sea", gy=1250, floor=None, refl=0,
        base=Image.fromarray(cv2.cvtColor(calm, cv2.COLOR_BGR2RGB)), data=data,
        living=("living", [light[0], light[1], 2.5, 6.5, W, H, 1, 1, 1.0, .95, .78], (900, 0), (900, 1)),
        pulses=[],
        flashes=[("bolt", overlay(img, bolt, blur=0, gain=1.6), "bolt"),
                 ("boltglow", overlay(img, bolt, blur=40, gain=2.0), "bolt"),
                 ("streak", lens_streak(W, H, [(1050, 205, 1.0), (1830, 285, .8)]), "bolt")],
        veils=[("farvapor", vapor(1.0, .020, .52, .085, 1.0, (.62, .74, .76), .45, 1), (BG_DX, .3)),
               ("spray", ("spray", [W, H, len(spots), 70, .78, .88, .90, 560], (900, 3), None), (BG_DX, .3)),
               ("nearvapor", vapor(.55, .045, .73, .10, 1.5, (.66, .73, .74), .5), (.34, .4))],
        drift=[("droplets", particles(W, H, 110, (225, 240, 245), 131, 0.7, 1.7, streak=2), (0.6, 0.25), 0.8, 150)],
    )

def spec_lilith(img, a):
    H, W = a.shape[:2]
    lava = mask_fire(a, 0.55) * (region((H, W), (0.255, 0.40, 0.32, 0.76)) + region((H, W), (0.69, 0.19, 0.745, 0.76)) + region((H, W), (0.365, 0.43, 0.39, 0.55)) + region((H, W), (0.61, 0.43, 0.635, 0.55)))
    fires = mask_fire(a, 0.6) * (region((H, W), (0.04, 0.80, 0.13, 0.96)) + region((H, W), (0.87, 0.80, 0.96, 0.96)) + region((H, W), (0.13, 0.49, 0.18, 0.76)) + region((H, W), (0.82, 0.49, 0.87, 0.76)) + region((H, W), (0.39, 0.68, 0.43, 0.76)) + region((H, W), (0.575, 0.68, 0.61, 0.76)))
    runes = mask_fire(a, 0.5) * region((H, W), (0.12, 0.755, 0.88, 0.93))
    return dict(
        title="Lilith's Lair", gy=1250, floor=None, refl=0,
        pulses=[("lava", overlay(img, lava, blur=10, gain=1.3), 60, 20, 150),
                ("fires", overlay(img, fires, blur=0), 15, 0, 110),
                ("runes", overlay(img, runes, blur=8, gain=1.5), 130, 0, 190)],
        flashes=[],
        drift=[("smoke", smoke(W, H, 131, col=(70, 38, 34), amax=65), (-0.2, 0), 0.7, 255),
               ("embers", particles(W, H, 110, (255, 130, 50), 132, 1.0, 2.6), (0.08, -0.5), 0.85, 230)],
    )

def spec_cain(img, a):
    H, W = a.shape[:2]
    fires = mask_fire(a, 0.55) * (region((H, W), (0.155, 0.63, 0.21, 0.70)) + region((H, W), (0.82, 0.63, 0.87, 0.70)) + region((H, W), (0.408, 0.395, 0.437, 0.455)) + region((H, W), (0.70, 0.39, 0.73, 0.445)))
    sun = mask_bright(a, 0.80) * region((H, W), (0.60, 0.05, 0.84, 0.30))
    return dict(
        title="The Land of Cain", gy=1240, floor=None, refl=0,
        pulses=[("fires", overlay(img, fires, blur=0), 15, 0, 110),
                ("sun", overlay(img, sun, blur=26, gain=1.0), 190, 0, 60)],
        flashes=[],
        drift=[("dust", smoke(W, H, 151, col=(150, 126, 92), amax=45), (0.35, 0), 0.75, 255),
               ("chaff", particles(W, H, 80, (226, 200, 130), 152, 1.0, 2.2), (0.4, 0.12), 0.85, 210)],
    )

def spec_ark(img, a):
    import holyfx, cv2
    H, W = a.shape[:2]
    lamps = mask_fire(a, 0.5) * (region((H, W), (0.222, 0.43, 0.248, 0.50)) + region((H, W), (0.515, 0.215, 0.54, 0.25)) + region((H, W), (0.288, 0.235, 0.31, 0.275)) + region((H, W), (0.452, 0.40, 0.468, 0.43)) + region((H, W), (0.51, 0.40, 0.525, 0.43)) + region((H, W), (0.547, 0.395, 0.563, 0.43)))
    def bolt(pts, seed, w, forks=3):      # lightning over the sea, behind the clouds' edge
        rng = np.random.default_rng(seed); m = holyfx._bolt(pts, H, W, 0, 0, 1, rng, .13, w); p = np.float32(pts)
        for k in range(forks): q = p[1 + k % (len(p) - 1)]; s = rng.choice([-1, 1]); L = rng.uniform(40, 80); m = np.maximum(m, holyfx._bolt([q, q + [s * L * .7, L * .5], q + [s * L * 1.2, L]], H, W, 0, 0, 1, rng, .2, w * .55) * .8)
        return m
    m = np.maximum(bolt([(2010, 70), (1985, 125), (2030, 180), (2005, 262)], 3, 5), bolt([(1690, 60), (1720, 120), (1700, 190), (1735, 262)], 8, 4)); glow = np.clip(cv2.GaussianBlur(m, (0, 0), 14) * 5 + cv2.GaussianBlur(m, (0, 0), 4) * 2.4, 0, .9)
    al = np.maximum(m, glow); rgb = np.float32([120, 180, 255]) * (1 - m[..., None]) + 255 * m[..., None]; strike = Image.fromarray(np.dstack([rgb, al * 255]).round().astype(np.uint8), "RGBA")
    return dict(
        title="Noah's Ark", gy=1250, floor=None, refl=0,
        pulses=[("lamps", overlay(img, lamps, blur=0), 23, 0, 90),
                ("lampglow", overlay(img, lamps, blur=30, gain=1.6), 60, 30, 130)],
        flashes=[("strike", strike, "bolt")],
        drift=[("haze", smoke(W, H, 171, col=(120, 140, 150), amax=50), (-0.35, 0), 0.75, 255),
               ("rain", particles(W, H, 260, (190, 214, 228), 172, 0.7, 1.4, streak=26), (-1.6, 7.5), 0.85, 150)],
    )

def spec_frozen(img, a):
    H, W = a.shape[:2]
    sun = mask_bright(a, 0.84) * region((H, W), (0.56, 0.02, 0.76, 0.28))
    return dict(
        title="Frozen in Time", gy=1245, floor=None, refl=0,
        pulses=[("sun", overlay(img, sun, blur=26, gain=1.0), 210, 0, 60)],
        flashes=[],
        drift=[("haze", smoke(W, H, 181, col=(206, 220, 234), amax=55), (0.5, 0), 0.75, 255),
               ("snow", particles(W, H, 230, (240, 247, 255), 182, 1.2, 3.0), (0.5, 1.1), 0.85, 230)],
    )

def spec_apocalypse(img, a):
    H, W = a.shape[:2]
    lava = mask_fire(a, 0.66) * region((H, W), (0.40, 0.57, 0.61, 0.675))
    fires = mask_fire(a, 0.72) * (region((H, W), (0.08, 0.10, 0.14, 0.23)) + region((H, W), (0.23, 0.20, 0.305, 0.40)) + region((H, W), (0.38, 0.16, 0.44, 0.28)) + region((H, W), (0.58, 0.14, 0.635, 0.24)) + region((H, W), (0.67, 0.03, 0.78, 0.18)) + region((H, W), (0.735, 0.12, 0.825, 0.35)) + region((H, W), (0.055, 0.47, 0.12, 0.60)) + region((H, W), (0.23, 0.53, 0.29, 0.64)) + region((H, W), (0.70, 0.51, 0.76, 0.64)) + region((H, W), (0.875, 0.48, 0.95, 0.60)))
    neon = mask_cyan(a, 0.45) * region((H, W), (0.565, 0.42, 0.61, 0.53)); walk = mask_fire(a, 0.6) * region((H, W), (0.795, 0.48, 0.815, 0.515))
    return dict(
        title="Apocalypse Now", gy=1245, floor=None, refl=0,
        pulses=[("lava", overlay(img, lava, blur=10, gain=1.3), 70, 20, 150),
                ("fires", overlay(img, np.clip(fires, 0, 1), blur=0), 15, 0, 110),
                ("neon", overlay(img, neon, blur=5, gain=1.6), 13, 0, 200),
                ("walk", overlay(img, walk, blur=6, gain=1.6), 48, 0, 220)],
        flashes=[],
        drift=[("smoke", smoke(W, H, 191, col=(64, 38, 30), amax=70), (0.35, 0), 0.7, 255),
               ("embers", particles(W, H, 130, (255, 130, 45), 192, 1.0, 2.8), (0.2, -0.5), 0.85, 230)],
    )

def spec_sands(img, a):
    H, W = a.shape[:2]
    sun = mask_bright(a, 0.88) * region((H, W), (0.60, 0.0, 0.82, 0.18))
    return dict(
        title="Sands of Time", gy=1245, floor=None, refl=0,
        pulses=[("sun", overlay(img, sun, blur=24, gain=1.0), 170, 0, 60)],
        flashes=[],
        drift=[("dust", smoke(W, H, 201, col=(224, 192, 140), amax=50), (0.5, 0), 0.75, 255),
               ("sand", particles(W, H, 150, (250, 220, 160), 202, 0.7, 1.7), (1.4, 0.1), 0.85, 190)],
    )

def spec_throne(img, a):
    H, W = a.shape[:2]; h, s, v = hsv(a)
    green = smooth(h, 70, 95) * (1 - smooth(h, 185, 200)) * smooth(v, .42, .70); water = green * (region((H, W), (0.30, 0.47, 0.40, 0.70)) + region((H, W), (0.69, 0.57, 0.76, 0.67)) + region((H, W), (0.36, 0.65, 0.70, 0.70)))
    torch = np.clip(mask_fire(a, 0.55) * (region((H, W), (0.165, 0.37, 0.19, 0.44)) + region((H, W), (0.85, 0.36, 0.875, 0.43)) + region((H, W), (0.498, 0.50, 0.522, 0.56)) + region((H, W), (0.64, 0.50, 0.665, 0.56)) + region((H, W), (0.55, 0.42, 0.565, 0.46)) + region((H, W), (0.652, 0.42, 0.665, 0.46))), 0, 1); witch = mask_bright(a, 0.5) * smooth(s, .25, .45) * (region((H, W), (0.175, 0.56, 0.215, 0.65)) + region((H, W), (0.80, 0.56, 0.84, 0.65)))
    return dict(
        title="Samael's Throne", gy=1245, floor=None, refl=0,
        pulses=[("water", overlay(img, water, blur=12, gain=1.3), 120, 10, 120),
                ("torches", overlay(img, torch, blur=0), 15, 0, 110),
                ("witchfire", overlay(img, np.clip(witch, 0, 1), blur=9, gain=1.4), 40, 20, 170)],
        flashes=[],
        drift=[("smoke", smoke(W, H, 211, col=(34, 60, 54), amax=60), (-0.2, 0), 0.7, 255),
               ("wisps", particles(W, H, 80, (120, 240, 150), 212, 1.0, 2.4), (0.05, -0.35), 0.85, 210)],
    )

def spec_endtimes(img, a):
    H, W = a.shape[:2]
    fires = mask_fire(a, 0.55) * (region((H, W), (0.10, 0.61, 0.137, 0.71)) + region((H, W), (0.87, 0.61, 0.907, 0.71)) + region((H, W), (0.005, 0.375, 0.03, 0.425)) + region((H, W), (0.795, 0.345, 0.825, 0.39)))
    sun = mask_bright(a, 0.78) * region((H, W), (0.0, 0.0, 0.26, 0.24))
    return dict(
        title="End of Times", gy=1245, floor=None, refl=0,
        pulses=[("fires", overlay(img, fires, blur=0), 15, 0, 110),
                ("sun", overlay(img, sun, blur=28, gain=1.0), 200, 0, 60)],
        flashes=[],
        drift=[("smoke", smoke(W, H, 221, col=(120, 110, 98), amax=48), (0.3, 0), 0.75, 255),
               ("ash", particles(W, H, 110, (214, 200, 182), 222, 0.9, 2.2), (0.15, 0.35), 0.85, 190)],
    )

def spec_sheba(img, a):
    H, W = a.shape[:2]
    fires = mask_fire(a, 0.6) * (region((H, W), (0.05, 0.635, 0.095, 0.68)) + region((H, W), (0.91, 0.63, 0.95, 0.68)) + region((H, W), (0.715, 0.40, 0.735, 0.425)))
    sun = mask_bright(a, 0.86) * region((H, W), (0.10, 0.10, 0.28, 0.27))
    return dict(
        title="Land of Sheba", gy=1245, floor=None, refl=0,
        pulses=[("fires", overlay(img, fires, blur=0), 15, 0, 110),
                ("sun", overlay(img, sun, blur=26, gain=1.0), 190, 0, 60)],
        flashes=[],
        drift=[("dust", smoke(W, H, 231, col=(230, 194, 136), amax=44), (0.35, 0), 0.75, 255),
               ("motes", particles(W, H, 90, (255, 222, 150), 232, 0.8, 1.9), (0.3, -0.1), 0.85, 190)],
    )

def spec_bethel(img, a):
    H, W = a.shape[:2]; h, sat, v = hsv(a)
    fires = mask_fire(a, 0.55) * (region((H, W), (0.18, 0.53, 0.222, 0.60)) + region((H, W), (0.782, 0.54, 0.822, 0.60)) + region((H, W), (0.32, 0.41, 0.36, 0.45)) + region((H, W), (0.65, 0.41, 0.686, 0.45)) + region((H, W), (0.424, 0.60, 0.446, 0.64)) + region((H, W), (0.554, 0.60, 0.577, 0.64)))
    sun = mask_bright(a, 0.86) * region((H, W), (0.05, 0.12, 0.30, 0.30)); calf = smooth(v, .58, .86) * smooth(sat, .30, .5) * region((H, W), (0.45, 0.46, 0.545, 0.62))      # the gold answers the fires
    return dict(
        title="The Temple and The Calf", gy=1245, floor=None, refl=0,
        pulses=[("fires", overlay(img, fires, blur=0), 15, 0, 110),
                ("calf", overlay(img, calf, blur=5, gain=1.1), 96, 0, 120),
                ("sun", overlay(img, sun, blur=26, gain=1.0), 190, 0, 60)],
        flashes=[],
        drift=[("dust", smoke(W, H, 241, col=(226, 198, 150), amax=44), (0.35, 0), 0.75, 255),
               ("motes", particles(W, H, 90, (255, 222, 150), 242, 0.8, 1.9), (0.3, -0.1), 0.85, 190)],
    )

def spec_den(img, a):
    H, W = a.shape[:2]
    fires = mask_fire(a, 0.55) * (region((H, W), (0.18, 0.60, 0.22, 0.67)) + region((H, W), (0.782, 0.60, 0.822, 0.67)) + region((H, W), (0.245, 0.235, 0.264, 0.272)) + region((H, W), (0.408, 0.42, 0.428, 0.446)) + region((H, W), (0.515, 0.41, 0.543, 0.444)))
    sun = mask_bright(a, 0.86) * region((H, W), (0.0, 0.0, 0.24, 0.22))
    return dict(
        title="Samson's Den", gy=1245, floor=None, refl=0,
        pulses=[("fires", overlay(img, fires, blur=0), 15, 0, 110),
                ("sun", overlay(img, sun, blur=28, gain=1.0), 190, 0, 60)],
        flashes=[],
        drift=[("dust", smoke(W, H, 251, col=(228, 194, 138), amax=44), (0.35, 0), 0.75, 255),
               ("chaff", particles(W, H, 110, (255, 220, 130), 252, 0.8, 1.9, streak=3), (0.7, 0.08), 0.85, 180)],
    )

def spec_cush(img, a):
    H, W = a.shape[:2]
    fires = mask_fire(a, 0.55) * (region((H, W), (0.16, 0.51, 0.216, 0.635)) + region((H, W), (0.79, 0.52, 0.85, 0.635)))
    sun = mask_bright(a, 0.88) * region((H, W), (0.70, 0.16, 0.835, 0.36))
    return dict(
        title="Land of Cush", gy=1245, floor=None, refl=0,
        pulses=[("fires", overlay(img, fires, blur=0), 15, 0, 110),
                ("sun", overlay(img, sun, blur=26, gain=1.0), 190, 0, 64)],
        flashes=[],
        drift=[("sand", particles(W, H, 120, (236, 200, 140), 261, 0.7, 1.7, streak=5), (-0.9, 0.05), 0.85, 180),
               ("motes", particles(W, H, 80, (255, 222, 150), 262, 0.8, 1.9), (-0.25, -0.1), 0.85, 190)],
    )

def spec_gath(img, a):
    H, W = a.shape[:2]
    fires = mask_fire(a, 0.55) * (region((H, W), (0.034, 0.58, 0.088, 0.68)) + region((H, W), (0.912, 0.58, 0.967, 0.68)) + region((H, W), (0.41, 0.345, 0.431, 0.378)) + region((H, W), (0.278, 0.555, 0.307, 0.602)) + region((H, W), (0.325, 0.53, 0.344, 0.565)) + region((H, W), (0.418, 0.53, 0.438, 0.56)))
    sky = mask_bright(a, 0.86) * region((H, W), (0.0, 0.0, 0.48, 0.20))
    return dict(
        title="Land of Gath", gy=1245, floor=None, refl=0,
        pulses=[("fires", overlay(img, fires, blur=0), 15, 0, 110),
                ("break", overlay(img, sky, blur=28, gain=1.0), 210, 0, 54)],
        flashes=[],
        drift=[("smoke", smoke(W, H, 271, col=(126, 118, 108), amax=48), (0.35, 0), 0.75, 255),
               ("ash", particles(W, H, 100, (210, 200, 186), 272, 0.9, 2.1), (0.2, 0.3), 0.85, 180)],
    )

def spec_revolt(img, a):
    H, W = a.shape[:2]
    fires = mask_fire(a, 0.55) * (region((H, W), (0.085, 0.585, 0.122, 0.685)) + region((H, W), (0.354, 0.58, 0.384, 0.67)) + region((H, W), (0.218, 0.265, 0.265, 0.345)) + region((H, W), (0.338, 0.49, 0.37, 0.55)) + region((H, W), (0.855, 0.285, 0.898, 0.345)))
    sky = mask_bright(a, 0.86) * region((H, W), (0.16, 0.0, 0.42, 0.22))
    return dict(
        title="Maccabean Revolt", gy=1245, floor=None, refl=0,
        pulses=[("fires", overlay(img, fires, blur=0), 15, 0, 110),
                ("break", overlay(img, sky, blur=28, gain=1.0), 210, 0, 58)],
        flashes=[],
        drift=[("smoke", smoke(W, H, 281, col=(132, 122, 110), amax=46), (0.4, 0), 0.75, 255),
               ("ash", particles(W, H, 110, (214, 202, 186), 282, 0.9, 2.1), (0.3, 0.25), 0.85, 180)],
    )

def spec_palace(img, a):
    H, W = a.shape[:2]
    fires = mask_fire(a, 0.55) * (region((H, W), (0.134, 0.59, 0.174, 0.665)) + region((H, W), (0.826, 0.585, 0.866, 0.665)) + region((H, W), (0.362, 0.515, 0.403, 0.545)) + region((H, W), (0.598, 0.515, 0.639, 0.545)))
    gold = mask_fire(a, 0.6) * region((H, W), (0.455, 0.33, 0.545, 0.615))
    return dict(
        title="King Solomon's Palace", gy=1245, floor=None, refl=14,
        pulses=[("fires", overlay(img, fires, blur=0), 15, 0, 110),
                ("gold", overlay(img, gold, blur=14, gain=1.0), 170, 0, 54)],
        flashes=[],
        drift=[("incense", smoke(W, H, 291, col=(226, 212, 186), amax=36), (0.15, 0), 0.75, 255),
               ("motes", particles(W, H, 110, (255, 226, 160), 292, 0.8, 1.9), (0.12, -0.12), 0.85, 190)],
    )

def spec_shaul(img, a):
    H, W = a.shape[:2]
    fires = mask_fire(a, 0.55) * (region((H, W), (0.088, 0.56, 0.13, 0.645)) + region((H, W), (0.872, 0.565, 0.914, 0.645)) + region((H, W), (0.204, 0.33, 0.219, 0.39)) + region((H, W), (0.781, 0.33, 0.797, 0.39)) + region((H, W), (0.346, 0.515, 0.368, 0.55)) + region((H, W), (0.632, 0.512, 0.654, 0.55)))
    sun = mask_bright(a, 0.86) * region((H, W), (0.60, 0.0, 0.74, 0.28))
    return dict(
        title="King Shaul's Throne", gy=1245, floor=None, refl=0,
        pulses=[("fires", overlay(img, fires, blur=0), 15, 0, 110),
                ("sun", overlay(img, sun, blur=26, gain=1.0), 190, 0, 56)],
        flashes=[],
        drift=[("dust", smoke(W, H, 301, col=(214, 192, 156), amax=38), (0.2, 0), 0.75, 255),
               ("motes", particles(W, H, 110, (255, 224, 160), 302, 0.8, 1.9), (0.15, -0.1), 0.85, 190)],
    )

def spec_agag(img, a):
    H, W = a.shape[:2]
    fires = mask_fire(a, 0.55) * (region((H, W), (0.072, 0.57, 0.107, 0.672)) + region((H, W), (0.897, 0.56, 0.932, 0.672)) + region((H, W), (0.20, 0.20, 0.23, 0.265)) + region((H, W), (0.349, 0.30, 0.369, 0.342)) + region((H, W), (0.757, 0.245, 0.777, 0.283)))
    sun = mask_bright(a, 0.86) * region((H, W), (0.10, 0.0, 0.50, 0.24))
    return dict(
        title="Agag's Defeat", gy=1312, floor=None, refl=0,
        pulses=[("fires", overlay(img, fires, blur=0), 15, 0, 110),
                ("sun", overlay(img, sun, blur=28, gain=1.0), 200, 0, 60)],
        flashes=[],
        drift=[("dust", smoke(W, H, 311, col=(224, 190, 142), amax=46), (0.4, 0), 0.75, 255),
               ("ash", particles(W, H, 110, (224, 206, 180), 312, 0.9, 2.1), (0.35, 0.15), 0.85, 180)],
    )

def spec_coliseum(img, a):
    H, W = a.shape[:2]
    fires = mask_fire(a, 0.55) * region((H, W), (0.25, 0.55, 0.8, 0.72))
    sun = mask_bright(a, 0.9) * region((H, W), (0.2, 0.0, 0.85, 0.25))
    return dict(
        title="Roman Coliseum", gy=1240, floor=None, refl=0,
        pulses=[("fires", overlay(img, fires, blur=0), 17, 0, 110),
                ("sun", overlay(img, sun, blur=24, gain=1.0), 160, 0, 60)],
        flashes=[],
        drift=[("dust", particles(W, H, 90, (240, 225, 190), 101, 0.6, 1.4), (0.15, -0.05), 0.8, 170)],
    )

STAGES = [
    # id, painting, .def path (relative to stages/), spec, arcade blurb
    ("ledger", "ledger.jpg", "ledger.def", spec_ledger, "A web of chains and glowing blocks, the whole network awake."),
    ("genesis", "genesis.jpg", "genesis.def", spec_genesis, "A volcano erupts under a lightning storm, the world being made."),
    ("third-heights", "third-heights.jpg", "third-heights/third-heights.def", spec_temple, "The Temple courtyard, as the fire on the altar rises like a lion."),
    ("vault", "vault.jpg", "vault.def", spec_gates, "The gates of hell stand open, lava pouring down the cavern walls."),
    ("mempool", "mempool.jpg", "mempool.def", spec_mempool, "Late night on the local track. A train is coming in, and the wires are loose."),
    ("desert", "desert.jpg", "desert.def", spec_desert, "A desert military base as a sandstorm rolls in."),
    ("eden", "eden.jpg", "eden.def", spec_eden, "The Garden of Eden: the tree of life, golden vines and still water."),
    ("heaven", "heaven.jpg", "heaven/heaven.def", spec_heaven, "The gates of heaven above the clouds, two angels standing guard."),
    ("rooftop", "rooftop.jpg", "rooftop.def", spec_horizon, "On the edge of a black hole, stars falling into the light."),
    ("sinai", "sinai.jpg", "sinai.def", spec_sinai, "The foot of Mount Sinai, the tablets of the Law blazing on the summit."),
    ("babylon", "babylon.jpg", "babylon.def", spec_babylon, "An arena below the Tower of Babylon, behind the blue gates of the city."),
    ("egypt", "egypt.jpg", "egypt.def", spec_egypt, "A pharaoh's arena between the pyramids and the Sphinx."),
    ("coliseum", "coliseum.jpg", "coliseum.def", spec_coliseum, "The Roman Coliseum, the crowd on its feet for the next fight."),
    ("sodom", "sodom.jpg", "sodom.def", spec_sodom, "The cities burn below; a pillar of salt looks back."),
    ("jericho", "jericho.jpg", "jericho.def", spec_jericho, "The walls come down at the blast of the trumpets."),
    ("redsea", "redsea.jpg", "redsea.def", spec_redsea, "Walls of water on either side as Israel crosses on dry ground."),
    ("ayinsoph", "ayinsoph.jpg", "ayinsoph.def", spec_ayinsoph, "The Infinite: a platform before the endless light."),
    ("lilith", "lilith.jpg", "lilith.def", spec_lilith, "Lilith's throne room under the earth, a ring of burning runes."),
    ("cain", "cain.jpg", "cain.def", spec_cain, "Two altars still smoking, the sheep without a shepherd."),
    ("ark", "ark.jpg", "ark.def", spec_ark, "The deck in the great flood, a giant climbing out of the sea."),
    ("frozen", "frozen.jpg", "frozen.def", spec_frozen, "A dead city under snow, the tanks still where they stopped."),
    ("apocalypse", "apocalypse.jpg", "apocalypse.def", spec_apocalypse, "The last train stands over a street of fire and lava."),
    ("sands", "sands.jpg", "sands.def", spec_sands, "Egypt, Rome and a dragon, all under the same sand."),
    ("throne", "throne.jpg", "throne.def", spec_throne, "A cave of bones and green water, and his chair at the end of it."),
    ("endtimes", "endtimes.jpg", "endtimes.def", spec_endtimes, "The holy city after the last war, the fires still burning."),
    ("sheba", "sheba.jpg", "sheba.def", spec_sheba, "The queen's temple above the great dam, incense on every step."),
    ("bethel", "bethel.jpg", "bethel.def", spec_bethel, "Jeroboam's temple, and the golden calf in front of its doors."),
    ("den", "den.jpg", "den.def", spec_den, "Two cracked pillars, wheat in sheaves, and a temple on the hill."),
    ("cush", "cush.jpg", "cush.def", spec_cush, "Temples and steep pyramids on the river, at the end of the day."),
    ("gath", "gath.jpg", "gath.def", spec_gath, "The fortress of the Philistines, its forges lit under a storm."),
    ("revolt", "revolt.jpg", "revolt.def", spec_revolt, "The hills of Modiin on fire, and war elephants in the valley below."),
    ("palace", "palace.jpg", "palace.def", spec_palace, "Six steps, twelve gold lions, and the throne everyone came to see."),
    ("shaul", "shaul.jpg", "shaul.def", spec_shaul, "The hall at Givah: his spear by the throne, and a harp beside it."),
    ("agag", "agag.jpg", "agag.def", spec_agag, "The last day of the war with Amalek, and one chariot leaving early."),
    ("prayer", "prayer.jpg", "prayer.def", spec_prayer, "The house is full. They have stood him between the two pillars."),
]

HEAD = """; {title} — QuantumAI Arena stage (tools/hdstageforge.py from art/stages-hd/{src})
; The painting is shown at its own resolution; everything that moves is drawn from it.
[Info]
name = "{title}"
displayname = "{title}"
versiondate = 12,26,2026
mugenversion = 1.1
author = "QuantumAI"

[Camera]
startx = 0
starty = 0
boundleft = -{bound}
boundright = {bound}
boundhigh = -25
boundlow = 0
tension = 50
floortension = 0
verticalfollow = .2
overdrawhigh = 30
overdrawlow = 30
cuthigh = 0
cutlow = 0
zoomout = 1
zoomin = 1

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
screenleft = 30
screenright = 30

[StageInfo]
zoffset = {zoff}
zoffsetlink =
autoturn = 1
resetBG = 1
localcoord = 427, 240
xscale = 1
yscale = 1

[Shadow]
intensity = 110
color = 0,0,0
yscale = .3
fade.range = 0, 0

[Reflection]
intensity = {refl}

[Music]
bgmusic =
bgmvolume = 100

[BGdef]
spr = {sff}
debugbg = 0
"""

def pulse_action(no, period, amin, amax, frames=16):
    t = max(1, round(period / frames))
    lines = []
    for k in range(frames):
        v = amin + (amax - amin) * (0.5 - 0.5 * math.cos(2 * math.pi * k / frames))
        lines.append(f"{no},0, 0,0, {t}, , AS{int(v)}D256")
    return lines

def flash_action(no, seed):
    """lightning: long dark gaps, then a stuttering double strike"""
    rnd = random.Random(seed)
    lines = []
    for _ in range(4):
        lines.append(f"{no},0, 0,0, {rnd.randint(70, 190)}, , AS0D256")
        for a, t in ((256, 3), (40, 2), (256, 2), (180, 3), (90, 4), (30, 5)):
            lines.append(f"{no},0, 0,0, {t}, , AS{a}D256")
    return lines

def shade(kind, params, t1, t2):
    """the lines that hang a shader on a layer. The names are listed in data/arena/stagefx/stagefx.def, which the game
    loads only while Stage Effects are on (data/arena/arena.lua); without it every layer shows its plain picture"""
    return f"shader.name = {kind}\n" + "".join(f"shader.param{i} = {round(float(v), 5)}\n" for i, v in enumerate(params)) + "".join(f"shader.tex{i + 1}.spr = {t[0]}, {t[1]}\n" for i, t in enumerate((t1, t2)) if t)

def more_light(sp, living, img, a):
    """lens streaks on the brightest lights (breathing), and streaks or a lit sky on the lightning flashes"""
    if not living: return
    H, W = a.shape[:2]; f = living["flash"]
    for i, (spots, col, period) in enumerate(living["flares"]): sp["pulses"].append((f"flare{i or ''}", lens_streak(W, H, spots, col, W / 2576), period, 70, 215))
    if isinstance(f, str):      # lightning behind the clouds: the sky's own light, for a moment much brighter
        import cv2
        sky = cv2.resize(living["data"][1][2][..., 0], (W, H)).astype(np.float32) / 255; lum = a.max(2) / 255
        sp["flashes"].append(("skyflash", overlay(img, sky * np.clip(lum * 1.3 - .1, 0, .75), blur=10), "bolt"))
    elif f: sp["flashes"].append(("streak", lens_streak(W, H, f), "bolt"))

BEHIND_BARS = {"mempool": (85, 365, .42)}     # stage: first row, last row, how much light stays

def build(only=None):
    out_dir = os.path.join(ROOT, "stages")
    for sid, src, defpath, spec_fn, blurb in STAGES:
        if only and sid not in only: continue
        img = Image.open(os.path.join(ROOT, "art", "stages-hd", src)).convert("RGB")
        bright = img
        if sid in BEHIND_BARS:      # bright lettering right behind the life bars and the clock: turned down, so both can be read
            y0, y1, keep = BEHIND_BARS[sid]; y = np.arange(img.height, dtype=np.float32); t = np.clip((y - y0) / 30, 0, 1) * np.clip((y1 - y) / 30, 0, 1)
            img = Image.fromarray((np.asarray(img).astype(np.float32) * (1 - (1 - keep) * t)[:, None, None]).round().clip(0, 255).astype(np.uint8))
        global PX, SC
        PX = img.size[1] / 262      # the painting's height is the view plus a little camera travel
        SC = round(1 / PX, 6)
        W, H = img.size
        a = arr(img)
        sp = spec_fn(img, a)
        import livingstages
        living = livingstages.make(livingstages.ARCADE, sid, img, a)
        for k, v in living.items():
            if k not in ("flash", "flares"): sp[k] = v
        more_light(sp, living, img, a)
        gy = sp["gy"]
        ax = W // 2
        sprites, bgs, actions = [], [], []
        def bg_normal(name, g, delta, extra=""):
            bgs.append(f"[BG {name}]\ntype = normal\nspriteno = {g}, 0\nstart = 0, {ZOFF}\ndelta = {delta[0]}, {delta[1]}\nscalestart = {SC}, {SC}\nmask = 1\nlayerno = 0\n{extra}")
        def bg_anim(name, no, delta, extra="", scale=1):
            s = round(SC * scale, 6)
            bgs.append(f"[BG {name}]\ntype = anim\nactionno = {no}\nstart = 0, {ZOFF}\ndelta = {delta[0]}, {delta[1]}\nscalestart = {s}, {s}\nmask = 1\nlayerno = 0\n{extra}")
        bgd = (BG_DX, 0.3)
        # 0: the painting itself, untouched
        sprites.append((0, 0, sp.get("base", img).convert("RGBA"), ax, gy))
        for grp, num, px in sp.get("data", ()): sprites.append((grp, num, Image.fromarray(px, "RGBA"), 0, 0))
        bg_normal("painting", 0, bgd, shade(*sp["living"]) if sp.get("living") else "")
        # mirrored strips above the sky and below the ground, so a hard screen shake never shows black at the edge
        whole = sp.get("base", img)
        for k, (name, box, axy) in enumerate((("skyabove", (0, 0, W, 130), gy + 129), ("groundbelow", (0, H - 110, W, H), gy - H + 1))):
            sprites.append((0, 1 + k, whole.crop(box).transpose(Image.FLIP_TOP_BOTTOM).convert("RGBA"), ax, axy))
            bgs.insert(0, f"[BG {name}]\ntype = normal\nspriteno = 0, {1 + k}\nstart = 0, {ZOFF}\ndelta = {bgd[0]}, {bgd[1]}\nscalestart = {SC}, {SC}\nmask = 1\nlayerno = 0\n")
        no = 100
        # breathing glows (additive copies of the painting's own light)
        for name, ov, period, amin, amax in sp["pulses"]:
            half = ov.info.get("half")
            c, x0, y0 = crop(ov)
            if half:
                c = c.resize((max(1, c.width // 2), max(1, c.height // 2)), Image.LANCZOS)
                sprites.append((no, 0, c, (ax - x0) // 2, (gy - y0) // 2))
                bg_anim(name, no, bgd, scale=2)
            else:
                sprites.append((no, 0, c, ax - x0, gy - y0))
                bg_anim(name, no, bgd)
            actions.append(f"[Begin Action {no}]\n" + "\n".join(pulse_action(no, period, amin, amax)) + "\n")
            no += 1
        for k, (name, ov, kind) in enumerate(sp["flashes"]):
            half = ov.info.get("half")
            c, x0, y0 = crop(ov)
            if half:
                c = c.resize((max(1, c.width // 2), max(1, c.height // 2)), Image.LANCZOS)
                sprites.append((no, 0, c, (ax - x0) // 2, (gy - y0) // 2))
                bg_anim(name, no, bgd, scale=2)
            else:
                sprites.append((no, 0, c, ax - x0, gy - y0))
                bg_anim(name, no, bgd)
            actions.append(f"[Begin Action {no}]\n" + "\n".join(flash_action(no, 1234)) + "\n")
            no += 1
        if sp.get("twinkle"):
            name, src_img, m = sp["twinkle"]
            rnd = np.random.default_rng(5)
            groups = rnd.integers(0, 3, size=m.shape)
            for k in range(3):
                ov = overlay(src_img, m * (groups == k), blur=2, gain=2.0)
                c, x0, y0 = crop(ov)
                sprites.append((no, k, c, ax - x0, gy - y0))
            seq = []
            t = 9
            for k in range(3):
                for aa in (0, 120, 255, 120):
                    seq.append(f"{no},{k}, 0,0, {t}, , AS{aa}D256")
            bg_anim(name, no, bgd)
            actions.append(f"[Begin Action {no}]\n" + "\n".join(seq) + "\n")
            no += 1
        # vapor and spray: an empty sheet over the whole painting, filled in by its shader
        if sp.get("veils"):
            sprites.append((901, 0, Image.new("RGBA", (W // 32, H // 32), (0, 0, 0, 0)), 0, 0))
            for name, sh, delta in sp["veils"]:
                delta = delta or bgd
                sx, sy = SC * W / (W // 32), SC * H / (H // 32)
                bgs.append(f"[BG {name}]\ntype = normal\nspriteno = 901, 0\nstart = {round(-ax * SC, 3)}, {round(ZOFF - gy * SC, 3)}\ndelta = {delta[0]}, {delta[1]}\nscalestart = {round(sx, 6)}, {round(sy, 6)}\nmask = 1\nlayerno = 0\n" + shade(*sh))
        # drifting layers: embers, ash, data rain, smoke (tiled, moving)
        g = 1
        for name, tex, vel, dx, alpha in sp["drift"]:
            sprites.append((g, 0, tex, tex.width // 2, tex.height // 2))
            trans = "trans = add\n" if name != "smoke" else ""
            bg_normal(name, g, (dx, 0.5), f"tile = 1,1\nvelocity = {vel[0]}, {vel[1]}\n{trans}" + (f"alpha = {alpha},256\n" if name != "smoke" and alpha < 255 else "") + (shade("rest", (), None, None) if name in sp.get("rest", ()) else ""))
            g += 1
        # glass floor for paintings without ground
        if sp["floor"]:
            line, tint = sp["floor"]
            fw = int((427 + 2 * BOUND + 40) * PX)
            fh = H - gy + 40
            fl = glass_floor(fw, fh, line, tint, 3)
            sprites.append((g, 0, fl, fw // 2, 0))
            bg_normal("floor", g, (1, 1), "")
            g += 1
        # rock ground for paintings whose view has no floor under the fighters
        if sp.get("rock"):
            fw = int((427 + 2 * BOUND + 40) * PX)
            fh = H - gy + 40
            fl, top = rock_floor(img, fw, fh, sp["rock"])
            sprites.append((g, 0, fl, fw // 2, top))
            bg_normal("ground", g, (1, 1), "")
            g += 1
        # a solid deck for paintings with no ground at all
        if sp.get("deck"):
            fw = int((427 + 2 * BOUND + 40) * PX)
            fh = H - gy + 40
            fl, top = deck_floor(fw, fh, sp["deck"])
            sprites.append((g, 0, fl, fw // 2, top))
            bg_normal("deck", g, (1, 1), "")
            g += 1
        # additive pulses need trans = add on the anim BG (the AIR per-frame AS/D sets the strength)
        bgs = [b.replace("type = anim\n", "type = anim\n") for b in bgs]
        sff = os.path.basename(defpath).replace(".def", ".sff")
        dpath = os.path.join(out_dir, defpath)
        os.makedirs(os.path.dirname(dpath), exist_ok=True)
        write_sffv2(os.path.join(os.path.dirname(dpath), sff), sprites)
        txt = HEAD.format(title=sp["title"], src=src, bound=BOUND, zoff=ZOFF, refl=sp["refl"], sff=sff)
        open(dpath, "w").write(txt + "\n" + "\n".join(bgs) + "\n" + "\n".join(actions))
        import music; music.apply(dpath, sid)
        # arcade preview: the painting framed like the in-game view, with the glow layers at mid strength
        prev = preview(bright if sid in BEHIND_BARS else img, sp, gy)
        prev.save(os.path.join(ROOT, "art", "stage-previews", sid + ".png"))
        print(f"{sid}: {len(sprites)} sprites -> {dpath} ({os.path.getsize(os.path.join(os.path.dirname(dpath), sff)) // 1024} KB)")

def preview(img, sp, gy):
    W, H = img.size
    vw, vh = int(427 * PX), int(240 * PX)
    x0 = (W - vw) // 2
    y0 = gy - int(ZOFF * PX)
    base = img.convert("RGBA")
    for name, ov, period, amin, amax in sp["pulses"]:
        o = ov.copy()
        o.putalpha(o.getchannel("A").point(lambda v: v * ((amin + amax) / 2) // 256))
        add = Image.new("RGBA", base.size, (0, 0, 0, 0)); add.alpha_composite(o)
        b = np.asarray(base).astype(np.int32); p = np.asarray(add).astype(np.int32)
        b[..., :3] = np.clip(b[..., :3] + p[..., :3] * p[..., 3:4] // 255, 0, 255)
        base = Image.fromarray(b.astype(np.uint8), "RGBA")
    view = base.crop((x0, y0, x0 + vw, y0 + vh))
    if sp.get("rock"):
        fl, top = rock_floor(img, vw, vh - int(ZOFF * PX), sp["rock"])
        view.alpha_composite(fl, (0, int(ZOFF * PX) - top))
    if sp["floor"]:
        line, tint = sp["floor"]
        fl = glass_floor(vw, vh - int(ZOFF * PX), line, tint, 3)
        view.alpha_composite(fl, (0, int(ZOFF * PX)))
    if sp.get("deck"):
        fl, top = deck_floor(vw, vh - int(ZOFF * PX), sp["deck"])
        view.alpha_composite(fl, (0, int(ZOFF * PX) - top))
    return view.convert("RGB").resize((672, 378), Image.LANCZOS)

def wide(sid, zoom=.8, half=240, spread=(-62, -128, -196)):
    """stages/<sid>-final.def: the same stage for three against three. The camera stands further back (fighters at `zoom`
    size, six of them fit), and the painting is drawn larger by as much, so it fills the screen as always. Same .sff."""
    import re
    t = open(os.path.join(ROOT, "stages", sid + ".def"), encoding="utf-8").read(); k = 1 / zoom; f = lambda s: [float(v) for v in s.split(",")]
    t = re.sub(r"(?m)^(scalestart = )(.+)$", lambda m: m.group(1) + ", ".join(f"{v * k:.6f}" for v in f(m.group(2))), t)
    t = re.sub(r"(?m)^(start = )(.+)$", lambda m: m.group(1) + f"{f(m.group(2))[0] * k:.3f}, {ZOFF + (f(m.group(2))[1] - ZOFF) * k:.3f}", t)
    t = re.sub(r"(?m)^zoomout = .*$", f"zoomout = {zoom}", t); t = re.sub(r"(?m)^zoomin = .*$", f"zoomin = {zoom}\nzoomanchor = 1", t)
    b = int(half - 427 / 2 * 1); t = re.sub(r"(?m)^boundleft = .*$", f"boundleft = {-abs(b) - 30}", t); t = re.sub(r"(?m)^boundright = .*$", f"boundright = {abs(b) + 30}", t)
    pos = "".join(f"p{2 * i + s + 1}startx = {x if s == 0 else -x}\np{2 * i + s + 1}starty = 0\np{2 * i + s + 1}facing = {1 if s == 0 else -1}\n" for i, x in enumerate(spread) for s in (0, 1))
    t = re.sub(r"(?s)p1startx = .*?p2facing = -1\n", pos, t)
    t = t.replace("screenleft = 30\nscreenright = 30", "screenleft = 40\nscreenright = 40")      # nobody is pushed half off the screen
    t = t.replace("The painting is shown at its own resolution;", "The same stage with the camera further back, for three against three (wide() in the tool);", 1)
    open(os.path.join(ROOT, "stages", sid + "-final.def"), "w", encoding="utf-8").write(t); print(f"stages/{sid}-final.def")

if __name__ == "__main__":
    if "--wide" in sys.argv: wide("ayinsoph")
    else: build(set(sys.argv[1:]) or None)
