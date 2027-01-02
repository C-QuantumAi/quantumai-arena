"""The powers of King Solomon, Ashmedai and King Agag, painted per pixel: the ring with the seal and the shamir, the barley-sized
creature that split stone without iron (Gittin 68a), and the throne on its six steps with a lion on either side of each
(I Kings 10:19); the burning skull off the staff of Ashmedai, the ring he stole, and his two wings, one set on the earth and one
in the sky (Gittin 68b); the iron spear of Amalek, the sand he travels in, and the ambush at Refidim (Shemot 17:8, Devarim 25:18).
Throne, skull, wing and spear are cut from the stage painting, the front photos and the sheets (art/solomon/v3/throne.webp,
art/ashmedai/v3/skull.webp and wing.webp, art/agag/v3/spear.webp). Used through holyfx.render, like the other magic."""
import cv2, numpy as np
from hexfx import _ramp, _noise, _grid, _over, _done
from fallenfx import _load, _put, _lay, _edge, _blur, _cracks, _twinkle, _r, _S, _soft
N = 8
REGAL = np.float32([[30, 14, 2], [110, 66, 10], [188, 130, 28], [238, 188, 66], [255, 222, 124], [255, 243, 194], [255, 254, 242]])
SEAL = np.float32([[6, 8, 46], [22, 40, 132], [52, 96, 212], [112, 168, 250], [176, 214, 255], [226, 242, 255], [255, 255, 255]])
SHAMIR = np.float32([[2, 24, 14], [10, 84, 46], [34, 158, 84], [104, 222, 128], [184, 250, 176], [230, 255, 220], [255, 255, 250]])
SHED = np.float32([[18, 2, 4], [92, 8, 6], [184, 30, 8], [246, 86, 18], [255, 156, 52], [255, 220, 130], [255, 250, 226]])
SAND = np.float32([[44, 26, 14], [112, 74, 40], [172, 122, 72], [212, 166, 108], [236, 202, 150], [250, 232, 196], [255, 252, 238]])
FRAMES = dict(sixsteps=28, onewing=24, ambush=24)
TICKS = dict(sixsteps=3, onewing=3, ambush=3)
BOX = {}

def _tail(x, y, H, W, res, f, seed, x1, L, wide, sway=5., rise=0.):
    """A flame or a wind streaming back from x1, L units long: (strength, t, fine noise)."""
    roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1); fine, big = roll(_noise(H, W, 5 * res, seed, 2.8), 2), roll(_noise(H, W, 13 * res, seed + 1, 2.4), 1); t = np.clip((x1 - x) / L, 0, 1); w = wide * np.clip(1 - t, 0, 1) ** .68 + .1; d = np.abs(y + rise * t + big * sway * t) / w; return np.clip((1.12 - d) * 1.5 + .6 * fine * (.25 + t) - 1.22 * t ** 1.4, 0, 1.25) * np.clip((x1 + 3 - x) / 10, 0, 1), t, fine

def _star(u, v, r):
    """Distance to the outline of a six-pointed star (two triangles, inradius r)."""
    a = [np.radians(q) for q in (90, 210, 330)]; A = np.max([u * np.cos(q) + v * np.sin(q) for q in a], 0) - r; B = np.max([-u * np.cos(q) - v * np.sin(q) for q in a], 0) - r; return np.minimum(np.abs(A), np.abs(B)), np.minimum(A, B)

def _ring(out, x, y, cx, cy, R, q, gold, glow, edge, res, lit=1.):
    """A signet ring, three quarters on: the band behind, the seal in front with the star cut into it and light in the cut."""
    a = .22 * np.sin(q); u, v = (x - cx) * np.cos(a) + (y - cy) * np.sin(a), -(x - cx) * np.sin(a) + (y - cy) * np.cos(a); sq = .46 + .06 * np.sin(q); e = np.hypot(u / R, (v + R * .34) / (R * sq)); th = np.arctan2((v + R * .34) / sq, u); bw = .15 + .04 * np.sin(th); band = np.clip((bw - np.abs(e - 1)) * R * res * .45 + .5, 0, 1); nb = (e - 1) / bw; sh = np.clip(.58 - .42 * nb * np.sin(th) - .24 * np.cos(th - 2.2 + q) + .2 * np.cos(th * 2 + q), .04, 1)
    _over(out, (22, 10, 2), np.clip(_blur(band, .45 * res) * 1.6, 0, 1) * edge); _over(out, _ramp(sh, gold), band * edge)
    d = np.hypot(u, v); B = R * .74; disc = np.clip((B - d) * res * .6 + .5, 0, 1); rim = np.clip((d - B * .80) / (B * .2), 0, 1); up = -(u * .45 + v * .9) / np.maximum(d, .1); tone = .60 + .30 * up * np.sin(rim * np.pi) + .10 * np.cos(u * .5 + q) - .22 * (np.abs(rim - .04) < .05); _over(out, (22, 10, 2), np.clip(_blur(disc, .5 * res) * 1.6, 0, 1) * edge); _over(out, _ramp(np.clip(tone, .05, .98), gold), disc * edge)
    for k in range(24): t_ = k * np.pi / 12; _over(out, gold[5], np.exp(-(np.hypot(u - B * .90 * np.cos(t_), v - B * .90 * np.sin(t_)) / .62) ** 2) * .8 * edge)
    s, inn = _star(u, v, B * .36); cut = (d < B * .80); _over(out, glow[0], np.clip((1.9 - s) * 1.2, 0, 1) * cut * .9 * edge); _over(out, glow[3], np.exp(-(s / 1.15) ** 2) * cut * lit * edge); _over(out, glow[6], np.exp(-(s / .48) ** 2) * cut * (.7 + .3 * np.sin(q * 2)) * lit * edge); _over(out, glow[3], np.exp(-(d / (B * .34)) ** 2) * .55 * lit * edge); tw = ((u + v * .8) - (-R * 2 + 4 * R * ((q / (2 * np.pi)) % 1))) / (R * .16); _over(out, gold[6], np.maximum(disc, band) * np.exp(-tw ** 2) * .65 * edge)

# ── King Solomon ─────────────────────────────────────────────────────────────
def sealring(f, tint=None):
    """The ring of King Solomon, thrown: gold, the seal cut into it, blue light standing in the cut and streaming behind."""
    res = 4.3; x0, x1, y0, y1 = -72, 30, -25, 25; x, y, H, W = _grid(x0, x1, y0, y1, res); g, b = _r(REGAL, tint), _r(SEAL, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; fl, t, fine = _tail(x, y, H, W, res, f, 1001, 12, 82, 17.5)
    _over(out, b[1], np.clip(_blur(np.clip(fl, 0, 1), 1.6 * res) * .95, 0, .8) * edge); _over(out, _ramp(np.clip(fl * .76 - .30 * t + .08 * fine, .06, .92), b), np.clip(fl * 1.45 - .2, 0, 1) * .88 * edge); _over(out, g[4], np.exp(-(np.hypot(x - 5, y) / 21) ** 2) * .55 * edge)
    rad = np.hypot(x - 5, y); s, _ = _star((x - 5) * np.cos(q / 6) + y * np.sin(q / 6), -(x - 5) * np.sin(q / 6) + y * np.cos(q / 6), 10.2); _over(out, b[4], np.exp(-(s / .8) ** 2) * (rad < 21.5) * .55 * edge); _over(out, b[5], np.exp(-((rad - 21.2) / .75) ** 2) * .8 * edge); _ring(out, x, y, 5, 1.5, 15.5, q, g, b, edge, res)
    for i in range(3): p = (f / N + i / 3.) % 1; e = np.hypot((x + 4 + 54 * p) * 2.4, y); _over(out, b[5], np.exp(-((e - 5 - 13 * p ** .8) / 1.) ** 2) * (1 - p) * .6 * edge)
    _over(out, b[6], _twinkle(x, y, 5, 1.5, 15 + 3 * np.sin(q * 2), .2 * np.sin(q)) * .8 * edge); rng = np.random.default_rng(1003)
    for _ in range(14): p = (rng.uniform(0, 1) + f / N) % 1; px, py = -2 - 68 * p, rng.uniform(-16, 16) * (1 + .3 * p); _over(out, g[5], np.clip((1.2 * (1 - p) + .2 - np.hypot(x - px, y - py)) * 2.2, 0, 1) * edge)
    return _done(out, x0, y0, res)

def shamir(f, tint=None):
    """The shamir, no bigger than a grain of barley: a green light crawling fast, and the stone of the air opening behind it in one clean cut."""
    res = 4.3; x0, x1, y0, y1 = -84, 30, -24, 24; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(SHAMIR, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; fl, t, fine = _tail(x, y, H, W, res, f, 1011, 16, 96, 9.5, 3.)
    _over(out, r[1], np.clip(_blur(np.clip(fl, 0, 1), 1.8 * res) * 1.1, 0, .85) * edge); _over(out, r[2], np.clip(fl * 1.2 - .25, 0, 1) * .6 * edge); open_ = 3.6 * np.clip(t * 2.2, 0, 1) ** .7 * (1 - t) ** .5; jag = _noise(H, W, 3.2 * res, 1013, 1.6); jag = np.roll(jag, -int(round(W * f * 2 / N)), 1); c = np.abs(y + jag * .5 * t); on = (x < 15) * np.clip((x - x0 - 6) / 20, 0, 1)
    _over(out, (4, 14, 10), np.clip((open_ - c) * 1.6, 0, 1) * on * edge); _over(out, r[4], np.exp(-((c - open_) / 1.25) ** 2) * on * (1 - .5 * t) * edge); _over(out, r[6], np.exp(-((c - open_) / .5) ** 2) * on * (1 - .5 * t) * edge); _over(out, r[5], np.exp(-(y / .7) ** 2) * on * np.exp(-t * 2.4) * edge); rng = np.random.default_rng(1014)
    for i in range(20):      # chips of stone thrown to both sides
        p = (rng.uniform(0, 1) + f / N * (1 + i % 2)) % 1; s = 1 if i % 2 else -1; px, py = 12 - 76 * p, s * (2 + 19 * p ** .75 * rng.uniform(.5, 1.05)); a = i + q * (1 + i % 3); sz = (1.0 + (i % 4) * .45) * (1 - .45 * p); e = np.maximum(np.abs((x - px) * np.cos(a) + (y - py) * np.sin(a)), np.abs(-(x - px) * np.sin(a) + (y - py) * np.cos(a)) * 1.45); m = np.clip((sz - e) * 2.4 + .5, 0, 1); _over(out, (52, 62, 58), m * edge); _over(out, (196, 214, 200), np.clip((sz * .5 - np.hypot(x - px + .4, y - py + .5)) * 2.4 + .3, 0, 1) * edge)
    bx = 17.; seg = np.zeros_like(x)      # the creature: eight small rings, the last one the head
    for i in range(7): sx, sy = bx - i * 2.1, .9 * np.sin(q * 2 - i * .9); rr = 2.5 - abs(i - 1.6) * .28; e = np.hypot((x - sx) / .86, y - sy); m = np.clip((rr - e) * res * .6 + .5, 0, 1); _over(out, r[0], np.clip(_blur(m, .35 * res) * 1.5, 0, 1) * edge); _over(out, _ramp(np.clip(.74 - .30 * (y - sy) / rr + .22 * np.clip(1 - e / rr, 0, 1), .1, 1), r), m * edge); seg = np.maximum(seg, m)
    _over(out, r[4], np.exp(-(np.hypot(x - 15, y) / 8.5) ** 2) * .55 * edge); _over(out, r[6], np.exp(-(np.hypot((x - 18.4) / 1.2, y) / 1.9) ** 2) * edge); _over(out, r[6], _twinkle(x, y, 18.4, 0, 14 + 3 * np.sin(q * 2), .15 * np.sin(q)) * edge); return _done(out, x0, y0, res)

def sixsteps(f, tint=None):
    """The throne comes up out of the floor on its six steps, the lions with it, and light falls on whoever lies in front of it."""
    im = _load("solomon", "throne"); h, w = im.shape[:2]; n = FRAMES["sixsteps"]; res = 2.5; x0, x1, y0, y1 = -124, 124, -228, 20; x, y, H, W = _grid(x0, x1, y0, y1, res); g, b = _r(REGAL, tint), _r(SEAL, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1 + 8, 8); fade = 1 - _S((f - n + 5.) / 4.6); n1 = np.roll(_noise(H, W, 11 * res, 1021, 2.4), int(f * 2 * res), 1); n2 = np.roll(_noise(H, W, 30 * res, 1022, 2.), int(f * 2 * res), 1); rng = np.random.default_rng(1023); fl = np.hypot(x, (y - 5) * 4.4); k = 214. / w; top = h * k
    up = _S((f - 1.) / 8.); sink = (1 - up) * (top + 6); full = _S((f - 9.) / 3.) * fade; cy = -top * .68; th = np.arctan2(y - cy, x); rad = np.hypot(x, y - cy); rays = np.clip(np.sin(th * 16 + f * .09) * 1.1 + np.sin(th * 7 - f * .07) * .8 - .4, 0, 1) * np.exp(-(rad / 128) ** 2); V = _soft(x, y, x0, x1, y0, y1, .6); _over(out, g[2], np.exp(-(rad / 96) ** 2) * .55 * full * V); _over(out, g[4], rays * .58 * full * V)
    s, _ = _star(x, y - cy, 50); _over(out, b[2], np.exp(-(s / 4.5) ** 2) * (rad < 108) * .7 * full * edge); _over(out, b[5], np.exp(-(s / 1.3) ** 2) * (rad < 108) * .85 * full * edge); _over(out, b[4], np.exp(-((rad - 106) / 1.5) ** 2) * .8 * full * edge); _over(out, b[2], np.exp(-((rad - 106) / 5) ** 2) * .5 * full * edge)
    if f >= 1:
        shake = (1.4 * np.sin(f * 2.7) if f < 9 else 0); T = _put(im, H, W, x0, y0, res, (shake, 7 + sink), k, 0., (w * .5, h)); cut = np.clip((7 - y) * 1.6, 0, 1)[..., None]; T = T * cut; al = T[..., 3] / 255; _over(out, g[3], np.clip(_blur(al, 3.2 * res) * 1.4, 0, .8) * fade * edge); _over(out, (20, 10, 4), np.clip(_blur(al, .5 * res) * 1.6, 0, 1) * fade * edge); v = T[..., :3].max(2, keepdims=True) / np.maximum(T[..., 3:], 1); T[..., :3] = np.minimum(T[..., :3] * (.92 + .40 * v + .22 * full), T[..., 3:]); _lay(out, T, fade * edge); sh = np.exp(-(((x + y * .5) - (-170 + 34 * ((f - 8) % 12))) / 8) ** 2); _over(out, g[6], al * sh * .5 * fade * edge)
        for lx, ly in ((57, 458), (96, 404), (132, 362), (163, 330), (589, 332), (624, 360), (661, 404), (700, 456)):      # the eyes of the lions open when it stands
            for s_ in (-1, 1): ex, ey = (lx - w * .5) * k + s_ * 1.7, 7 + sink - (h - ly) * k; e = np.hypot(x - ex, (y - ey) * 1.3); _over(out, g[4], np.exp(-(e / 2.4) ** 2) * full * edge); _over(out, g[6], np.exp(-(e / .95) ** 2) * full * edge)
        dust = np.clip(1.15 - np.hypot(x / 94, (y - 3) / (10 + 9 * np.sin(min(f, 11) / 11. * np.pi))) + .6 * n1, 0, 1) * (1 - _S((f - 9) / 6.)) * (y < 16) * _S((1 - np.abs(x) / 120) / .32); _over(out, (150, 126, 92), dust * .78 * edge); _over(out, (222, 200, 160), np.clip(dust * (.6 + n1) - .35, 0, 1) * .6 * edge); cr = _cracks(H, W, x0, y0, res, 0, 7, 12, 112, .16, 1024, min(1, f / 4.)); _over(out, g[3], np.clip(_blur(cr, 2 * res) * 1.9, 0, .9) * fade * edge); _over(out, g[6], cr * .9 * fade * edge)
    if f >= 11:      # the sentence: a fall of light onto the floor before the steps
        u = (f - 11) / (n - 12.); land = np.exp(-(f - 11) / 3.); d = np.abs(x + n2 * 1.5) / (10 + 26 * land); beam = np.clip((1.1 - d) * 1.7, 0, 1) * np.clip((6 - y) / 8, 0, 1) * (land ** .6) * fade; _over(out, g[4], beam * .75 * edge); _over(out, g[6], np.clip(beam * 1.5 - .6, 0, 1) * edge); R = 12 + 104 * (1 - (1 - min(u * 1.6, 1)) ** 2); _over(out, g[5], np.exp(-((fl - R) / (8 * land + 2.4)) ** 2) * (1 - min(u * 1.3, 1)) * edge); _over(out, g[6], np.exp(-(np.hypot(x, (y + 4) * 1.6) / 54) ** 2) * land * .8 * edge)
    for i in range(30): p = (rng.uniform(0, 1) + f / 14.) % 1; px, py = rng.uniform(-106, 106), 4 - 200 * p; _over(out, g[5], np.clip((1.5 * (1 - p) + .2 - np.hypot(x - px, y - py)) * 1.8, 0, 1) * max(full, .3 * fade * (f > 3)) * edge)
    return _done(out, x0, y0, res)

# ── Ashmedai ─────────────────────────────────────────────────────────────────
def burningskull(f, tint=None):
    """The horned skull off the top of his staff, let go and burning."""
    im = _load("ashmedai", "skull"); h, w = im.shape[:2]; res = 4.2; x0, x1, y0, y1 = -80, 36, -35, 31; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(SHED, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; fl, t, fine = _tail(x, y, H, W, res, f, 1031, 16, 96, 23, 5.5, 5.); halo = np.clip((23 + 4 * fine - np.hypot(x - 7, (y + 1) * .96)) / 7, 0, 1); fl = np.maximum(fl, halo * .8)
    _over(out, r[0], np.clip(_blur(np.clip(fl, 0, 1), 2.4 * res) * 1.1, 0, .85) * edge); _over(out, r[1], np.clip(_blur(np.clip(fl, 0, 1), 1.2 * res), 0, .9) * edge); _over(out, _ramp(np.clip(fl * .74 - .28 * t + .12 * fine, .06, .9), r), np.clip(fl * 1.5 - .25, 0, 1) * .93 * edge)
    a = .09 * np.sin(q); S = _put(im, H, W, x0, y0, res, (8, -1 + .7 * np.sin(q * 2)), 55. / h, a + .10, (w * .5, h * .58)); al = S[..., 3] / 255; _over(out, (18, 4, 2), np.clip(_blur(al, .5 * res) * 1.6, 0, 1) * edge); S[..., :3] = np.minimum(S[..., :3] * 1.22 + S[..., 3:] * np.float32([.10, .03, .0]), S[..., 3:]); _lay(out, S, edge); rim = np.clip(_blur(al, .25 * res) - _blur(al, .9 * res), 0, 1); _over(out, r[4], np.clip(rim * 4, 0, 1) * .6 * edge)
    k = 55. / h
    for ex, ey in ((158, 298), (232, 298)): px, py = 8 + (ex - w * .5) * k, -1 + (ey - h * .58) * k + .7 * np.sin(q * 2); e = np.hypot(x - px, (y - py) * 1.25); _over(out, r[3], np.exp(-(e / 4.0) ** 2) * edge); _over(out, r[6], np.exp(-(e / 1.5) ** 2) * edge)
    rng = np.random.default_rng(1033)
    for _ in range(22): p = (rng.uniform(0, 1) + f / N) % 1; px, py = 4 - 80 * p, rng.uniform(-18, 18) * (1 + .3 * p) - 6 * p; _over(out, r[5], np.clip((1.35 * (1 - p) + .2 - np.hypot(x - px, y - py)) * 2.2, 0, 1) * edge)
    return _done(out, x0, y0, res)

def stolenring(f, tint=None):
    """The ring of Solomon in the wrong hands: the same gold, and black fire coming out of the seal."""
    res = 4.3; x0, x1, y0, y1 = -76, 30, -27, 27; x, y, H, W = _grid(x0, x1, y0, y1, res); g, r = _r(REGAL, tint), _r(SHED, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; fl, t, fine = _tail(x, y, H, W, res, f, 1041, 13, 88, 20, 6.); rad = np.hypot(x - 5, y); fl = np.maximum(fl, np.clip((20.5 + 3.2 * fine - rad) / 5, 0, 1) * .9)
    _over(out, r[1], np.clip(_blur(np.clip(fl, 0, 1), 1.8 * res) * 1.1, 0, .85) * edge); body = np.clip(fl * 1.5 - .25, 0, 1); _over(out, (12, 2, 6), body * .96 * edge); lick = np.exp(-((np.clip(fl, 0, 1.2) - .34) / .13) ** 2); _over(out, r[3], lick * .95 * edge); _over(out, r[5], np.exp(-((np.clip(fl, 0, 1.2) - .30) / .05) ** 2) * .9 * edge); vein = np.clip(1 - np.abs(fine) * 9, 0, 1) * body * np.clip(t * 3, 0, 1); _over(out, r[2], vein * .7 * edge); _ring(out, x, y, 5, 1.5, 15.5, -q, g, r, edge, res, 1.1); rng = np.random.default_rng(1043)
    for _ in range(18): p = (rng.uniform(0, 1) + f / N) % 1; px, py = -2 - 70 * p, rng.uniform(-18, 18) * (1 + .3 * p) - 4 * p; _over(out, r[4], np.clip((1.2 * (1 - p) + .2 - np.hypot(x - px, y - py)) * 2.2, 0, 1) * edge)
    _over(out, r[6], _twinkle(x, y, 5, 1.5, 12 + 3 * np.sin(q * 2), .3 * np.sin(q)) * .7 * edge); return _done(out, x0, y0, res)

def onewing(f, tint=None):
    """One wing set on the earth and one in the sky. They close, and whoever stood between them is four hundred parasangs away."""
    im = _load("ashmedai", "wing"); h, w = im.shape[:2]; n = FRAMES["onewing"]; res = 2.4; x0, x1, y0, y1 = -130, 130, -240, 22; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(SHED, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1 + 8, 8); fade = 1 - _S((f - n + 5.) / 4.6); n1 = np.roll(_noise(W, H, 9 * res, 1051, 2.6).T, int(f * 7 * res), 0); n2 = np.roll(_noise(W, H, 26 * res, 1052, 2.).T, int(f * 4 * res), 0); g = np.hypot(x, (y - 5) * 4.4); rng = np.random.default_rng(1053); hit = f >= 9; land = np.exp(-max(f - 9, 0) / 3.) if hit else 0.
    dark = _S((f + 1) / 4.) * fade * (1 - .55 * _S((f - 10) / 6.)); V = _soft(x + 10 * n2, y + 8 * n1, x0, x1, y0, y1, .85); _over(out, (14, 4, 10), V ** 1.2 * .72 * dark * edge); _over(out, r[1], np.clip(V * (.5 + n2), 0, 1) * .75 * dark * edge)
    open_ = _S((f - .5) / 4.) ; shut = _S((f - 7.) / 2.2); away = _S((f - 13.) / 5.)
    for which, base, closed, px, py in (("earth", -56, -6, -84, -20), ("sky", 66, 10, 84, -112)):
        a = np.radians(base * (1 - shut) + closed * shut + 4 * np.sin(f * .8) * (1 - shut)); k = 168. / w * (.25 + .75 * open_) * (1 + .10 * land); show = open_ * (1 - away) * fade; M = _put(im, H, W, x0, y0, res, (px, py), k, a if which == "sky" else -a, (w * .965, h * .68), which == "earth"); cut = np.clip((9 - y) * 1.2, 0, 1)[..., None]; M = M * cut * (_S(np.minimum(np.minimum(x - x0, x1 - x), y - y0) / 30.)[..., None]); al = M[..., 3] / 255; _over(out, r[3], np.clip(_blur(al, 3. * res) * 1.3, 0, .75) * show * edge); _over(out, (14, 4, 4), np.clip(_blur(al, .6 * res) * 1.6, 0, 1) * show * edge); M[..., :3] = np.minimum(M[..., :3] * np.float32([.92, .62, .60]) * (1 + .5 * land), M[..., 3:]); _lay(out, M, show * edge); rimw = np.clip(_blur(al, .3 * res) - _blur(al, 1.1 * res), 0, 1); _over(out, r[4], np.clip(rimw * 4, 0, 1) * .7 * show * edge)
    if 6 <= f < 9: u = (f - 6) / 3.; d = np.abs(y + 62) / (26 * (1 - u) + 3); _over(out, r[4], np.exp(-d ** 2) * np.exp(-(x / 84) ** 2) * .6 * u * edge)
    if hit:      # the blow, and the line of light where they went
        u = (f - 9) / (n - 10.); R = 14 + 104 * (1 - (1 - min(u * 1.7, 1)) ** 2); cr = _cracks(H, W, x0, y0, res, 0, 7, 11, 108, .16, 1054, min(1, (f - 8) / 3.)); _over(out, r[2], np.clip(_blur(cr, 2.2 * res) * 2, 0, .9) * fade * edge); _over(out, r[5], cr * .9 * fade * edge); _over(out, r[5], np.exp(-((g - R) / (8 * land + 2.3)) ** 2) * (1 - min(u * 1.4, 1)) * edge); c = np.hypot(x, y + 62); _over(out, r[4], np.exp(-((c - 20 - 96 * (1 - land)) / (9 * land + 2.5)) ** 2) * land * edge); _over(out, r[6], np.exp(-(c / (30 + 34 * land)) ** 2) * land * edge)
        ax, ay = 118., -226.; go = _S((f - 9.5) / 3.5); dx, dy = ax / np.hypot(ax, ay + 62), (ay + 62) / np.hypot(ax, ay + 62); al_ = x * dx + (y + 62) * dy; ac = -x * dy + (y + 62) * dx; L = np.hypot(ax, ay + 62); tr = np.exp(-(ac / (1.4 + 5 * np.clip(1 - al_ / L, 0, 1))) ** 2) * (al_ > 0) * np.clip((go * L - al_) / 8, 0, 1) * np.exp(-max(f - 13, 0) / 2.6); _over(out, r[4], tr * .85 * edge); _over(out, r[6], np.exp(-(ac / 1.1) ** 2) * (al_ > 0) * np.clip((go * L - al_) / 8, 0, 1) * np.exp(-max(f - 13, 0) / 2.6) * edge)
        if f >= 13: s_ = np.exp(-((f - 14.5) / 2.2) ** 2); _over(out, r[6], _twinkle(x, y, ax - 8, ay + 11, 30 * s_ + .1, .2) * s_ * np.clip(edge * 2, 0, 1)); _over(out, r[6], np.exp(-(np.hypot(x - ax + 8, y - ay - 11) / 4) ** 2) * s_)
    for i in range(34): p = (rng.uniform(0, 1) + f / 13.) % 1; px, py = rng.uniform(-112, 112) + 6 * np.sin(p * 8 + i), 6 - 220 * p; _over(out, r[5] if i % 3 else r[3], np.clip((1.6 * (1 - p) + .2 - np.hypot(x - px, y - py)) * 1.8, 0, 1) * dark * edge)
    return _done(out, x0, y0, res)

# ── King Agag ────────────────────────────────────────────────────────────────
def amalekspear(f, tint=None):
    """His iron spear, thrown low out of a skirt of sand."""
    im = _load("agag", "spear"); h, w = im.shape[:2]; res = 4.3; x0, x1, y0, y1 = -98, 34, -20, 20; x, y, H, W = _grid(x0, x1, y0, y1, res); r, e_ = _r(SAND, tint), _r(SHED, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 4); q = f / N * 2 * np.pi; fl, t, fine = _tail(x, y, H, W, res, f, 1061, 24, 112, 11, 3.2)
    _over(out, r[0], np.clip(_blur(np.clip(fl, 0, 1), 1.8 * res) * .9, 0, .7) * edge); _over(out, _ramp(np.clip(fl * .78 - .16 * t + .14 * fine, .08, .86), r), np.clip(fl * 1.3 - .25, 0, 1) * .8 * edge); streaks = np.clip(np.roll(_noise(H, W, 3 * res, 1063, 9.), -int(round(W * f * 2 / N)), 1) - .35, 0, 1) * np.clip(1 - np.abs(y) / 13, 0, 1) * np.clip((22 - x) / 20, 0, 1); _over(out, r[5], np.clip(streaks * 2.2, 0, 1) * .6 * edge)
    k = 112. / w; a = np.radians(.8) * np.sin(q); S = _put(im, H, W, x0, y0, res, (30, .2 * np.sin(q)), k, a, (w - 3., h * .5)); al = S[..., 3] / 255; _over(out, (20, 10, 6), np.clip(_blur(al, .5 * res) * 1.6, 0, 1) * edge); S[..., :3] = np.minimum(S[..., :3] * 1.30, S[..., 3:]); _lay(out, S, edge); heat = np.exp(-((x - 20) / 13) ** 2); _over(out, e_[3], al * heat * .30 * edge); _over(out, e_[5], np.exp(-(np.hypot((x - 29) / 1.5, y) / 2.8) ** 2) * .9 * edge); tw = ((x + y * 3) - (-84 + 128 * f / N)) / 3.4; _over(out, r[6], al * np.exp(-tw ** 2) * .7 * edge); _over(out, r[6], _twinkle(x, y, 29, 0, 12 + 2 * np.sin(q * 2), .1 * np.sin(q)) * .8 * edge); rng = np.random.default_rng(1064)
    for _ in range(20): p = (rng.uniform(0, 1) + f / N) % 1; px, py = 20 - 110 * p, rng.uniform(-9, 9) * (1 + .7 * p); _over(out, r[5], np.clip((.95 * (1 - p) + .15 - np.hypot(x - px, y - py)) * 2.4, 0, 1) * edge)
    return _done(out, x0, y0, res)

def sandbeast(f, tint=None):
    """Amalek could pass for an animal when it suited him: a rolling bank of sand, things with slit eyes running inside it, claws first."""
    res = 4.2; x0, x1, y0, y1 = -84, 38, -33, 29; x, y, H, W = _grid(x0, x1, y0, y1, res); r, e_ = _r(SAND, tint), _r(SHED, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; fl, t, fine = _tail(x, y, H, W, res, f, 1071, 16, 98, 25, 7.); swirl = np.roll(_noise(H, W, 9 * res, 1073, 2.0), -int(round(W * f / N)), 1); rng = np.random.default_rng(1074)
    front = np.clip((1 - np.hypot((x - 2) / 25, (y + .5) / 23)) * 3.2 + .75 * fine + .5 * swirl, 0, 1); body = np.maximum(np.clip(fl * 1.3 - .2, 0, 1), front); curl = np.cos(np.hypot(x - 2, y) * .55 - np.arctan2(y, x - 2) * 2 + q * 2); _over(out, r[1], np.clip(_blur(body, 2.4 * res) * .9, 0, .60) * (1 - .6 * t) * edge); light = np.clip(.44 - .011 * y + .13 * swirl + .09 * fine + .10 * curl * np.clip(1 - np.hypot(x - 2, y) / 26, 0, 1) - .14 * t, .07, .84); _over(out, _ramp(light, r), _S(body) * (.94 - .35 * t) * edge); _over(out, r[5], np.clip(np.roll(_noise(H, W, 3 * res, 1075, 8.), -int(round(W * f * 2 / N)), 1) - .4, 0, 1) * 1.6 * body * edge)
    for i, (ex, ey, s_) in enumerate(((8, -5, 1.25), (-17, 6, .95), (-36, -7, .75))):      # what is running in it
        ex, ey = ex + 1.5 * np.sin(q + i * 2), ey + 1.8 * np.sin(q * 1 + i * 2.2); _over(out, (22, 10, 6), np.exp(-(np.hypot((x - ex) / (13 * s_), (y - ey - 1.5) / (8.5 * s_)) ** 4)) * .82 * edge)
        for q_ in (-1, 1): dx, dy = x - ex - q_ * 5.3 * s_, y - ey; dd = np.hypot(dx / (4.0 * s_), (dy + q_ * -dx * -.30) / (2.0 * s_)); _over(out, e_[3], np.exp(-(dd / 2.2) ** 2) * .55 * edge); _over(out, e_[4], np.clip((1.05 - dd) * 3, 0, 1) * edge); _over(out, e_[6], np.exp(-(dd / .55) ** 2) * edge); _over(out, (22, 8, 4), np.clip((1 - np.hypot(dx / (.75 * s_), dy / (1.9 * s_))) * 3, 0, 1) * edge)
    for j in range(3):      # three long cuts in the air in front of it
        cx, cy, R = -20., -1. + 1.5 * np.sin(q), 41. + j * 5.2; th = np.arctan2(y - cy, x - cx); u = (th - np.radians(-3 + j * 4)) / np.radians(27 - j * 3); w_ = 1.55 * np.clip(1 - u ** 2, 0, 1) ** .8; d = np.abs(np.hypot(x - cx, y - cy) - R); _over(out, r[2], np.exp(-(d / 2.6) ** 2) * np.clip(1 - u ** 2, 0, 1) * .6 * edge); _over(out, r[6], np.clip((w_ - d) * 2.4, 0, 1) * (np.abs(u) < 1) * edge)
    for _ in range(26): p = (rng.uniform(0, 1) + f / N) % 1; px, py = 16 - 98 * p, rng.uniform(-22, 22) * (1 + .3 * p); _over(out, r[5], np.clip((1.1 * (1 - p) + .2 - np.hypot(x - px, y - py)) * 2.2, 0, 1) * edge)
    return _done(out, x0, y0, res)

def ambush(f, tint=None):
    """The ambush at Refidim: the sand comes up on every side, eyes open in it, and the spears come out of the back of it."""
    im = _load("agag", "spear"); h, w = im.shape[:2]; n = FRAMES["ambush"]; res = 2.4; x0, x1, y0, y1 = -130, 130, -232, 22; x, y, H, W = _grid(x0, x1, y0, y1, res); r, e_ = _r(SAND, tint), _r(SHED, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1 + 8, 10); fade = 1 - _S((f - n + 6.) / 5.6); rng = np.random.default_rng(1084); n1 = np.roll(_noise(H, W, 10 * res, 1081, 2.2), int(f * 6 * res), 1); n2 = np.roll(_noise(H, W, 30 * res, 1082, 1.8), -int(f * 4 * res), 1); n3 = np.roll(_noise(H, W, 4 * res, 1083, 7.), int(f * 11 * res), 1); g = np.hypot(x, (y - 5) * 4.4)
    rise = _S((f + 1) / 6.); topy = -24 - 178 * rise; side = _S((1.06 - np.abs(x + 12 * n2) / 118 - .10 * n1) / .62); wall = _S(((y - topy) / 74 + .42 * n2 + .22 * n1) / 1.05) * side * np.clip((15 - y) / 8, 0, 1) * fade
    _over(out, r[0], np.clip(_blur(wall, 4 * res) * .9, 0, .62) * side * edge); _over(out, _ramp(np.clip(.42 + .11 * n1 + .13 * n2 + .0016 * (-y - 60), .16, .80), r), wall * .84 * edge)
    for s0, sp, am in ((1085, 9, .42), (1086, 15, .34)): m_ = np.roll(_noise(H, W * 2, 7 * res, s0, 4.5)[:, ::2], int(f * sp * res), 1); _over(out, r[5] if sp == 15 else r[1], np.clip(m_ - .25, 0, 1) * wall * am * edge)      # streaks of it driven sideways
    eyes = _S((f - 3.) / 2.) * (1 - _S((f - 15.) / 4.)) * fade
    for i, (ex, ey, s_) in enumerate(((-84, -66, 1.), (80, -76, 1.1), (-58, -128, .8), (54, -136, .85), (-102, -116, .7), (102, -124, .7), (4, -168, .9))):
        bl = 0. if (f + i * 3) % 13 == 0 else 1.
        for q_ in (-1, 1): dx, dy = x - ex - q_ * 6.4 * s_, y - ey; dd = np.hypot(dx / (4.2 * s_), (dy + q_ * dx * .28) / (2.1 * s_ * bl + .2)); _over(out, (22, 8, 4), np.exp(-(dd / 2.4) ** 2) * .75 * eyes * edge); _over(out, e_[4], np.clip((1.05 - dd) * 3, 0, 1) * eyes * edge); _over(out, e_[6], np.exp(-(dd / .55) ** 2) * eyes * edge); _over(out, (22, 8, 4), np.clip((1 - np.hypot(dx / (.8 * s_), dy / (2. * s_))) * 3, 0, 1) * eyes * edge)
    L = 128.; k = L / w; S = ((-70, 62, 5.5), (64, 118, 6.2), (-34, 52, 7.), (40, 126, 7.7), (-12, 76, 8.4), (18, 102, 9.1), (-92, 50, 9.8), (92, 130, 10.4), (2, 90, 11.2))
    for j, (px, a_, t0) in enumerate(S):
        u = np.clip((f - t0) / 1.6, 0, 1)
        if f < t0: continue
        a = np.radians(a_); back = (1 - u) * 190; py = 9 - (j % 3) * 4; tip = (px - np.cos(a) * back, py - np.sin(a) * back); M = _put(im, H, W, x0, y0, res, (tip[0] + np.cos(a) * 12, tip[1] + np.sin(a) * 12), k, a + .05 * np.exp(-(f - t0 - 1.6) / 1.6) * np.sin((f - t0) * 2.8) * (u >= 1), (w - 3., h * .5)); cut = np.clip((py + 1 - y) * 1.5, 0, 1) if u > .8 else np.ones_like(y); M = M * cut[..., None]; al = M[..., 3] / 255; _over(out, (18, 8, 4), np.clip(_blur(al, .55 * res) * 1.6, 0, 1) * fade * edge); M[..., :3] = np.minimum(M[..., :3] * 1.32, M[..., 3:]); _lay(out, M, fade * edge)
        if u < 1: ac = -(x - tip[0]) * np.sin(a) + (y - tip[1]) * np.cos(a); al_ = (x - tip[0]) * np.cos(a) + (y - tip[1]) * np.sin(a); _over(out, r[5], np.exp(-(ac / 2.6) ** 2) * (al_ < 0) * np.clip(1 + al_ / 150, 0, 1) * .7 * edge)
        else: hh = np.exp(-(f - t0 - 1.6) / 1.5); dust = np.clip(1.1 - np.hypot((x - px) / (8 + 20 * (1 - hh)), (y - py + 4) / 9) + .5 * n1, 0, 1) * hh; _over(out, r[3], dust * .85 * edge); _over(out, e_[5], np.exp(-(np.hypot(x - px, (y - py) * 1.6) / 7) ** 2) * hh * .9 * edge)
    if f >= 12: u = (f - 12) / (n - 13.); land = np.exp(-(f - 12) / 3.); R = 14 + 104 * (1 - (1 - min(u * 1.6, 1)) ** 2); cr = _cracks(H, W, x0, y0, res, 0, 7, 11, 106, .16, 1085, min(1, (f - 11) / 3.)); _over(out, (24, 10, 6), cr * .9 * fade * edge); _over(out, e_[3], np.clip(_blur(cr, 1.6 * res) * 1.4, 0, .7) * fade * edge); _over(out, r[5], np.exp(-((g - R) / (9 * land + 2.4)) ** 2) * (1 - min(u * 1.3, 1)) * edge); _over(out, r[6], np.exp(-(np.hypot(x, (y + 6) * 1.5) / 52) ** 2) * land * .6 * edge)
    return _done(out, x0, y0, res)
