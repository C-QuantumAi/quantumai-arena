"""The powers of King Shaul, painted per pixel: the spear he throws, the evil spirit that troubled him, which he casts off
at last (I Samuel 16:14), and the first crown of Israel, which comes down out of a light like poured oil (I Samuel 10:1).
Spear and crown are cut from his own sheets and front photo (art/shaul/v3/spear.webp, crown.webp). Used through
holyfx.render, like the other magic."""
import cv2, numpy as np
from hexfx import _ramp, _noise, _grid, _over, _done
from fallenfx import _load, _put, _lay, _edge, _blur, _cracks, _twinkle, _r, _S
N = 8
OIL = np.float32([[46, 20, 0], [150, 84, 8], [232, 158, 34], [255, 212, 92], [255, 236, 160], [255, 249, 220], [255, 255, 252]])
TEKHELET = np.float32([[2, 8, 40], [14, 42, 120], [40, 96, 196], [96, 158, 240], [170, 208, 255], [226, 240, 255], [255, 255, 255]])      # the blue of the fringes
RUACH = np.float32([[6, 2, 16], [34, 14, 66], [84, 40, 136], [142, 86, 204], [196, 150, 244], [234, 214, 255], [255, 252, 255]])
FRAMES = dict(firstcrown=26)
TICKS = dict(firstcrown=3)
BOX = {}

def hurledspear(f, tint=None):
    """The spear of King Shaul in flight: it turns on its own length, and the air it parts burns blue behind the head."""
    im = _load("shaul", "spear"); h, w = im.shape[:2]; res = 4.4; x0, x1, y0, y1 = -96, 34, -19, 19; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(TEKHELET, tint); g_ = _r(OIL, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 4); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1); fine, big = roll(_noise(H, W, 5 * res, 901, 2.6), 2), roll(_noise(H, W, 13 * res, 902, 2.2), 1)
    t = np.clip((26 - x) / 110, 0, 1); d = np.abs(y + big * 1.6 * t) / (1.2 + 9.5 * np.clip(t * 4.5, 0, 1) ** .6 * (1 - t) ** .55); fl = np.clip((1.12 - d) / .6 + .42 * fine * (.3 + t) - .95 * t ** 1.3, 0, 1.2) * (x < 27); _over(out, r[1], np.clip(fl, 0, 1) * .62 * edge); _over(out, _ramp(np.clip(fl * .78 - .10 * t, .05, .88), r), np.clip(fl * 1.35 - .25, 0, 1) * .82 * edge)
    for i in range(2): p = (f / N + i / 2.) % 1; cx = 20 - 58 * p; e = np.hypot((x - cx) * 2.6, y); _over(out, r[5], np.exp(-((e - 4 - 9 * p ** .8) / .9) ** 2) * (1 - p) * .85 * edge)
    k = 116. / w; a = np.radians(.7) * np.sin(q); b = _put(im, H, W, x0, y0, res, (29, .2 * np.sin(q)), k, a, (w - 22., h * .5 + 1)); al = b[..., 3] / 255; _over(out, g_[2], np.clip(_blur(al, 1.1 * res) * 1.4, 0, .6) * edge); _lay(out, b, edge); tw = ((x + y * 3.0) - (-80 + 124 * f / N)) / 3.4; _over(out, r[6], al * np.exp(-tw ** 2) * .75 * edge)
    _over(out, r[5], np.exp(-(np.hypot((x - 24) / 1.8, y) / 3.2) ** 2) * .55 * edge); _over(out, r[6], _twinkle(x, y, 27, 0, 15 + 2 * np.sin(q * 2), .1 * np.sin(q)) * edge); rng = np.random.default_rng(903)
    for _ in range(11): p = (rng.uniform(0, 1) + f / N) % 1; px, py = 16 - 104 * p, rng.uniform(-7, 7) * (1 + .7 * p); _over(out, r[6], np.clip((1.0 * (1 - p) + .15 - np.hypot(x - px, y - py)) * 2.4, 0, 1) * edge)
    return _done(out, x0, y0, res)

def evilspirit(f, tint=None):
    """The spirit that troubled him, thrown out: a cloak of black air with nobody in it, two cold lights under the hood, hands out."""
    res = 4.2; x0, x1, y0, y1 = -74, 34, -33, 31; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(RUACH, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1); fine, big = roll(_noise(H, W, 5 * res, 911, 2.6), 2), roll(_noise(H, W, 13 * res, 912, 2.2), 1)
    t = np.clip((14 - x) / 84, 0, 1); cy = 2.4 * np.sin(t * 7 + q) * t; w = 17.5 * np.clip(t * 5 + .35, 0, 1) ** .55 * (1 - t) ** .5 + .2; d = np.abs(y - cy + big * 3.6 * t) / w; body = np.clip((1.14 - d) * 2.1 + .55 * fine * (.25 + t) - 1.2 * t ** 2.2, 0, 1) * np.clip((16 - x) / 5, 0, 1); hood = np.clip((1 - np.hypot((x - 6) / 15.5, (y + 3 + .8 * np.sin(q)) / 16.5)) * 5 + .25 * fine, 0, 1); cloak = np.maximum(body, hood)
    _over(out, r[1], np.clip(_blur(cloak, 2.4 * res) * 1.3, 0, .85) * edge); _over(out, r[3], np.clip(_blur(cloak, 1.0 * res) * 1.25 - .28, 0, .6) * edge); _over(out, (12, 6, 26), np.clip(cloak * 1.25, 0, 1) * .96 * edge); fold = np.clip(.5 + .5 * np.sin((y - cy) * .9 + x * .12 + 1.3 * big - q), 0, 1) ** 3; _over(out, r[2], cloak * fold * np.clip(t * 3, 0, 1) * (1 - t) * .75 * edge); rim = np.clip(_blur(cloak, .35 * res) - _blur(cloak, 1.1 * res), 0, 1); _over(out, r[4], np.clip(rim * 4.5, 0, 1) * .85 * edge)
    _over(out, (2, 0, 8), np.clip((1 - np.hypot((x - 10.5) / 9.4, (y + 2.5 + .8 * np.sin(q)) / 11.5)) * 1.7, 0, 1) * edge)
    for s in (-1, 1):       # the sleeves, and the fingers at the end of them
        ax, ay = 14 + 1.5 * np.sin(q + s), s * 13.5 + 1 + 1.2 * np.sin(q * 2 + s); u = np.clip((x + 8) / (ax + 8), 0, 1); m = np.exp(-((y - (ay * u ** .7)) / (4.6 - 1.6 * u)) ** 2) * np.clip((x + 9) / 12, 0, 1) * np.clip((ax + 2 - x) / 3, 0, 1); _over(out, (12, 6, 26), np.clip(m * 1.8 - .3, 0, 1) * edge); _over(out, r[3], np.exp(-((np.clip(m * 1.8 - .3, 0, 1) - .4) / .2) ** 2) * .5 * np.clip((x + 1) / 7, 0, 1) * edge)
        for j in range(4):
            fa = np.radians((j - 1.5) * 17 - s * 9); L = 9.5 - abs(j - 1.3); sx, sy = x - ax, y - ay; a_, b_ = sx * np.cos(fa) + sy * np.sin(fa), -sx * np.sin(fa) + sy * np.cos(fa); b_ = b_ - s * .035 * a_ ** 2 * .6; fi = np.exp(-(b_ / (1.15 * np.clip(1 - a_ / L, 0, 1) ** .6 + .05)) ** 2) * (a_ > -1) * (a_ < L); _over(out, r[4], np.clip(fi * 1.3, 0, 1) * .9 * edge); _over(out, r[6], np.clip(fi * 1.6 - .9, 0, 1) * edge)
    for ex, k in ((7.4, 1.), (13.8, .9)): ey = -4.6 + .8 * np.sin(q); e = np.hypot((x - ex) / 1.5, (y - ey) + .16 * (x - ex)); _over(out, r[4], np.exp(-(e / 2.9) ** 2) * k * edge); _over(out, r[6], np.exp(-(e / 1.15) ** 2) * edge)
    rng = np.random.default_rng(913)
    for _ in range(12): p = (rng.uniform(0, 1) + f / N) % 1; px, py = -4 - 66 * p, rng.uniform(-14, 14) * (1 + .5 * p); _over(out, r[5], np.clip((1.1 * (1 - p) + .15 - np.hypot(x - px, y - py)) * 2.3, 0, 1) * .9 * edge)
    return _done(out, x0, y0, res)

def firstcrown(f, tint=None):
    """The first crown of Israel: light runs down like oil out of a horn, the crown comes down through it and stands over the fallen."""
    im = _load("shaul", "crown"); h, w = im.shape[:2]; n = FRAMES["firstcrown"]; res = 2.5; x0, x1, y0, y1 = -112, 112, -236, 20; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(OIL, tint); tk = _r(TEKHELET, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1 + 8, 8); fade = 1 - _S((f - n + 5.) / 4.6); n1 = np.roll(_noise(W, H, 12 * res, 921, 2.4).T, int(f * 5 * res), 0); n2 = np.roll(_noise(W, H, 30 * res, 922, 2.0).T, int(f * 3 * res), 0); rng = np.random.default_rng(923)
    g = np.hypot(x, (y - 5) * 4.4); pour = _S((f + 1.) / 4.); foot = -236 + 246 * min(1, ((f + 1) / 4.) ** 1.3); hit = f >= 9; land = np.exp(-max(f - 9, 0) / 3.5) if hit else 0.
    # the oil: a thread that widens into a fall of light and spreads over the floor
    wd = (4 + 17 * _S((f - 1.) / 6.)) * (1 - .80 * _S((f - 10.) / 7.)); d = np.abs(x + n2 * 1.6) / (wd * (1 + .9 * np.exp(-np.clip(8 - y, 0, None) / 12))); fall = np.clip((1.16 - d) * 1.9 + .28 * n1, 0, 1) * np.clip((foot - y) / 10, 0, 1) * fade; _over(out, r[1], np.clip(_blur(fall, 3.2 * res) * 1.2, 0, .8) * edge); _over(out, _ramp(np.clip(.44 + .16 * n1 + .40 * np.clip(1 - d, 0, 1), .1, .98), r), fall * .88 * edge); pool = np.clip(1.15 - g / (12 + 88 * _S((f - 3.) / 8.)), 0, 1) * (f > 2) * fade; _over(out, r[2], np.clip(pool * 1.6, 0, 1) * .85 * edge); _over(out, r[4], np.clip(pool * 1.3 - .45 + .22 * n2, 0, 1) * (pool > 0) * .8 * edge)
    drop = 1 - _S((f - 3.) / 6.) ; ease = drop ** 1.6; cw = 138.; k = cw / w; cy = -62 - 150 * ease + (2.2 * np.sin((f - 9) * 1.6) * land if hit else 0); show = _S((f - 2.) / 2.) * fade; cx = .0
    rad, th = np.hypot(x - cx, y - cy), np.arctan2(y - cy, x - cx); glory = _S((f - 8.) / 3.) * fade; rays = np.clip(np.sin(th * 18 + f * .10) * 1.1 + np.sin(th * 7 - f * .08) * .9 - .55, 0, 1) * np.exp(-(rad / 92) ** 2); V = _S((1 - rad / 112) / .6) * edge; _over(out, r[2], np.exp(-(rad / 78) ** 2) * .62 * glory * V); _over(out, r[4], rays * glory * .85 * V); _over(out, tk[3], np.exp(-((rad - 84 - 1.5 * np.sin(th * 24)) / 1.4) ** 2) * glory * .75 * edge); _over(out, tk[4], np.exp(-((rad - 78) / .8) ** 2) * glory * .7 * edge)
    for a in range(12):      # twelve lights in the ring, one for each tribe
        t_ = a * np.pi / 6 + f * .05; lx, ly = cx + 81 * np.cos(t_), cy + 81 * np.sin(t_); e = np.hypot(x - lx, y - ly); _over(out, r[3], np.exp(-(e / 5) ** 2) * glory * edge); _over(out, r[6], np.exp(-(e / 2.1) ** 2) * glory * edge)
    b = _put(im, H, W, x0, y0, res, (cx, cy), k, np.radians(5 * ease * np.sin(f * .7)), (w * .5, h * .56)); al = b[..., 3] / 255; _over(out, r[3], np.clip(_blur(al, 3.0 * res) * 1.5, 0, .9) * show * edge); _over(out, (36, 16, 2), np.clip(_blur(al, .5 * res) * 1.7, 0, 1) * show * edge); v = b[..., :3].max(2, keepdims=True) / np.maximum(b[..., 3:], 1); b[..., :3] = np.clip(b[..., :3] * (.86 + .42 * v + .18 * glory), 0, b[..., 3:]); _lay(out, b, show * edge); sh = np.exp(-(((x + y * .6) - (-130 + 26 * ((f - 6) % 11))) / 7) ** 2); _over(out, r[6], al * sh * .55 * show * edge)
    for gx, gy, c in ((0, -.33, tk), (-.415, -.13, r), (.415, -.13, r), (0, .07, r)): _over(out, c[6], _twinkle(x, y, cx + gx * cw, cy + gy * h * k, 22 * (.5 + .5 * np.sin(f * .9 + gx * 9)) + .1, 0) * glory * edge)
    if hit:      # it lands: the floor opens in light and a ring runs out
        u = (f - 9) / (n - 10.); R = 14 + 92 * (1 - (1 - min(u * 1.8, 1)) ** 2); cr = _cracks(H, W, x0, y0, res, 0, 7, 11, 104, .16, 924, min(1, (f - 8) / 3.)); _over(out, r[3], np.clip(_blur(cr, 2.0 * res) * 1.9, 0, .9) * fade * edge); _over(out, r[6], cr * .9 * fade * edge); _over(out, r[5], np.exp(-((g - R) / (7 * land + 2.2)) ** 2) * (1 - min(u * 1.5, 1)) * edge); _over(out, r[6], np.exp(-(rad / 52) ** 2) * land * .55 * edge)
    for i in range(26): p = (rng.uniform(0, 1) + f / 13.) % 1; px, py = rng.uniform(-84, 84), 6 - 190 * p; _over(out, r[5], np.clip((1.6 * (1 - p) + .2 - np.hypot(x - px, y - py)) * 1.8, 0, 1) * max(glory, pour * .4 * fade) * edge)
    return _done(out, x0, y0, res)
