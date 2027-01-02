"""The powers of Yehuda Maccabee and King Antiochus IV, painted per pixel: the burning shield that goes out from his own, the
one jar of oil with the seal still on it (Shabbat 21b), and the eight iron spears his men stood in the Temple court and lit
lamps on, because there was no menorah left (Pesikta Rabbati 2); the gold eagle of Antioch, the thunder Antiochus borrowed for
his coins, and the anchor of the house of Seleucus. Shield and eagle are cut from the front photos (art/maccabee/v3/shield.webp,
art/antiochus/v3/eagle.webp); the spears are the spear of art/shaul/v3, in iron. Used through holyfx.render, like the other magic."""
import cv2, numpy as np
from hexfx import _ramp, _noise, _grid, _over, _done
from fallenfx import _load, _put, _lay, _edge, _blur, _cracks, _twinkle, _r, _S, _soft
N = 8
LAMP = np.float32([[52, 14, 0], [164, 62, 4], [236, 128, 20], [255, 190, 62], [255, 226, 130], [255, 246, 206], [255, 255, 250]])
VOLT = np.float32([[12, 4, 44], [48, 22, 128], [104, 74, 214], [164, 148, 255], [208, 204, 255], [236, 236, 255], [255, 255, 255]])
GILT = np.float32([[34, 16, 2], [104, 62, 8], [180, 122, 26], [232, 180, 62], [255, 220, 122], [255, 242, 190], [255, 254, 240]])
FRAMES = dict(eightspears=28, anchor=24)
TICKS = dict(eightspears=3, anchor=3)
BOX = {}

def _flame(x, y, cx, cy, h, w, ph, n1, n2):
    """A lamp flame standing on (cx, cy): 0..1.3, white core inside, the tip leaning and licking."""
    u = np.clip((cy - y) / h, -0.4, 1.25); lean = (.9 * np.sin(ph) + .6 * np.sin(ph * 2 + 1)) * w * .35 * np.clip(u, 0, 1) ** 1.6; ww = w * np.where(u < .28, np.sqrt(np.clip((u + .12) / .40, 0, 1)), np.clip(1 - (u - .28) / .74, 0, 1) ** .78) + .01
    d = np.abs(x - cx - lean + n1 * w * .16 * np.clip(u, 0, 1)) / ww; return np.clip((1.12 - d) * 1.5 + .12 * n2, 0, 1.3) * (u > -.13) * (u < 1.06)

def _bolt(H, W, x0, y0, res, a, b, seed, w, rough=.16, fork=.35):
    """A branching stroke of lightning from a to b (units), as a mask."""
    m = np.zeros((H, W), np.uint8); rng = np.random.default_rng(seed); P = lambda p: (int((p[0] - x0) * res * 16), int((p[1] - y0) * res * 16))
    def run(p, q, w, deep):
        pts = [np.float32(p), np.float32(q)]; L = np.hypot(*(pts[1] - pts[0])); amp = L * rough
        for _ in range(5 if L > 40 else 4):
            new = [pts[0]]
            for s, e in zip(pts[:-1], pts[1:]): d = e - s; l = np.hypot(*d) + 1e-3; new += [(s + e) / 2 + np.float32([-d[1], d[0]]) / l * rng.normal(0, amp * .55), e]
            pts = new; amp *= .52
        for i in range(len(pts) - 1): cv2.line(m, P(pts[i]), P(pts[i + 1]), 255, max(1, int(round(w * res * (1 - .55 * i / len(pts))))), cv2.LINE_AA, 4)
        if deep:
            for i in range(3, len(pts) - 3, 4):
                if rng.random() < fork: d = pts[min(i + 3, len(pts) - 1)] - pts[i]; an = np.arctan2(d[1], d[0]) + rng.choice([-1, 1]) * rng.uniform(.4, 1.); run(pts[i], pts[i] + np.float32([np.cos(an), np.sin(an)]) * L * rng.uniform(.16, .36), w * .5, deep - 1)
    run(a, b, w, 1); return m.astype(np.float32) / 255

# ── Yehuda Maccabee ──────────────────────────────────────────────────────────
def burningshield(f, tint=None):
    """The round shield of Modiin spinning through the air, its rim on fire, the flame streaming back."""
    im = _load("maccabee", "shield"); h, w = im.shape[:2]; res = 4.2; x0, x1, y0, y1 = -78, 34, -29, 29; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(LAMP, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1); fine, big = roll(_noise(H, W, 5 * res, 931, 2.8), 2), roll(_noise(H, W, 13 * res, 932, 2.4), 1)
    R = 20.; t = np.clip((10 - x) / 84, 0, 1); ww = (R + 3) * np.clip(1 - t, 0, 1) ** .62 + .1; d = np.abs(y + big * 5 * t) / ww; fl = np.clip((1.12 - d) * 1.5 + .62 * fine * (.25 + t) - 1.25 * t ** 1.5, 0, 1.25) * (x < 12); rad = np.hypot((x - 6) / .92, y); halo = np.clip((R + 5.2 + 2.4 * fine - rad) / 4.2, 0, 1); fl = np.maximum(fl, halo)
    _over(out, r[1], np.clip(_blur(np.clip(fl, 0, 1), 1.6 * res) * .95, 0, .8) * edge); _over(out, _ramp(np.clip(fl * .74 - .30 * t + .10 * fine, .06, .93), r), np.clip(fl * 1.5 - .18, 0, 1) * .94 * edge)
    a = q; M = im.copy(); k = 2 * R / w; yy, xx = np.mgrid[0:h, 0:w]; c, s = np.cos(a), np.sin(a); rot = cv2.warpAffine(M, np.float32([[c, -s, w / 2 - c * w / 2 + s * h / 2], [s, c, h / 2 - s * w / 2 - c * h / 2]]), (w, h), flags=cv2.INTER_CUBIC).clip(0, 255); lit = np.clip(1.06 + .34 * (-(xx - w / 2) * .2 - (yy - h / 2)) / (w / 2), .6, 1.5)[..., None]; rot[..., :3] = np.minimum(rot[..., :3] * lit, rot[..., 3:])     # it turns; the light on it stays where it is
    G = np.float32([[k * res * .92, 0, (6 - R * .92 - x0) * res], [0, k * res, (-R - y0) * res]]); b = cv2.warpAffine(rot, G, (W, H), flags=cv2.INTER_AREA if k * res < .7 else cv2.INTER_CUBIC).clip(0, 255); al = b[..., 3] / 255; _over(out, (30, 8, 0), np.clip(_blur(al, .5 * res) * 1.5, 0, 1) * edge); _lay(out, b, edge)
    th = np.arctan2(y, (x - 6) / .92); rim = np.exp(-((rad - R + .6) / 1.5) ** 2); _over(out, r[4], rim * (.55 + .45 * np.sin(th * 3 - q * 2)) * edge); _over(out, r[6], np.exp(-((rad - R + .4) / .7) ** 2) * np.clip(np.cos(th + .2), 0, 1) ** 1.4 * edge); inner = np.clip(fine * 1.2 - .25, 0, 1) * np.clip((rad - 9) / 9, 0, 1) * (rad < R); _over(out, r[3], inner * .55 * edge)
    rng = np.random.default_rng(933)
    for _ in range(18): p = (rng.uniform(0, 1) + f / N) % 1; px, py = -2 - 74 * p, rng.uniform(-18, 18) * (1 + .3 * p) - 4 * p; _over(out, r[5], np.clip((1.3 * (1 - p) + .2 - np.hypot(x - px, y - py)) * 2.2, 0, 1) * edge)
    return _done(out, x0, y0, res)

_v = np.linspace(-18, 15, 331)
_JAR = (_v, np.convolve(np.pad(np.interp(_v, [-15.5, -14, -12.6, -10.5, -8, -5, -1, 3, 7, 10, 11.6, 12.4], [3.2, 4.3, 3.3, 2.7, 3.1, 6.2, 9.2, 10.1, 8.4, 5.2, 4.3, 4.0]), 12, mode="edge"), np.hanning(25) / np.hanning(25).sum(), "valid"))      # the outline of the jar, rounded

def oiljar(f, tint=None):
    """One small clay jar of oil, the High Priest's seal still on its neck, thrown burning: eight lights go with it."""
    res = 4.4; x0, x1, y0, y1 = -74, 30, -33, 27; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(LAMP, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1); fine, big = roll(_noise(H, W, 5 * res, 941, 2.8), 2), roll(_noise(H, W, 13 * res, 942, 2.4), 1)
    t = np.clip((8 - x) / 78, 0, 1); ww = 16.5 * np.clip(1 - t, 0, 1) ** .7 + .1; d = np.abs(y + 3 * t + big * 4.5 * t) / ww; fl = np.clip((1.12 - d) * 1.5 + .6 * fine * (.25 + t) - 1.2 * t ** 1.4, 0, 1.25) * np.clip((15 - x) / 13, 0, 1); glow = np.exp(-(np.hypot(x - 4, y) / 15.5) ** 2); _over(out, r[1], np.clip(_blur(np.clip(fl, 0, 1), 1.6 * res) * .95, 0, .8) * edge); _over(out, _ramp(np.clip(fl * .80 - .32 * t + .08 * fine, .06, .97), r), np.clip(fl * 1.5 - .18, 0, 1) * .93 * edge); _over(out, r[4], glow * .8 * edge)
    a = np.radians(14) * np.sin(q) + np.radians(62); u, v = (x - 5) * np.cos(a) + y * np.sin(a), -(x - 5) * np.sin(a) + y * np.cos(a)      # v runs from the foot (+) to the lip (-) of the jar
    prof = np.interp(v, *_JAR); body = np.clip((prof - np.abs(u)) * res * .6 + .5, 0, 1) * np.clip((v + 15.5) * res * .6 + .5, 0, 1) * np.clip((12.4 - v) * res * .6 + .5, 0, 1)
    nu = np.clip(u / np.maximum(prof, .1), -1, 1); nx = np.cos(a) * nu; ny = np.sin(a) * nu; nz = np.sqrt(np.clip(1 - nu ** 2, 0, 1)); lam = np.clip(-.55 * nx * .2 - .62 * ny + .62 * nz, 0, 1); grain = _noise(H, W, 1.6 * res, 943, 1.6) * .10 + _noise(H, W, 6 * res, 944, 2.) * .07; clay = np.float32([188, 112, 64]) * (.34 + .92 * lam + grain)[..., None] + np.float32([120, 64, 20]) * np.clip(nu * -np.sign(np.sin(a)) * 0 + (1 - nz) * .55, 0, 1)[..., None]
    for bv in (-4.2, 5.6): clay *= (1 - .42 * np.exp(-((v - bv) / .55) ** 2))[..., None]
    _over(out, (26, 8, 2), np.clip(_blur(body, .55 * res) * 1.7, 0, 1) * edge); _over(out, clay.clip(0, 255), body * edge); hd = np.exp(-((np.hypot((np.abs(u) - 4.2) / 2.5, (v + 8.6) / 3.6) - 1) / .30) ** 2) * (np.abs(u) > 2.6); _over(out, (132, 72, 38), np.clip(hd * 1.4, 0, 1) * edge)
    _over(out, r[6], np.exp(-(((u + 3.4) / 1.5) ** 2 + ((v - .5) / 4.6) ** 2)) * .55 * body * edge); seal = np.hypot(u, v + 9.4); _over(out, (150, 18, 16), np.clip((2.5 - seal) * 3, 0, 1) * edge); _over(out, (238, 92, 70), np.exp(-((seal - 1.6) / .35) ** 2) * .9 * edge)
    lx, ly = 5 - np.sin(a) * -15.4 * -1, np.cos(a) * -15.4; lx = 5 + np.sin(a) * 15.4; ly = -np.cos(a) * 15.4; fm = _flame(x, y, lx - 1, ly + 2.4, 17, 5.4, q, fine, big); _over(out, _ramp(np.clip(.30 + .62 * fm, 0, 1), r), np.clip(fm * 1.6 - .1, 0, 1) * edge); _over(out, r[6], np.clip(_flame(x, y, lx - 1, ly + 1.4, 9, 2.9, q, fine, big) * 1.5 - .3, 0, 1) * edge)
    for i in range(8):        # eight lights round it
        b = q + i * np.pi / 4; px, py = -2 + 20 * np.cos(b), 17.5 * np.sin(b); e = np.hypot(x - px, (y - py) * .8); _over(out, r[3], np.exp(-(e / 3.1) ** 2) * .9 * edge); _over(out, r[6], np.exp(-(e / 1.35) ** 2) * edge)
    return _done(out, x0, y0, res)

def eightspears(f, tint=None):
    """Eight iron spears come down in a row round the fallen, heads in the ground, and a lamp is lit on each, one night after another."""
    im = _load("shaul", "spear"); h, w = im.shape[:2]; n = FRAMES["eightspears"]; res = 2.4; x0, x1, y0, y1 = -126, 126, -224, 20; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(LAMP, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1 + 8, 8); fade = 1 - _S((f - n + 5.) / 4.6); n1 = np.roll(_noise(W, H, 9 * res, 951, 2.6).T, int(f * 7 * res), 0); n2 = np.roll(_noise(W, H, 26 * res, 952, 2.0).T, int(f * 4 * res), 0); iron = im.copy(); g_ = iron[..., :3].mean(2, keepdims=True); iron[..., :3] = np.minimum(g_ * np.float32([.92, .98, 1.10]) * 1.08, iron[..., 3:]); g = np.hypot(x, (y - 5) * 4.4)
    full = _S((f - 17.) / 3.) * fade; V = _soft(x, y, x0, x1, y0, y1, .75); rays = np.clip(np.sin(np.arctan2(y + 96, x) * 16 + f * .12) * 1.1 + .1, 0, 1) * np.exp(-(np.hypot(x, y + 96) / 120) ** 2); _over(out, r[2], np.exp(-(np.hypot(x / 92, (y + 96) / 84)) ** 2) * .50 * full * V); _over(out, r[4], rays * .46 * full * V)
    _over(out, r[2], np.exp(-(g / 74) ** 2) * (.25 + .45 * full) * fade * _S((1 - np.abs(x) / 124) / .5) * edge)
    order = [0, 1, 2, 3, 4, 5, 6, 7]; xs = np.linspace(-98, 98, 8); L = 104.; k = L / w
    for back in (1, 0):
        for i in order:
            if (i % 2) != back: continue
            px = xs[i]; py = -3 if back else 9; t0 = 1 + i * .85; u = np.clip((f - t0) / 2.2, 0, 1)
            if f < t0: continue
            drop = (1 - u) ** 1.0 * 150; lean = np.radians([-7, 5, -4, 3, -3, 4, -5, 7][i]) + .05 * np.exp(-(f - t0 - 2.2) / 2.) * np.sin((f - t0) * 2.6) * (u >= 1); top = (px - np.sin(lean) * -(L - 9) * -1, 0)
            b = _put(iron, H, W, x0, y0, res, (px, py + 9 - drop), k, np.pi / 2 + lean, (w - 2., h * .5 + 1)); cut = np.clip((py + .6 - y) * 1.6, 0, 1) if u > .8 else 1.; b = b * (cut[..., None] if isinstance(cut, np.ndarray) else 1); al = b[..., 3] / 255; _over(out, (10, 8, 14), np.clip(_blur(al, .55 * res) * 1.6, 0, .95) * fade * edge); b[..., :3] = np.minimum(b[..., :3] * (1 + .35 * full) + b[..., 3:] * np.float32([.24, .12, .02]) * (full if full > 0 else 0), b[..., 3:]); _lay(out, b, fade * edge)
            bx, by = px + np.sin(lean) * (L - 10), py + 9 - drop - np.cos(lean) * (L - 2)
            if u < 1: _over(out, r[4], np.exp(-((x - bx) / 2.4) ** 2) * np.clip((by - y) / 46 + 1, 0, 1) * (y < by + 40) * .7 * (1 - u * .3) * edge); continue
            hit = np.exp(-(f - t0 - 2.2) / 1.5); cr = np.hypot(x - px, (y - py) * 3.6); _over(out, r[4], np.exp(-((cr - 5 - 20 * (1 - hit)) / 3.4) ** 2) * hit * .85 * edge); dust = np.clip(1.1 - np.hypot((x - px) / (8 + 16 * (1 - hit)), (y - py + 5) / 8.5) + .5 * n1, 0, 1) * hit; _over(out, (150, 122, 92), dust * .7 * edge)
            lit = _S((f - t0 - 2.6) / 1.6)      # the lamp on the butt: a shallow clay saucer and the flame in it
            sa = np.hypot((x - bx) / 7.2, (y - by - 1.2) / 3.0); cup = np.clip((1 - sa) * 7, 0, 1) * (y > by - .2); _over(out, (120, 70, 40), cup * fade * edge); _over(out, (222, 156, 92), np.exp(-((y - by - .2) / .8) ** 2) * (np.abs(x - bx) < 7) * .9 * fade * edge)
            hh = (20 + 13 * full) * lit; 
            if hh > 1:
                ph = f * 1.5 + i * 1.9; fm = _flame(x, y, bx, by + .6, hh, (5.2 + 2.2 * full) * lit ** .5, ph, n1, n2); _over(out, r[2], np.exp(-(np.hypot(x - bx, (y - by + hh * .42) * .85) / (11 + 9 * full)) ** 2) * .75 * lit * fade * edge); _over(out, _ramp(np.clip(.22 + .66 * fm, 0, 1), r), np.clip(fm * 1.7 - .12, 0, 1) * fade * edge); _over(out, r[6], np.clip(_flame(x, y, bx, by - .6, hh * .55, 2.9 * lit ** .5, ph, n1, n2) * 1.5 - .35, 0, 1) * fade * edge)
    if f >= 17:      # all eight are burning: the light runs together over the court
        u = (f - 17) / (n - 18.); R = 12 + 104 * (1 - (1 - min(u * 1.6, 1)) ** 2); land = np.exp(-(f - 17) / 3.); _over(out, r[5], np.exp(-((g - R) / (8 * land + 2.4)) ** 2) * (1 - min(u * 1.3, 1)) * edge); arch = np.hypot(x / 100, (y + 92) / 46); _over(out, r[4], np.exp(-((arch - 1) / .035) ** 2) * (y < -92) * full * (.6 + .4 * n1.clip(-1, 1)) * edge); _over(out, r[4], np.exp(-(np.hypot(x, y + 40) / 66) ** 2) * land * .5 * edge)
    rng = np.random.default_rng(953)
    for i in range(34): p = (rng.uniform(0, 1) + f / 14.) % 1; px, py = rng.uniform(-104, 104) + 5 * np.sin(p * 9 + i), -20 - 180 * p; _over(out, r[5], np.clip((1.5 * (1 - p) + .2 - np.hypot(x - px, y - py)) * 1.8, 0, 1) * max(full, .35 * fade * (f > 6)) * edge)
    return _done(out, x0, y0, res)

# ── King Antiochus IV ────────────────────────────────────────────────────────
def goldeagle(f, tint=None):
    """The gold eagle off the top of his staff, wings open, lightning in its claws."""
    im = _load("antiochus", "eagle").copy(); h, w = im.shape[:2]; yy, xx = np.mgrid[0:h, 0:w]; im *= (1 - np.clip((yy - (h - 46)) / 14., 0, 1) * (np.abs(xx - w * .5) < w * .30))[..., None].astype(np.float32); res = 4.2; x0, x1, y0, y1 = -76, 40, -37, 35; x, y, H, W = _grid(x0, x1, y0, y1, res); r, v = _r(GILT, tint), _r(VOLT, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1); fine, big = roll(_noise(H, W, 5 * res, 961, 2.8), 2), roll(_noise(H, W, 13 * res, 962, 2.4), 1)
    t = np.clip((14 - x) / 88, 0, 1); ww = 25 * np.clip(1 - t, 0, 1) ** .7 + .1; d = np.abs(y + big * 5 * t) / ww; fl = np.clip((1.10 - d) * 1.4 + .6 * fine * (.25 + t) - 1.25 * t ** 1.3, 0, 1.2) * np.clip((22 - x) / 12, 0, 1); _over(out, v[1], np.clip(_blur(np.clip(fl, 0, 1), 1.8 * res) * .95, 0, .75) * edge); _over(out, _ramp(np.clip(fl * .62 - .28 * t + .08 * fine, .05, .8), v), np.clip(fl * 1.35 - .22, 0, 1) * .85 * edge)
    flap = np.sin(q); k = 62. / w; cx, cy = 5, 1 - 1.6 * flap; X = (x - cx) / k + w * .5; spread = np.clip((np.abs(X - w * .5) - w * .13) / (w * .37), 0, 1); Y = (y - cy) / k + h * .5 - flap * spread ** 1.35 * h * .16 * -1; X2 = w * .5 + (X - w * .5) * (1 + .10 * (1 - np.cos(q)) * spread); b = cv2.remap(cv2.GaussianBlur(im, (0, 0), .9), X2.astype(np.float32), Y.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT).clip(0, 255)
    al = b[..., 3] / 255; _over(out, v[3], np.clip(_blur(al, 1.5 * res) * 1.5, 0, .85) * edge); _over(out, (30, 14, 2), np.clip(_blur(al, .4 * res) * 1.5, 0, 1) * edge); b[..., :3] = np.minimum(b[..., :3] * 1.22 + b[..., 3:] * np.float32([.05, .03, .0]), b[..., 3:]); _lay(out, b, edge); tw = ((x + y * 1.4) - (-70 + 150 * f / N)) / 4.2; _over(out, r[6], al * np.exp(-tw ** 2) * .7 * edge)
    for j in range(4): a0 = (cx + (-12, 12, -20, 22)[j], cy + 24 + (j > 1) * -6); m = _bolt(H, W, x0, y0, res, a0, (a0[0] - 30 - 14 * (j % 2), a0[1] + (-9, 6, -20, 3)[j]), 963 + j * 11 + f * 7, .8, .2); _over(out, v[3], np.clip(_blur(m, 1.1 * res) * 2.2, 0, .8) * edge); _over(out, v[6], np.clip(m * 1.3, 0, 1) * edge)
    _over(out, v[6], _twinkle(x, y, cx + 3, cy - 23, 9 + 2 * np.sin(q * 2), .2 * np.sin(q)) * .8 * edge)
    return _done(out, x0, y0, res)

def borrowedthunder(f, tint=None):
    """A thunderbolt like the one on his coins: a shaft of white light bound in gold, forked at both ends, the air tearing round it."""
    res = 4.2; x0, x1, y0, y1 = -72, 42, -26, 26; x, y, H, W = _grid(x0, x1, y0, y1, res); r, v = _r(GILT, tint), _r(VOLT, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1); fine, big = roll(_noise(H, W, 5 * res, 971, 2.8), 2), roll(_noise(H, W, 13 * res, 972, 2.4), 1)
    t = np.clip((30 - x) / 98, 0, 1); d = np.abs(y + big * 3 * t) / (13.5 * np.clip(t * 5, 0, 1) ** .6 * (1 - t) ** .6 + .3); fl = np.clip((1.1 - d) * 1.3 + .5 * fine * (.25 + t) - 1.1 * t ** 1.5, 0, 1.2); _over(out, v[1], np.clip(_blur(np.clip(fl, 0, 1), 1.8 * res), 0, .8) * edge); _over(out, _ramp(np.clip(fl * .62 - .18 * t, .05, .8), v), np.clip(fl * 1.3 - .2, 0, 1) * .8 * edge)
    for j in range(6): s = -1 if j % 2 else 1; a0 = (24 - j * 5, s * 2); m = _bolt(H, W, x0, y0, res, a0, (a0[0] - 38 - 6 * j % 20, s * (8 + 3 * (j % 3))), 973 + j * 13 + f * 5, .75, .2); _over(out, v[3], np.clip(_blur(m, 1.0 * res) * 2, 0, .8) * edge); _over(out, v[6], np.clip(m * 1.2, 0, 1) * .95 * edge)
    a = .04 * np.sin(q); u, w_ = (x - 3) * np.cos(a) + y * np.sin(a), -(x - 3) * np.sin(a) + y * np.cos(a); jag = (_noise(H, W, 4 * res, 974, 1.4) * .9 + 1.1 * np.sin(u * .62 + q * 2) * np.clip((np.abs(u) - 6) / 12, 0, 1)) * .8; wd = 3.9 * np.clip((31 - u) / 34, 0, 1) ** .55 * np.clip((u + 46) / 46, 0, 1) ** .8 + .01; d = np.abs(w_ - jag) / wd * (np.abs(u + 7) < 39) + 9 * (np.abs(u + 7) >= 39); _over(out, v[2], np.clip(1.5 - d * .42, 0, 1) * .8 * edge); _over(out, v[4], np.clip(1.5 - d * .75, 0, 1) * edge); _over(out, v[6], np.clip(1.5 - d * 1.15, 0, 1) * edge)
    for c_, L_ in ((-6.5, 5.4), (13, 4.6)):       # two gold bands hold the light together
        m = np.clip((1 - np.hypot((u - c_) / 2.3, w_ / (L_ * 1.05))) * 6, 0, 1); _over(out, (30, 14, 2), np.clip(_blur(m, .4 * res) * 1.5, 0, 1) * edge); _over(out, _ramp(np.clip(.62 - .55 * w_ / L_ + .16 * np.sin((u - c_) * 2.6), .05, 1), r), m * edge)
    hd = np.clip((np.minimum((31 - u) * .42, (u - 16) * 1.6 + 3.2) - np.abs(w_)) * 1.4, 0, 1) * (u > 13) * (u < 31); _over(out, (30, 14, 2), np.clip(_blur(hd, .4 * res) * 1.5, 0, 1) * edge); _over(out, _ramp(np.clip(.66 - .30 * np.sign(w_) - .05 * np.abs(w_) + .1 * fine, .1, 1), r), hd * edge); _over(out, r[6], np.exp(-(w_ / .5) ** 2) * hd * .8 * edge)
    _over(out, v[6], np.exp(-(np.hypot((x - 32) / 1.4, y) / 3.6) ** 2) * edge); _over(out, v[6], _twinkle(x, y, 33, 0, 15 + 3 * np.sin(q * 2), .2 * np.sin(q)) * .9 * edge)
    return _done(out, x0, y0, res)

def _seg(x, y, a, b):
    d = (b[0] - a[0], b[1] - a[1]); t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / (d[0] ** 2 + d[1] ** 2), 0, 1); return np.hypot(x - a[0] - d[0] * t, y - a[1] - d[1] * t), t
_forged = {}
def _anchor_art():
    """The anchor of the Seleucids, 560 px tall, forged once: gold over iron, worn on the edges, arms, flukes, stock and ring."""
    if "a" in _forged: return _forged["a"]
    k = 4.; H, W = 620, 640; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); x, y = (xx - W / 2) / k, (yy - 30) / k      # units: ring at y=6, crown at y=128
    parts = []; s, _ = _seg(x, y, (0, 22), (0, 120)); parts.append((6.0 + .035 * (y - 22)) - s); s, t = _seg(x, y, (-34, 36), (34, 36)); parts.append(4.6 - 1.2 * np.abs(t - .5) * 2 - s)
    for q in (-36, 36): parts.append(6.0 - np.hypot(x - q, y - 36))
    parts.append(2.7 - np.abs(np.hypot(x, y - 9) - 10.5)); parts.append(7.0 - np.hypot(x * .9, y - 24)); ax = np.abs(x); ang = np.arctan2(y - 66, ax); arc = np.hypot(ax, y - 66); parts.append(np.where(ang > .12, (7.4 - 3.0 * np.clip((np.pi / 2 - ang) / 1.5, 0, 1)) - np.abs(arc - 56), -9)); parts.append(9.5 - np.hypot(x, (y - 124) * .8))
    fx, fy = 55.4, 74.; u, v = (ax - fx) * .42 + (y - fy) * .907, (ax - fx) * .907 - (y - fy) * .42; parts.append(np.minimum(np.minimum((u + 27) * .46 - np.abs(v + 1.0), (11 - u) * 1.1), 30))
    sd = np.max(parts, 0); body = np.clip(sd * k * .5 + .5, 0, 1); hgt = np.sqrt(np.clip(sd, 0, 5) / 5.) * 5; hgt = cv2.GaussianBlur(hgt, (0, 0), 1.1) + _noise(H, W, 7, 981, 1.8) * .035 + _noise(H, W, 34, 982, 2.) * .16; gx, gy = np.gradient(hgt, axis=1) * k, np.gradient(hgt, axis=0) * k; nz = 1 / np.sqrt(1 + gx ** 2 + gy ** 2); nx, ny = -gx * nz, -gy * nz; lam = np.clip(-.46 * nx - .62 * ny + .64 * nz, 0, 1); spec = np.clip(-.30 * nx - .44 * ny + .85 * nz, 0, 1) ** 26; back = np.clip(.8 * nx + .3 * ny, 0, 1) ** 2; c = _ramp(np.clip(.10 + .66 * lam + .10 * _noise(H, W, 46, 983, 2.), 0, .86), GILT) + 255 * spec[..., None] * np.float32([1, .94, .78]) + back[..., None] * np.float32([74, 46, 120]); ao = np.clip(sd / 1.6, .35, 1)[..., None]; rgb = (c * ao).clip(0, 255) * body[..., None]; _forged["a"] = (np.dstack([rgb, body * 255]).astype(np.float32), k, (W / 2., 30 + 128 * k)); return _forged["a"]

def anchor(f, tint=None):
    """The anchor of the house of Seleucus comes down out of a storm on its chain and breaks the floor."""
    n = FRAMES["anchor"]; res = 2.5; x0, x1, y0, y1 = -118, 118, -240, 22; x, y, H, W = _grid(x0, x1, y0, y1, res); r, v = _r(GILT, tint), _r(VOLT, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1 + 8, 8); fade = 1 - _S((f - n + 5.) / 4.6); n1 = np.roll(_noise(H, W, 11 * res, 984, 2.4), int(f * 2 * res), 1); n2 = np.roll(_noise(H, W, 30 * res, 985, 2.0), int(f * 3 * res), 1); g = np.hypot(x, (y - 5) * 4.4); hit = f >= 8; land = np.exp(-max(f - 8, 0) / 3.2) if hit else 0.; rng = np.random.default_rng(986)
    cl = np.clip((-168 - y) / 44 + .55 * n2 + .35 * n1, 0, 1) * _S((1.02 - np.abs(x + 9 * n2) / 116) / .55) * np.clip((y + 238) / 26, 0, 1) * _S((f + 1.) / 3.) * fade; _over(out, (20, 10, 40), np.clip(cl * 1.3, 0, 1) * .92 * edge); _over(out, v[2], np.clip(cl * (.5 + n1) - .25, 0, 1) * (.35 + .65 * (f % 3 == 1)) * .8 * edge)
    im, k0, piv = _anchor_art(); u = np.clip((f - 2.) / 6., 0, 1); drop = (1 - u ** 2.2) * 215; size = 1.08; k = size / k0; sway = np.radians(9) * (1 - u) * np.sin(f * .9) + np.radians(3.4) * (land * np.sin((f - 8) * 1.9) if hit else 0); foot = 7.; cy = foot - drop; ring = (np.sin(sway) * 119 * size, cy - np.cos(sway) * 119 * size)
    if f >= 2:
        L = 9.5
        for j in range(20):       # the chain up into the cloud, link by link, edge-on and face-on in turn
            yy_ = ring[1] - 8 - j * L * .96; xx_ = ring[0] * (1 - j / 20.) + 1.4 * np.sin(j * .7 + f) * (1 - land)
            if yy_ < -236: break
            e = np.hypot((x - xx_) / (3.6 if j % 2 else 1.3), (y - yy_) / 6.2); m = np.exp(-((e - .82) / .27) ** 2) if j % 2 else np.clip((1.1 - e) * 4, 0, 1); a_ = np.clip((yy_ + 226) / 40, 0, 1) * fade; _over(out, (24, 12, 4), np.clip(_blur(m, .5 * res) * 1.5, 0, 1) * a_ * edge); _over(out, _ramp(np.clip(.58 - (x - xx_) * .09 - (y - yy_) * .03, .1, .95), r), np.clip(m * 1.3, 0, 1) * a_ * edge)
        streak = np.exp(-(x / 30) ** 2) * np.clip((cy - 60 - y) / 60, 0, 1) * np.clip(1 - (cy - 60 - y) / 150, 0, 1) * (1 - land) * (u > .25) * (u < 1); _over(out, v[4], streak * np.clip(.4 + n1, 0, 1) * .6 * edge)
        b = _put(im, H, W, x0, y0, res, (0, cy), k, sway, piv); cut = np.clip((6.5 - y) * 1.4, 0, 1)[..., None]; b = b * cut; al = b[..., 3] / 255; _over(out, v[3], np.clip(_blur(al, 3.2 * res) * 1.35, 0, .85) * fade * edge); _over(out, (22, 10, 4), np.clip(_blur(al, .6 * res) * 1.6, 0, 1) * fade * edge); _lay(out, b, fade * edge); sh = np.exp(-(((x + y * .55) - (-150 + 30 * ((f - 7) % 11))) / 7) ** 2); _over(out, r[6], al * sh * .6 * fade * edge)
    strikes = {1: 2, 3: 1, 5: 2, 8: 4, 9: 3, 11: 2, 14: 2, 17: 1}; c = strikes.get(f, 0)
    for j in range(c): s = -1 if j % 2 else 1; m = _bolt(H, W, x0, y0, res, (s * rng.uniform(10, 50), -206), (s * rng.uniform(34, 92), rng.uniform(-4, 8)), 987 + f * 17 + j, 1.5, .15); _over(out, v[2], np.clip(_blur(m, 3.6 * res) * 3, 0, .8) * edge); _over(out, v[4], np.clip(_blur(m, 1.1 * res) * 2, 0, .9) * edge); _over(out, v[6], np.clip(m * 1.3, 0, 1) * edge)
    if hit:
        q = (f - 8) / (n - 9.); R = 14 + 98 * (1 - (1 - min(q * 1.8, 1)) ** 2); cr = _cracks(H, W, x0, y0, res, 0, 7, 12, 110, .16, 988, min(1, (f - 7) / 3.)); _over(out, v[2], np.clip(_blur(cr, 2.2 * res) * 2, 0, .9) * fade * edge); _over(out, v[6], cr * .9 * fade * edge); _over(out, v[5], np.exp(-((g - R) / (8 * land + 2.2)) ** 2) * (1 - min(q * 1.5, 1)) * edge); _over(out, v[6], np.exp(-(np.hypot(x, (y + 6) * 1.5) / 46) ** 2) * land * .8 * edge)
        dust = np.clip(1.15 - np.hypot(x / (30 + 74 * (1 - land)), (y - 4) / (11 + 15 * (1 - land))) + .55 * n1, 0, 1) * (y < 14) * (land ** .55) * fade; _over(out, (118, 96, 108), dust * .72 * edge); _over(out, (196, 172, 168), np.clip(dust * (.6 + n1) - .35, 0, 1) * .6 * edge)
        for i in range(22): a_, s_ = rng.uniform(.25, np.pi - .25), rng.uniform(50, 130); tt = (f - 8) * .11; px, py = np.cos(a_) * s_ * tt * 1.5, 4 - np.sin(a_) * s_ * tt * 1.7 + 92 * tt ** 2; e = np.maximum(np.abs((x - px) * np.cos(i + f * .5) + (y - py) * np.sin(i + f * .5)), np.abs(-(x - px) * np.sin(i + f * .5) + (y - py) * np.cos(i + f * .5)) * 1.3); m = np.clip((1.9 + (i % 3) * .8 - e) * 2, 0, 1) * (py < 10) * fade; _over(out, (62, 50, 56), m * edge); _over(out, (170, 150, 150), np.clip((1.0 + (i % 3) * .4 - np.hypot(x - px + .7, y - py + .8)) * 2, 0, 1) * (py < 10) * .8 * fade * edge)
    return _done(out, x0, y0, res)
