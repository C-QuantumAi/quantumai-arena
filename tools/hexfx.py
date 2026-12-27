"""Dark magic painted per pixel for Lilith: witchfire, claw slashes, the hex circle and the shadow talons that burst out
of it, biting fangs, stolen life streaming to her, and wings of shadow.
render(kind, frame, tint) -> (RGBA image, axis x, axis y, pixels per game unit)."""
import cv2, numpy as np
from PIL import Image

FRAMES = dict(witchfire=8, claw=7, hexcircle=16, talons=13, fangs=9, lifestream=16, wings=13, wingbeat=8)
TIMES = dict(witchfire=3, claw=2, hexcircle=3, talons=3, fangs=2, lifestream=2, wings=3, wingbeat=2)
RED = np.float32([[8, 0, 10], [58, 6, 44], [160, 10, 44], [238, 40, 52], [255, 128, 104], [255, 214, 190], [255, 250, 244]])

def _ramp(x, r=RED):
    x = np.clip(x, 0, 1) * (len(r) - 1); i = np.clip(x.astype(int), 0, len(r) - 2); f = (x - i)[..., None]
    return r[i] * (1 - f) + r[i + 1] * f

def _tinted(tint):
    if not tint: return RED
    t = np.float32(tint); return np.float32([t * .05, t * .2, t * .55, t * .95, t + (255 - t) * .45, t + (255 - t) * .8, [255, 255, 255]])

_n = {}
def _noise(h, w, cell, seed, stretch=1.0):
    """Smooth noise that repeats at its edges, so a scrolling loop has no seam."""
    k = (h, w, cell, seed, stretch)
    if k not in _n:
        f = np.zeros((h, w)); fy, fx = np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None]; rng = np.random.default_rng(seed)
        for o in range(4):
            c = cell / 2 ** o; f += np.real(np.fft.ifft2(np.fft.fft2(rng.normal(0, 1, (h, w))) * np.exp(-2 * (np.pi * .30 * c) ** 2 * (fy ** 2 + (fx * stretch) ** 2)))) * c * .5 ** o
        _n[k] = (f / f.std()).astype(np.float32)
    return _n[k]

def _grid(x0, x1, y0, y1, res):
    W, H = int((x1 - x0) * res), int((y1 - y0) * res); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    return (xx + .5) / res + x0, (yy + .5) / res + y0, H, W

def _over(dst, rgb, a):
    a = np.clip(a, 0, 1)[..., None]; dst[..., :3] = np.asarray(rgb, np.float32) * a + dst[..., :3] * (1 - a); dst[..., 3:] = 255 * a + dst[..., 3:] * (1 - a)

def _poly(shape, pts, x0, y0, res, q=3):
    m = np.zeros((shape[0] * q, shape[1] * q), np.uint8); cv2.fillPoly(m, [np.int32((np.float32(pts) - [x0, y0]) * res * q * 16)], 255, cv2.LINE_AA, 4)
    return cv2.resize(m, (shape[1], shape[0]), interpolation=cv2.INTER_AREA).astype(np.float32) / 255

def _done(pm, x0, y0, res):
    a = pm[..., 3:]; rgb = np.where(a > .5, np.clip(pm[..., :3] * 255 / np.maximum(a, .5), 0, 255), 0); o = np.dstack([rgb, a]).round().clip(0, 255).astype(np.uint8); o[o[..., 3] < 3] = 0
    return Image.fromarray(o, "RGBA"), int(round(-x0 * res)), int(round(-y0 * res)), res

def witchfire(f, tint=None, k=1.0):
    """A ball of black and crimson fire flying right, its flames streaming behind."""
    res = 3.0; x, y, H, W = _grid(-50 * k, 26 * k, -24 * k, 24 * k, res); x, y = x / k, y / k; r = _tinted(tint); n = FRAMES["witchfire"]; roll = lambda a, s: np.roll(a, -int(round(W * f * s / n)), 1)
    big, fine = roll(_noise(H, W, 20 * res, 3, .6), 1), roll(_noise(H, W, 8 * res, 4, .55), 2); t = np.clip((8 - x) / 54, 0, 1); yw = y + big * 5.2 * t + fine * 2.4 * t
    w = np.where(x > 8, np.sqrt(np.clip(196 - (x - 8) ** 2, 0, None)), 14 * (1 - t) ** .62 + 1.5 * (1 - t)); d = np.abs(yw) / np.maximum(w, .1)
    flame = np.clip((1.12 - d) / .5 + .30 * fine * (.35 + t) - .62 * t, 0, 1.25); out = np.zeros((H, W, 4), np.float32)
    glow = np.exp(-(((x + 2) / 24) ** 2 + (y / 13) ** 2)) * .55; edge = np.clip(np.minimum(np.minimum(x + 50, 26 - x), np.minimum(y + 24, 24 - y)) / 8, 0, 1); _over(out, r[2], glow * edge)
    _over(out, _ramp(np.minimum(flame * .9, np.clip(.30 + .50 * np.clip(1 - d, 0, 1) + .17 * fine + .10 * big - .22 * t, .12, .95)), r), np.clip(flame * 2.0, 0, 1) * edge)
    core = np.hypot(x - 9, y); swirl = np.sin(np.arctan2(y, x - 9) * 3 + core * .55 + f * 2 * np.pi / n * 3); _over(out, r[0], np.clip((8.6 - core) / 2.4, 0, 1) * .92); _over(out, _ramp(.52 + .2 * swirl, r), np.clip((8.4 - core) / 2, 0, 1) * np.clip(swirl - .35, 0, 1) * 1.2)
    rim = np.exp(-((core - 9.6) / 1.5) ** 2) * (.75 + .25 * swirl); _over(out, r[5], rim * np.clip(.55 + (x - 9) / 16, .12, 1))
    return _done(out, -50 * k, -24 * k, res)

def claw(f, tint=None):
    """Four parallel gashes torn downwards in front of her."""
    res = 4.5; x0, x1, y0, y1 = -30, 34, -46, 46; x, y, H, W = _grid(x0, x1, y0, y1, res); out = np.zeros((H, W, 4), np.float32); r = _tinted(tint); head = min(1, (f + 1.2) / 3); tail = max(0, (f - 1.6) / 4.6); fade = 1 if f < 4 else 1 - (f - 3.4) / 4
    heat = np.zeros((H, W), np.float32); dark = heat.copy()
    for k, (dx, size) in enumerate(((-15, .80), (-5, 1), (5.5, .95), (15, .72))):
        R, cx = 46.0, dx - 40; ang = np.arctan2(y - 2 * k + 3, x - cx); s = (ang / .80 / size + 1) / 2; d = np.hypot(x - cx, y - 2 * k + 3) - R
        w = 3.0 * size * np.clip(np.sin(np.pi * np.clip(s, 0, 1)), 0, 1) ** .75 * np.clip((head - s) / .10, 0, 1) * np.clip((s - tail) / .30, 0, 1); inside = (s > 0) & (s < 1); w = np.where(inside, w, 0)
        heat = np.maximum(heat, np.clip(1.15 - np.abs(d) / np.maximum(w, .05), 0, 1) * (w > .15)); dark = np.maximum(dark, np.clip(1.1 - np.abs(d + 1.2) / np.maximum(w * 1.9, .05), 0, 1) * (w > .15))
    glow = cv2.GaussianBlur(heat, (0, 0), 3.4 * res); _over(out, r[2], np.clip(glow * 1.5, 0, .6) * fade); _over(out, r[1] * .5, np.clip(dark * 1.6, 0, .85) * fade); _over(out, _ramp(.45 + .6 * heat, r), np.clip(heat * 2.4, 0, 1) * fade)
    return _done(out, x0, y0, res)

def hexcircle(f, tint=None):
    """A summoning circle on the floor: two rings, a seven-pointed star and seven moons. It is drawn, burns, and dies out."""
    res = 3.0; x0, x1, y0, y1 = -58, 58, -30, 22; x, y, H, W = _grid(x0, x1, y0, y1, res); out = np.zeros((H, W, 4), np.float32); r = _tinted(tint); R = 46; u, v = x / R, y / (R * .30); rad = np.hypot(u, v); rot = f * .035
    px = 1 / (R * res); ln = lambda d, w: np.clip(1.4 - np.abs(d) / (w * 1.0), 0, 1); ang = np.arctan2(v, u); draw = np.clip((f + 1) / 5, 0, 1); shown = np.clip((draw * 1.08 - ((ang + rot * 3) / (2 * np.pi)) % 1) / .06, 0, 1) if f < 5 else 1
    m = np.maximum(ln(rad - .97, .022), ln(rad - .80, .014)); m = np.maximum(m, ln(rad - .885, .05) * (np.abs(((ang - rot) * 28 / (2 * np.pi)) % 1 - .5) < .10))
    P = [(np.cos(rot + 2 * np.pi * i / 7) * .80, np.sin(rot + 2 * np.pi * i / 7) * .80) for i in range(7)]
    for i in range(7):
        (ax, ay), (bx, by) = P[i], P[(i + 3) % 7]; L2 = (bx - ax) ** 2 + (by - ay) ** 2; t = np.clip(((u - ax) * (bx - ax) + (v - ay) * (by - ay)) / L2, 0, 1); m = np.maximum(m, ln(np.hypot(u - ax - t * (bx - ax), v - ay - t * (by - ay)), .013) * .95)
        a = rot + 2 * np.pi * (i + .5) / 7; mx, my = np.cos(a) * .60, np.sin(a) * .60; moon = np.clip((.075 - np.hypot(u - mx, v - my)) / .02, 0, 1) * np.clip((np.hypot(u - mx - .035 * np.cos(a), v - my - .035 * np.sin(a)) - .058) / .02, 0, 1); m = np.maximum(m, moon)
    m = m * shown; life = 1 if f < 11 else 1 - (f - 10) / 6; hot = np.clip(.62 + .12 * f / 6, 0, .8) + (.25 if 6 <= f <= 8 else 0)
    pit = np.clip((1.0 - rad) / .10, 0, 1) * np.clip(f / 4, 0, 1) * .55; _over(out, (14, 0, 12), pit * life); _over(out, r[2], np.clip((1 - rad) / .8, 0, 1) * np.clip((f - 2) / 5, 0, 1) * .55 * life)
    glow = cv2.GaussianBlur(m.astype(np.float32), (0, 0), sigmaX=2.6 * res, sigmaY=1.4 * res); _over(out, r[3], np.clip(glow * 2.0, 0, .8) * life); _over(out, _ramp(np.full((H, W), hot, np.float32), r), m * life)
    n = np.roll(_noise(H, W, 12 * res, 7, 2.2), -int(f * 3.2 * res), 0); mist = np.clip(1 - np.abs(rad - .95) / .5, 0, 1) * np.clip((-y + 6) / 30, 0, 1) * np.clip(.3 + .5 * n, 0, 1) * np.clip((f - 3) / 4, 0, 1) * np.clip((y - y0) / 8, 0, 1); _over(out, r[2], mist * .5 * life)
    return _done(out, x0, y0, res)

def talons(f, tint=None):
    """A giant hand of shadow bursts out of the circle and closes."""
    res = 3.0; x0, x1, y0, y1 = -56, 56, -116, 14; x, y, H, W = _grid(x0, x1, y0, y1, res); out = np.zeros((H, W, 4), np.float32); r = _tinted(tint); up = min(1, ((f + 1) / 4)) ** .7; shut = np.clip((f - 1) / 4, 0, 1); life = 1 if f < 8 else 1 - (f - 7) / 6
    n1, n2 = np.roll(_noise(H, W, 26 * res, 5), int(f * 9 * res), 0), np.roll(_noise(H, W, 10 * res, 6), int(-f * 12 * res), 0); n1 = np.roll(_noise(H, W, 26 * res, 5), -int(f * 9 * res), 0)
    top = 62 * up; h = np.clip(-y / max(top, 1), -.3, 2); fire = np.clip(1.05 - (np.abs(x + n1 * 5 * h) / (30 * (1 - .55 * np.clip(h, 0, 1)))) ** 2 - h * .8 + .30 * n2, 0, 1) * np.clip((y1 - y) / 12, 0, 1) * (y < 8)
    _over(out, r[2], np.exp(-((x / 34) ** 2 + ((y + 34) / 44) ** 2)) * .45 * life * np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 14, 0, 1)); _over(out, _ramp(fire * .74, r), np.clip(fire * 1.7, 0, 1) * life * .92)
    for bx, tall, lean, w in ((-34, 72, 26, 6.0), (33, 70, -25, 6.0), (-19, 98, 17, 7.0), (18, 96, -16, 7.0), (0, 88, 5, 7.6)):
        T = tall * up; s = np.linspace(0, 1, 26)[:, None]; bend = lean * (.35 + 1.0 * shut); mid = np.hstack([bx + bend * s ** 2.1 - lean * .28 * np.sin(np.pi * s), 6 - (T + 6) * s]); tg = np.gradient(mid, axis=0); nr = np.hstack([-tg[:, 1:], tg[:, :1]]); nr /= np.linalg.norm(nr, axis=1, keepdims=True)
        half = w * (1 - s ** 1.6) * (1 + .22 * np.exp(-((s - .52) / .06) ** 2) + .18 * np.exp(-((s - .26) / .06) ** 2)); m = _poly((H, W), np.vstack([mid + nr * half, (mid - nr * half)[::-1]]), x0, y0, res); side = 1 if lean > 0 else -1
        inner = _poly((H, W), np.vstack([mid + nr * half * (.9 if side < 0 else -.45), (mid + nr * half * (.45 if side < 0 else -.9))[::-1]]), x0, y0, res); g = cv2.GaussianBlur(m, (0, 0), 2.2 * res); _over(out, r[3], np.clip(g * 1.1, 0, .75) * life)
        _over(out, np.float32([22, 8, 26]) + 12 * n2[..., None], m * life); hgt = np.clip(-y / max(T, 1), 0, 1); _over(out, _ramp(.42 + .40 * hgt, r), cv2.GaussianBlur(inner, (0, 0), .35 * res) * life * .95)
    base = np.clip(1 - np.hypot(x / 40, (y - 2) / 9), 0, 1); _over(out, _ramp(.5 + .4 * base, r), np.clip(base * 1.4, 0, 1) * life * .8)
    return _done(out, x0, y0, res)

def fangs(f, tint=None):
    """Two rows of fangs snap shut."""
    res = 4.5; x0, x1, y0, y1 = -26, 26, -30, 30; x, y, H, W = _grid(x0, x1, y0, y1, res); out = np.zeros((H, W, 4), np.float32); r = _tinted(tint); gap = (13, 11, 6, 0, -1, 0, 0, 0, 0)[f]; life = (.5, .85, 1, 1, 1, .85, .6, .35, .15)[f]
    if f >= 3: _over(out, r[4], np.exp(-((x / (10 + 4 * f)) ** 2 + (y / 6) ** 2)) * max(0, 1 - (f - 3) / 3.5) * np.clip((26 - np.abs(x)) / 9, 0, 1))
    for sg in (1, -1):
        m = np.zeros((H, W), np.float32); shade = m.copy()
        for cx, L, w in ((-15, 5, 2.6), (-9.5, 15, 3.4), (-4, 5.5, 2.4), (0, 5, 2.2), (4, 5.5, 2.4), (9.5, 15, 3.4), (15, 5, 2.6)):
            L = L if sg > 0 else L * .82; cx = cx if sg > 0 else cx * .84; b = gap + 8.5 - (cx / 15) ** 2 * 3.4; s = np.linspace(0, 1, 14)[:, None]; mid = np.hstack([cx - np.sign(cx) * 2.4 * s ** 2, -sg * (b - L * s)]); half = w * (1 - s ** 1.7); o = np.hstack([half, half * 0])
            t = _poly((H, W), np.vstack([mid + o, (mid - o)[::-1]]), x0, y0, res, 2); t = t * np.clip((b - np.abs(y) + .2) / 2.6, 0, 1); m = np.maximum(m, t); shade = np.maximum(shade, t * np.clip((x - cx + w * .3) / w, 0, 1))
        g = cv2.GaussianBlur(m, (0, 0), 2.4 * res); _over(out, r[3], np.clip(g * 1.6, 0, .85) * life); edge = cv2.GaussianBlur(m, (0, 0), .8 * res); _over(out, r[1], np.clip(edge * 2, 0, 1) * (1 - m) * life); _over(out, np.float32([255, 244, 232]) * (1 - .45 * shade[..., None]) + r[2] * (.35 * shade[..., None]), m * life)
    return _done(out, x0, y0, res)

def lifestream(f, tint=None):
    """Wisps of stolen life drawn from the opponent (right) to her (left)."""
    res = 2.6; x0, x1, y0, y1 = -14, 58, -30, 30; x, y, H, W = _grid(x0, x1, y0, y1, res); out = np.zeros((H, W, 4), np.float32); r = _tinted(tint); n = FRAMES["lifestream"]; heat = np.zeros((H, W), np.float32)
    for k in range(7):
        st = k * 1.35; amp = (14, -11, 6, -17, 10, -5, 17)[k]; ph = (.0, .7, 1.6, 2.2, 3.1, 4.0, 5.2)[k]
        for j in range(60):
            t = (f - st - j * .10) / 6.5
            if not 0 <= t <= 1: continue
            e = t * t * (3 - 2 * t); px, py = 50 * (1 - e) + 1, amp * np.sin(np.pi * t) + 3 * np.sin(ph + t * 6); w = (3.0 if k % 2 else 2.3) * (1 - j / 62); heat = np.maximum(heat, np.exp(-((x - px) ** 2 + (y - py) ** 2) / (2 * (w * .62) ** 2)) * (1 - j / 66) * min(1, t * 6, (1 - t) * 8 + .25))
    g = cv2.GaussianBlur(heat, (0, 0), 2.4 * res); _over(out, r[2], np.clip(g * 1.7, 0, .7)); _over(out, _ramp(.38 + .62 * heat, r), np.clip(heat * 1.8, 0, 1)); here = np.exp(-((x - 1) ** 2 + y ** 2) / 90) * np.clip(np.sin(np.pi * np.clip((f - 5) / (n - 6), 0, 1)), 0, 1); _over(out, r[4], here * .55)
    return _done(out, x0, y0, res)

def _wing(shape, x0, y0, res, open_, side, beat):
    """One bat wing. open_ 0 folded .. 1 spread. Returns membrane mask, bones mask, distance shading."""
    pts = dict(root=(2, 2), elbow=(20, -26), wrist=(38, -48), thumb=(39, -58), a=(94, -40), b=(92, -4), c=(72, 22), d=(42, 30), hip=(4, 24)); th = np.radians((1 - open_) * 68 - beat * 9); k = .45 + .55 * open_
    def P(n):
        px, py = pts[n]; px, py = px * k, py * (.72 + .28 * open_); px, py = px * np.cos(th) - py * np.sin(th) * .55, px * np.sin(th) * .8 + py * np.cos(th * .6); return np.float32([px * side, py])
    q = {n: P(n) for n in pts}; curve = lambda A, C, B, m=12: [(1 - t) ** 2 * A + 2 * t * (1 - t) * C + t * t * B for t in np.linspace(0, 1, m)]
    out = [q["root"], q["elbow"], q["wrist"]] + curve(q["wrist"], (q["wrist"] + q["a"]) / 2 + np.float32([4 * side, -9]), q["a"])
    for A, B in (("a", "b"), ("b", "c"), ("c", "d"), ("d", "hip")): out += curve(q[A], (q[A] + q[B]) / 2 * .62 + q["wrist"] * .38 if B != "hip" else (q[A] + q[B]) / 2 * .8 + q["elbow"] * .2, q[B])
    mem = _poly(shape, out, x0, y0, res); bone = np.zeros(shape, np.float32)
    def rod(A, B, w0, w1, bow=0.):
        nonlocal bone
        s = np.linspace(0, 1, 14)[:, None]; D = B - A; N = np.float32([-D[1], D[0]]) / (np.linalg.norm(D) + 1e-3); mid = A + D * s + N * bow * np.sin(np.pi * s); h = w0 + (w1 - w0) * s; bone = np.maximum(bone, _poly(shape, np.vstack([mid + N * h, (mid - N * h)[::-1]]), x0, y0, res))
    rod(q["root"], q["elbow"], 2.6, 1.9); rod(q["elbow"], q["wrist"], 2.0, 1.6); rod(q["wrist"], q["thumb"], 1.5, .1)
    for n, b in (("a", -6), ("b", -5), ("c", -3), ("d", -1)): rod(q["wrist"], q[n], 1.35, .2, b * side)
    return mem, bone, q["wrist"]

def wings(f, tint=None, beat=False):
    """Wings of shadow unfold behind her, hang in the air, and dissolve into smoke."""
    res = 2.6; x0, x1, y0, y1 = -104, 104, -78, 62; x, y, H, W = _grid(x0, x1, y0, y1, res); out = np.zeros((H, W, 4), np.float32); r = _tinted(tint); n1, n2 = _noise(H, W, 30 * res, 8), _noise(H, W, 9 * res, 9)
    if beat: op = (.45, .85, 1, 1, .9, .85, .8, .8)[f]; bt = (1.5, 1, .2, -1.4, -2.2, -2, -1.6, -1.4)[f]; life = (.7, 1, 1, 1, .85, .6, .35, .15)[f]
    else: op = (.12, .45, .80, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1)[f]; bt = (0, 1, 1.2, .4, -.4, -.6, -.4, 0, .3, .4, .4, .4, .4)[f]; life = (.6, .9, 1, 1, 1, 1, 1, 1, .9, .72, .5, .3, .12)[f]
    melt = np.clip((life * 1.5 - .5 - (-n1 * .22 + .22) * (1 - life) * 3) + .5, 0, 1) if life < 1 else 1
    for side, k in ((1, .80), (-1, 1.0)):
        mem, bone, wr = _wing((H, W), x0, y0, res, op * (.94 if side > 0 else 1), side, bt); d = np.hypot(x - wr[0], y - wr[1]) / 62; g = cv2.GaussianBlur(np.maximum(mem * .7, bone), (0, 0), 3.2 * res); _over(out, r[2], np.clip(g, 0, .6) * .55 * life)
        rgb = np.float32([26, 6, 30]) * (1 - np.clip(d, 0, 1))[..., None] + np.float32([112, 10, 42]) * np.clip(d, 0, 1)[..., None]; veins = np.clip(1 - np.abs(n2) * 7, 0, 1) * np.clip(d, .1, .9); rgb = rgb * (1 + .16 * n1[..., None]) + np.float32([96, 14, 34]) * veins[..., None]; rgb *= k
        lip = np.clip(cv2.GaussianBlur(mem, (0, 0), 1.0 * res), 0, 1); lip = np.clip((1 - lip) * 2.6, 0, 1) * mem; _over(out, rgb, mem * (.90 - .12 * np.clip(d, 0, 1)) * melt); _over(out, r[3] * k, lip * .8 * melt); _over(out, np.float32([16, 5, 20]), bone * melt)
        hi = np.clip(bone - np.roll(np.roll(bone, int(.7 * res), 0), int(-.4 * res * side), 1), 0, 1); _over(out, r[4] * k, hi * .85 * melt)
    return _done(out, x0, y0, res)

def render(kind, frame, tint=None, size=1.0):
    if kind == "witchfire": return witchfire(frame, tint, size)
    if kind == "wingbeat": return wings(frame, tint, True)
    return globals()[kind](frame, tint)

if __name__ == "__main__":      # contact sheet: python3 tools/hexfx.py out.png
    import sys
    rows = []
    for k, n in FRAMES.items():
        ims = [render(k, f)[0] for f in range(n)]; z = min(1, 2400 / sum(i.width for i in ims)); ims = [i.resize((max(1, int(i.width * z)), max(1, int(i.height * z))), Image.LANCZOS) for i in ims]; R = Image.new("RGBA", (2420, ims[0].height + 6), (74, 92, 110, 255)); u = 0
        for i in ims: R.alpha_composite(i, (u, 3)); u += i.width
        rows.append(R)
    S = Image.new("RGB", (2420, sum(r.height for r in rows))); v = 0
    for r in rows: S.paste(r.convert("RGB"), (0, v)); v += r.height
    S.save(sys.argv[1])
