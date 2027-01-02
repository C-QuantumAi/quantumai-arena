"""The powers of the King of Cush and of King Achish of Gath, painted per pixel: the arrow of the land of the bow, the gold ram
of his staff and the pyramid that comes up out of the sand; the bronze bird of the staff, the great shield at a
roll and the five lords of the Philistines closing their shields. The ram is cut from the front photo of the King of Cush
(art/cush/v3/ramhead.webp), bird and shield from that of Achish (art/achish/v3/bird.webp, shield.webp). Used through holyfx.render, like the other magic."""
import cv2, numpy as np
from hexfx import _ramp, _noise, _grid, _over, _done, _poly
from fallenfx import _load, _put, _lay, _edge, _blur, _cracks, _twinkle, _r, _S
from tribefx import _chip
N = 8
NUBIA = np.float32([[44, 10, 0], [150, 54, 4], [236, 122, 18], [255, 184, 62], [255, 224, 138], [255, 246, 212], [255, 255, 252]])
NILE = np.float32([[0, 10, 34], [0, 48, 112], [8, 104, 176], [50, 168, 222], [140, 218, 246], [220, 246, 255], [255, 255, 255]])
GATH = np.float32([[26, 14, 4], [96, 54, 18], [178, 112, 42], [236, 172, 84], [255, 218, 146], [255, 244, 214], [255, 255, 250]])
SAND = (204, 166, 108)
FRAMES = dict(pyramid=26, fivelords=24)
TICKS = dict(pyramid=3, fivelords=3)
BOX = {}

# ── The King of Cush ─────────────────────────────────────────────────────────
def _arrow(out, x0, y0, res, tip, L, ang, r, k, size=1.0):
    """One war arrow: cedar shaft bound with gold, a leaf head of gold, three barred feathers."""
    H, W = out.shape[:2]; c, s = np.cos(ang), np.sin(ang); P = lambda pts: _poly((H, W), [(tip[0] + u * c - v * s, tip[1] + u * s + v * c) for u, v in pts], x0, y0, res); z = size
    shaft = P([(-L, -.52 * z), (-7 * z, -.52 * z), (-7 * z, .52 * z), (-L, .52 * z)]); head = P([(0, 0), (-3.6 * z, -1.9 * z), (-8.2 * z, -2.3 * z), (-9.4 * z, -.8 * z), (-9.4 * z, .8 * z), (-8.2 * z, 2.3 * z), (-3.6 * z, 1.9 * z)]); vane = lambda g: P([(-L + 1, g * .3 * z), (-L - 1.6 * z, g * 2.5 * z), (-L + 2 * z, g * 2.9 * z), (-L + 7 * z, g * 2.2 * z), (-L + 11.5 * z, g * .4 * z)]); up, dn = vane(-1), vane(1)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); X, Y = xx / res + x0 - tip[0], yy / res + y0 - tip[1]; u, v = X * c + Y * s, -X * s + Y * c; allm = np.maximum(np.maximum(shaft, head), np.maximum(up, dn)); _over(out, r[2], np.clip(_blur(allm, 1.2 * res) * 1.5, 0, .6) * k); _over(out, (34, 18, 8), np.clip(_blur(allm, .28 * res) * 1.9, 0, 1) * k)
    w_ = u + np.abs(v) * .8 + L; bar = np.clip(np.sin(w_ * 2.3 / z) * 2.2, -1, 1) * .5 + .5; barb = .88 + .12 * np.sin(w_ * 15 / z); fe = np.float32([206, 178, 136]) * (1 - .62 * bar)[..., None] * barb[..., None] * np.clip(1.05 - .10 * v / z, .7, 1.2)[..., None]; _over(out, fe, np.maximum(up, dn) * k); _over(out, np.float32([112, 66, 36]) + np.float32([84, 58, 40]) * np.clip(.5 - v / z, 0, 1)[..., None], shaft * k)
    ring = np.clip(1 - np.abs((u + 11.5 * z) / z) / 1.0, 0, 1) + np.clip(1 - np.abs((u + L - 13 * z) / z) / .9, 0, 1); _over(out, (226, 172, 74), np.clip(ring * 2, 0, 1) * shaft * k); lit = np.clip(.56 - .24 * v / z, 0, 1); _over(out, _ramp(np.clip(.22 + .62 * lit, 0, 1), r), head * k); _over(out, r[5], head * np.exp(-((v + .1 * z) / (.34 * z)) ** 2) * .85 * k)

def sunarrow(f, tint=None):
    """An arrow from the land of the bow, loosed out of the sun: three rings of light round it, and its fire drawn out behind."""
    res = 4.2; x0, x1, y0, y1 = -74, 34, -21, 21; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(NUBIA, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1); fine, big = roll(_noise(H, W, 7 * res, 711, .4), 2), roll(_noise(H, W, 20 * res, 712, .4), 1)
    t = np.clip((22 - x) / 94, 0, 1); w = 9.5 * np.clip(np.sin(np.pi * np.clip(t * 1.05 + .06, 0, 1)), 0, 1) ** .7 + .4; d = np.abs(y + big * 2.2 * t) / w; fl = np.clip((1.14 - d) / .6 + .45 * fine * (.25 + t) - .85 * t ** 1.5, 0, 1.2) * np.clip((27 - x) / 8, 0, 1); _over(out, r[1], np.clip(fl, 0, 1) * .6 * edge); _over(out, _ramp(np.clip(fl * .74 - .10 * t, .05, .86), r), np.clip(fl * 1.35 - .14, 0, 1) * .86 * edge)
    for i in range(3):      # rings of light, left behind one after the other
        p = (f / N + i / 3.) % 1; cx = 16 - 62 * p; R = 5.5 + 9.5 * p ** .7; e = np.hypot((x - cx) * 2.7, y); back = np.exp(-((e - R) / 1.1) ** 2) * (1 - p) ** 1.1; _over(out, r[4], back * .95 * edge)
    _arrow(out, x0, y0, res, (29, .25 * np.sin(q)), 50, np.radians(.9) * np.sin(q), r, edge, 1.2); g = np.hypot(x - 27, y); _over(out, r[4], np.exp(-(g / 6.5) ** 2) * .7 * edge); _over(out, r[6], _twinkle(x, y, 27, 0, 15 + 2 * np.sin(q * 2), .1 * np.sin(q)) * edge); rng = np.random.default_rng(713)
    for i in range(12): p = (rng.uniform(0, 1) + f / N) % 1; px, py = 14 - 84 * p, rng.uniform(-9, 9) * (1 + .6 * p); _over(out, r[5], np.clip((1.15 * (1 - p) + .15 - np.hypot(x - px, y - py)) * 2.4, 0, 1) * edge)
    return _done(out, x0, y0, res)

def sunram(f, tint=None):
    """The gold ram of his staff, head down: the curled horns hit first, and the light of the river runs off them, blue and gold."""
    im = _load("cush", "ramhead"); h, w = im.shape[:2]; res = 4.6; x0, x1, y0, y1 = -66, 34, -36, 34; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(NUBIA, tint); nile = _r(NILE, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1); fine, big = roll(_noise(H, W, 8 * res, 721, .5), 2), roll(_noise(H, W, 20 * res, 722, .5), 1)
    t = np.clip((8 - x) / 68, 0, 1); d = np.abs(y + 2 + big * 5 * t) / (26 * (1 - t) ** .6 + .5); fl = np.clip((1.16 - d) / .7 + .42 * fine * (.3 + t) - 1.0 * t ** 1.3, 0, 1.2) * np.clip((14 - x) / 18, 0, 1); _over(out, nile[1], np.clip(fl * 1.1, 0, 1) * .8 * edge); _over(out, _ramp(np.clip(fl * .74 - .08 * t, .05, .86), nile), np.clip(fl * 1.35 - .3, 0, 1) * .88 * edge); _over(out, r[2], np.exp(-(np.hypot(x - 3, y) / 25) ** 2) * .7 * edge)
    for i in range(3):      # the shock in front of the horns
        p = (f / N + i / 3.) % 1; R = 29 + 5 * p; e = np.hypot(x - 1, (y - 1) * 1.02); _over(out, nile[5], np.exp(-((e - R) / .9) ** 2) * np.clip((x - 6) / 12, 0, 1) * (1 - p) * .85 * edge)
    for s_ in (-1, 1): _over(out, r[5], np.exp(-((y - s_ * (20 * (1 - t) ** .4 + 2) + big * 3 * t) / .9) ** 2) * (1 - t) * np.clip((6 - x) / 10, 0, 1) * .8 * edge)
    a = np.radians(-9 + 5 * np.sin(q)); k = 55. / h; cx, cy = 3 + 1.2 * np.sin(q * 2), 0.; b = _put(im, H, W, x0, y0, res, (cx, cy), k, a, (w * .5, h * .5), flip=True); al = b[..., 3] / 255; _over(out, r[3], np.clip(_blur(al, 1.7 * res) * 1.6, 0, .85) * edge); _over(out, (44, 20, 4), np.clip(_blur(al, .3 * res) * 1.7, 0, 1) * edge); v = b[..., :3].max(2, keepdims=True) / np.maximum(b[..., 3:], 1); b[..., :3] = np.clip(b[..., :3] * np.float32([1.30, 1.12, .80]) * (.72 + .66 * v), 0, 255 * al[..., None]); _lay(out, b, edge)
    c, s = np.cos(a), np.sin(a); at = lambda px, py: (cx - (px - .5) * w * c * k - (py - .5) * h * s * k, cy - (px - .5) * w * s * k + (py - .5) * h * c * k); sx, sy = at(.47, .215); g = np.hypot(x - sx, y - sy); _over(out, r[4], al * np.exp(-(g / 8) ** 2) * (.50 + .15 * np.sin(q * 2)) * edge); _over(out, r[6], np.exp(-(np.hypot(x - sx - 2.5, y - sy + 3) / 2.6) ** 2) * .9 * edge); ex, ey = at(.535, .688); e = np.hypot(x - ex, y - ey); _over(out, nile[4], np.exp(-(e / 2.6) ** 2) * .95 * edge); _over(out, r[6], np.exp(-(e / 1.1) ** 2) * edge); sh = np.exp(-(((x + y * .5) - (-50 + 100 * f / N)) / 5) ** 2); _over(out, r[6], al * sh * .45 * edge); rng = np.random.default_rng(723)
    for i in range(14): p = (rng.uniform(0, 1) + f / N) % 1; px, py = 4 - 66 * p, rng.uniform(-21, 21) * (1 + .3 * p); _over(out, (r if i % 2 else nile)[5], np.clip((1.3 * (1 - p) + .15 - np.hypot(x - px, y - py)) * 2.3, 0, 1) * edge)
    return _done(out, x0, y0, res)

_wall = {}
def _masonry(n=640):
    """Courses of sandstone, seen square on: 1 = the full light of the sun."""
    if 0 not in _wall:
        rng = np.random.default_rng(731); g = _noise(n, n, 5, 732, .6) * .07 + _noise(n, n, 34, 733, .6) * .06; m = np.ones((n, n), np.float32) * .80; h = 27; lines = np.zeros((n, n), np.float32)
        for j in range(n // h + 1):
            y = j * h; cv2.line(lines, (0, y), (n, y), 1., 2, cv2.LINE_AA); x = -rng.integers(0, 40)
            while x < n: w = int(rng.integers(40, 88)); tone = rng.normal(0, .045); m[y:y + h, max(x, 0):max(x + w, 0)] += tone; cv2.line(lines, (x + w, y), (x + w, y + h), 1., 2, cv2.LINE_AA); x += w
        hi = np.roll(lines, 3, 0); pits = (_noise(n, n, 9, 734, .5) > 1.5).astype(np.float32); _wall[0] = np.clip(m + g - .30 * cv2.GaussianBlur(lines, (0, 0), .9) + .10 * cv2.GaussianBlur(hi, (0, 0), 1.0) - .22 * cv2.GaussianBlur(pits, (0, 0), 1.2), 0, 1.15)
    return _wall[0]

def pyramid(f, tint=None):
    """A pyramid of Meroe comes up through the sand under the opponent; the sun stands on its gold point, and the archers answer."""
    n = FRAMES["pyramid"]; res = 2.5; x0, x1, y0, y1 = -116, 116, -226, 22; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(NUBIA, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1 + 8, 8); fade = 1 - _S((f - n + 5.) / 4.6); rng = np.random.default_rng(741); n1 = np.roll(_noise(H, W, 16 * res, 742, .8), -int(f * 2.5 * res), 0); n2 = np.roll(_noise(H, W, 40 * res, 743, .9), int(f * 1.5 * res), 1); g = np.hypot(x, (y - 5) * 4.2); op = _S((f + 1.) / 4.)
    HT, HW = 176., 66.; up = 1 - np.exp(-((f + .5) * .42) ** 1.8) if f < 11 else 1.; drop = HT * (1 - up); shake = .9 * np.exp(-max(f - 5, 0) / 3.) * np.sin(f * 2.8); ax, ay = shake, 8 - HT + drop; sun = _S((f - 8.) / 4.) * fade; _over(out, r[1], np.clip(1.1 - g / (44 + 64 * op), 0, 1) * .8 * fade * edge); cr = _cracks(H, W, x0, y0, res, 0, 7, 10, 108, .16, 744, op); _over(out, r[3], np.clip(_blur(cr, 2.2 * res) * 1.9, 0, .9) * fade * edge); _over(out, r[5], cr * .9 * fade * edge)
    th, rad = np.arctan2(y - ay, x - ax), np.hypot(x - ax, y - ay); rays = np.clip(np.sin(th * 16 + f * .12) * 1.2 + np.sin(th * 7 - f * .09) * .9 - .6, 0, 1) * np.exp(-(rad / (70 + 46 * sun)) ** 2); V = _S((1 - rad / 114) / .6) * edge; _over(out, r[2], np.exp(-(rad / 68) ** 2) * .8 * sun * V); _over(out, r[4], rays * sun * .9 * V); _over(out, r[5], np.exp(-(rad / 24) ** 2) * sun * edge)
    px = lambda u, v: (int((u - x0) * res * 16), int((v - y0) * res * 16)); rx = 10.       # the corner that faces us stands a little to the right
    A, L, C, R_ = (ax, ay), (ax - HW, 8 + drop - 5), (ax + rx, 8 + drop + 3), (ax + HW, 8 + drop - 5); wall = _masonry(); nn = wall.shape[0]; mask_floor = np.clip((10 - y + 2.5 * n1) / 3, 0, 1) * fade
    for pts, tone, col in (((A, L, C), .74, (184, 130, 92)), ((A, C, R_), 1.06, (246, 196, 128))):
        m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.int32([px(*p) for p in pts])], 255, cv2.LINE_AA, 4); m = m.astype(np.float32) / 255; (tx, ty), (bx, by), (cx, cy) = pts; s_ = np.clip((y - ty) / max(by - ty, 1e-3), 1e-3, 1.1); e0, e1 = tx + (bx - tx) * s_, tx + (cx - tx) * s_; uu = np.clip((x - e0) / np.where(np.abs(e1 - e0) < 1e-3, 1e-3, e1 - e0), 0, 1); tex = cv2.remap(wall, (((uu - .5) * s_ * .62 + .5) * (nn - 1)).astype(np.float32), (np.clip(s_, 0, 1) * (nn - 1)).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); c = (np.float32(col) if not tint else r[2] * .55 + np.float32(col) * .45) * (tex * tone)[..., None] * (1 + .25 * sun * np.clip(1 - s_, 0, 1))[..., None]
        _over(out, (40, 22, 10), np.clip(_blur(m, .7 * res) * 1.7, 0, 1) * mask_floor * edge); _over(out, np.clip(c, 0, 255), m * mask_floor * edge); cap = m * np.clip((.17 - s_) * 90, 0, 1); lit = (.46 if tone < 1 else .80) + .16 * np.sin(s_ * 60 + uu * 5); _over(out, _ramp(np.clip(lit + .22 * sun, 0, 1), r), cap * mask_floor * edge)
    ridge = np.exp(-((x - (ax + rx * np.clip((y - ay) / HT, 0, 1))) / .7) ** 2) * (y > ay) * (y < 8 + drop + 3); _over(out, (255, 224, 170) if not tint else r[4], ridge * .55 * mask_floor * edge); gate = np.hypot((x - ax - rx - 15) / 1., 0)      # the light from the point runs down the edge
    _over(out, r[6], ridge * np.exp(-((y - (ay + 190 * np.clip((f - 10) / 6., 0, 1.3))) / 20) ** 2) * sun * edge); _over(out, r[6], _twinkle(x, y, ax, ay, 46 * sun + .1, .02 * f) * sun * edge); R0 = 13.5; disc = np.clip((R0 - np.hypot(x - ax, y - ay + 17)) * 1.6, 0, 1) * sun; _over(out, r[3], np.exp(-(np.hypot(x - ax, y - ay + 17) / 24) ** 2) * sun * .9 * edge); _over(out, _ramp(np.clip(.96 - np.hypot(x - ax + 3, y - ay + 20) / 44, 0, 1), r), disc * edge)
    if f < 12:       # sand pours off it as it comes
        dd = np.exp(-(((x) / (62 + 4 * f)) ** 2 + ((y - 4) / (13 + 2.2 * f)) ** 2)) * np.clip(.78 + .34 * n1, 0, 1) * np.exp(-max(f - 3, 0) / 4.5); _over(out, SAND if not tint else r[2], np.clip(dd * 1.25, 0, .95) * edge); _over(out, (246, 222, 176) if not tint else r[4], np.clip(dd * 1.5 - .7 + .25 * n1, 0, 1) * .8 * edge)
        for i in range(24): vx, vy, z = rng.normal(0, 8), -rng.uniform(9, 24), rng.uniform(3, 9); _chip(out, x0, y0, res, np.sign(vx) * 34 + vx * f, 4 + vy * f * .8 + 1.15 * f * f, z, i + f * .6, i, np.clip((11 - f) / 4, 0, 1) * (y < 9) * edge, (1.5, 1.28, .96))
    rng = np.random.default_rng(745)
    for i in range(11):      # the archers of Cush: arrows come down round it
        t0, tx_ = 9 + i * .8, rng.uniform(-92, 92); tx_ = tx_ + np.sign(tx_) * 10; a = np.radians(90 + rng.uniform(-24, 24)); u = f - t0; L_ = 40.
        if u < 0: continue
        fall = max(0, 3 - u) * 62; hit = 9 - rng.uniform(0, 5); deep = 9. if fall == 0 else 0.; tip = (tx_ - np.cos(a) * (fall - deep), hit - np.sin(a) * (fall - deep)); k = np.clip((hit + .5 - y) / 2, 0, 1) * fade * edge
        if fall > 0: dx, dy = np.cos(a), np.sin(a); al_, pr = (x - tip[0]) * dx + (y - tip[1]) * dy, -(x - tip[0]) * dy + (y - tip[1]) * dx; _over(out, r[4], np.exp(-(pr / 1.7) ** 2) * np.clip((al_ + 110) / 100, 0, 1) * (al_ < 0) * .8 * k)
        _arrow(out, x0, y0, res, tip, L_, a, r, k, .95)
        if 3 <= u < 6: _over(out, SAND if not tint else r[3], np.exp(-(((x - tx_) / (5 + 4 * (u - 2))) ** 2 + ((y - 5) / 5.) ** 2)) * np.exp(-(u - 3) / 1.6) * .9 * edge)
    for i in range(22): p = (rng.uniform(0, 1) + f / 12.) % 1; qx, qy = rng.uniform(-88, 88), 6 - 200 * p; _over(out, r[5], np.clip((1.6 * (1 - p) + .15 - np.hypot(x - qx, y - qy)) * 1.8, 0, 1) * sun * edge)
    return _done(out, x0, y0, res)

# ── King Achish ──────────────────────────────────────────────────────────────
def _bronze(b, k=1.0, glow=0., warm=(1.20, 1.04, .80)):
    al = b[..., 3:] / 255; v = b[..., :3].max(2, keepdims=True) / np.maximum(b[..., 3:], 1); g = glow[..., None] if isinstance(glow, np.ndarray) else glow; o = b.copy(); o[..., :3] = np.clip(b[..., :3] * np.float32(warm) * (.74 + .62 * v + g) * (k[..., None] if isinstance(k, np.ndarray) else k), 0, 255 * al); return o

def _wings(im, up):
    """The bird with its wings lifted (+) or brought down (-) from the shoulders."""
    h, w = im.shape[:2]; im = cv2.copyMakeBorder(im, 90, 90, 40, 40, cv2.BORDER_CONSTANT); H, W = im.shape[:2]; y, x = np.mgrid[0:H, 0:W].astype(np.float32); cx = .535 * w + 40; s = np.abs(x - cx); wing = np.clip((.80 * h + 90 - y) / 40, 0, 1); t = np.clip((s - 52) / 190, 0, 1) * wing; lift = up * 88 * t ** 1.3; draw = 1 + .12 * abs(up) * t
    return cv2.remap(im, (cx + (x - cx) * draw).astype(np.float32), (y + lift).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT).clip(0, 255), (cx, 90 + .56 * h)

def bronzebird(f, tint=None):
    """The bronze bird comes off his staff alive, beating its wings, with sparks of the forge behind it."""
    res = 4.6; x0, x1, y0, y1 = -62, 34, -36, 34; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(GATH, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1); fine, big = roll(_noise(H, W, 7 * res, 751, .5), 2), roll(_noise(H, W, 19 * res, 752, .5), 1); beat = np.sin(q)
    t = np.clip((6 - x) / 64, 0, 1); d = np.abs(y + 2 + big * 5 * t) / (22 * (1 - t) ** .6 + .5); fl = np.clip((1.15 - d) / .7 + .45 * fine * (.3 + t) - 1.0 * t ** 1.3, 0, 1.2) * np.clip((12 - x) / 16, 0, 1); _over(out, (132, 40, 12) if not tint else r[1], np.clip(fl, 0, 1) * .7 * edge); _over(out, _ramp(np.clip(fl * .76 - .08 * t, .05, .84), r), np.clip(fl * 1.35 - .3, 0, 1) * .82 * edge); _over(out, r[2], np.exp(-(np.hypot(x - 2, y) / 24) ** 2) * .6 * edge)
    for s in (-1, 1): _over(out, r[4], np.exp(-((y - s * (17 * (1 - t) ** .4 + 2) + big * 3 * t) / .9) ** 2) * (1 - t) * np.clip((4 - x) / 10, 0, 1) * .7 * edge)
    im, piv = _wings(_load("achish", "bird"), .9 * beat); a = np.radians(24 + 4 * np.sin(q + 1)); b = _put(im, H, W, x0, y0, res, (2, 1 + 2.4 * np.cos(q)), .100, a, piv); al = b[..., 3] / 255; _over(out, r[3], np.clip(_blur(al, 1.6 * res) * 1.5, 0, .8) * edge); _over(out, (34, 16, 6), np.clip(_blur(al, .3 * res) * 1.7, 0, 1) * edge); _lay(out, _bronze(b, 1.16, .10), edge); sh = np.exp(-(((x + y * .6) - (-46 + 92 * f / N)) / 5) ** 2); _over(out, r[5], al * sh * .55 * edge)
    im0 = _load("achish", "bird"); h, w = im0.shape[:2]; u, v = (.53 * w + 40 - piv[0]) * .100, (.31 * h + 90 - piv[1]) * .100; ex, ey = 2 + u * np.cos(a) - v * np.sin(a), 1 + 2.4 * np.cos(q) + u * np.sin(a) + v * np.cos(a); e = np.hypot(x - ex, y - ey); _over(out, r[3], np.exp(-(e / 2.2) ** 2) * .9 * edge); _over(out, r[6], np.exp(-(e / .85) ** 2) * edge); rng = np.random.default_rng(753)
    for i in range(14): p = (rng.uniform(0, 1) + f / N) % 1; px, py = 2 - 60 * p, rng.uniform(-18, 20) * (1 + .3 * p) + 5 * p * p; L = 2.6 * (1 - p); _over(out, r[5], np.clip((.75 - np.hypot(np.clip(np.abs(x - px) - L, 0, None), y - py)) * 2.6, 0, 1) * (1 - p) * edge)
    return _done(out, x0, y0, res)

def _shieldlight(x, y, cx, cy, R, squash=1.0):
    """Light on a round bronze shield: it stays where the sun is while the shield turns."""
    u, v = (x - cx) / (R * squash), (y - cy) / R; d = np.hypot(u, v); dish = .96 - .30 * u * .5 - .34 * v + .26 * np.exp(-((d - .96) / .05) ** 2) * (v < .2) - .18 * np.clip(u * .6 + v * .8 - .45, 0, 1); hot = np.exp(-(((u + .34) / .30) ** 2 + ((v + .44) / .20) ** 2)); return dish, hot

def rollshield(f, tint=None):
    """The great shield of Gath let go on its rim: it rolls along the ground, throwing sparks and dirt."""
    im = _load("achish", "shield"); h, w = im.shape[:2]; res = 5.0; x0, x1, y0, y1 = -50, 34, -32, 46; floor = 41.; R = 29.; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(GATH, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1); fine, big = roll(_noise(H, W, 7 * res, 761, .5), 2), roll(_noise(H, W, 18 * res, 762, .5), 1); cx, cy = 2., floor - R
    for i in range(5): p = (i + .5) / 5; _over(out, r[3], np.exp(-((np.hypot((x - cx + 27 * p), y - cy) - R * (1 - .10 * p)) / (1.3 + p)) ** 2) * (x < cx - 27 * p) * (1 - p) * .55 * edge)      # where the rim has just been
    t = np.clip((8 - x) / 56, 0, 1); dust = np.clip(1.15 - np.abs(y - floor + 9 * t + 3 + big * 3) / (5 + 17 * t), 0, 1) * np.clip((6 - x) / 10, 0, 1) * (1 - t) ** .5 * np.clip(.7 + .38 * fine + .2 * big, 0, 1); _over(out, (172, 138, 98) if not tint else r[2], np.clip(dust * 1.35, 0, .92) * edge); _over(out, (232, 208, 168) if not tint else r[4], np.clip(dust * 1.8 - .8, 0, 1) * .75 * edge)
    b = _put(im, H, W, x0, y0, res, (cx, cy), 2 * R / h, q, (w * .5, h * .5)); al = b[..., 3] / 255; dish, hot = _shieldlight(x, y, cx, cy, R); _over(out, r[3], np.clip(_blur(al, 1.5 * res) * 1.3, 0, .6) * edge); _over(out, (30, 16, 6), np.clip(_blur(al, .35 * res) * 1.6, 0, 1) * edge); _lay(out, _bronze(b, dish * 1.10, .05), edge); _over(out, r[5], al * hot * .55 * edge); _over(out, r[6], al * np.exp(-(np.hypot(x - cx + 3.5, y - cy + 4) / 2.8) ** 2) * .8 * edge)
    c = np.hypot(x - cx, y - floor); _over(out, r[4], np.exp(-(c / 6) ** 2) * .8 * edge); _over(out, r[6], np.exp(-(c / 2.4) ** 2) * edge); rng = np.random.default_rng(763)
    for i in range(20): p = (rng.uniform(0, 1) + f / N) % 1; a = np.radians(rng.uniform(182, 236)); v = rng.uniform(26, 58); px, py = cx + np.cos(a) * v * p, floor - 1 + np.sin(a) * v * p * .9 + 26 * p * p; a2 = np.arctan2(np.sin(a) * v * .9 + 52 * p, np.cos(a) * v); dx, dy = np.cos(a2), np.sin(a2); s, n_ = (x - px) * dx + (y - py) * dy, -(x - px) * dy + (y - py) * dx; L = 3.4 * (1 - p) + .4; _over(out, r[5], np.clip((.7 - np.hypot(np.clip(np.abs(s) - L, 0, None), n_)) * 2.8, 0, 1) * (1 - p) ** .6 * np.clip((floor + .5 - y) * 2, 0, 1) * edge)
    return _done(out, x0, y0, res)

def fivelords(f, tint=None):
    """Five lords of the Philistines, five shields: they come up out of the ground all round, close with one blow, and the spears go up through the middle."""
    n = FRAMES["fivelords"]; res = 2.5; x0, x1, y0, y1 = -136, 136, -184, 22; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(GATH, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1 + 8, 8); fade = 1 - _S((f - n + 5.) / 4.6); rng = np.random.default_rng(771); n1 = np.roll(_noise(H, W, 18 * res, 772, .9), -int(f * 2 * res), 0); im = _load("achish", "shield"); h, w = im.shape[:2]; hit = f - 11.; shock = np.exp(-max(hit, 0) / 2.0) * (hit >= 0)
    g = np.hypot(x, (y - 5) * 4.2); op = _S((f + 1.) / 4.); _over(out, r[1], np.clip(1.1 - g / (50 + 62 * op), 0, 1) * .8 * fade * edge); cr = _cracks(H, W, x0, y0, res, 0, 7, 11, 112, .16, 773, np.clip((f + 1) / 12., 0, 1)); _over(out, r[2], np.clip(_blur(cr, 2. * res) * 1.9, 0, .9) * fade * edge); _over(out, (22, 12, 6), np.clip(cr * 1.3, 0, 1) * .9 * fade * edge)
    for i, (bx, lean, top) in enumerate(((-15, -7, 158), (17, 9, 150), (-46, -19, 136), (48, 21, 130), (0, 1, 172))):      # the spears, up through the middle
        u = np.clip((f - 11.2 - i * .3) / 1.7, 0, 1); u = (u * u * (3 - 2 * u)) * (1 - np.clip((f - n + 6) / 5., 0, 1))
        if u <= 0: continue
        a = np.radians(-90 + lean); c, s = np.cos(a), np.sin(a); tip = (bx + c * top * u, 8 + s * top * u); Lp = lambda pts: _poly((H, W), [(tip[0] + a_ * c - b_ * s, tip[1] + a_ * s + b_ * c) for a_, b_ in pts], x0, y0, res); shaft = Lp([(-190, -1.5), (-21, -1.5), (-21, 1.5), (-190, 1.5)]); head = Lp([(0, 0), (-8, -3.9), (-15, -4.9), (-21, -2.0), (-25, -1.9), (-25, 1.9), (-21, 2.0), (-15, 4.9), (-8, 3.9)]); m = np.maximum(shaft, head); v = -(x - tip[0]) * s + (y - tip[1]) * c; uu = (x - tip[0]) * c + (y - tip[1]) * s; k = np.clip((9 - y) / 2, 0, 1) * fade * edge
        _over(out, r[3], np.clip(_blur(m, 2.4 * res) * 1.6, 0, .8) * np.exp(-max(hit - 2, 0) / 3.) * k); _over(out, (22, 14, 8), np.clip(_blur(m, .55 * res) * 1.7, 0, 1) * k); _over(out, np.float32([108, 68, 40]) + np.float32([84, 58, 40]) * np.clip(.5 - v * .4, 0, 1)[..., None], shaft * k); _over(out, np.float32([150, 156, 168]) + np.float32([70, 72, 76]) * np.clip(.1 - v * .35, -.8, 1)[..., None], head * k); _over(out, (250, 252, 255), head * np.exp(-((v + .1) / .45) ** 2) * (uu > -19) * .9 * k); _over(out, (196, 140, 66), shaft * np.exp(-((uu + 27) / 2.2) ** 2) * k)
    # where each stands at first and where it ends: two above, two at the sides, one in front
    P = ((-92, -92, -25, -74, 31, -.9), (92, -92, 25, -74, 31, .9), (-98, -32, -44, -27, 33, -.5), (98, -32, 44, -27, 33, .5), (0, 90, 0, -28, 35, .15)); close = np.clip((f - 7.5) / 3.5, 0, 1) ** 2.4
    for i in range(5):
        ox, oy, ix, iy, R, tw = P[i]; u = f + 1 - (.4, 1.0, 1.6, 2.2, 0)[i]
        if u <= 0: continue
        up = 1 - np.exp(-(u * .55) ** 1.6) if u < 8 else 1.
        if i == 4: lift = np.clip((f - 8.2) / 2.8, 0, 1); cx, cy = 0, oy + (iy - oy) * (1 - (1 - lift) ** 2)
        else: cx, cy = ox + (ix - ox) * close, oy + (iy - oy) * close + 130 * (1 - up)
        cx += .9 * shock * np.sin(f * 3 + i) + np.sign(ix) * 3.0 * shock * np.cos(hit * 2.4); sq = 1 - .30 * (1 - close) * (i != 4); a = tw + 2.2 * tw * (1 - close); z = _put(im, H, W, x0, y0, res, (cx, cy), 2 * R / h, a, (w * .5, h * .5))
        if sq < .995: z = cv2.warpAffine(z, np.float32([[sq, 0, (cx - x0) * res * (1 - sq)], [0, 1, 0]]), (W, H), flags=cv2.INTER_LINEAR).clip(0, 255)
        al = z[..., 3] / 255; fl = np.clip((10 - y) / 2.5, 0, 1) * fade; dish, hot = _shieldlight(x, y, cx, cy, R, sq); _over(out, r[2], np.clip(_blur(al, 3 * res) * 1.1, 0, .5) * (.4 + .6 * shock) * fl * edge); _over(out, (18, 10, 4), np.clip(_blur(al, 1.5 * res) * 1.5, 0, 1) * .8 * fl * edge); _over(out, (18, 10, 4), np.clip(_blur(al, .6 * res) * 1.7, 0, 1) * fl * edge); _lay(out, _bronze(z, dish * .96, .0 + .55 * shock, (1.10, .97, .78)), fl * edge); _over(out, r[5], al * hot * .45 * fl * edge)
        if u < 7 and i in (2, 3): _over(out, (176, 142, 100) if not tint else r[2], np.exp(-(((x - cx) / (30 + 3 * u)) ** 2 + ((y - 5) / (9 + u)) ** 2)) * np.clip(.78 + .35 * n1, 0, 1) * np.exp(-u / 4.) * .9 * edge)
    if hit >= 0:       # the blow: rings of bronze light, sparks where the rims meet
        for c_, (qx, qy) in enumerate(((0, -40), (0, -74))): R_ = 12 + 20 * hit + c_ * 5; _over(out, r[4], np.exp(-((np.hypot(x - qx, y - qy) - R_) / (1.6 + .6 * hit)) ** 2) * np.exp(-hit / 2.6) * .8 * edge)
        _over(out, r[5], np.exp(-(np.hypot(x / 1.2, y + 50) / 40) ** 2) * np.exp(-(hit / 1.1) ** 2) * .9 * edge); _over(out, r[6], _twinkle(x, y, 0, -50, 104) * np.exp(-(hit / 1.3) ** 2) * edge)
        for i in range(54):
            a, v, z = rng.uniform(0, 2 * np.pi), rng.uniform(8, 25), rng.uniform(.5, 1.1); qx, qy = ((0, -50), (-24, -48), (24, -48))[i % 3]; tt = hit + .4; px, py = qx + np.cos(a) * v * tt * .8, qy + np.sin(a) * v * tt * .7 + .9 * tt * tt; vx, vy = np.cos(a) * v * .8, np.sin(a) * v * .7 + 1.8 * tt; l = np.hypot(vx, vy); dx, dy = vx / l, vy / l; s, n_ = (x - px) * dx + (y - py) * dy, -(x - px) * dy + (y - py) * dx; _over(out, r[5], np.clip((z - np.hypot(np.clip(np.abs(s) - 4.5 * np.exp(-tt / 4), 0, None), n_)) * 2, 0, 1) * np.exp(-tt / 4.5) * (y < 9) * edge)
    return _done(out, x0, y0, res)
