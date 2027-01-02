#!/usr/bin/env python3
"""The last picture of the story (data/arena/story.lua, 'Home'): the Land of Israel restored, and Yosef with Rossella, Shoshana and
their son Noah Eliyahu on the road into the sun. Put together from the project's own paintings and figures (the hills and olive trees
of art/stages-hd/cain.jpg, the Temple of third-heights.jpg, the fighters' pose sheets); the light, the child and the haze are painted here.

    python3 tools/storyart.py      -> data/arena/story.sff, art/story/home.jpg
"""
import os, sys
import cv2, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); W, H = 1708, 960
SUN = (1318., 352.)
k_ = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
S = lambda z: np.clip(z, 0, 1) ** 2 * (3 - 2 * np.clip(z, 0, 1))
def rgb(p): return np.asarray(Image.open(os.path.join(ROOT, p)).convert("RGB")).astype(np.float32)
def poly(shape, pts, soft=0):
    m = np.zeros(shape[:2], np.uint8); cv2.fillPoly(m, [np.int32(pts)], 255, cv2.LINE_AA); m = m.astype(np.float32) / 255; return cv2.GaussianBlur(m, (0, 0), soft) if soft else m
def over(a, c, m): m = np.clip(m, 0, 1)[..., None]; return a * (1 - m) + np.asarray(c, np.float32) * m
def screen(a, c, m): return 255 - (255 - a) * (1 - np.clip(np.asarray(c, np.float32) / 255 * np.clip(m, 0, None)[..., None], 0, 1))

def land():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); sx, sy = SUN; r = np.hypot(xx - sx, yy - sy); k = W / 2576.
    a = cv2.resize(rgb("art/stages-hd/cain.jpg"), (W, round(1440 * k) + 1), interpolation=cv2.INTER_AREA)[:H]; a = a[:H] if a.shape[0] >= H else np.vstack([a, a[-(H - a.shape[0]):][::-1]])
    # dawn: the storm lifts, gold from where the sun stands, blue high up on the other side
    warm = cv2.GaussianBlur(a[..., 0] - a[..., 2], (0, 0), 1.0); dark = a.mean(2); wood = S((warm - 9) / 12) * S((150 - dark) / 40); wood = np.maximum(wood, S((42 - dark) / 14)); trees = poly(a.shape, [(0, 0), (436, 0), (440, 126), (300, 200), (285, 300), (290, 440), (0, 440)], 10) + poly(a.shape, [(1384, 130), (1460, 84), (1600, 76), (1708, 120), (1708, 440), (1330, 440), (1340, 300), (1390, 270)], 10)
    sky = S((430 - yy) / 90) * np.clip(1 - np.clip(trees, 0, 1) * wood, 0, 1); hills = S((yy - 262 - 26 * np.sin(xx / 170.)) / 40) * (1 - np.clip(trees, 0, 1)) * .55; sky = sky * (1 - hills)
    lum = a.mean(2, keepdims=True) / 255; lum = (lum - cv2.GaussianBlur(lum[..., 0], (0, 0), 60)[..., None]) ; t = np.clip(r / 900, 0, 1)[..., None]
    dawn = (np.float32([255, 226, 158]) * (1 - t) ** 1.6 + np.float32([236, 176, 132]) * (4 * t * (1 - t)) * .55 + np.float32([112, 146, 196]) * t ** 1.3).clip(0, 255); dawn = dawn * (1 + 1.25 * lum); a = a * (1 - .86 * sky[..., None]) + dawn.clip(0, 255) * .86 * sky[..., None]
    a = a * np.float32([1.20, 1.07, .84]) + np.float32([16, 10, 0])
    # the ground: the same road, closer, so that the altars of that other story are gone
    g = rgb("art/stages-hd/cain.jpg"); g = g[905:1440]; q = .86; g = cv2.resize(g, None, fx=q, fy=q, interpolation=cv2.INTER_AREA); x0 = (g.shape[1] - W) // 2 - 30; g = g[:, x0:x0 + W]; top = H - g.shape[0]
    gr = np.zeros_like(a); gr[top:] = g; fe = np.clip((yy - top) / 46, 0, 1); green = np.float32([1.02, 1.04, .80]); gr = gr * green * 1.16 + np.float32([22, 15, 4]); a = over(a, gr, S(fe))
    return a, xx, yy, r

def temple(a, xx, yy):
    t = rgb("art/stages-hd/third-heights.jpg"); k = 1288 / t.shape[1]; t = cv2.resize(t, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); m = poly(t.shape, [(0, 372), (12, 318), (58, 318), (62, 338), (100, 346), (132, 300), (126, 282), (240, 150), (258, 128), (240, 100), (284, 34), (294, 26), (640, 124), (643, 158), (626, 184), (626, 545), (560, 552), (590, 578), (440, 586), (230, 584), (150, 584), (130, 578), (0, 582)], .8)
    m = m * (1 - S((t[..., 2] - t[..., 0] + 4) / 22) * (np.mgrid[0:t.shape[0], 0:t.shape[1]][0] < 172)); q = .60; t = cv2.resize(t[:600, :660], None, fx=q, fy=q, interpolation=cv2.INTER_AREA); m = cv2.resize(m[:600, :660], None, fx=q, fy=q, interpolation=cv2.INTER_AREA); ox, oy = 392, 132; h, w = m.shape; lay = np.zeros_like(a); al = np.zeros(a.shape[:2], np.float32); lay[oy:oy + h, ox:ox + w] = t; al[oy:oy + h, ox:ox + w] = m
    lay = lay * np.float32([1.16, 1.06, .92]) + 22; side = np.clip((xx - 600) / 420, 0, 1)[..., None]; lay = lay * (1 + .22 * side) + np.float32([34, 22, 4]) * side; lay = lay * .80 + np.float32([246, 214, 164]) * .20
    a = over(a, lay, al); return meadow(a, [(250, 520), (380, 482), (540, 478), (780, 470), (960, 456), (1130, 430), (1230, 420), (1330, 424), (1560, 480), (1560, 660), (250, 660)], 7)

def meadow(a, line, seed):
    """Standing grass and wheat in the sun, drawn blade by blade."""
    rng = np.random.default_rng(seed); m = poly(a.shape, line, 14); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); noise = lambda s: (lambda n: n / n.std())(cv2.GaussianBlur(rng.normal(0, 1, a.shape[:2]).astype(np.float32), (0, 0), s)); n, n2 = noise(30), noise(7)
    m = m * np.clip((624 + 16 * n2 + 12 * n - yy) / 60, 0, 1) * np.clip((xx - 300 - 22 * n2) / 90, 0, 1) * np.clip((1500 + 24 * n2 - xx) / 120, 0, 1); sun = np.clip((xx - 420) / 900, 0, 1)[..., None]; base = np.float32([128, 108, 50]) * (1 + .16 * n + .07 * n2)[..., None] + np.float32([74, 56, 18]) * sun; q = cv2.resize(a * (1 - m[..., None]) + base * m[..., None], None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR); ys, xs = np.nonzero(m > .12); pick = rng.integers(0, len(ys), 34000); pick = pick[np.argsort(ys[pick])]
    for i in pick:
        x, y = int(xs[i]), int(ys[i]); d = (y - 410) / 220.; ln = rng.uniform(5, 11) * (1 + 1.4 * d); c = (np.float32([142, 116, 50]) * (1 + .14 * n[y, x]) * rng.uniform(.66, 1.22) + np.float32([78, 58, 20]) * sun[y, x, 0] + rng.uniform(0, 1) ** 5 * 60) * m[y, x] + q[2 * y, 2 * x] * (1 - m[y, x]); lean = .22 + .16 * n[y, x] + rng.uniform(-.28, .28); cv2.line(q, (2 * x, 2 * y), (int(2 * x + lean * 2 * ln), int(2 * y - 2 * ln)), tuple(float(v) for v in c.clip(0, 255)), 1 + int(d > .6), cv2.LINE_AA)
    return cv2.resize(q, (W, H), interpolation=cv2.INTER_AREA)

def figure(cid, pose, h, wipe=(), fill=(), branch=()):
    """A figure from the pose sheets, `h` px high, with the weapons taken out of the hands: `wipe` = outlines to drop, `fill` = outlines
    where the weapon lay over the body, painted over from what is round it (both for a picture 900 px high)."""
    im = Image.open(os.path.join(ROOT, "art", cid, "v3", pose + ".webp")).convert("RGBA"); k = 900 / im.height; a = np.asarray(im.resize((round(im.width * k), 900), Image.LANCZOS)).copy()
    for p in fill:
        m = (poly(a.shape, p) > .1).astype(np.uint8); bad = cv2.dilate(m, k_(5)) | (a[..., 3] < 200).astype(np.uint8); a[..., :3] = np.where(m[..., None] > 0, cv2.inpaint(a[..., :3][..., ::-1].copy(), bad * m, 7, cv2.INPAINT_TELEA)[..., ::-1], a[..., :3])
    for q in branch: f = a.astype(np.float32); olive(f, *q); a = f.clip(0, 255).astype(np.uint8)
    for p in wipe: a[..., 3] = (a[..., 3] * (1 - poly(a.shape, p, .7))).astype(np.uint8)
    return np.asarray(Image.fromarray(a).resize((round(a.shape[1] * h / 900), h), Image.LANCZOS)).astype(np.float32)

def father(h):
    """Yosef walking, his arms folded round the child: the chest and arms of one pose on the legs of another."""
    legs = figure("yosef", "walk1", 900, wipe=[[(498, 556), (452, 524), (440, 566), (500, 592), (770, 700), (770, 660)], [(190, 448), (262, 470), (262, 500), (190, 478)], [(452, 330), (560, 330), (560, 510), (494, 510), (452, 420)]], fill=[[(330, 468), (372, 468), (378, 510), (500, 560), (500, 600), (440, 580), (366, 548), (352, 566), (318, 556), (322, 520), (262, 496), (262, 470), (330, 500)]])
    top = figure("yosef", "win2", 900, wipe=[[(302, 216), (330, 110), (372, -30), (440, -30), (440, 120), (356, 230), (350, 300), (338, 300), (334, 262), (322, 232)]], fill=[[(262, 262), (300, 280), (306, 214), (336, 222), (330, 290), (344, 292), (338, 304), (290, 300), (258, 288)], [(258, 372), (284, 372), (276, 400), (256, 396)]]); K = 1.085; top = cv2.resize(top, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC).clip(0, 255)
    o = np.zeros((960, 900, 4), np.float32); o[60:960, 60:60 + legs.shape[1]] = legs; cut = 60 + 412; hide = np.zeros(o.shape[:2], np.float32); hide[:cut - 6] = 1; keep = poly(o.shape, [(300, 170), (140, 560), (60, 760), (60, 900), (250, 900), (300, 520), (302, 330)], 3); o[..., 3] *= 1 - hide * (1 - keep)      # his cloak stays
    dx, dy = 60 + 378 - round(232 * K), cut - round(436 * K); t = np.zeros_like(o); h_, w_ = top.shape[:2]; y1 = min(h_, 960 - dy); t[max(0, dy):dy + y1, dx:dx + w_] = top[max(0, -dy):y1]; body = poly(o.shape, [(dx + 60, 0), (dx + 440, 0), (dx + 440, cut + 6), (dx + 108, cut + 6), (dx + 108, 330), (dx + 70, 320)], 2); t[..., 3] *= body
    al = t[..., 3:] / 255; o[..., :3] = o[..., :3] * (1 - al) + t[..., :3] * al; o[..., 3:] = np.maximum(o[..., 3:], t[..., 3:])
    bag(o, 416, 574, 168, 118); bx, by = dx + 232 * K, dy + 322 * K; bundle(o, bx, by); ys, xs = np.nonzero(o[..., 3] > 20); o = o[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; k = h / o.shape[0]; return cv2.resize(o, None, fx=k, fy=k, interpolation=cv2.INTER_AREA).clip(0, 255)

def olive(a, p0, p1, seed=3):
    """An olive branch along the line where the knife was."""
    rng = np.random.default_rng(seed); p0, p1 = np.float32(p0), np.float32(p1); d = p1 - p0; L = float(np.hypot(*d)); d /= L; n = np.float32([-d[1], d[0]]); pt = lambda t, o=0: p0 + d * t * L + n * (o + 12 * np.sin(t * 2.6)); Q = lambda *v: np.int32(np.float32(v) * 16)
    def shape(pts, col): a[:] = np.where((lambda m: m[..., None] > 0)(m := cv2.fillPoly(np.zeros(a.shape[:2], np.uint8), [Q(*pts)], 255, cv2.LINE_AA, 4)), a * (1 - m[..., None] / 255.) + np.float32([*col, 255]) * (m[..., None] / 255.), a)
    line = [pt(t) for t in np.linspace(-.16, 1, 24)]; m = cv2.polylines(np.zeros(a.shape[:2], np.uint8), [Q(*line)], False, 255, 9, cv2.LINE_AA, 4)[..., None] / 255.; a[:] = a * (1 - m) + np.float32([66, 50, 32, 255]) * m
    for k in range(34):
        t = .10 + .92 * (k // 2) / 16.; side = 1 if k % 2 else -1; b = pt(t); ang = side * rng.uniform(.5, 1.05); e = d * np.cos(ang) + n * np.sin(ang); f = np.float32([-e[1], e[0]]); ln, w = rng.uniform(44, 62) * (1.1 - .35 * t), rng.uniform(7, 10)
        for grow, col in ((2.6, (34, 42, 24)), (0, tuple(np.float32([112, 128, 78]) * rng.uniform(.75, 1.25)))): shape([b + e * ln * u + f * np.sin(np.pi * u) ** .8 * (w + grow) * q for u, q in [(u, 1) for u in np.linspace(0, 1, 9)] + [(u, -1) for u in np.linspace(1, 0, 9)]], col)
        shape([b + e * ln * u + f * (1.1 * q) for u, q in ((.05, 1), (.9, 1), (.9, -1), (.05, -1))], (178, 186, 140))
    for t, o in ((.28, 15), (.5, -16), (.72, 13)): c = pt(t, o); [shape([c + np.float32([np.cos(v) * r_, np.sin(v) * r_ * 1.25]) for v in np.linspace(0, 6.28, 20)], col) for r_, col in ((9.5, (30, 30, 20)), (7.5, (74, 70, 46)))]

def bag(o, cx, cy, w, h):
    """A leather bag at his hip, the strap going up under the cloak."""
    def box(x0, y0, x1, y1, r, col, shade=0):
        yy, xx = np.mgrid[0:o.shape[0], 0:o.shape[1]].astype(np.float32); d = np.hypot(np.clip(np.abs(xx - (x0 + x1) / 2) - (x1 - x0) / 2 + r, 0, None), np.clip(np.abs(yy - (y0 + y1) / 2) - (y1 - y0) / 2 + r, 0, None)) - r; m = np.clip(.5 - d, 0, 1)[..., None]; c = np.float32(col) * (1 + shade * ((yy - y0) / (y1 - y0) - .5) * -1)[..., None]; o[..., :3] = o[..., :3] * (1 - m) + c * m; o[..., 3:] = np.maximum(o[..., 3:], m * 255)
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2; st = np.zeros(o.shape[:2], np.uint8); cv2.line(st, (int(x0 + 14), int(y0 + 10)), (int(x0 - 6), int(y0 - 90)), 255, 15, cv2.LINE_AA); cv2.line(st, (int(x1 - 14), int(y0 + 10)), (int(x1 - 30), int(y0 - 70)), 255, 15, cv2.LINE_AA); m = st[..., None] / 255.; o[..., :3] = o[..., :3] * (1 - m) + np.float32([58, 40, 30]) * m
    box(x0 - 3, y0 - 3, x1 + 3, y1 + 3, 20, (26, 18, 14)); box(x0, y0, x1, y1, 18, (70, 50, 38), .5); box(x0 - 2, y0 - 3, x1 + 2, y0 + h * .58, 17, (30, 21, 16)); box(x0, y0, x1, y0 + h * .55, 16, (86, 62, 46), .55)
    for x in (cx - w * .24, cx + w * .24): box(x - 7, y0 + h * .40, x + 7, y0 + h * .72, 4, (46, 32, 24)); box(x - 9, y0 + h * .56, x + 9, y0 + h * .68, 3, (168, 138, 84), .6)

def bundle(o, cx, cy):
    """The child, asleep or nearly: wrapped in a white cloth with blue stripes, in the crook of the arm, his face to the sun."""
    yy, xx = np.mgrid[0:o.shape[0], 0:o.shape[1]].astype(np.float32); t = np.radians(-20); u, v = (xx - cx) * np.cos(t) + (yy - cy) * np.sin(t), -(xx - cx) * np.sin(t) + (yy - cy) * np.cos(t)
    def lay(c, m): m = np.clip(m, 0, 1)[..., None]; o[..., :3] = o[..., :3] * (1 - m) + np.asarray(c, np.float32) * m; o[..., 3:] = np.maximum(o[..., 3:], m * 255)
    half = 44 * np.clip(1 - (np.clip(-u - 2, 0, None) / 84) ** 2.2, 0, 1) ** .5 * np.clip(1 - (np.clip(u - 26, 0, None) / 62) ** 2.4, 0, 1) ** .5; d = half - np.abs(v); lay((52, 40, 36), np.clip(d + 2.6, 0, 1) * (half > 1)); s = np.clip(.82 - .40 * v / 44 + .09 * np.sin(u * .13 + v * .09) + .07 * np.sin(u * .31 - v * .12), .25, 1.05)[..., None]; body = np.clip(d, 0, 1) * (half > 1)
    lay(np.float32([250, 243, 228]) * s, body)
    for c in (-58, -46): lay(np.float32([58, 96, 176]) * s, np.clip(3.2 - np.abs(u - c - .0030 * v ** 2), 0, 1) * body)
    for c, k in ((-34, 1.4), (-14, 1.2), (4, 1.1)): lay((166, 148, 132), np.clip(k - np.abs(v - .02 * (u - c) ** 2 + 24 - (u + 80) * .28), 0, 1) * body * (u < 12) * .8)
    fx, fy = u - 48, v + 2; g = np.hypot(fx, fy * 1.02); lay((60, 42, 34), np.clip(37.5 - g, 0, 1)); lay(np.float32([250, 243, 228]) * (.95 - .10 * np.clip(fy / 36, -1, 1))[..., None], np.clip(36 - g, 0, 1)); lay((176, 156, 138), np.clip(1.4 - np.abs(g - 31), 0, 1) * .7); f = np.hypot(fx - 3, (fy - 1) * 1.04); lay((120, 86, 66), np.clip(28.6 - f, 0, 1)); lum = np.clip(1.03 - .010 * (fy + 8) - .004 * np.abs(fx - 8), .74, 1.06)[..., None]; lay(np.float32([246, 202, 172]) * lum, np.clip(27.4 - f, 0, 1))
    lay((86, 58, 42), np.clip(27.4 - f, 0, 1) * np.clip((-fy - 15.5 + .016 * (fx - 5) ** 2) * .8, 0, 1)); [lay((232, 140, 122), np.exp(-(((fx - c) / 6.4) ** 2 + ((fy - 9) / 5) ** 2)) * .6) for c in (-9, 17)]
    for ex in (-6, 14): lay((62, 40, 34), np.clip(1.9 - np.abs(np.hypot(fx - ex, fy + 3) - 5.4), 0, 1) * (fy > -2))
    lay((190, 96, 84), np.clip(1.8 - np.abs(np.hypot(fx - 4, fy - 9) - 5.4), 0, 1) * (fy > 11)); lay((212, 146, 120), np.exp(-(((fx - 4.5) / 3) ** 2 + ((fy - 5) / 2.4) ** 2)) * .7)

def place(a, fig, x, foot, r, glow):
    """Against the sun: darker and warmer, a line of light down the side it shines on, a long shadow towards us."""
    h, w = fig.shape[:2]; X, Y = round(x - w / 2), foot - h; lay = np.zeros((H, W, 4), np.float32); lay[Y:Y + h, max(0, X):X + w] = fig[:, max(0, -X):]; m = lay[..., 3] / 255; c = lay[..., :3]
    sh = cv2.warpAffine(m, np.float32([[1, -.95, .95 * foot], [0, -.34, foot * 1.34 - 5]]), (W, H)); sh = cv2.GaussianBlur(sh, (0, 0), 4); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); a = a * (1 - .50 * (np.clip(sh, 0, 1) * np.clip(1 - (yy - foot) / 230, 0, 1) * (yy > foot - 14))[..., None])
    c = c * np.float32([.86, .74, .62]) + np.float32([26, 14, 4]); haze = .10; c = c * (1 - haze) + np.float32([255, 214, 150]) * haze
    sx, sy = SUN; dx, dy = (sx - x), (sy - (foot - h * .6)); n = np.hypot(dx, dy); dx, dy = dx / n, dy / n; rim = np.zeros_like(m)
    for s in (2, 4, 7): rim += np.clip(m - cv2.warpAffine(m, np.float32([[1, 0, -dx * s], [0, 1, -dy * s]]), (W, H)), 0, 1) / 3
    form = cv2.GaussianBlur(m, (0, 0), 16); gx = cv2.Sobel(form, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(form, cv2.CV_32F, 0, 1, ksize=3); lit = np.clip(-(gx * dx + gy * dy) * 26, 0, 1) * m; c = c * (1 + .75 * lit[..., None]) + np.float32([74, 46, 14]) * lit[..., None]; a = over(a, c.clip(0, 255), m)
    return screen(a, (255, 232, 180), cv2.GaussianBlur(rim, (0, 0), .8) * 1.5 * glow)

def light(a, xx, yy, r):
    sx, sy = SUN; th = np.arctan2(yy - sy, xx - sx); ray = sum(w * np.cos(th * n + p) for n, p, w in ((7, .4, .3), (13, 2., .3), (23, .9, .25), (41, 3., .15))); ray = np.clip(.45 + ray, 0, 1)
    a = screen(a, (255, 214, 138), np.exp(-(r / 560) ** 1.5) * .62); a = screen(a, (255, 228, 168), ray * np.exp(-r / 520) * .50); a = screen(a, (255, 244, 214), np.exp(-(r / 150) ** 1.6) * 1.05); return over(a, (255, 253, 242), S((86 - r) / 22))

def home():
    a, xx, yy, r = land(); a = temple(a, xx, yy); a = light(a, xx, yy, r); mist = np.exp(-((yy - 508) / 34) ** 2) * .30; a = over(a, (255, 224, 166), mist)
    a = place(a, figure("shoshana", "walk1", 420, wipe=[[(-6, 340), (60, 380), (118, 432), (114, 486), (60, 460), (-6, 400)], [(500, 380), (560, 300), (620, 280), (620, 340), (540, 420), (514, 420), (520, 452), (470, 476), (444, 462), (452, 440), (474, 436), (494, 420)], [(150, 478), (186, 480), (182, 508), (150, 500)]]), 668, 806, r, .9)
    a = place(a, father(462), 862, 828, r, 1.); a = place(a, figure("rossella", "walk1", 416, wipe=[[(56, 424), (104, 440), (100, 462), (56, 452)]], fill=[[(126, 456), (172, 456), (180, 478), (236, 510), (296, 572), (230, 560), (166, 520), (128, 512)]], branch=[((128, 476), (322, 566))]), 1052, 812, r, 1.1)
    yy_ = yy; a = screen(a, (255, 220, 150), np.exp(-(np.hypot(xx - SUN[0], (yy_ - SUN[1]) * .9) / 420) ** 2) * .34); rng = np.random.default_rng(9)
    for _ in range(90): x, y, s, o = rng.uniform(0, W), rng.uniform(120, H - 60), rng.uniform(1, 2.8), rng.uniform(.3, .95); w = np.s_[max(0, int(y - 12)):int(y + 13), max(0, int(x - 12)):int(x + 13)]; a[w] = screen(a[w], (255, 236, 178), np.exp(-((xx[w] - x) ** 2 + (yy[w] - y) ** 2) / s ** 2) * o)
    v = 1 - .20 * S((np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)) - .75) / .7); return (a * v[..., None]).clip(0, 255).astype(np.uint8)

if __name__ == "__main__":
    im = Image.fromarray(home()); os.makedirs(os.path.join(ROOT, "art", "story"), exist_ok=True); im.save(os.path.join(ROOT, "art", "story", "home.jpg"), quality=93, subsampling=0)
    import charforge; charforge.SPRITE_COLORS = 0; charforge.write_sffv2(os.path.join(ROOT, "data", "arena", "story.sff"), [(1, 0, im.convert("RGBA"), 0, 0)]); print("data/arena/story.sff", os.path.getsize(os.path.join(ROOT, "data", "arena", "story.sff")) // 1024, "KB")
