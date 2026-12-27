"""QuantumAI Arena's own 17+ badge: a carved stone hexagon in the style of the menu buttons.

An original design. It is the publisher's own notice, not a ratings-board icon.
Usage: python3 tools/badgeforge.py OUT_DIR   (run from the repo root)
  badge.png        full badge, "17+" with the MATURE plate (transparent)
  ring_0..3.png    the electric ring alone, 4 frames (transparent)
  badge_small.png  simplified badge for small sizes (transparent)
"""
import math, os, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

N = 1600                                    # master canvas (square)
FONT = os.path.join("font", "Cinzel", "Cinzel-Black.ttf")
CX, CY, R = 800, 790, 600
LIGHT = np.array([-0.46, -0.62, 0.64]); LIGHT = LIGHT / np.linalg.norm(LIGHT)

def hexpts(cx, cy, r, rot=0):
    return np.array([(cx + r * math.cos(math.radians(a + rot)), cy + r * math.sin(math.radians(a + rot))) for a in range(0, 360, 60)])

def mask_poly(pts):
    m = np.zeros((N, N), np.uint8)
    cv2.fillPoly(m, [np.round(np.asarray(pts) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    return m

def mask_text(txt, size, cx, cy, track=0):
    f = ImageFont.truetype(FONT, size)
    im = Image.new("L", (N, N), 0); d = ImageDraw.Draw(im)
    w = sum(f.getlength(c) for c in txt) + track * (len(txt) - 1)
    l, t, r, b = f.getbbox(txt)
    x = cx - w / 2
    for c in txt:                           # letter by letter, for the tracking
        d.text((x, cy - (t + b) / 2), c, font=f, fill=255); x += f.getlength(c) + track
    return np.asarray(im)

def number(size, cx, cy, fat, gap):
    """the "17+": Cinzel numerals made heavier, with a broad plus of our own (the font's is hairline-thin)"""
    f = ImageFont.truetype(FONT, size); l, t, r, b = f.getbbox("17"); cap = b - t
    arm, bar = cap * .56, cap * .20 + fat
    w = (r - l) + gap + arm; x0 = cx - w / 2
    im = Image.new("L", (N, N), 0); ImageDraw.Draw(im).text((x0 - l, cy - (t + b) / 2), "17", font=f, fill=255)
    m = cv2.dilate(np.asarray(im), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * fat + 1, 2 * fat + 1)))
    px, py = x0 + (r - l) + gap + arm / 2, cy + cap * .02
    for hw, hh in ((arm / 2 + fat, bar / 2), (bar / 2, arm / 2 + fat)):
        m = cv2.max(m, mask_poly([(px - hw, py - hh), (px + hw, py - hh), (px + hw, py + hh), (px - hw, py + hh)]))
    return m

def bevel(mask, width, power=1.0):
    """0..1 height that rises over `width` pixels from the edge of the shape"""
    d = cv2.distanceTransform((mask > 127).astype(np.uint8), cv2.DIST_L2, 5)
    return np.clip(d / width, 0, 1) ** power

def fbm(seed, octs=(6, 14, 34, 90, 220), gain=0.62):
    rng = np.random.default_rng(seed); out = np.zeros((N, N), np.float32); a = 1.0
    for o in octs:
        out += a * cv2.resize(rng.standard_normal((o + 3, o + 3)).astype(np.float32), (N, N), interpolation=cv2.INTER_CUBIC); a *= gain
    return out / out.std()

def shade(height, k=1.0):
    gx = cv2.Sobel(height, cv2.CV_32F, 1, 0, ksize=3) / 8 * k; gy = cv2.Sobel(height, cv2.CV_32F, 0, 1, ksize=3) / 8 * k
    n = np.dstack([-gx, -gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    diff = np.clip(n @ LIGHT, 0, 1)
    h = LIGHT + np.array([0, 0, 1]); h = h / np.linalg.norm(h)
    return n, diff, np.clip(n @ h, 0, 1)

def ramp(t, stops):
    xs = [s[0] for s in stops]
    return np.dstack([np.interp(t, xs, [s[1][i] for s in stops]) for i in range(3)]).astype(np.float32)

GOLD = [(0, (38, 17, 4)), (.28, (112, 58, 12)), (.5, (206, 134, 36)), (.7, (255, 198, 84)), (.88, (255, 232, 160)), (1, (255, 251, 232))]
SILVER = [(0, (18, 20, 26)), (.3, (78, 84, 98)), (.55, (168, 176, 192)), (.75, (222, 229, 240)), (1, (255, 255, 255))]

def comp(rgb, a, col, m):
    """paint colour (array or tuple) through an 8-bit mask, keep a running alpha"""
    k = (m.astype(np.float32) / 255)[..., None]
    rgb[:] = rgb * (1 - k) + np.asarray(col, np.float32) * k
    a[:] = np.maximum(a, m)

def crack(rng, x, y, ang, length, step, wander):
    pts = [(x, y)]
    for _ in range(int(length / step)):
        ang += rng.uniform(-wander, wander); x += math.cos(ang) * step; y += math.sin(ang) * step; pts.append((x, y))
    return pts

def cracks(seed, face):
    """lava cracks: enter from the edge of the face, taper toward the middle"""
    rng = np.random.default_rng(seed); core = np.zeros((N, N), np.uint8); e = hexpts(CX, CY, R * .87)
    for side, t, ln in ((0, .30, 330), (0, .78, 250), (1, .25, 300), (1, .72, 330), (2, .35, 260), (2, .80, 330), (3, .55, 250), (4, .35, 170), (5, .62, 190)):
        a, b = e[side], e[(side + 1) % 6]; p = a + (b - a) * t
        ang = math.atan2(CY - p[1], CX - p[0]) + rng.uniform(-.35, .35)
        pts = crack(rng, p[0], p[1], ang, ln, 15, .62)
        for i, (q, r) in enumerate(zip(pts, pts[1:])):
            cv2.line(core, tuple(int(v * 16) for v in q), tuple(int(v * 16) for v in r), 255, max(2, int(13 * (1 - i / len(pts)))), cv2.LINE_AA, 4)
        for _ in range(3):
            k = int(rng.integers(1, max(2, len(pts) - 3))); br = crack(rng, *pts[k], ang + rng.choice((-1, 1)) * rng.uniform(.6, 1.2), rng.uniform(50, 130), 13, .5)
            for i, (q, r) in enumerate(zip(br, br[1:])):
                cv2.line(core, tuple(int(v * 16) for v in q), tuple(int(v * 16) for v in r), 255, max(1, int(6 * (1 - i / len(br)))), cv2.LINE_AA, 4)
    return cv2.bitwise_and(core, face)

def blur(m, s):
    """wide blurs at quarter size"""
    if s < 8: return cv2.GaussianBlur(m, (0, 0), s)
    q = cv2.resize(m, (N // 4, N // 4), interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(q, (0, 0), s / 4), (N, N), interpolation=cv2.INTER_LINEAR)

def arc(rng, a, b, rough, first=None):
    """lightning between two points (midpoint displacement)"""
    pts = [np.array(a, float), np.array(b, float)]; big = first
    while np.linalg.norm(pts[1] - pts[0]) > 11:
        nxt = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            d = q - p; n = np.array([-d[1], d[0]]); nxt += [(p + q) / 2 + n * rng.uniform(-1, 1) * (rough if big is None else big), q]
        pts = nxt; big = None if big is None or big * 1.6 >= rough else big * 1.6
    return pts

def ring(frame, r=R + 26):
    rng = np.random.default_rng(700 + frame); core = np.zeros((N, N), np.uint8); fine = np.zeros((N, N), np.uint8)
    def line(img, pts, w): cv2.polylines(img, [np.round(np.array(pts) * 16).astype(np.int32)], False, 255, w, cv2.LINE_AA, 4)
    p = hexpts(CX, CY, r) + rng.uniform(-7, 7, (6, 2))
    for i in range(6):
        line(core, arc(rng, p[i], p[(i + 1) % 6], .15, .05), 7)
        line(fine, arc(rng, p[i], p[(i + 1) % 6], .26, .075), 3)
    for _ in range(11):                     # sparks that leave the ring
        i = int(rng.integers(6)); t = rng.random(); s = p[i] + (p[(i + 1) % 6] - p[i]) * t
        out = (s - (CX, CY)) / np.linalg.norm(s - (CX, CY)); ang = math.atan2(out[1], out[0]) + rng.uniform(-.9, .9); ln = rng.uniform(35, 95)
        line(fine, arc(rng, s, s + ln * np.array([math.cos(ang), math.sin(ang)]), .22), 3)
    both = cv2.max(core, fine).astype(np.float32) / 255
    g1, g2, g3 = blur(both, 5), blur(both, 18), blur(both, 52)
    blue = np.array([52, 112, 255], np.float32)
    light = both[..., None] * np.array([232, 243, 255]) + np.clip(g1 * 1.5, 0, 1)[..., None] * np.array([96, 160, 255]) + (g2 * 2.0 + g3 * 2.0)[..., None] * blue
    light = np.clip(light, 0, 255); al = light.max(axis=2)
    edge = np.minimum(np.minimum.outer(np.minimum(np.arange(N), N - 1 - np.arange(N)), np.full(N, N)), np.minimum(np.arange(N), N - 1 - np.arange(N))[None, :])
    al *= np.clip(edge / 60, 0, 1)          # the glow ends before the canvas does
    return np.dstack([np.clip(light / np.maximum(al, 1)[..., None] * 255, 0, 255), al]).astype(np.uint8)

def plate_pts(cx, cy, w, h):
    k = h * .42
    return np.array([(cx - w / 2, cy), (cx - w / 2 + k, cy - h / 2), (cx + w / 2 - k, cy - h / 2), (cx + w / 2, cy), (cx + w / 2 - k, cy + h / 2), (cx - w / 2 + k, cy + h / 2)])

def shadow(rgb, a, m, dx, dy, s, k, inside=None):
    sh = blur(cv2.warpAffine(m, np.float32([[1, 0, dx], [0, 1, dy]]), (N, N)), s).astype(np.float32) * k
    if inside is not None: sh = np.minimum(sh, inside)
    rgb *= 1 - (sh / 255)[..., None]; a[:] = np.maximum(a, sh)

def metal(rgb, a, m, width, stops, seed, lift=26, y0=None, y1=None):
    """raised bevelled metal lettering"""
    h = bevel(m, width) * lift; n, diff, spec = shade(cv2.GaussianBlur(h, (0, 0), 1.6), 1.0)
    yy = np.linspace(0, 1, N)[:, None] * np.ones((1, N)); g = np.clip((yy * N - y0) / (y1 - y0), 0, 1)
    band = .74 - .34 * g + .16 * np.exp(-((g - .30) / .07) ** 2) - .13 * np.exp(-((g - .56) / .06) ** 2)   # polished-metal reflection
    t = band + (diff - LIGHT[2]) * 1.15 + fbm(seed, (60, 200, 420), .8) * .012
    comp(rgb, a, ramp(np.clip(t, 0, 1), stops) + (np.clip(spec, 0, 1) ** 60 * 90 * (np.abs(n[..., 2]) < .985))[..., None], m)

def badge(small=False):
    rgb = np.zeros((N, N, 3), np.float32); a = np.zeros((N, N), np.float32)
    outer = mask_poly(hexpts(CX, CY, R)); line_o = mask_poly(hexpts(CX, CY, R * (.885 if not small else .90))); line_i = mask_poly(hexpts(CX, CY, R * (.845 if not small else .80)))
    face = line_i
    shadow(rgb, a, outer, 0, 26, 26, .75)
    # stone rim, lit facet by facet
    rough = fbm(5); fine = fbm(9, (40, 120, 300, 520), .8)
    h = bevel(outer, 62) * 46 + rough * 1.5 * (outer > 0) + fine * .55
    n, diff, spec = shade(h, 1.0)
    base = np.clip(.10 + diff * .74 + rough * .018 + spec ** 24 * .16, 0, 1)
    comp(rgb, a, ramp(base, [(0, (10, 11, 15)), (.35, (52, 55, 64)), (.65, (112, 117, 130)), (1, (208, 214, 228))]), outer)
    # chips knocked out of the rim's outer edge
    # gold inlay
    inlay = cv2.subtract(line_o, line_i)
    shadow(rgb, a, line_o, 0, 0, 7, .8, outer)
    metal(rgb, a, inlay, 12 if not small else 26, GOLD, 3, 13 if not small else 26, CY - R * .8, CY + R * .8)
    # sunken face of dark stone
    h = rough * 2.6 + fbm(21, (10, 26, 70, 180, 420), .66) * 1.3 + fine * .3
    n, diff, spec = shade(h, 1.0); yy = np.linspace(0, 1, N)[:, None] * np.ones((1, N))
    r2 = np.hypot(*np.meshgrid(np.arange(N) - CX, np.arange(N) - (CY - 90))) / R
    stone = np.clip(.16 + (diff - LIGHT[2]) * 1.0 + .16 * np.clip(1 - r2 * 1.15, 0, 1) + rough * .012, 0, 1)
    comp(rgb, a, ramp(stone, [(0, (5, 6, 10)), (.2, (30, 33, 43)), (.5, (72, 78, 96)), (1, (150, 160, 186))]), face)
    d = cv2.distanceTransform((face > 127).astype(np.uint8), cv2.DIST_L2, 5)          # the rim's shadow on the face
    k = np.clip(d / 70, 0, 1) ** .6; m = face > 0; rgb[m] *= (.25 + .75 * k[m])[:, None]
    if not small:
        c = cracks(40, face); dark = cv2.GaussianBlur(cv2.dilate(c, np.ones((7, 7), np.uint8)), (0, 0), 2.5)
        comp(rgb, a, (6, 5, 8), cv2.bitwise_and(dark, face))
        heat = np.clip((yy * N - (CY - R * .75)) / (R * 1.4), 0, 1)                    # blue energy on top, embers below
        col = (1 - heat)[..., None] * np.array([70, 170, 255]) + heat[..., None] * np.array([255, 96, 16])
        hot = (1 - heat)[..., None] * np.array([225, 244, 255]) + heat[..., None] * np.array([255, 196, 92])
        cf = c.astype(np.float32) / 255; g = (blur(cf, 9) * 1.2 + blur(cf, 34) * 2.3)[..., None] * (face / 255.)[..., None]
        rgb += g * col; k = cf[..., None]; rgb[:] = rgb * (1 - k) + hot * k
    np.clip(rgb, 0, 255, rgb)
    # 17+
    if small: num, y0, y1, w = number(560, CX - 4, CY + 4, 16, 34), CY - 215, CY + 215, 30
    else: num, y0, y1, w = number(496, CX - 4, CY - 92, 9, 38), CY - 286, CY + 100, 26
    out = cv2.dilate(num, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
    shadow(rgb, a, out, 8, 26, 18, .85, outer); shadow(rgb, a, out, 0, 0, 40, .55, outer)
    comp(rgb, a, (12, 8, 8), cv2.GaussianBlur(out, (0, 0), 1.2))
    metal(rgb, a, num, w, GOLD, 8, 30, y0, y1)
    if not small:
        P = (CX, CY + 262); pm = mask_poly(plate_pts(*P, 1250, 206)); pi = mask_poly(plate_pts(*P, 1196, 168)); pf = mask_poly(plate_pts(*P, 1176, 154))
        shadow(rgb, a, pm, 0, 26, 20, .9)
        h = bevel(pm, 20) * 20 + rough * 1.2 + fine * .5; n, diff, spec = shade(h, 1.0)
        comp(rgb, a, ramp(np.clip(.08 + diff * .72 + spec ** 24 * .15, 0, 1), [(0, (10, 11, 15)), (.35, (58, 61, 71)), (.65, (122, 127, 141)), (1, (214, 220, 234))]), pm)
        metal(rgb, a, cv2.subtract(pi, pf), 5, GOLD, 4, 7, P[1] - 80, P[1] + 80)
        comp(rgb, a, ramp(np.clip(.14 + (diff - LIGHT[2]) * .9 + rough * .014, 0, 1), [(0, (4, 5, 9)), (.3, (34, 37, 49)), (1, (120, 128, 150))]), pf)
        word = mask_text("MATURE", 146, P[0], P[1] + 1, 34)
        shadow(rgb, a, cv2.dilate(word, np.ones((7, 7), np.uint8)), 3, 9, 6, .9, pf)
        metal(rgb, a, word, 9, SILVER, 6, 10, P[1] - 56, P[1] + 60)
    np.clip(rgb, 0, 255, rgb)
    return np.dstack([rgb, np.clip(a, 0, 255)]).astype(np.uint8)

def under(top, bottom):
    b = Image.fromarray(bottom); b.alpha_composite(Image.fromarray(top)); return b

def main(out):
    os.makedirs(out, exist_ok=True)
    b = badge(); Image.fromarray(b).save(f"{out}/badge_stone.png", compress_level=3)
    for f in range(4): Image.fromarray(ring(f)).save(f"{out}/ring_{f}.png", compress_level=3)
    under(b, ring(0)).save(f"{out}/badge.png", compress_level=3)
    Image.fromarray(badge(True)).save(f"{out}/badge_small.png", compress_level=3)

if __name__ == "__main__":
    main(sys.argv[1])
