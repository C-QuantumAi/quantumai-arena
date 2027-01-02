"""The powers of the fallen angels, painted per pixel: the serpent, the blade of venom and the great sword of Samael; the
spinning axe wheel and the binding chains of Shemyaza; the star, the beam and the falling stars of Kokabiel; the burning
daggers and the bed of blades of Azazel; the black eagle, the dark star and the abyss of Armilus. The sword, the blade and the axe head are cut from their own pose sheets
(art/<id>/v3/gallsword.webp, blade.webp, axehead.webp), the eagle, the star and its rocks
from the front photo of Armilus (eagle.webp, void.webp, rocks.webp). Queen Makeda's black lion, the sun of her staff
and the great stele of Aksum are here too (lion.webp and stele.webp from her front photo). Used through holyfx.render, like the magic of the archangels."""
import os
import cv2, numpy as np
from PIL import Image
from hexfx import _ramp, _tinted, _noise, _grid, _over, _done, _poly
N = 8
GALL = np.float32([[16, 0, 6], [84, 0, 20], [168, 8, 30], [236, 30, 46], [255, 108, 104], [255, 200, 188], [255, 250, 246]])
STAR = np.float32([[8, 4, 34], [38, 24, 108], [92, 74, 204], [146, 156, 252], [196, 216, 255], [234, 243, 255], [255, 255, 255]])
BIND = np.float32([[10, 6, 24], [44, 26, 86], [98, 66, 168], [158, 126, 230], [204, 188, 255], [236, 230, 255], [255, 255, 255]])
FORGE = np.float32([[40, 6, 0], [150, 30, 2], [232, 84, 10], [255, 150, 34], [255, 210, 96], [255, 242, 184], [255, 255, 248]])
CROWN = np.float32([[18, 2, 14], [74, 6, 46], [160, 16, 74], [232, 44, 92], [255, 118, 138], [255, 208, 214], [255, 250, 252]])
SHEBA = np.float32([[34, 14, 0], [120, 62, 8], [206, 128, 24], [255, 194, 66], [255, 226, 140], [255, 246, 210], [255, 255, 250]])
FRAMES = dict(gallsword=18, chains=20, bladebed=20, abyss=24, stele=22)
TICKS = dict(gallsword=3, chains=3, bladebed=3, abyss=3, stele=3)
BOX = dict(starbeam=(-10, -18, 262, 18))
_r = lambda ramp, tint: _tinted(tint) if tint else ramp
_S = lambda z: np.clip(z, 0, 1) ** 2 * (3 - 2 * np.clip(z, 0, 1))
_art = {}

def _load(who, name):
    k = (who, name)
    if k not in _art:
        a = np.asarray(Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "art", who, "v3", name + ".webp")).convert("RGBA")).astype(np.float32); a[..., :3] *= a[..., 3:] / 255; _art[k] = a
    return _art[k]

def _put(im, H, W, x0, y0, res, at, k, ang=0., pivot=(0., 0.), flip=False):
    """The drawing `im` laid on the canvas: its pixel `pivot` at the point `at`, k units per pixel, turned by ang (radians)."""
    c, s = np.cos(ang) * k * res, np.sin(ang) * k * res; f = -1 if flip else 1
    M = np.float32([[c * f, -s, 0], [s * f, c, 0]]); M[:, 2] = [(at[0] - x0) * res, (at[1] - y0) * res] - M[:, :2] @ np.float32(pivot)
    src = im
    while abs(k * res) < .5: src = cv2.resize(src, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA); M[:, :2] *= 2; k *= 2
    return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT).clip(0, 255)

def _lay(out, im, k=1.0):
    im = im * (k[..., None] if isinstance(k, np.ndarray) else k); out[:] = im + out * (1 - im[..., 3:] / 255)

def _edge(x, y, x0, x1, y0, y1, w): return np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / w, 0, 1)
def _soft(x, y, x0, x1, y0, y1, k=.62, low=.0):
    """1 in the middle, 0 well before the edge of the picture, round: for wide light and smoke, which would otherwise end in a straight line on the screen."""
    cy, ry = (y0 + y1) / 2 + low, (y1 - y0) / 2 + abs(low) * .6; return _S((1 - np.hypot((x - (x0 + x1) / 2) / ((x1 - x0) / 2), (y - cy) / ry)) / k)
def _blur(m, s): return cv2.GaussianBlur(m, (0, 0), s)

def _cracks(H, W, x0, y0, res, cx, cy, count, length, squash, seed, grown):
    """Cracks running out over the floor from (cx, cy): jagged, forking, thinner as they go."""
    m = np.zeros((H, W), np.uint8); rng = np.random.default_rng(seed); P = lambda p: (int((cx + p[0] - x0) * res * 16), int((cy + p[1] * squash - y0) * res * 16))
    def run(p, a, L, w, deep):
        n = max(2, int(L / 7)); go = L * grown
        for i in range(n):
            if i * 7 > go: break
            a2 = a + rng.normal(0, .42); q = p + np.float32([np.cos(a2), np.sin(a2)]) * 7; cv2.line(m, P(p), P(q), 255, max(1, int(round(w * res * (1 - i / n * .8)))), cv2.LINE_AA, 4); p = q
            if deep and rng.random() < .30: run(p, a + rng.choice([-1, 1]) * rng.uniform(.5, .9), L * (1 - i / n) * .5, w * .6, deep - 1)
    for c in range(count): run(np.float32([0, 0]), c * 2 * np.pi / count + rng.uniform(-.2, .2), length * rng.uniform(.6, 1), 1.5, 2)
    return m.astype(np.float32) / 255

# ── Samael ───────────────────────────────────────────────────────────────────
_steel = []
def viper(f, tint=None):
    """The old serpent leaves his shoulders and hunts along the ground: the painted snake of the Moses sheet in black steel, red in the eye."""
    if not _steel:      # the same drawing, new skin: brown scales become dark steel, the belly keeps a little of its warmth
        s = _load("moses", "serpent").copy(); al = np.maximum(s[..., 3:], 1) / 255; c = s[..., :3] / al; v = (c @ np.float32([.30, .52, .18]) / 255).clip(0, 1); v = np.clip((v - .10) * 1.28, 0, 1) ** 1.15; warm = np.clip((c[..., 0] - c[..., 2] - 60) / 90, 0, 1) * np.clip((v - .55) / .3, 0, 1)
        k = v[..., None]; col = np.where(k < .5, np.float32([10, 9, 14]) * (1 - 2 * k) + np.float32([74, 74, 90]) * 2 * k, np.float32([74, 74, 90]) * (2 - 2 * k) + np.float32([214, 218, 234]) * (2 * k - 1)); col = col * (1 - .3 * warm[..., None]) + np.float32([150, 60, 58]) * .3 * warm[..., None]; maw = np.clip((c[..., 0] - c[..., 1] - 34) / 30, 0, 1)[..., None]; col = col * (1 - maw) + (c * np.float32([1.0, .30, .34])).clip(0, 255) * maw; s[..., :3] = col * al * (s[..., 3:] > 0); _steel.append(s)
    s = _steel[0]; h, w = s.shape[:2]; res = 4.5; x0, x1, y0, y1 = -38, 38, -22, 45; floor = 41; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(GALL, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 3); q = f / N * 2 * np.pi; k = h / 56.; up = np.clip((floor - y) / 56, 0, 1.2)
    dx = 4.0 * np.sin(q) * up ** 1.6 + 1.3 * np.sin(q * 2 + up * 5) * (1 - up).clip(0, 1); dy = 1.0 * np.cos(q) * up; mist = np.roll(_noise(H, W, 10 * res, 401), -int(round(W * f / N)), 1); _over(out, r[1], np.exp(-((y - floor + 4) / 7) ** 2) * np.clip((x + 37) / 14, 0, 1) * np.clip((26 - x) / 30, 0, 1) * np.clip(.62 + .45 * mist, 0, 1) * .8 * edge)
    im = cv2.remap(s, ((x - dx) * k + w * .47).astype(np.float32), ((y - dy - floor) * k + h - 7).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0).clip(0, 255); al = im[..., 3] / 255
    _over(out, r[2], np.clip(_blur(al, 2.4 * res) * 1.6, 0, 1) * .62 * edge); _over(out, r[3], np.clip(_blur(al, .9 * res) * 1.7, 0, 1) * .55 * edge); _lay(out, im, edge); u = (h - 27) / k / 56; ex, ey = (175 - w * .47) / k + 4.0 * np.sin(q) * u ** 1.6 + 1.3 * np.sin(q * 2 + u * 5) * max(1 - u, 0), (27 - h) / k + floor + 1.0 * np.cos(q) * u; e = np.hypot(x - ex, y - ey); _over(out, r[3], np.exp(-(e / 3.2) ** 2) * .85 * edge); _over(out, r[5], np.exp(-(e / 1.05) ** 2) * edge); return _done(out, x0, y0, res)

def gall(f, tint=None):
    """A drop of gall flung from the edge of his sword: a sickle of crimson light, venom tearing off behind it."""
    res = 3.6; x0, x1, y0, y1 = -52, 30, -38, 38; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(GALL, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 7); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1)
    fine, big = roll(_noise(H, W, 7 * res, 411, .4), 2), roll(_noise(H, W, 18 * res, 412, .5), 1); ro, ri = np.hypot(x + 16, y), np.hypot(x + 27, y * .93); a = np.arctan2(y, x + 16); tip = np.clip(1.08 - np.abs(a) / 1.22, 0, 1); blade = np.clip((37 + fine * .5 - ro) * 1.0, 0, 1) * np.clip((ri - 37.5 + fine * .8) * .55, 0, 1) * (x > -22) * np.clip(tip * 5, 0, 1)
    wake = np.clip((36 - ro) / 9, 0, 1) * np.clip(1.05 - (-x - 2) / 46, 0, 1) * np.clip(.38 + .55 * fine + .32 * big, 0, 1) * np.clip(tip * 2.2, 0, 1) * np.clip((x + 52) / 26, 0, 1) * np.clip(1.15 - np.abs(y) / 32, 0, 1)
    _over(out, r[2], np.exp(-(((x - 4) / 24) ** 2 + (y / 26) ** 2)) * .5 * edge); _over(out, r[1], wake * .75 * edge); _over(out, r[3], np.clip(wake * 1.6 - .8, 0, 1) * .8 * edge); g = _blur(blade.astype(np.float32), 2.2 * res); _over(out, r[3], np.clip(g * 1.7, 0, .85) * edge)
    rim = np.exp(-((ro - 35.6) / 1.7) ** 2) * np.clip(tip * 3, 0, 1); _over(out, _ramp(np.clip(.34 + .5 * rim + .16 * fine, 0, 1), r), blade * edge); _over(out, r[6], rim ** 2 * blade * (.8 + .2 * np.sin(q)) * edge)
    rng = np.random.default_rng(413)
    for k in range(9):
        p = (rng.uniform(0, 1) + f / N) % 1; cx, cy = 12 - 60 * p, rng.uniform(-20, 20) * (1 - .3 * p) + 5 * p * p; z = rng.uniform(1.1, 2.3) * (1 - p * .7); e = np.hypot((x - cx) / 1.7, y - cy) / z; _over(out, r[2], np.exp(-(e / 1.7) ** 2) * .7 * (1 - p) * edge); _over(out, r[4], np.clip((1 - e) * 3, 0, 1) * (1 - p) * edge)
    return _done(out, x0, y0, res)

def gallsword(f, tint=None):
    """The angel of death holds a sword with one drop of gall at its point. It comes down out of the sky and splits the ground."""
    n = FRAMES["gallsword"]; res = 2.4; x0, x1, y0, y1 = -96, 96, -236, 20; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(GALL, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0 - 99, y1, 8); im = _load("samael", "gallsword"); h, w = im.shape[:2]; k = 168. / h; hit = 4.; fade = 1 - _S((f - n + 6.) / 5.5); j = f - hit
    tip = 9. if j >= 0 else 9 + j * 62.; rad = np.hypot(x, y * 2.6); n1 = _noise(H, W, 12 * res, 421); n2 = np.roll(_noise(H, W, 20 * res, 422, .8), -int(f * 5 * res), 0)
    if j < 0: _over(out, r[2], np.exp(-(x / 15) ** 2) * np.clip((tip - 20 - y) / 60, 0, 1) * .6 * edge); _over(out, r[5], np.exp(-(x / 3.2) ** 2) * np.clip((tip - 90 - y) / 60, 0, 1) * .75 * edge)
    else:
        p = j / (n - hit); burst = np.exp(-(j / 1.6) ** 2); pool = np.clip(1.05 - rad / (34 + 58 * _S(p * 1.7)), 0, 1); _over(out, r[1], pool * np.clip(.8 + .3 * n1, 0, 1) * .85 * fade * edge)
        crack = _cracks(H, W, x0, y0, res, 0, 8, 9, 84, .34, 423, _S((j + .6) / 2.6))
        _over(out, r[3], np.clip(_blur(crack, 2.2 * res) * 1.8, 0, .9) * fade * edge); _over(out, r[5], crack * fade * edge)
        for q, s in ((1.0, 1.), (.62, .7)): R = 18 + 74 * _S(j / 6) * q; _over(out, r[4], np.exp(-((rad - R) / 4.2) ** 2) * np.clip(1 - j / 7, 0, 1) * s * edge)
        col = np.exp(-(x / (15 + 13 * n2 * .3 + 9 * burst)) ** 2) * np.clip((-y + 6) / 26, 0, 1) * np.clip((y + 214) / 120, 0, 1); _over(out, r[2], col * np.clip(.5 + .35 * n2, 0, 1) * (.55 + .45 * burst) * fade * edge); _over(out, r[4], np.exp(-(x / 12) ** 2) * np.clip((y + 230) / 60, 0, 1) * burst * .9 * edge)
    ground = np.clip((5.5 - y) * 1.2, 0, 1) if j >= 0 else np.ones((H, W), np.float32); shake = (1.6 * np.exp(-j / 2.2) * np.sin(j * 2.6) if j > 0 else 0.); s = _put(im, H, W, x0, y0, res, (shake, tip), k, np.radians(shake * .8), (w / 2., h - 1.)); al = s[..., 3] / 255
    top = tip - 168 + 4; grip = lambda P: _poly((H, W), P, x0, y0, res)
    if top > y0 - 40:       # his fist hides the grip on the sheet, so grip and pommel are drawn here
        for P, lo, hi in (([(-3.4, top - 27), (3.4, top - 27), (2.7, top + 2), (-2.7, top + 2)], (40, 14, 18), (158, 66, 60)), ([(0, top - 41), (6.5, top - 33), (3.6, top - 25), (-3.6, top - 25), (-6.5, top - 33)], (66, 48, 24), (234, 196, 122))): m = grip(P); _over(out, (14, 8, 8), np.clip(_blur(m, .8 * res * .5) * 2.4, 0, 1) * fade * edge); c = np.clip(.62 - x * .13 + .12 * np.sin(y * 1.9), 0, 1)[..., None]; _over(out, np.float32(lo) * (1 - c) + np.float32(hi) * c, m * fade * edge)
    _over(out, r[3], np.clip(_blur(al, 4.2 * res) * 1.25, 0, .7) * ground * fade * edge); s[..., :3] = np.minimum(255 * al[..., None], s[..., :3] * 1.12 + r[3] * al[..., None] * (.16 + .30 * np.exp(-(max(j, 0) / 2.4)))); _lay(out, s, ground * fade * edge)
    if j >= 0:
        _over(out, r[6], np.exp(-((x / 30) ** 2 + ((y - 1) / 15) ** 2)) * np.exp(-(j / 1.3) ** 2) * edge); rng = np.random.default_rng(424)
        for q in range(34): th = rng.uniform(-2.9, -.24); v = rng.uniform(9, 25); px_, py_ = np.cos(th) * v * j * .8, np.sin(th) * v * j * .75 + 1.15 * j * j; z = rng.uniform(1., 2.8) * max(0, 1 - j / 10); _over(out, r[4 if q % 3 else 3], np.clip((z - np.hypot((x - px_) / 1.2, y - py_)) * 1.2, 0, 1) * (py_ < 8) * edge) if z > .2 else None
    return _done(out, x0, y0, res)

# ── Shemyaza ─────────────────────────────────────────────────────────────────
def axewheel(f, tint=None):
    """The wheel and the axe of his halberd, broken loose and spinning."""
    res = 4.0; R0 = 40; x, y, H, W = _grid(-R0, R0, -R0, R0, res); r = _r(BIND, tint); out = np.zeros((H, W, 4), np.float32); edge = np.clip((R0 - np.hypot(x, y)) / 4, 0, 1); im = _load("shemyaza", "axehead"); piv = _hub(im); k = 1 / 3.85; a = f / N * 2 * np.pi; rad, th = np.hypot(x, y), np.arctan2(y, x)
    _over(out, r[1], np.exp(-(rad / 27) ** 2) * .62 * edge); smear = np.zeros((H, W, 4), np.float32); m = 9
    for i in range(m): smear += _put(im, H, W, -R0, -R0, res, (0, 0), k, a - .085 * (i + 1), piv) * (1 - i / m)
    smear /= m * .62; al = np.clip(smear[..., 3], 0, 255) / 255; _over(out, r[3], np.clip(_blur(al, 1.6 * res) * .8, 0, .5) * edge); _over(out, np.where(smear[..., 3:] > 1, smear[..., :3] * 255 / np.maximum(smear[..., 3:], 1), 0).clip(0, 255) * .8 + r[4] * .2, al * .62 * edge)
    for q in range(3): p = ((th - a) / (2 * np.pi) + q / 3) % 1; _over(out, r[5], np.exp(-((rad - 27 - 1.5 * q) / .9) ** 2) * np.clip((p - .55) / .42, 0, 1) ** 2 * np.clip((1 - p) / .03, 0, 1) * .75 * edge)
    _lay(out, _put(im, H, W, -R0, -R0, res, (0, 0), k, a, piv), edge); _over(out, r[5], np.exp(-(rad / 4.4) ** 2) * .8 * edge); return _done(out, -R0, -R0, res)

_hubs = {}
def _hub(im):
    """The middle of the wheel: the brightest round boss of the axe head."""
    if "h" not in _hubs: v = _blur(im[..., :3].min(2) * (im[..., 3] > 250), 5.); h, w = v.shape; v[:, int(w * .8):] = 0; yy, xx = np.mgrid[:h, :w]; v = v * np.exp(-(((xx - w * .53) / (w * .12)) ** 2 + ((yy - h * .42) / (h * .14)) ** 2)); i = int(v.argmax()); _hubs["h"] = (float(i % w), float(i // w))
    return _hubs["h"]

def _links(pts, H, W, x0, y0, res, size=1.0, until=1.0, phase=0):
    """Links of a chain along a line of points: every other one is seen edge-on. Returns a premultiplied picture."""
    p = np.float32(pts); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; step = 6.6 * size; n = int(d[-1] / step * until); lay = np.zeros((H, W, 4), np.uint8); F = 16; at = lambda s: (np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1]))
    for turn in (1, 0):
        for i in range(n):
            if (i + phase) % 2 != turn: continue
            s = (i + .5) * step; cx, cy = at(s); bx, by = at(s - step * .4); ex, ey = at(s + step * .4); a = np.degrees(np.arctan2(ey - by, ex - bx)); c = (int((cx - x0) * res * F), int((cy - y0) * res * F)); q = lambda u: max(1, int(round(u * res * size)))
            if turn: e = (int(4.9 * size * res * F), int(2.7 * size * res * F)); [cv2.ellipse(lay, (c[0] + int(o * res * F), c[1] + int(o * res * F)), e, a, 0, 360, col, q(t), cv2.LINE_AA, 4) for col, t, o in (((14, 11, 14, 255), 3.1, 0), ((104, 98, 104, 255), 1.75, 0), ((206, 202, 212, 255), .55, -.42 * size))]
            else: u = np.float32([np.cos(np.radians(a)), np.sin(np.radians(a))]) * 3.9 * size * res * F; [cv2.line(lay, tuple(int(v) for v in np.float32(c) - u + o * res * F), tuple(int(v) for v in np.float32(c) + u + o * res * F), col, q(t), cv2.LINE_AA, 4) for col, t, o in (((14, 11, 14, 255), 3.9, 0), ((92, 86, 94, 255), 2.4, 0), ((190, 186, 198, 255), .7, -.5 * size))]
    lay = lay.astype(np.float32); lay[..., :3] = np.minimum(lay[..., :3], lay[..., 3:]); return lay

def chains(f, tint=None):
    """Bound beneath the hills: chains break out of the ground on every side, wind round the opponent, draw tight, and burst."""
    n = FRAMES["chains"]; res = 2.5; x0, x1, y0, y1 = -124, 124, -176, 18; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(BIND, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1 + 8, 9); rng = np.random.default_rng(431); snap = 13.; j = f - snap; tight = _S((f - 6.) / 3.); fade = 1 - _S((f - n + 4.) / 3.6); glow = np.zeros((H, W), np.float32)
    C = [(-112, 34, 1, .0), (112, 52, -1, .6), (-84, 82, 1, 1.0), (88, 98, -1, .4), (-54, 62, -1, 1.5), (58, 26, 1, 1.2), (-100, 116, 1, 1.8), (104, 78, -1, 2.0)]; n1 = _noise(H, W, 11 * res, 432)
    for i, (gx, hgt, turn, wait) in enumerate(C):
        g = np.clip((f + 1 - wait) / 5.2, 0, 1); q = np.linspace(0, 1, 90); side = np.sign(gx); a = np.clip(q / .55, 0, 1); b = np.clip((q - .55) / .45, 0, 1); slack = (1 - tight) * (26 + 5 * np.sin(f * 1.3 + i)); tx, ty = side * (17 - 3 * tight), -hgt
        px = gx + (tx - gx) * a; py = 7 + (ty - 7) * a ** (1.25 - .25 * tight) + np.sin(a * np.pi) * slack * .55; px = np.where(q > .55, side * np.cos(b * np.pi * 1.9) * (17 - 3 * tight), px); py = np.where(q > .55, ty + np.sin(b * np.pi * 1.9) * 5.5 * turn + b * 9 * turn, py)
        if tight > .9 and j < 0: py = py + np.sin(q * 40 + f * 2.7) * .9
        hole = np.exp(-(((x - gx) / 15) ** 2 + ((y - 7) / 5.5) ** 2)) * np.clip((f + 1.5 - wait) / 2, 0, 1); _over(out, r[2], hole * .8 * fade * edge); _over(out, (24, 18, 26), np.clip(hole * 3 - 1.7, 0, 1) * fade * edge); up = np.clip(f - wait, 0, 9); _over(out, (136, 122, 128), np.exp(-(((x - gx) / (9 + 3 * up)) ** 2 + ((y + 1 + 2.2 * up) / (5 + 2.4 * up)) ** 2)) * np.clip(1 - up / 7, 0, 1) * np.clip(.7 + .4 * n1, 0, 1) * .7 * edge)
        if g <= 0: continue
        if j < 0:
            lay = _links(np.stack([px, py], 1), H, W, x0, y0, res, .98 + .12 * (i % 3), g, i); al = lay[..., 3] / 255; glow = np.maximum(glow, al); hot = _S((f - 8.) / 5.); lay[..., :3] = np.minimum(lay[..., 3:], lay[..., :3] + r[3] * al[..., None] * .55 * hot); _over(out, r[2], np.clip(_blur(al, 2.4 * res) * (.7 + .9 * hot), 0, .8) * np.clip((9 - y) / 4, 0, 1) * edge); _lay(out, lay, np.clip((9 - y) / 2, 0, 1) * edge)
        else:
            for m in range(9):
                s = int(rng.uniform(0, 89)); vx, vy = rng.normal(0, 7) + np.sign(px[s]) * rng.uniform(1, 9), rng.uniform(-15, 1); cx, cy = px[s] + vx * j, min(5, py[s] + vy * j + 1.5 * j * j); th = rng.uniform(0, 6) + j * rng.uniform(-1, 1); u = np.float32([np.cos(th), np.sin(th)]) * 5.4; _lay(out, _links([np.float32([cx, cy]) - u, np.float32([cx, cy]) + u], H, W, x0, y0, res, 1.0, 1.0, m), fade * edge)
    if 9 <= f < snap: _over(out, r[4], np.exp(-((x / 26) ** 2 + ((y + 62) / 58) ** 2)) * _S((f - 9.) / 4.) * .55 * edge)
    if j >= 0:
        rad = np.hypot(x, (y + 60)); _over(out, r[6], np.exp(-(rad / (44 + 7 * j)) ** 2) * np.exp(-(j / 1.5) ** 2) * edge); R = 20 + 86 * _S(j / 5.5); _over(out, r[4], np.exp(-((rad - R) / 5.) ** 2) * np.clip(1 - j / 5.5, 0, 1) * edge); _over(out, r[3], np.exp(-((np.hypot(x, (y - 5) * 3.2) - R) / 5.) ** 2) * np.clip(1 - j / 5.5, 0, 1) * .8 * edge)
    return _done(out, x0, y0, res)

# ── Kokabiel ─────────────────────────────────────────────────────────────────
def _twinkle(x, y, cx, cy, s, spin=0.):
    """A star with four long rays and four short ones."""
    u, v = (x - cx) * np.cos(spin) + (y - cy) * np.sin(spin), -(x - cx) * np.sin(spin) + (y - cy) * np.cos(spin); ray = lambda a, b, L, w: np.exp(-(b / (w * np.clip(1 - np.abs(a) / L, .02, 1))) ** 2) * np.clip(1 - np.abs(a) / L, 0, 1)
    d1, d2 = (u + v) * .7071, (u - v) * .7071; return np.clip(np.maximum(np.maximum(ray(u, v, s, s * .10), ray(v, u, s, s * .10)), .8 * np.maximum(ray(d1, d2, s * .52, s * .08), ray(d2, d1, s * .52, s * .08))) + np.exp(-(np.hypot(u, v) / (s * .17)) ** 2), 0, 1)

def star(f, tint=None):
    """One of the stars he named: rings of gold turn round it, and it draws the night behind it."""
    res = 3.8; x0, x1, y0, y1 = -62, 34, -31, 31; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(STAR, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 6); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1); fine, big = roll(_noise(H, W, 9 * res, 441, .5), 2), roll(_noise(H, W, 22 * res, 442, .5), 1)
    t = np.clip((4 - x) / 62, 0, 1); w = 15 * (1 - t) ** .55 + .5; tail = np.clip(1.1 - np.abs(y + big * 3 * t) / w, 0, 1) * (x < 8) * (1 - t) ** .6; _over(out, r[1], np.clip(tail * (1.0 + .35 * big), 0, .85) * edge); _over(out, (150, 60, 190) if not tint else r[2], np.clip(tail * (.35 + .6 * fine), 0, .6) * edge); _over(out, r[3], np.clip(tail * 1.3 - .72 + .22 * fine, 0, 1) * .75 * edge); _over(out, r[2], np.exp(-(np.hypot(x - 4, y) / 21) ** 2) * .55 * edge)
    rng = np.random.default_rng(443)
    for k in range(11): p = (rng.uniform(0, 1) + f / N) % 1; cy = rng.uniform(-11, 11) * (1 - .4 * p); _over(out, r[6], _twinkle(x, y, 2 - 58 * p, cy, rng.uniform(2.4, 5.) * (1 - .5 * p)) * (1 - p) ** .7 * edge)
    for k, (tilt, rr) in enumerate(((.5, 17.5), (-.7, 15.5))):
        a = tilt + np.sin(q + k * 2) * .10; u, v = (x - 4) * np.cos(a) + y * np.sin(a), -(x - 4) * np.sin(a) + y * np.cos(a); sq = .34 + .12 * np.sin(q + k * 1.7); e = np.hypot(u, v / sq); ln = np.exp(-(((e - rr) * np.where(np.abs(v) > .5 * rr * sq, sq, 1)) / 1.05) ** 2); _over(out, (70, 46, 20), np.clip(ln * 1.6, 0, 1) * .85 * edge); _over(out, (244, 208, 128), np.clip(ln * 1.7 - .7, 0, 1) * edge)
        bx, by = 4 + np.cos(a) * rr * np.cos(q + k * 3) - np.sin(a) * rr * sq * np.sin(q + k * 3), np.sin(a) * rr * np.cos(q + k * 3) + np.cos(a) * rr * sq * np.sin(q + k * 3); _over(out, r[5], np.exp(-(np.hypot(x - bx, y - by) / 1.7) ** 2) * edge)
    s = _twinkle(x, y, 4, 0, 27 + 2.5 * np.sin(q * 2), .06 * np.sin(q)); _over(out, r[4], np.clip(_blur(s, 1.6 * res) * 1.9, 0, .85) * edge); _over(out, r[6], s * edge); _over(out, r[6], np.clip((6.0 - np.hypot(x - 4, y)) / 2.4, 0, 1) * edge); return _done(out, x0, y0, res)

def starbeam(f, tint=None):
    """The light of the first star: a white line with the whole night sky wrapped round it."""
    res = 2.6; x0, x1, y0, y1 = -20, 284, -36, 36; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(STAR, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 9); roll = lambda a, s: np.roll(a, int(round(W * f * s / N)), 1); fine, big = roll(_noise(H, W, 12 * res, 451, .4), 2), roll(_noise(H, W, 34 * res, 452, .5), 1); q = f / N * 2 * np.pi
    end = np.clip((272 + big * 9 - x) / 40, 0, 1) * np.clip((x + 10) / 12, 0, 1); w = 12.5 * np.clip((x + 9) / 26, .01, 1) ** .5; night = np.clip(1.25 - np.abs(y + big * 1.6) / (w * 1.35), 0, 1); _over(out, r[1], np.clip(night * 1.2, 0, .9) * end * edge); _over(out, (146, 58, 196) if not tint else r[2], np.clip(night * (.3 + .55 * fine), 0, .7) * end * edge); _over(out, r[3], np.clip(1.1 - np.abs(y) / (w * .72), 0, 1) * np.clip(.7 + .3 * fine, 0, 1) * .85 * end * edge)
    core = np.exp(-(y / (3.6 + .5 * np.sin(x * .12 - q * 2))) ** 2); _over(out, r[5], np.clip(_blur(core.astype(np.float32), 1.6 * res) * 1.1, 0, .9) * end * edge); _over(out, r[6], core * end * edge)
    for s in (1, -1): h = np.sin(x * .085 - q * s) * w * .92; _over(out, r[4], np.exp(-((y - h * s) / 1.0) ** 2) * .8 * end * edge)
    rng = np.random.default_rng(453)
    for k in range(17): p = (rng.uniform(0, 1) + f / N * rng.choice([1, 1, 2])) % 1; _over(out, r[6], _twinkle(x, y, 10 + 256 * p, rng.uniform(-15, 15), rng.uniform(5, 11)) * np.clip(p * 8, 0, 1) * np.clip((1 - p) * 6, 0, 1) * edge)
    s = _twinkle(x, y, 1, 0, 26 + 3 * np.sin(q * 2)); _over(out, r[4], np.exp(-(np.hypot(x, y) / 15) ** 2) * .9 * edge); _over(out, r[6], s * edge); return _done(out, x0, y0, res)

def meteor(f, tint=None):
    """A star falls: the burning point below, the torn sky above it."""
    res = 3.4; x0, x1, y0, y1 = -24, 24, -118, 30; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(STAR, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(H * f * s / N)), 0); fine = roll(_noise(W, H, 8 * res, 461, .4).T, 2); big = roll(_noise(W, H, 20 * res, 462, .5).T, 1)
    t = np.clip((6 - y) / 118, 0, 1); w = 12.5 * (1 - t) ** .8 + .4; d = np.abs(x + big * 2.4 * t) / w; tail = np.clip(1.15 - d, 0, 1) * (1 - t) ** .5 * (y < 10); _over(out, r[1], np.clip(tail * 1.3, 0, .9) * edge); _over(out, (168, 70, 210) if not tint else r[2], np.clip(tail * (.35 + .6 * fine), 0, .8) * edge); _over(out, r[4], np.clip(1.05 - d * 2.1, 0, 1) * (1 - t) ** .8 * np.clip(.75 + .3 * fine, 0, 1) * (y < 8) * edge); _over(out, r[6], np.exp(-(x / (2.6 * (1 - t) + .3)) ** 2) * (1 - t) * (y < 6) * edge)
    _over(out, r[2], np.exp(-(np.hypot(x, y - 5) / 15) ** 2) * .75 * edge); s = _twinkle(x, y, 0, 6, 19 + 2 * np.sin(q * 2)); _over(out, r[4], np.clip(_blur(s, 1.4 * res) * 1.7, 0, .9) * edge); _over(out, r[6], np.maximum(s, np.clip((7 - np.hypot(x, y - 5)) / 2.6, 0, 1)) * edge); rng = np.random.default_rng(463)
    for k in range(9): p = (rng.uniform(0, 1) + f / N) % 1; _over(out, r[6], _twinkle(x, y, rng.uniform(-12, 12) * (1 - .5 * p), 6 - 108 * p, rng.uniform(3, 6)) * (1 - p) * edge)
    return _done(out, x0, y0, res)

# ── Azazel ───────────────────────────────────────────────────────────────────
def _hot(im, r, k, at=.0):
    """Steel straight out of the fire: dark metal takes the colour of the embers, bright edges go white."""
    al = im[..., 3:] / 255; v = (im[..., :3].max(2, keepdims=True) / np.maximum(im[..., 3:], 1)).clip(0, 1); c = _ramp(np.clip(.26 + .62 * v[..., 0] + at, 0, 1), r) * al; o = im.copy(); o[..., :3] = im[..., :3] * (1 - k) + c * k; return o

def dagger(f, tint=None):
    """One of the burning daggers that hang over his hand: a blade still white from the forge, flames blown back along it."""
    res = 4.4; x0, x1, y0, y1 = -46, 30, -17, 17; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(FORGE, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1); fine, big = roll(_noise(H, W, 6.5 * res, 471, .5), 2), roll(_noise(H, W, 15 * res, 472, .5), 1)
    t = np.clip((16 - x) / 60, 0, 1); w = 3.2 + 7.5 * np.clip(np.sin(np.pi * np.clip(t * 1.15, 0, 1)), 0, 1) ** .8; d = np.abs(y + big * 3.2 * t + fine * 1.1 * t) / w; fl = np.clip((1.12 - d) / .55 + .5 * fine * (.3 + t) - 1.05 * t ** 1.4, 0, 1.2) * np.clip((24 - x) / 9, 0, 1); _over(out, r[2], np.exp(-(((x + 4) / 22) ** 2 + (y / 8.5) ** 2)) * .5 * edge); _over(out, _ramp(np.clip(fl * .85 - .10 * t, .08, .86), r), np.clip(fl * 1.5, 0, 1) * .9 * edge)
    a = np.radians(1.5) * np.sin(q); c, s = np.cos(a), np.sin(a); P = lambda pts: _poly((H, W), [(u * c - v * s, u * s + v * c) for u, v in pts], x0, y0, res); gr = P([(-21, -1.5), (-11, -1.7), (-11, 1.7), (-21, 1.5)]); pm = P([(-26, 0), (-23, -2.7), (-20, 0), (-23, 2.7)]); _over(out, (22, 10, 6), np.clip(_blur(np.maximum(gr, pm), .45 * res) * 2.2, 0, 1) * edge); g = np.clip(.55 - y * .24 + .22 * np.sin(x * 2.6), 0, 1)[..., None]; _over(out, np.float32([62, 24, 14]) * (1 - g) + np.float32([190, 104, 60]) * g, gr * edge); _over(out, np.float32([110, 72, 26]) * (1 - g) + np.float32([255, 220, 140]) * g, pm * edge)
    im = _load("azazel", "blade"); h, w_ = im.shape[:2]; b = _put(im, H, W, x0, y0, res, (-11.5, 0), 38. / h, np.pi / 2 + a, (w_ * .5, h * .955)); al = b[..., 3] / 255; _over(out, r[3], np.clip(_blur(al, 1.3 * res) * 1.6, 0, .8) * edge); _lay(out, _hot(b, r, .62, .10 + .05 * np.sin(q)), edge); _over(out, r[6], np.exp(-(np.hypot((x - 24) / 1.6, y) / 3.2) ** 2) * .55 * edge); rng = np.random.default_rng(473)
    for k in range(8): p = (rng.uniform(0, 1) + f / N) % 1; cx, cy = 6 - 50 * p, rng.uniform(-5, 5) * (1 + 1.4 * p) - 4 * p; _over(out, r[5], np.clip((1.25 * (1 - p) + .15 - np.hypot(x - cx, y - cy)) * 2.4, 0, 1) * edge)
    return _done(out, x0, y0, res)

def bladebed(f, tint=None):
    """Buried in Dudael, under sharp stones: the ground opens and every blade he ever forged comes up through it."""
    n = FRAMES["bladebed"]; res = 2.4; x0, x1, y0, y1 = -116, 116, -178, 18; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(FORGE, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1 + 8, 8); fade = 1 - _S((f - n + 5.) / 4.6); im = _load("azazel", "blade"); h, w_ = im.shape[:2]; rng = np.random.default_rng(481); n1 = np.roll(_noise(H, W, 13 * res, 482, .8), -int(f * 4 * res), 0); g = np.hypot(x, (y - 4) * 4.2); op = _S((f + 1.) / 4.)
    _over(out, r[1], np.clip(1.1 - g / (40 + 66 * op), 0, 1) * .85 * fade * edge)
    cr = _cracks(H, W, x0, y0, res, 0, 7, 12, 104, .16, 483, op)
    _over(out, r[3], np.clip(_blur(cr, 2.2 * res) * 1.9, 0, .95) * fade * edge); _over(out, r[5], cr * fade * edge); _over(out, r[2], np.exp(-((y + 10) / 44) ** 2) * np.clip(1.1 - np.abs(x) / 104, 0, 1) * np.clip(.35 + .4 * n1, 0, 1) * op * .8 * fade * edge)
    B = [(-3, 1.95, 1.4, -2), (-26, 1.62, .4, -9), (24, 1.72, .8, 8), (-50, 1.34, 1.8, -15), (47, 1.42, 2.2, 14), (-72, 1.02, 3.0, -21), (70, 1.10, 2.6, 20), (-14, 1.36, 2.9, 4), (13, 1.28, 3.3, -5), (-90, .74, 3.9, -26), (88, .78, 4.2, 26), (36, 1.0, 4.0, 3), (-38, 1.02, 3.6, -3)]
    for bx, k, wait, tilt in sorted(B, key=lambda q: -q[1]):
        u = f + 1 - wait
        if u <= 0: continue
        up = 1 - np.exp(-u * 1.5) * np.cos(u * 2.0) if u < 6 else 1.; L = h / 4.4 * k; gone = _S((f - n + 6.5 - wait * .3) / 4.); b = _put(im, H, W, x0, y0, res, (bx, 6 + L * (1.0 - .92 * up)), k / 4.4, np.radians(tilt), (w_ * .5, h * 1.)); mask = np.clip((7.5 - .02 * abs(bx) - y) * .9, 0, 1) * (1 - gone); al = b[..., 3] / 255; hot = np.clip(1.05 - (u - 1) / 9, .22, 1) * np.clip(1.15 + (y + 8) / 130, .35, 1); q = hot[..., None]
        _over(out, r[2], np.clip(_blur(al, 3.2 * res) * 1.1, 0, .6) * hot * mask * edge); _lay(out, _hot(b, r, q * .85), mask * edge); _over(out, r[4], np.exp(-(((x - bx) / 9) ** 2 + ((y - 4) / 4.5) ** 2)) * np.exp(-u / 4) * mask * edge)
        for m in range(4): vx, vy, z = rng.normal(0, 3.4), -rng.uniform(6, 17), rng.uniform(.7, 1.9); px_, py_ = bx + vx * u, 2 + vy * u * .8 + .75 * u * u; _over(out, r[5 if m % 2 else 4], np.clip((z * max(0, 1 - u / 9) + .1 - np.hypot(x - px_, y - py_)) * 1.6, 0, 1) * (py_ < 8) * (u < 9) * edge)
    return _done(out, x0, y0, res)

# ── Armilus ──────────────────────────────────────────────────────────────────
def _swirl(H, W, x0, y0, res, at, k, turn):
    """The painted dark star turning by a quarter each loop: two copies a quarter apart, one fading into the other, so the loop has no seam."""
    im = _load("armilus", "void"); c = (im.shape[1] / 2., im.shape[0] / 2.); u = turn % 1; a = -np.pi / 2 * u
    return _put(im, H, W, x0, y0, res, at, k, a, c) * (1 - u) + _put(im, H, W, x0, y0, res, at, k, a + np.pi / 2, c) * u

def _rock(i):
    im = _load("armilus", "rocks"); return im[:, 60 * i:60 * i + 60]

def darkstar(f, tint=None):
    """The star he holds over his palm: a hole in the light, stones hanging round it, everything near it leaning in."""
    res = 4.2; x0, x1, y0, y1 = -48, 34, -32, 32; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(CROWN, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 6); q = f / N * 2 * np.pi; rad, th = np.hypot(x, y), np.arctan2(y, x); fine = np.roll(_noise(H, W, 8 * res, 491, .5), -int(round(W * f / N)), 1)
    t = np.clip(-x / 48, 0, 1); _over(out, r[0], np.clip(1.1 - np.abs(y + fine * 2.2 * t) / (15 * (1 - t) ** .7 + .4), 0, 1) * (x < 6) * (1 - t) ** .7 * .8 * edge); _over(out, r[2], np.clip(1.05 - np.abs(y + fine * 3 * t) / (13 * (1 - t) ** .7 + .4), 0, 1) * (x < 4) * np.clip(.25 + .5 * fine, 0, 1) * (1 - t) * .8 * edge)
    _over(out, r[2], np.exp(-(rad / 21) ** 2) * .85 * edge); _over(out, r[3], np.exp(-((rad - 17) / 4.5) ** 2) * (.55 + .2 * np.sin(th * 2 + q)) * edge)
    for s in range(3):      # the light it drags in
        p = (th + s * 2 * np.pi / 3 + q / 3 - np.clip(rad - 10, 0, 40) * .115) % (2 * np.pi / 1); arm = np.exp(-((((p + np.pi) % (2 * np.pi)) - np.pi) / .34) ** 2) * np.clip((29 - rad) / 9, 0, 1) * np.clip((rad - 9) / 4, 0, 1); _over(out, r[0], arm * .85 * edge); _over(out, r[4], np.clip(arm * 1.8 - 1.25, 0, 1) * .7 * edge)
    _lay(out, _swirl(H, W, x0, y0, res, (0, 0), .21, f / N), edge); _over(out, (4, 0, 4), np.clip((7.2 - rad) / 2.4, 0, 1) * edge); _over(out, r[5], np.exp(-((rad - 8.2) / .75) ** 2) * (.55 + .35 * np.sin(th - q)) * edge)
    for i in range(6):
        a = q + i * np.pi / 3 * 1.0 + .3 * np.sin(i * 7.1); R = 20.5 + 3.2 * np.sin(i * 2.7 + q); px_, py_ = np.cos(a) * R, np.sin(a) * R * .78; b = _put(_rock(i % 3), H, W, x0, y0, res, (px_, py_), (.13, .15, .12, .10, .11, .13)[i], i * 1.9 + q * (1 if i % 2 else -1), (30, 30)); _lay(out, b, edge)
    return _done(out, x0, y0, res)

def _flap(im, up):
    """The eagle with its wings raised (+) or lowered (-) from the shoulders."""
    h, w = im.shape[:2]; pad = 70; im = cv2.copyMakeBorder(im, pad, pad, 20, 20, cv2.BORDER_CONSTANT); H, W = im.shape[:2]; y, x = np.mgrid[0:H, 0:W].astype(np.float32); cx = 209 + 20 - 2.; s = np.abs(x - cx); t = np.clip((s - 26) / 160, 0, 1); lift = up * 62 * t ** 1.35; draw = 1 + .10 * abs(up) * t
    return cv2.remap(im, (cx + (x - cx) * draw).astype(np.float32), (y + lift).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT).clip(0, 255), (cx, pad + 200.)

def eagle(f, tint=None):
    """The black eagle leaves his staff, wings beating, the fire of the staff still on it."""
    res = 4.2; x0, x1, y0, y1 = -58, 40, -40, 36; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(CROWN, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 6); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1); fine, big = roll(_noise(H, W, 7 * res, 495, .5), 2), roll(_noise(H, W, 19 * res, 496, .5), 1); beat = np.sin(q)
    im, piv = _flap(_load("armilus", "eagle"), beat); b = _put(im, H, W, x0, y0, res, (3, 1 + 2.2 * np.cos(q)), .158, np.radians(17 + 3 * np.sin(q + 1)), piv); al = b[..., 3] / 255
    wake = np.zeros((H, W), np.float32)
    for i in range(1, 9): wake = np.maximum(wake, np.roll(_blur(al, (.5 + .35 * i) * res), -int(i * 3.6 * res), 1) * (1 - i / 9.5))
    wake[:, -int(30 * res):] *= np.linspace(1, 0, int(30 * res)) ** .5; fl = np.clip(wake * 1.15 + .34 * fine * np.clip(wake * 2, 0, 1) + .12 * big - .30, 0, 1); _over(out, r[1], np.clip(_blur(wake, 1.6 * res) * 1.1, 0, .8) * edge); _over(out, _ramp(np.clip(.20 + .62 * fl, 0, .84), r), np.clip(fl * 1.7, 0, 1) * .92 * edge)
    _over(out, r[3], np.clip(_blur(al, 1.5 * res) * 1.7, 0, .85) * edge); _over(out, r[4], np.clip(_blur(al, .55 * res) * 1.8, 0, .7) * edge); rng = np.random.default_rng(497)
    for k in range(10): p = (rng.uniform(0, 1) + f / N) % 1; px_, py_ = 14 - 66 * p, rng.uniform(-20, 16) - 5 * p; _over(out, r[5], np.clip((1.3 * (1 - p) + .1 - np.hypot(x - px_, y - py_)) * 2.2, 0, 1) * edge)
    _lay(out, b, edge)
    return _done(out, x0, y0, res)

def abyss(f, tint=None):
    """The end of the light: the dark star opens over the opponent, pulls in the ground, closes to a point, and bursts."""
    n = FRAMES["abyss"]; res = 2.4; x0, x1, y0, y1 = -112, 112, -190, 20; cy = -62; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(CROWN, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1 + 6, 9); rad, th = np.hypot(x, y - cy), np.arctan2(y - cy, x); shut = 14.; j = f - shut; rng = np.random.default_rng(501); n1 = _noise(H, W, 14 * res, 502)
    grow = _S((f + 1.2) / 5.) * (1 - _S((f - 10.8) / 3.0)); size = 50 * grow; g = np.hypot(x, (y - 5) * 4.4)
    if j < 0:
        _over(out, r[0], np.clip(1.15 - g / (30 + 62 * _S(f / 6)), 0, 1) * .85 * edge); V = _S((1 - rad / 112) / .5); _over(out, r[1], np.exp(-(rad / (size * 1.35 + 6)) ** 2) * .85 * V * edge); _over(out, r[2], np.exp(-(rad / (size * 1.10 + 4)) ** 2) * .75 * V * edge)
        for s in range(5):  # long arms of light and dust, wound tighter towards the middle
            p = ((th + s * 2 * np.pi / 5 - np.log(np.maximum(rad, 4)) * 2.1 - f * .55 + np.pi) % (2 * np.pi)) - np.pi; arm = np.exp(-((p + .12 * n1) / .30) ** 2) * np.clip((size * 2.1 - rad) / 26, 0, 1) * np.clip((rad - size * .55) / 10, 0, 1); _over(out, r[0], arm * .8 * np.sqrt(V) * edge); _over(out, r[4], np.clip(arm * 1.9 - 1.25, 0, 1) * .75 * edge)
        k = size / 74.
        if k > .03:
            _lay(out, _swirl(H, W, x0, y0, res, (0, cy), k, f / 7.), edge); _over(out, (3, 0, 4), np.clip((size * .42 - rad) / (size * .12 + .5), 0, 1) * edge); _over(out, r[5], np.exp(-((rad - size * .455) / (.8 + size * .018)) ** 2) * (.6 + .3 * np.sin(th * 2 - f)) * edge); _over(out, r[3], np.exp(-((rad - size * 1.12) / (2.2 + size * .05)) ** 2) * .55 * edge)
        for i in range(26):  # the ground comes loose and goes in
            a0, R, w, z, d = rng.uniform(0, 2 * np.pi), rng.uniform(70, 118), rng.uniform(.20, .34), rng.uniform(.14, .42), rng.uniform(0, 5.); u = np.clip((f - d) / (13.5 - d), 0, 1)
            if u <= 0: continue
            sx, sy = np.cos(a0) * R, 6 + 5 * np.sin(a0); v = u ** 1.7; a = np.arctan2(sy - cy, sx) + 2.6 * v; q = np.hypot(sx, sy - cy) * (1 - v); b = _put(_rock(i % 3), H, W, x0, y0, res, (np.cos(a) * q, cy + np.sin(a) * q * (.8 + .2 * v)), z * (1 - .55 * v), i + f * w * 2, (30, 30)); _lay(out, b, np.clip(q / 14, 0, 1) * np.clip((f - d) * 1.2, 0, 1) * edge)
        if f >= 11: _over(out, r[6], np.exp(-(rad / (3 + (14 - f) * 2.)) ** 2) * (f - 10) / 3 * edge)
    else:
        fade = 1 - _S((f - n + 6.) / 5.6); flash = np.exp(-(j / 1.5) ** 2); _over(out, r[1], np.clip(1.15 - rad / (56 + 58 * _S(j / 6)), 0, 1) * np.clip(.55 + .32 * n1, 0, 1) * .9 * fade * edge); _over(out, r[2], np.clip(1.1 - rad / (36 + 46 * _S(j / 5)), 0, 1) * np.clip(.42 + .4 * n1, 0, 1) * np.exp(-j / 4.) * edge)
        cr = _cracks(H, W, x0, y0, res, 0, 7, 11, 98, .17, 503, _S((j + .8) / 2.4)); _over(out, r[0], np.clip(1.1 - g / 88, 0, 1) * .8 * fade * edge); _over(out, r[3], np.clip(_blur(cr, 2.2 * res) * 1.8, 0, .9) * fade * edge); _over(out, r[5], cr * fade * edge)
        for s, w in ((1., 1.), (.66, .7)): R = 12 + 98 * _S((j + .7) / 6.5) * s; _over(out, r[5], np.exp(-((rad - R) / (3.2 + j * .5)) ** 2) * np.clip(1 - j / 7.5, 0, 1) * w * edge)
        ray = np.clip(np.sin(th * 11 + 1.3 * np.sin(th * 5 + 1.)) * 1.6 - .55, 0, 1) * np.clip(1.1 - rad / (60 + 40 * _S(j / 3)), 0, 1); _over(out, r[4], ray * np.exp(-j / 2.) * .9 * edge)
        for i in range(30):
            a, v, z = rng.uniform(-np.pi, np.pi), rng.uniform(7, 21), rng.uniform(.12, .36); px_, py_ = np.cos(a) * v * (j + .5) * .82, cy + np.sin(a) * v * (j + .5) * .72 + .9 * j * j
            if py_ < 12: _lay(out, _put(_rock(i % 3), H, W, x0, y0, res, (px_, py_), z, i + j * .5, (30, 30)), np.clip(1.3 - j / 8, 0, 1) * edge)
        _over(out, r[6], np.exp(-(rad / (16 + 24 * flash)) ** 2) * flash * edge)
    return _done(out, x0, y0, res)

# ── Queen Makeda ─────────────────────────────────────────────────────────────
def blacklion(f, tint=None):
    """The black lion who walks beside her, bounding along the ground out of a cloud of incense."""
    im = _load("makeda", "lion"); h, w = im.shape[:2]; res = 5.0; x0, x1, y0, y1 = -46, 34, -32, 46; floor = 41.; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(SHEBA, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1); fine, big = roll(_noise(H, W, 8 * res, 511, .6), 2), roll(_noise(H, W, 20 * res, 512, .6), 1)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); leg = np.clip((yy - 640) / 220, 0, 1) ** 1.3; near = np.clip((330 - xx) / 40, 0, 1); far = 1 - near      # the paws take turns
    sx = 40 * np.sin(q) * near - 34 * np.sin(q) * far; sy_n, sy_f = -40 * max(np.cos(q), 0), 40 * max(np.cos(q), 0) - 10 * max(-np.cos(q), 0); mf = np.clip((xx - 317) / 3, 0, 1) * np.clip((yy - 610) / 40, 0, 1); go = lambda layer, dx, dy: cv2.remap(layer, (xx - dx * leg).astype(np.float32), (yy - dy * leg).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT); fr = go(im * (1 - mf)[..., None], sx[0, 0], sy_n); fa = go(im * mf[..., None], sx[0, -1], sy_f); im = fr + fa * np.minimum(1, (255 - fr[..., 3:]) / np.maximum(fa[..., 3:], 1))
    im = im * np.clip((xx - 20 - .10 * yy) / 120, 0, 1)[..., None]      # his back is lost in the smoke
    k = 66. / h; hop = 3.2 * np.abs(np.sin(q)); b = _put(im, H, W, x0, y0, res, (3, floor + 1.5 - hop), k, np.radians(2.6 * np.sin(q + .6)), (w * .52, h - 8.)); al = b[..., 3] / 255
    t = np.clip((6 - x) / 50, 0, 1); sm = np.clip(1.12 - np.abs(y - 10 + big * 5 * t) / (30 * (1 - t) ** .5 + .5), 0, 1) * np.clip((14 - x) / 14, 0, 1) * (1 - t) ** .6 * np.clip(.62 + .42 * fine + .2 * big, 0, 1); _over(out, (164, 122, 70) if not tint else r[2], np.clip(sm * 1.25, 0, .9) * edge); _over(out, r[4], np.clip(sm * 1.7 - .72, 0, 1) * .85 * edge); _over(out, r[5], np.clip(sm * 1.9 - 1.35, 0, 1) * .7 * edge)
    rng = np.random.default_rng(513)
    for i in range(12): p = (rng.uniform(0, 1) + f / N) % 1; px_, py_ = 12 - 56 * p, rng.uniform(-18, 36) - 6 * p; _over(out, r[5], np.clip((1.2 * (1 - p) + .1 - np.hypot(x - px_, y - py_)) * 2.2, 0, 1) * edge)
    _over(out, r[1], np.exp(-((y - floor + 1) / 5) ** 2) * np.clip((24 - x) / 20, 0, 1) * np.clip((x + 44) / 14, 0, 1) * np.clip(.6 + .4 * fine, 0, 1) * .7 * edge); _over(out, r[2], np.clip(_blur(al, 2.6 * res) * 1.5, 0, .75) * edge); _over(out, r[4], np.clip(_blur(al, .8 * res) * 1.8, 0, .85) * edge); _lay(out, b, edge)
    for px, py in ((342, 218), (455, 222)):     # his eyes
        a = np.radians(2.6 * np.sin(q + .6)); u, v = (px - w * .52) * k, (py - h + 8.) * k; ex, ey = 3 + u * np.cos(a) - v * np.sin(a), floor + 1.5 - hop + u * np.sin(a) + v * np.cos(a); e = np.hypot(x - ex, y - ey); _over(out, r[3], np.exp(-(e / 2.0) ** 2) * .75 * edge); _over(out, r[5], np.exp(-(e / .7) ** 2) * .95 * edge)
    return _done(out, x0, y0, res)

def _goldsun(out, x, y, cx, cy, R, spin, r, edge):
    """The golden sun of her staff: a polished ball in a crown of points."""
    d, a = np.hypot(x - cx, y - cy), np.arctan2(y - cy, x - cx) + spin; m = 16; p = ((a / (2 * np.pi) * m) % 1) * 2 - 1; long_ = (np.floor(a / (2 * np.pi) * m) % 2) * .42; tip = R * (1.52 + long_); w = np.clip((tip - d) / (tip - R * .9), 0, 1) * .62; ray = np.clip((w - np.abs(p)) * d * np.pi / m * 3.2 + .5, 0, 1) * (d > R * .8) * (d < tip); ink = np.clip((w + .16 - np.abs(p)) * d * np.pi / m * 3.2 + .5, 0, 1) * (d > R * .8) * (d < tip + 1)
    _over(out, (74, 38, 6), ink * edge); _over(out, _ramp(np.clip(.44 + .26 * p * np.sign(np.cos(a)) + .10 * np.sin(a * 3), .2, .9), r), ray * edge); ball = np.clip((R - d) * 3 + .5, 0, 1); _over(out, (74, 38, 6), np.clip((R + .7 - d) * 3 + .5, 0, 1) * edge); nx, ny = (x - cx) / R, (y - cy) / R; nz = np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, 0, 1)); lit = np.clip(-.50 * nx - .62 * ny + .60 * nz, 0, 1); _over(out, _ramp(np.clip(.22 + .52 * lit + .10 * np.clip(nx * .6 + ny * .7, 0, 1), 0, 1), r), ball * edge); _over(out, r[6], np.exp(-(np.hypot(nx + .36, ny + .42) / .24) ** 2) * ball * .95 * edge)

def saba(f, tint=None):
    """The sun off her staff, spinning, with ribbons of burning frankincense wound round its path."""
    res = 4.2; x0, x1, y0, y1 = -62, 32, -29, 29; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(SHEBA, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 6); q = f / N * 2 * np.pi; fine = np.roll(_noise(H, W, 9 * res, 521, .45), -int(round(W * f * 2 / N)), 1); t = np.clip((2 - x) / 62, 0, 1)
    _over(out, r[1], np.clip(1.1 - np.abs(y) / (17 * (1 - t) ** .6 + .4), 0, 1) * (x < 6) * (1 - t) ** .7 * np.clip(.55 + .35 * fine, 0, 1) * .85 * edge); _over(out, r[2], np.exp(-(np.hypot(x - 2, y) / 19) ** 2) * .85 * edge)
    for s in range(3):      # the smoke: pale ribbons, in front of the light and behind it
        ph = x * .13 + q + s * 2 * np.pi / 3; yy_ = np.sin(ph) * 11.5 * (1 - t) ** .5 * np.clip((8 - x) / 12, 0, 1); wd = 1.5 + 1.5 * np.abs(np.cos(ph)); rb = np.exp(-((y - yy_ + fine * 1.1 * t) / wd) ** 2) * (x < 8) * (1 - t) ** .5 * np.clip(.72 + .4 * fine, 0, 1); _over(out, r[4] if s else r[5], rb * (.55 + .35 * np.clip(np.cos(ph), 0, 1)) * edge)
    _over(out, r[3], np.exp(-((np.hypot(x - 2, y) - 17.5) / 1.5) ** 2) * (.55 + .2 * np.sin(q * 2)) * edge); _goldsun(out, x, y, 2, 0, 8.6, -q / 8 * 1.0, r, edge); rng = np.random.default_rng(522)
    for i in range(10): p = (rng.uniform(0, 1) + f / N) % 1; px_, py_ = 2 - 58 * p, rng.uniform(-11, 11) * (1 + .3 * p); _over(out, r[6], np.clip((1.2 * (1 - p) + .1 - np.hypot(x - px_, y - py_)) * 2.4, 0, 1) * edge)
    return _done(out, x0, y0, res)

def stele(f, tint=None):
    """The stones of Aksum: the great stele comes up through the floor under the opponent, two smaller ones beside it, every window lit."""
    n = FRAMES["stele"]; res = 2.5; x0, x1, y0, y1 = -104, 104, -224, 20; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(SHEBA, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1 + 8, 8); fade = 1 - _S((f - n + 5.) / 4.6); im = _load("makeda", "stele"); h, w_ = im.shape[:2]; rng = np.random.default_rng(531); n1 = np.roll(_noise(H, W, 15 * res, 532, .8), -int(f * 3 * res), 0); g = np.hypot(x, (y - 4) * 4.2); op = _S((f + 1.) / 4.)
    _over(out, r[1], np.clip(1.1 - g / (40 + 58 * op), 0, 1) * .85 * fade * edge); cr = _cracks(H, W, x0, y0, res, 0, 7, 11, 98, .16, 533, op); _over(out, r[3], np.clip(_blur(cr, 2.2 * res) * 1.9, 0, .95) * fade * edge); _over(out, r[5], cr * fade * edge)
    beam = np.exp(-(x / (30 + 5 * n1)) ** 2) * np.clip((-y + 8) / 30, 0, 1) * np.clip((y + 226) / 90, 0, 1); _over(out, r[2], beam * np.clip(.35 + .3 * n1, 0, 1) * _S(f / 4.) * fade * edge); v = im[..., :3].mean(2) / np.maximum(im[..., 3] / 255, .02); sq = np.clip((cv2.GaussianBlur(v, (0, 0), 11) - cv2.GaussianBlur(v, (0, 0), 1.2) - 17) / 14, 0, 1); hole = cv2.morphologyEx(sq, cv2.MORPH_OPEN, np.ones((5, 3), np.uint8)) * (cv2.erode((im[..., 3] > 200).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0)
    glow_ = np.dstack([hole[..., None] * r[4][None, None] , hole * 255]).astype(np.float32)
    for bx, k, wait, tilt in ((-62, .60, 4.2, -5), (60, .66, 5.0, 5), (0, 1.0, .2, 0)):
        u = f + 1 - wait
        if u <= 0: continue
        L = 196. * k; up = 1 - np.exp(-(u * .62) ** 1.6) if u < 7 else 1.; s = L / h; shake = 1.1 * np.exp(-u / 2.2) * np.sin(u * 2.7); at = (bx, 8 + L * (1 - up)); b = _put(im, H, W, x0, y0, res, at, s, np.radians(tilt + shake), (w_ * .5, h - 2.)); mask = np.clip((7.5 - .015 * abs(bx) - y) * .9, 0, 1) * fade; al = b[..., 3] / 255; hot = np.clip(1.1 - u / 7, .18, 1)
        _over(out, r[3], np.clip(_blur(al, 3.4 * res) * 1.15, 0, .7) * hot * mask * edge); _over(out, (24, 12, 4), np.clip(_blur(al, .7 * res) * 1.6, 0, 1) * mask * edge); b[..., :3] = np.minimum(255 * al[..., None], b[..., :3] * 1.10 + r[3] * al[..., None] * .20 * hot); _lay(out, b, mask * edge); l_ = _put(glow_, H, W, x0, y0, res, at, s, np.radians(tilt + shake), (w_ * .5, h - 2.)); lit = _S((u - 2.5 + (y + L * .0) * -.012) / 3.) * mask; _lay(out, l_ * .95, lit * edge); _over(out, r[3], np.clip(_blur(l_[..., 3] / 255, 1.6 * res) * 1.7, 0, .75) * lit * edge)
        if u < 9:       # dust and broken paving at its foot
            _over(out, (196, 158, 104) if not tint else r[2], np.exp(-(((x - bx) / (20 * k + 3 * u)) ** 2 + ((y - 5) / (7 + u)) ** 2)) * np.clip(.7 + .4 * n1, 0, 1) * np.exp(-u / 4.) * .85 * fade * edge)
            for m in range(int(9 * k)): vx, vy, z = rng.normal(0, 6.5), -rng.uniform(9, 21), rng.uniform(1.2, 3.4); px_, py_ = bx + np.sign(vx) * 10 * k + vx * u, 4 + vy * u * .8 + 1.1 * u * u; P = [(px_ + np.cos(a_ + u * .5 + m) * z * q_, py_ + np.sin(a_ + u * .5 + m) * z * q_) for a_, q_ in ((0, 1), (1.4, .8), (2.9, 1.1), (4.4, .75))]; mk = _poly((H, W), P, x0, y0, res) * (py_ < 9); _over(out, (150, 116, 76), mk * fade * edge); _over(out, (86, 60, 36), mk * (y > py_) * .6 * fade * edge)
        else: [rng.random() for _ in range(3)]
    top = 8 - 196 - 6; sun = _S((f - 6.) / 3.) * fade
    if sun > .01: _over(out, r[3], np.exp(-(np.hypot(x, y - top) / 34) ** 2) * .85 * sun * edge); th = np.arctan2(y - top, x); _over(out, r[5], np.clip(np.sin(th * 12 + f * .25) * 2 - 1, 0, 1) * np.exp(-(np.hypot(x, y - top) / 26) ** 2) * .6 * sun * edge); q_ = out.copy(); _goldsun(q_, x, y, 0, top, 9.5, f * .06, r, edge); out[:] = out * (1 - sun) + q_ * sun
    if f < 4: _over(out, r[6], np.exp(-((x / 26) ** 2 + ((y - 2) / 12) ** 2)) * np.exp(-(f / 1.6) ** 2) * edge)
    return _done(out, x0, y0, res)
