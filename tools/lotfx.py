"""The powers of Lot, painted per pixel: a lump of salt out of his sling, the burning sulfur that fell on Sodom (Bereshit 19:24),
and the pillar of salt that stood there in the morning (Bereshit 19:26). Used through holyfx.render, like the other magic."""
import cv2, numpy as np
from hexfx import _ramp, _noise, _grid, _over, _done
from fallenfx import _edge, _soft, _blur, _cracks, _twinkle, _r, _S
from wisdomfx import _tail
N = 8
SALT = np.float32([[46, 44, 62], [98, 96, 118], [156, 154, 172], [204, 202, 212], [234, 232, 236], [252, 250, 248], [255, 255, 255]])
SULFUR = np.float32([[18, 6, 30], [112, 20, 10], [214, 62, 10], [252, 132, 18], [255, 196, 54], [255, 236, 138], [255, 253, 232]])
FRAMES = dict(saltpillar=28); TICKS = dict(saltpillar=3); BOX = {}

def _facets(u, v, seed, size, res):
    """Crystal faces: every point belongs to the nearest seed, every seed has its own tilt. Returns (shade 0..1, edge 0..1)."""
    rng = np.random.default_rng(seed); span = 200.; n = int((span / size) ** 2); c = rng.uniform(-span / 2, span / 2, (n, 2)).astype(np.float32); t = rng.uniform(-1, 1, n).astype(np.float32); d1 = np.full(u.shape, 1e9, np.float32); d2 = d1.copy(); s = np.zeros(u.shape, np.float32); lo = (float(u.min()) - 2 * size, float(v.min()) - 2 * size); hi = (float(u.max()) + 2 * size, float(v.max()) + 2 * size)
    for (a, b), q in zip(c, t):
        if a < lo[0] or b < lo[1] or a > hi[0] or b > hi[1]: continue
        d = np.hypot(u - a, (v - b) * .62); near = d < d1; d2 = np.where(near, d1, np.minimum(d2, d)); s = np.where(near, q, s); d1 = np.where(near, d, d1)
    return .5 + .5 * s, np.clip(1 - (d2 - d1) * res * .22, 0, 1)

def saltstone(f, tint=None):
    """A lump of rock salt from the shore of the dead sea, slung: turning, glittering, grains torn off behind it."""
    res = 4.2; x0, x1, y0, y1 = -66, 26, -22, 22; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(SALT, tint) if tint else SALT; out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; fl, t, fine = _tail(x, y, H, W, res, f, 1101, 9, 72, 13.5, 3.5)
    _over(out, r[2], np.clip(_blur(np.clip(fl, 0, 1), 1.8 * res) * .6, 0, .5) * edge); _over(out, _ramp(np.clip(.62 + .22 * fine - .12 * t, .2, 1), r), np.clip(fl * 1.25 - .35, 0, 1) ** 1.4 * .62 * edge); rng = np.random.default_rng(1103)
    for i in range(34):      # grains
        p = (rng.uniform(0, 1) + f / N) % 1; px, py = 4 - 66 * p, rng.uniform(-12, 12) * (1 + .5 * p); s = (.5 + (i % 4) * .32) * (1 - .6 * p); a = i + q * 2; e = np.abs((x - px) * np.cos(a) + (y - py) * np.sin(a)) + np.abs(-(x - px) * np.sin(a) + (y - py) * np.cos(a)); _over(out, r[5], np.clip((s * 1.5 - e) * 2.4 + .3, 0, 1) * edge)
    c, s = np.cos(q), np.sin(q); u, v = (x - 5) * c + y * s, -(x - 5) * s + y * c; rad, th = np.hypot(u, v), np.arctan2(v, u); R = 10.4 + 1.5 * np.cos(3 * th + .6) + .9 * np.cos(5 * th + 2) + .5 * np.cos(8 * th); body = np.clip((R - rad) * res * .7 + .5, 0, 1); sh, ed = _facets(u, v, 1104, 5.4, res); rel = np.clip(.60 - .034 * ((x - 5) * .5 + y) - .012 * rad, 0, 1)
    _over(out, (16, 14, 26), np.clip(_blur(body, .5 * res) * 1.6, 0, 1) * edge); _over(out, _ramp(np.clip(rel + .34 * (sh - .5), .06, 1), r), body * edge); _over(out, r[6], ed * body * .55 * edge); _over(out, r[1], np.clip((rad - R + 1.6) / 1.6, 0, 1) * body * np.clip(.04 * (y + 4), 0, .7) * edge)
    for k in range(3): a = k * 2.1 + .4; px, py = 5 + 6.2 * np.cos(a + q), 6.2 * np.sin(a + q); _over(out, r[6], _twinkle(x, y, px, py, 7 + 3 * np.sin(q * 2 + k * 2), .3) * (.55 + .45 * np.sin(q * 2 + k * 2)) * edge)
    return _done(out, x0, y0, res)

def brimstone(f, tint=None):
    """Burning sulfur: a black stone split by heat, yellow fire torn back from it, blue where the sulfur burns."""
    res = 4.2; x0, x1, y0, y1 = -86, 32, -27, 27; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(SULFUR, tint) if tint else SULFUR; out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; fl, t, fine = _tail(x, y, H, W, res, f, 1111, 19, 100, 24, 6.); blue = (60, 104, 255) if not tint else r[3]
    _over(out, r[1], np.clip(_blur(np.clip(fl, 0, 1), 2.4 * res) * 1.05, 0, .82) * edge); rimf = np.clip(fl * 1.5, 0, 1) * np.clip(1 - fl * 1.15, 0, 1); _over(out, _ramp(np.clip(fl * .80 - .30 * t + .08 * fine, .05, .95), r), np.clip(fl * 1.5 - .2, 0, 1) * .95 * edge); _over(out, blue, rimf * 1.5 * np.clip(t * 1.6 - .1, 0, 1) * .75 * edge); _over(out, r[5], np.exp(-(np.hypot(x - 8, y) / 11.5) ** 2) * .8 * edge)
    u, v = (x - 8) * np.cos(q) + y * np.sin(q), -(x - 8) * np.sin(q) + y * np.cos(q); rad, th = np.hypot(u, v), np.arctan2(v, u); R = 10.8 + 1.3 * np.cos(2 * th + 1) + 1. * np.cos(5 * th) + .6 * np.cos(7 * th + 2); body = np.clip((R - rad) * res * .7 + .5, 0, 1); sh, ed = _facets(u, v, 1114, 5.2, res); _over(out, (20, 8, 6), np.clip(_blur(body, .5 * res) * 1.5, 0, 1) * edge); tone = np.clip(.34 + .30 * (sh - .5) - .03 * y - .012 * rad, 0, 1)[..., None]; _over(out, np.float32([34, 20, 20]) * (1 - tone) + np.float32([168, 132, 84]) * tone, body * edge)
    g = np.clip(ed * 1.25 - .18, 0, 1) * body; _over(out, r[3], np.clip(_blur(g, .5 * res) * 1.5, 0, 1) * body * edge); _over(out, r[6], np.clip(ed * 1.6 - .75, 0, 1) * body * edge); _over(out, r[4], np.clip((rad - R + 2.2) / 2.2, 0, 1) * body * np.clip(.55 + (x - 8) / 20, 0, 1) * edge); rng = np.random.default_rng(1115)
    for i in range(30): p = (rng.uniform(0, 1) + f / N * (1 + i % 2)) % 1; px, py = 6 - 84 * p, rng.uniform(-15, 15) * (1 + .5 * p) + 3 * np.sin(p * 9 + i); _over(out, r[5] if i % 4 else blue, np.clip((1.35 * (1 - p) + .25 - np.hypot((x - px) * .7, y - py)) * 2, 0, 1) * edge)
    return _done(out, x0, y0, res)

def saltpillar(f, tint=None):
    """Fire and sulfur come down on the place, and where somebody turned to look there stands a pillar of salt."""
    n = FRAMES["saltpillar"]; res = 2.5; x0, x1, y0, y1 = -124, 124, -232, 22; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(SULFUR, tint) if tint else SULFUR; s_ = _r(SALT, tint) if tint else SALT; out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1 + 8, 9); V = _soft(x, y, x0, x1, y0, y1, .8); fade = 1 - _S((f - n + 5.) / 4.6); rng = np.random.default_rng(1121); g = np.hypot(x, (y - 5) * 4.4); n1 = np.roll(_noise(W, H, 9 * res, 1122, 2.6).T, int(f * 7 * res), 0); n2 = np.roll(_noise(W, H, 26 * res, 1123, 2.).T, int(f * 4 * res), 0); blue = (70, 110, 255) if not tint else r[3]
    heat = _S((f + 1) / 4.) * fade; _over(out, r[1], np.clip(V * (.55 + .8 * n2), 0, 1) * .62 * heat); low = np.clip((y + 70 + 46 * n2 + 20 * n1) / 74, 0, 1) * np.clip((13 - y) / 8, 0, 1) * _S((1.02 - np.abs(x + 9 * n1) / 112) / .5) * heat * (1 - .55 * _S((f - 15) / 6.)); _over(out, _ramp(np.clip(low * .80 + .14 * n1, .05, .86), r), np.clip(low * 1.5 - .25, 0, 1) * .85 * edge); _over(out, blue, np.clip(low * 1.6 - .1, 0, 1) * np.clip(.55 - low, 0, 1) * 1.1 * edge)
    for i in range(22):      # the rain of it: each one falls steeply, burns, and bursts on the floor
        t0 = i * .62 + rng.uniform(-.4, .4); gx = rng.uniform(-104, 104); ln = rng.uniform(34, 62); wd = rng.uniform(2.0, 4.2); u = (f - t0) / 3.1
        if u < 0: continue
        if u < 1: hx, hy = gx - 58 * (1 - u), 6 - 236 * (1 - u); al = (x - hx) * .24 + (y - hy) * .971; ac = -(x - hx) * .971 + (y - hy) * .24; m = np.clip((1 - np.abs(ac + n1 * 2.2 * np.clip(-al / ln, 0, 1)) / (wd * np.clip(1 + al / ln, 0, 1) ** .7 + .05)) * 1.6, 0, 1) * (al < wd) * (al > -ln); _over(out, r[2], np.clip(_blur(m, 1.6 * res) * 1.5, 0, .9) * edge); _over(out, _ramp(np.clip(.95 + al / ln * .75, .1, 1), r), m * edge); _over(out, r[6], np.exp(-(np.hypot(al, ac) / wd) ** 2) * edge)
        else: a = np.exp(-(f - t0 - 3.1) / 1.7); e = np.hypot(x - gx, (y - 6) * 2.2); _over(out, r[4], np.exp(-((e - 6 - 20 * (1 - a)) / 3.5) ** 2) * a * .8 * edge); _over(out, r[5], np.exp(-(np.hypot((x - gx) / (5 + 7 * (1 - a)), (y - 2) / (15 * a + 2))) ** 2) * (y < 9) * a * edge)
    if f >= 9:      # the pillar
        up = 1 - (1 - np.clip((f - 9) / 4.2, 0, 1)) ** 3; land = np.exp(-(f - 9) / 2.6); T = 148. * up; yy = np.clip((7 - y) / 148., 0, 1.2); prof = 19.5 + 12 * np.exp(-yy / .07) + 2.6 * np.sin(yy * 9 + .5) + 3.4 * np.exp(-((yy - .80) / .09) ** 2) - 6.5 * np.exp(-((yy - .665) / .05) ** 2); cx = 2.2 * np.sin(yy * 5.); jag = _noise(H, W, 9 * res, 1125, 1.2) * .7 + _noise(H, W, 26 * res, 1126, 1.) * 1.5; top = T - 9 * (np.abs(x - cx) / 12) ** 2 - 1.5 * jag; ux = (x - cx) / (prof + jag); body = np.clip((1 - np.abs(ux)) * 12 * res * .5, 0, 1) * np.clip((7 - y) * res * .5, 0, 1) * np.clip((top - (7 - y)) * res * .3, 0, 1); sh, ed = _facets(x, y * .62, 1127, 13., res); lum = np.clip(.56 - .34 * ux - .30 * ux ** 2 + .58 * (sh - .5) + .02 * jag, .04, .96)
        _over(out, s_[5], np.clip(_blur(body, 5 * res) * .7, 0, .34) * fade * edge); _over(out, (22, 16, 26), np.clip(_blur(body, .7 * res) * 1.6, 0, 1) * fade * edge); col = _ramp(lum, s_); warm = np.clip(np.abs(ux) * 1.5 - .72, 0, 1)[..., None]; _over(out, col * (1 - .55 * warm) + np.float32(r[4]) * .55 * warm, body * fade * edge); _over(out, s_[6], ed * body * .32 * fade * edge); _over(out, s_[1], np.clip(ed * 1.4 - .9, 0, 1) * body * np.clip(ux + .2, 0, 1) * .6 * fade * edge)
        for k in range(7): a = (k * .37 + f * .21) % 1; px, py = 24 * np.sin(k * 2.3), 2 - 140 * ((k * .617) % 1) * up; _over(out, s_[6], _twinkle(x, y, px * .55, py, 13 * np.sin(a * np.pi) + .1, .2) * np.sin(a * np.pi) * fade * edge)
        cr = _cracks(H, W, x0, y0, res, 0, 7, 12, 110, .16, 1128, min(1, (f - 8) / 3.)); _over(out, s_[4], np.clip(_blur(cr, 1.8 * res) * 1.6, 0, .85) * fade * edge); _over(out, s_[6], cr * .95 * fade * edge); R = 14 + 96 * (1 - (1 - min((f - 9) / 9., 1)) ** 2); _over(out, s_[6], np.exp(-((g - R) / (8 * land + 2.3)) ** 2) * (1 - min((f - 9) / 11., 1)) * edge); _over(out, s_[6], np.exp(-(np.hypot(x / 1.1, (y + 62) / 1.7) / (22 + 34 * land)) ** 2) * land * .9 * V)
        dust = np.clip(1.15 - np.hypot(x / (28 + 66 * (1 - land)), (y - 3) / (10 + 13 * (1 - land))) + .5 * n1, 0, 1) * (y < 14) * np.clip(1.2 - (f - 9) / 10., 0, 1) * _S((1 - np.abs(x) / 118) / .4); _over(out, s_[4], dust * .75 * edge)
        for i in range(38): t0 = rng.uniform(0, 12); q = (f - 9 + t0) % 12 / 12.; a = rng.uniform(-1, 1); px, py = a * (16 + 54 * q), -rng.uniform(0, 140) * up + 60 * q ** 2; _over(out, s_[5], np.clip((1.4 * (1 - q) + .15 - np.hypot(x - px, y - py)) * 1.8, 0, 1) * (py < 8) * fade * edge)
    for i in range(30): p = (rng.uniform(0, 1) + f / 13.) % 1; px, py = rng.uniform(-108, 108) + 6 * np.sin(p * 8 + i), 6 - 210 * p; _over(out, r[5], np.clip((1.5 * (1 - p) + .2 - np.hypot(x - px, y - py)) * 1.8, 0, 1) * heat * edge)
    return _done(out, x0, y0, res)
