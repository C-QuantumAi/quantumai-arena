"""Painted per pixel for the two women who fight with the curved knife. Delilah: the knife she throws, the seven locks (Shoftim 16:19)
and the silver of the five lords, eleven hundred pieces from each (Shoftim 16:5). Rossella: the shot out of her pistol and the volley
that ends her finisher. Used through holyfx.render, like the other magic."""
import cv2, numpy as np
from hexfx import _ramp, _noise, _grid, _over, _done
from fallenfx import _edge, _soft, _blur, _cracks, _twinkle, _r, _S
from wisdomfx import _tail
N = 8
STEEL = np.float32([[18, 20, 34], [62, 70, 92], [122, 132, 154], [178, 188, 204], [220, 227, 236], [246, 249, 252], [255, 255, 255]])
POWDER = np.float32([[10, 12, 46], [26, 44, 150], [66, 112, 244], [255, 176, 70], [255, 220, 138], [255, 244, 212], [255, 255, 255]])
HAIR = ((38, 22, 14), (74, 46, 28), (116, 76, 46), (176, 126, 80))
FRAMES = dict(silver=32, volley=24, locks=20); TICKS = dict(silver=3, volley=3, locks=3)

def _win(out, x0, y0, res, cx, cy, r):
    """The part of the picture round (cx, cy), with its own coordinates: for many small things."""
    H, W = out.shape[:2]; a, b = max(0, int((cy - r - y0) * res)), min(H, int((cy + r - y0) * res) + 2); c, d = max(0, int((cx - r - x0) * res)), min(W, int((cx + r - x0) * res) + 2)
    if a >= b or c >= d: return None, None, None
    yy, xx = np.mgrid[a:b, c:d].astype(np.float32); return out[a:b, c:d], (xx + .5) / res + x0 - cx, (yy + .5) / res + y0 - cy

def throwknife(f, tint=None):
    """Her throwing knife, point first: polished steel, a ring on the end of the grip, a red ribbon and the cut air behind it."""
    res = 4.5; x0, x1, y0, y1 = -64, 24, -15, 15; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(STEEL, tint) if tint else STEEL; out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 4); q = f / N * 2 * np.pi
    fl, t, fine = _tail(x, y, H, W, res, f, 1201, 0, 60, 7.5, 2.); _over(out, r[3], np.clip(fl * 1.1 - .2, 0, 1) ** 1.3 * .5 * edge)
    for k, c0 in ((-1.4, -.6), (1.6, .8)): _over(out, r[5], np.exp(-((y - k - .6 * np.sin(x * .16 + q + c0)) / .42) ** 2) * np.clip((x + 60) / 48, 0, 1) * (x < 0) * .7 * edge)
    s = np.clip((-12 - x) / 26, 0, 1); mid = 3.2 * s * np.sin(-x * .30 + q) + 1.6 * s * np.sin(-x * .13 + q); w = 2.3 * (1 - .55 * s) * (.55 + .45 * np.abs(np.cos(-x * .15 + q / 2))); rib = np.clip((w - np.abs(y - mid)) * res * .7 + .5, 0, 1) * (x < -11.5) * (x > -38); red = np.float32(tint) * .8 if tint else np.float32([158, 24, 42])
    _over(out, red * .25, np.clip((w + .7 - np.abs(y - mid)) * res * .7 + .5, 0, 1) * (x < -11) * (x > -38.6) * edge); _over(out, red * (.72 + .42 * np.cos(-x * .30 + q))[..., None], rib * edge)
    half = np.where(x < 13, 2.3 + .45 * np.sin((x - 2) * .28), 2.35 * np.clip((21.5 - x) / 8.5, 0, 1) ** .78) * (x > -1); blade = np.clip((half - np.abs(y)) * res * .8 + .5, 0, 1) * (x > -1) * (x < 21.5); _over(out, (14, 14, 24), np.clip((half + .5 - np.abs(y)) * res * .8 + .5, 0, 1) * (x > -1.4) * (x < 22.4) * edge)
    lum = np.where(y < 0, .80 - .10 * np.abs(y) / 2.4, .36 + .16 * np.abs(y) / 2.4) + .30 * np.exp(-((x - (q / 6.283 * 34 - 6) + y) / 2.4) ** 2); _over(out, _ramp(np.clip(lum, 0, 1), r), blade * edge); _over(out, r[1], np.exp(-(y / .35) ** 2) * (x > 0) * (x < 15) * .6 * edge); _over(out, r[6], np.exp(-((np.abs(y) - half + .5) / .4) ** 2) * (y < 0) * blade * .8 * edge)
    guard = np.clip((1.15 - np.abs(x + 1.1)) * res + .5, 0, 1) * np.clip((3.7 - np.abs(y)) * res + .5, 0, 1); _over(out, (30, 18, 8), np.clip((1.55 - np.abs(x + 1.1)) * res + .5, 0, 1) * np.clip((4.1 - np.abs(y)) * res + .5, 0, 1) * edge); _over(out, np.float32([206, 158, 74]) * (1.05 - .09 * (y + 4.5))[..., None], guard * edge)
    grip = np.clip((1.25 - np.abs(y)) * res + .5, 0, 1) * (x < -2) * (x > -10); _over(out, (22, 12, 10), np.clip((1.65 - np.abs(y)) * res + .5, 0, 1) * (x < -1.8) * (x > -10.4) * edge); _over(out, np.float32([118, 66, 42]) * (.95 + .3 * np.sin(x * 3.2 + y))[..., None], grip * edge); d = np.abs(np.hypot(x + 12.1, y) - 1.9); _over(out, (20, 14, 12), np.clip((1.25 - d) * res + .5, 0, 1) * edge); _over(out, r[3], np.clip((.62 - d) * res + .5, 0, 1) * edge)
    _over(out, r[6], _twinkle(x, y, 18, -.6, 8 + 3 * np.sin(q), .2) * (.55 + .4 * np.sin(q)) * edge); return _done(out, x0, y0, res)

def leadshot(f, tint=None):
    """The ball out of her pistol: white hot, a short gold flame behind it and the blue of her powder round that."""
    res = 4.2; x0, x1, y0, y1 = -50, 16, -11, 11; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(POWDER, tint) if tint else POWDER; out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 4); fl, t, fine = _tail(x, y, H, W, res, f, 1211, 6, 52, 6.4, 1.2)
    _over(out, r[2], np.clip(_blur(np.clip(fl, 0, 1), 1.3 * res) * .95, 0, .8) * edge); _over(out, _ramp(np.clip(1. - .62 * t + .06 * fine, .3, 1), r), np.clip(fl * 1.5 - .25, 0, 1) * edge); _over(out, r[6], np.exp(-((x - 3) / 9) ** 2 - (y / 1.7) ** 2) * edge); _over(out, r[6], np.clip((2.9 - np.hypot(x - 6, y)) * res * .6, 0, 1) * edge)
    return _done(out, x0, y0, res)

def locks(f, tint=None):
    """Seven locks of hair, cut one after the other, turning as they come down. (0, 0) is the head, the floor is 100 below it."""
    n = FRAMES["locks"]; res = 4.5; x0, x1, y0, y1 = -50, 50, -26, 110; H, W = int((y1 - y0) * res), int((x1 - x0) * res); q = 2; S = res * q; out = np.zeros((H * q, W * q, 4), np.float32); rng = np.random.default_rng(1221); fade = 1 - _S((f - n + 5) / 4.5)
    for i in range(7):
        t = f - i * 1.1; side = -1 if i % 2 else 1; sx, L = rng.uniform(3, 14) * side, rng.uniform(30, 42); ph, lay, bend = rng.uniform(0, 6), rng.uniform(-.25, .25), rng.uniform(.8, 1.3) * side; seeds = rng.uniform(-1, 1, (26, 4))
        if t < 0: continue
        g = min(t / 9., 1.); cy = -14 + 112 * g ** 1.5; cx = sx * (1 + 1.1 * g) + 6 * np.sin(t * .5 + ph) * (1 - g ** 3); land = _S((g - .84) / .16); a = (np.pi / 2 + .7 * np.sin(t * .42 + ph)) * (1 - land) + lay * land
        s = np.linspace(0, 1, 40)
        for k in range(26):     # fine strands that start together where the knife went through, and end in a point
            e = seeds[k]; c = (k - 12.5) / 12.5; wide = 1.5 * np.clip(s * 9 + .5, 0, 1) + 2.6 * s ** 1.3 + 1.1 * e[3] * s ** 2; u = (s * (1 - .30 * abs(c) ** 1.5 - .20 * abs(e[0])) - .45) * L
            v = c * wide + bend * 4.2 * np.sin(s * 4.6 + ph * .2 + t * .16 * (1 - land)) * s ** .8 * (1 - .45 * land) + e[1] * .5 * s + 1.6 * bend * s ** 3; px, py = cx + u * np.cos(a) - v * np.sin(a), np.minimum(cy + u * np.sin(a) + v * np.cos(a), 99 + 1.2 * e[2]); lum = np.clip(.34 + .42 * np.exp(-((c + .30) / .34) ** 2) + .16 * e[3], .05, 1.) * 3; j = min(2, int(lum)); col = np.float32(HAIR[j]) * (1 - lum + j) + np.float32(HAIR[j + 1]) * (lum - j)
            if tint: col = np.float32(tint) * (.25 + .30 * lum)
            x_, y_ = np.int32((np.array([px.min(), px.max()]) - x0) * S), np.int32((np.array([py.min(), py.max()]) - y0) * S); ox, oy = max(0, x_[0] - 8), max(0, y_[0] - 8); w = np.s_[oy:y_[1] + 9, ox:x_[1] + 9]
            if out[w].size == 0: continue
            m = np.zeros(out[w].shape[:2], np.uint8); cv2.polylines(m, [np.int32(np.stack([(px - x0) * S - ox, (py - y0) * S - oy], 1) * 16)], False, 255, 2, cv2.LINE_AA, 4); _over(out[w], tuple(float(z) for z in np.clip(col, 0, 255)), m.astype(np.float32) / 255 * fade)
    out = cv2.resize(out, (W, H), interpolation=cv2.INTER_AREA); x, y, _, _ = _grid(x0, x1, y0, y1, res); cut = f % 3 / 3.
    if f < 9: _over(out, (255, 255, 255), _twinkle(x[:H, :W], y[:H, :W], 9 * np.sin(f * 2.1), -6 + 5 * np.cos(f * 1.7), 17 * (1 - cut), .5) * (1 - cut) * .95)
    return _done(out, x0, y0, res)

def _coin(out, x0, y0, res, r, cx, cy, R, face, turn, al=1.):
    """One silver piece. face: 1 seen from the front .. 0 from the edge; turn: which way it leans."""
    w, x, y = _win(out, x0, y0, res, cx, cy, R + 1.4)
    if w is None: return
    u, v = x * np.cos(turn) + y * np.sin(turn), -x * np.sin(turn) + y * np.cos(turn); b = max(.13, abs(face)); e = np.hypot(u / R, v / (R * b)); px = res * R * b * .75
    _over(w, (16, 18, 30), np.clip((1 + .75 / (R * b) - e) * px + .3, 0, 1) * al); lum = .40 + .22 * abs(face) + .42 * (-x * .5 - y * .8) / R; rim = np.exp(-((e - .86) / .13) ** 2); _over(w, _ramp(np.clip(lum + .30 * rim, .05, .97), r), np.clip((1 - e) * px + .5, 0, 1) * al)
    if b > .45: _over(w, r[1], np.clip((.40 - np.hypot(u / R + .06, v / (R * b) * .8 + .05)) * 4, 0, 1) * .55 * al); _over(w, r[5], np.exp(-((np.hypot(u / R + .12, v / (R * b) * .8 + .12) - .36) / .09) ** 2) * .7 * al); _over(w, r[1], np.exp(-((e - .68) / .06) ** 2) * .6 * al)

def silver(f, tint=None):
    """Eleven hundred pieces of silver from each of the five lords: they come down like hail and lie in a heap."""
    n = FRAMES["silver"]; res = 2.9; x0, x1, y0, y1 = -124, 124, -232, 20; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(STEEL, tint) if tint else STEEL; out = np.zeros((H, W, 4), np.float32); V = _soft(x, y, x0, x1, y0, y1, .8); edge = _edge(x, y, x0, x1, y0, y1 + 8, 9); fade = 1 - _S((f - n + 5.) / 4.6); rng = np.random.default_rng(1231); pour = _S(f / 5.) * (1 - _S((f - 19) / 5.)); g = np.hypot(x, (y - 4) * 4.2)
    _over(out, r[3], np.clip(V * np.exp(-(x / 62) ** 2), 0, 1) * .34 * pour); _over(out, r[4], np.exp(-(g / (40 + 30 * _S((f - 8) / 9.))) ** 2) * (y < 15) * .55 * _S((f - 7) / 4.) * fade * edge)
    for i in range(16): gx = rng.uniform(-88, 88); ln = rng.uniform(40, 90); yy = ((rng.uniform(0, 1) + f / rng.uniform(4.5, 7)) % 1) * 260 - 240; _over(out, r[5], np.exp(-((x - gx) / .55) ** 2) * np.clip(1 - np.abs(y - yy) / ln, 0, 1) * .42 * pour * (y < 6) * edge)
    grow = _S((f - 8) / 11.); heap = []
    for i in range(260):      # the heap, from the back to the front and from the floor up
        a = rng.uniform(-1, 1); a = np.sign(a) * abs(a) ** 1.25; top = 40 * np.clip(1 - abs(a) ** 1.5, 0, 1); h = rng.uniform(0, 1) ** .8 * top; z = rng.uniform(-1, 1); heap.append((z * 3.4 - h * .02, a * 84 + rng.uniform(-3, 3), 4 + z * 4 - h, rng.uniform(.28, .62), rng.uniform(-.5, .5), h / 40. * .72 + rng.uniform(0, .28)))
    for z, cx, cy, face, turn, when in sorted(heap):
        if when < grow: _coin(out, x0, y0, res, r, cx, cy + 6 * (1 - _S((grow - when) * 12)) * -1, 5.3, face, turn, fade)
    for i in range(170):      # the ones still in the air: they turn, strike, jump once to the side and roll out
        t0 = i * .113 - 1.5 + rng.uniform(-.6, .6); gx = rng.normal(0, 36); hit = 4 - 36 * np.clip(1 - (abs(gx) / 84) ** 1.5, 0, 1) * grow; sp, ph, R = rng.uniform(1.1, 2.1), rng.uniform(0, 6), rng.uniform(4.6, 6.2); u = (f - t0) / 3.6; vx = rng.uniform(.5, 1) * (1 if gx > 0 else -1)
        if u < 0 or u > 2.1: continue
        if u < 1: cx, cy = gx, -240 + (240 + hit) * (.35 * u + .65 * u * u)
        else: b = u - 1; cx, cy = gx + vx * 44 * b, hit - 74 * b + 84 * b * b
        if cy > 8 or abs(cx) > 116: continue
        if u < 1: w, a_, b_ = _win(out, x0, y0, res, cx, cy - 15, 22); w is not None and _over(w, r[4], np.exp(-(a_ / (R * .55)) ** 2) * np.clip((15 - b_) / 30, 0, 1) * (b_ < 15) * .30)
        _coin(out, x0, y0, res, r, cx, cy, R, np.cos(f * sp + ph), ph + f * .3, min(1, (2.1 - u) * 3))
        if 1 <= u < 1.25: _over(out, r[6], _twinkle(x, y, cx, hit, 16 * (1.25 - u) * 4, .4) * .9 * edge)
    for k in range(9): a = (k * .37 + f * .17) % 1; cx = 62 * np.sin(k * 2.4); _over(out, r[6], _twinkle(x, y, cx, 1 - 33 * np.clip(1 - (abs(cx) / 84) ** 1.5, 0, 1) * grow, 15 * np.sin(a * np.pi) + .1, .2) * np.sin(a * np.pi) * grow * fade * edge)
    if 9 <= f < 22: e = 14 + 100 * (1 - (1 - (f - 9) / 13.) ** 2); _over(out, r[6], np.exp(-((g - e) / 4) ** 2) * (1 - (f - 9) / 13.) * (y < 16) * edge)
    return _done(out, x0, y0, res)

def volley(f, tint=None):
    """Rossella empties the pistol: shots from her side cross the place one after the other, and the last two go off together."""
    n = FRAMES["volley"]; res = 2.9; x0, x1, y0, y1 = -124, 124, -176, 20; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(POWDER, tint) if tint else POWDER; out = np.zeros((H, W, 4), np.float32); V = _soft(x, y, x0, x1, y0, y1, .8); edge = _edge(x, y, x0, x1, y0, y1 + 8, 9); rng = np.random.default_rng(1241); big = f - 10
    smoke = np.roll(_noise(H, W, 15 * res, 1242, .8), -int(f * 3.2 * res), 0) * .6 + np.roll(_noise(H, W, 7 * res, 1243, 1.), int(f * 1.6 * res), 1) * .4; gone = 1 - _S((f - n + 9.) / 8.6)
    for i in range(7):
        t = f - i * 1.35; cy = -66 + rng.uniform(-34, 30); tilt = rng.uniform(-.10, .10); cx = rng.uniform(-9, 9)
        if t < 0: continue
        d = (y - cy) - (x - cx) * tilt; p = np.exp(-t / 1.25); head = -124 + 250 * min(1, (t + .7) / 1.3); _over(out, r[2], np.exp(-(d / (7.5 * p + .6)) ** 2) * (x < head) * p * .85 * edge); _over(out, _ramp(np.clip(.5 + .5 * p, 0, 1), r), np.exp(-(d / (2.7 * p + .25)) ** 2) * (x < head) * np.clip(p * 1.35, 0, 1) * edge)
        rad = np.hypot(x - cx, y - cy); _over(out, r[4], _twinkle(x, y, cx, cy, 44 * p + 1, i * .7) * p * edge); _over(out, r[6], np.exp(-(rad / (13 * p + .5)) ** 2) * p * edge); _over(out, r[3], np.exp(-((rad - 30 * (1 - p)) / 2.4) ** 2) * p * .8 * edge)
        for k in range(9): a = k * .7 + i + rng.uniform(-.3, .3); v = rng.uniform(12, 34); px, py = cx + v * t * .8 * np.cos(a), cy + v * t * .8 * np.sin(a) + 1.1 * t * t; _over(out, r[2] if k % 3 == 0 else r[5], np.clip((1.7 * p + .1 - np.hypot(x - px, y - py)) * 1.8, 0, 1) * edge)
    puff = np.clip(1.05 - np.hypot((x + 8) / (34 + 4.2 * f), (y + 64 + 1.6 * f) / (26 + 3.0 * f)) + .44 * smoke, 0, 1) ** 1.3 * _S(f / 7.) * gone; _over(out, np.float32([150, 158, 190]) * (1 - .25 * np.clip(smoke, -1, 1))[..., None] if not tint else r[3], puff * .44 * V)
    if big >= 0:
        p = np.exp(-big / 2.7); ox, oy = x, y + 62; rad = np.hypot(ox, oy); a = np.arctan2(oy, ox); rg = np.random.default_rng(1244); wob = _noise(H, W, 20 * res, 1245, 1.) * .6 + _noise(H, W, 8 * res, 1246, 1.) * .4; R = 26 + 62 * (1 - p) ** .8; d = rad * (1 - .20 * wob) / R; lit = np.clip(p * 1.7, 0, 1)
        for k in range(17):     # long thin rays, no two alike
            b = rg.uniform(0, 6.283); ln = rg.uniform(52, 118) * (.55 + .45 * np.clip(1.4 - p, 0, 1)) * np.clip(p * 1.6, 0, 1); u, v = ox * np.cos(b) + oy * np.sin(b), -ox * np.sin(b) + oy * np.cos(b); m = np.exp(-(v / (3.1 * np.clip(1 - u / (ln + .1), 0, 1) + .05)) ** 2) * (u > 0) * (u < ln); _over(out, r[2], np.clip(_blur(m, 1.5 * res) * 1.5, 0, .8) * p * edge); _over(out, r[5] if k % 2 else r[4], m * np.clip(p * 1.3, 0, 1) * edge)
        _over(out, r[1], np.clip((1.42 - d) * 2.2, 0, 1) * lit * .7 * V); _over(out, r[2], np.clip((1.18 - d) * 3., 0, 1) * lit * (.9 - .4 * (1 - p)) * V); _over(out, _ramp(np.clip(1.06 - .50 * d + .12 * wob, .45, 1), r), np.clip((.92 - d + .18 * (p - .6)) * 3.4, 0, 1) * np.clip(p * 2.0 - .1, 0, 1) * V); _over(out, r[6], np.exp(-(rad / (30 * p + 1)) ** 2) * lit)
        _over(out, r[2], np.exp(-((rad - 112 * (1 - p)) / 2.6) ** 2) * p * .9 * V)
        for k in range(60): a_ = rg.uniform(0, 6.283); v = rg.uniform(7, 17); q = big + .5; px, py = v * q * np.cos(a_) * np.exp(-q * .06), -62 + v * q * np.sin(a_) * np.exp(-q * .06) + .5 * q * q; _over(out, r[2] if k % 3 == 0 else r[4], np.clip((1.9 * np.exp(-q / 5.5) - np.hypot(x - px, y - py)) * 1.8, 0, 1) * (py < 12) * np.clip((q - 1.2) / 2., 0, 1) * edge)
    return _done(out, x0, y0, res)
