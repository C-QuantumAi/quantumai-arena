"""The powers of Samson and of King Jeroboam, painted per pixel: the stone torn out of the pillar and the two pillars of
Dagon coming down; the golden calf at a run and the great calf of Bethel rising on its altar. The stones are cut from the
picture of Samson's Den (art/samson/v3/block1.webp, block2.webp), the calf from the front photo of Jeroboam and the altar
from the picture of his temple (art/jeroboam/v3/calf.webp, idol.webp, staffhead.webp). Used through holyfx.render, like the other magic."""
import cv2, numpy as np
from hexfx import _ramp, _noise, _grid, _over, _done
from fallenfx import _load, _put, _lay, _edge, _blur, _cracks, _twinkle, _r, _S
N = 8
SPIRIT = np.float32([[36, 12, 0], [126, 50, 8], [214, 110, 30], [255, 178, 84], [255, 220, 156], [255, 244, 216], [255, 255, 252]])
CALF = np.float32([[40, 12, 0], [140, 62, 2], [226, 132, 10], [255, 196, 44], [255, 226, 120], [255, 246, 204], [255, 255, 250]])
DUST = (176, 150, 118)
FRAMES = dict(pillars=26, bethel=24)
TICKS = dict(pillars=3, bethel=3)
BOX = {}

_bits = []
def _splinters():
    """Broken pieces of the pillar: irregular bits cut out of the stone itself, each with a light top and a dark under side."""
    if not _bits:
        im = _load("samson", "block1"); rng = np.random.default_rng(601)
        for i in range(9):
            z = int(rng.integers(34, 52)); cx, cy = int(rng.integers(60, im.shape[1] - 60)), int(rng.integers(70, im.shape[0] - 60)); c = im[cy - z // 2:cy + z // 2, cx - z // 2:cx + z // 2].copy(); h, w = c.shape[:2]
            a = np.sort(rng.uniform(0, 2 * np.pi, 7)); rr = rng.uniform(.30, .49, 7) * h; m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [np.int32([(w / 2 + np.cos(t) * q * 1.05, h / 2 + np.sin(t) * q * .8) for t, q in zip(a, rr)])], 255); m = cv2.GaussianBlur(m, (0, 0), .9).astype(np.float32) / 255
            lit = np.clip(1.45 - 1.0 * (np.mgrid[0:h, 0:w][0] / h), .5, 1.5)[..., None]; c[..., :3] = np.minimum(c[..., :3] * lit * 1.15, 255); _bits.append(c * m[..., None])
    return _bits

def _chip(out, x0, y0, res, px, py, z, turn, i, k, col=None):
    """One flying splinter at (px, py), z units across."""
    im = _splinters()[i % 9]; h, w = im.shape[:2]; H, W = out.shape[:2]; R = int(z * res * 1.6) + 3; cx, cy = int((px - x0) * res), int((py - y0) * res); xa, ya, xb, yb = max(0, cx - R), max(0, cy - R), min(W, cx + R), min(H, cy + R)
    if xb - xa < 2 or yb - ya < 2: return
    b = _put(im, yb - ya, xb - xa, x0 + xa / res, y0 + ya / res, res, (px, py), z / h, turn, (w * .5, h * .5))
    if col is not None: b[..., :3] *= np.float32(col)
    kk = k[ya:yb, xa:xb, None] if isinstance(k, np.ndarray) else k; b = b * kk; o = out[ya:yb, xa:xb]; out[ya:yb, xa:xb] = b + o * (1 - b[..., 3:] / 255)

# ── Samson ───────────────────────────────────────────────────────────────────
def pillarstone(f, tint=None):
    """A stone torn out of the pillar and thrown, turning over as it flies."""
    res = 4.4; x0, x1, y0, y1 = -66, 32, -30, 30; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(SPIRIT, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1)
    fine, big = roll(_noise(H, W, 7 * res, 611, .5), 2), roll(_noise(H, W, 18 * res, 612, .5), 1); t = np.clip((4 - x) / 62, 0, 1); d = np.abs(y + big * 4 * t) / (21 * (1 - t) ** .5 + .5)
    sm = np.clip(1.2 - d, 0, 1) * np.clip((6 - x) / 14, 0, 1) * (1 - t) ** .6 * np.clip(.62 + .45 * fine + .25 * big, 0, 1); _over(out, r[2], np.exp(-(np.hypot(x - 1, y) / 24) ** 2) * .6 * edge); _over(out, DUST if not tint else r[2], np.clip(sm * 1.35, 0, .92) * edge); _over(out, (226, 206, 176) if not tint else r[4], np.clip(sm * 1.8 - .8, 0, 1) * .7 * edge)
    for s in (-1, 1): _over(out, r[4], np.exp(-((y - s * (15 * (1 - t) ** .35) + big * 2 * t) / 1.1) ** 2) * (1 - t) ** .8 * np.clip((2 - x) / 8, 0, 1) * .8 * edge)      # the air it cuts
    im = _load("samson", "block1"); h, w = im.shape[:2]; b = _put(im, H, W, x0, y0, res, (1, 0), 33. / h, q, (w * .5, h * .5)); al = b[..., 3] / 255; lit = .92 + .20 * np.clip(-y / 18, -1, 1) + .12 * np.clip(x / 18, -1, 1)
    _over(out, r[3], np.clip(_blur(al, 1.6 * res) * 1.5, 0, .85) * edge); _over(out, (26, 18, 12), np.clip(_blur(al, .4 * res) * 1.7, 0, 1) * edge); b[..., :3] = np.minimum(255 * al[..., None], b[..., :3] * 1.22 * lit[..., None]); _lay(out, b, edge)
    rim = np.clip(_blur(al, .5 * res) - _blur(al, 1.8 * res), 0, 1) * np.clip((x - 1) / 15, 0, 1) * al; _over(out, r[5], np.clip(rim * 2.6, 0, .7) * edge); rng = np.random.default_rng(613)
    for i in range(11): p = (rng.uniform(0, 1) + f / N) % 1; _chip(out, x0, y0, res, -14 - 46 * p, rng.uniform(-15, 15) * (1 + .3 * p) + 5 * p * p, rng.uniform(4, 9) * (1 - .5 * p), rng.uniform(0, 6) + q * rng.choice([-1, 1]), i, np.clip((1 - p) * 3, 0, 1) * np.clip(p * 6, 0, 1) * edge)
    return _done(out, x0, y0, res)

def _stones(H, W, x0, y0, res, f, up):
    """Both pillars, stone by stone: standing, leaning in, then every stone on its own way down into the heap in the middle."""
    a, b = _load("samson", "block2"), _load("samson", "block1"); out = np.zeros((H, W, 4), np.float32); order = []
    for side in (-1, 1):
        y = 0.
        for i, (im, k) in enumerate(((a, .215), (a, .205), (b, .215))):
            h, w = im.shape[:2]; z = h * k; sx, sy = side * 66., 8 - y - z * .5 + 214 * (1 - up); y += z * .965; lean = np.clip((f - 5.) / 3.5, 0, 1) ** 2; sx -= side * lean * (2, 9, 19)[i]; ang = -side * np.radians(8.) * lean
            go = f - (9.6, 8.9, 8.2)[i] - .35 * (side > 0); end = ((side * 47, 8 - z * .46, -side * .22), (side * 24, 8 - z * .50, -side * 1.35), (side * 9 - 3, 8 - z * (1.18 if side > 0 else .95), -side * 1.95))[i]
            if go > 0: T = (1.6, 3.2, 4.3)[i]; u = min(go / T, 1.); sx, sy, ang = sx + (end[0] - sx) * u, sy + (end[1] - sy) * u * u, ang + (end[2] - ang) * u; sy -= 2.2 * np.sin(np.clip((go - T) / 2., 0, 1) * np.pi)
            order.append((i, side, im, k, sx, sy, ang, w, h))
    for i, side, im, k, sx, sy, ang, w, h in sorted(order, key=lambda o: (o[0], o[1])): piece = _put(im, H, W, x0, y0, res, (sx, sy), k, ang, (w * .5, h * .5), flip=side < 0); sh = np.clip(_blur(piece[..., 3] / 255, .8 * res) * 1.5, 0, 1); _over(out, (20, 14, 10), sh * np.clip(out[..., 3] / 255, 0, 1) * .8); _lay(out, piece)
    return out

def pillars(f, tint=None):
    """He sets a hand to either pillar. They lean, they break, and the house of Dagon comes down between them."""
    n = FRAMES["pillars"]; res = 2.4; x0, x1, y0, y1 = -124, 124, -222, 22; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(SPIRIT, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1 + 8, 8); fade = 1 - _S((f - n + 7.) / 6.6); rng = np.random.default_rng(621); n1 = np.roll(_noise(H, W, 26 * res, 622, .9), -int(f * 1.6 * res), 0); n2 = np.roll(_noise(H, W, 52 * res, 623, .9), int(f * 1.3 * res), 1)
    up = 1 - np.exp(-((f + 1) * .62) ** 1.7); hit = f - 12.5; cr = _cracks(H, W, x0, y0, res, 0, 7, 10, 112, .17, 624, _S((f - 1.) / 11.)); _over(out, r[2], np.clip(_blur(cr, 2.0 * res) * 1.9, 0, .9) * fade * edge); _over(out, (20, 12, 8), np.clip(cr * 1.3, 0, 1) * fade * edge); _over(out, r[4], cr * np.exp(-((f - 12.5) / 4) ** 2) * edge)
    strain = np.clip((f - 2) / 5., 0, 1) * (1 - np.clip((f - 9) / 3., 0, 1)); _over(out, r[2], np.exp(-((x / 52) ** 2 + ((y + 70) / 84) ** 2)) * .55 * strain * edge); dust = (1 - _S((f - n + 9.) / 8.6)) * edge
    col = _stones(H, W, x0, y0, res, f + .0, up); al = col[..., 3] / 255; fl = np.clip((11 - y) / 3, 0, 1) * fade; _over(out, r[3], np.clip(_blur(al, 3.2 * res) * 1.1, 0, .6) * strain * fl * edge); _over(out, (24, 16, 10), np.clip(_blur(al, .7 * res) * 1.6, 0, 1) * fl * edge); col[..., :3] = np.minimum(255 * al[..., None], col[..., :3] * 1.16); _lay(out, col, fl * edge)
    if f < 7:      # the floor breaks where they come up
        for bx in (-66, 66): _over(out, DUST if not tint else r[2], np.exp(-(((x - bx) / (24 + 3 * f)) ** 2 + ((y - 4) / (9 + 1.5 * f)) ** 2)) * np.clip(.8 + .3 * n1, 0, 1) * np.exp(-f / 4.) * edge)
    for i in range(16):      # grit shaken loose while they lean
        bx, t0, sp = rng.choice([-1, 1]) * rng.uniform(44, 84), rng.uniform(3, 10), rng.uniform(-.5, .5); u = f - t0
        if 0 < u: _chip(out, x0, y0, res, bx, min(-rng.uniform(60, 190) + 1.9 * u * u, 7), rng.uniform(2.4, 5.5), sp * u + i, i, fl * edge)
        else: rng.random(2)
    if hit >= -1:      # the ruin: dust that rolls out along the ground, and stone thrown from it
        g = max(hit + 1, 0); w1, h1 = 60 + 56 * (1 - np.exp(-g / 3.)), 36 + 66 * (1 - np.exp(-g / 4.)); d = np.hypot(x / w1, np.minimum(y - 8, 0) / h1); body = np.clip((1.12 - d) * 1.6 + .30 * n1 + .22 * n2, 0, 1) * np.clip((16 - y) / 8, 0, 1) * np.clip(1.25 - d * .8, 0, 1)
        _over(out, (104, 86, 68) if not tint else r[1], np.clip(body * 1.05, 0, .93) * dust); _over(out, DUST if not tint else r[2], np.clip(body * (.62 + .42 * n1), 0, .9) * dust); _over(out, (238, 220, 192) if not tint else r[4], np.clip(body * (.34 + .62 * n1 + .25 * n2 - (y + 30) / 190), 0, .85) * dust)
        for i in range(30):
            vx, vy, z, sp = rng.normal(0, 9.5), -rng.uniform(10, 25), rng.uniform(5, 17), rng.uniform(-.7, .7); px, py = np.sign(vx) * 10 + vx * .8 * g, 0 + vy * g * .9 + 1.25 * g * g; rest = py > 7 - z * .3; _chip(out, x0, y0, res, px, min(py, 7 - z * .3), z, sp * g + i, i, fade * edge)
        if hit < 3: _over(out, r[5], np.exp(-((x / 74) ** 2 + ((y + 4) / 20) ** 2)) * np.exp(-((hit + .2) / 1.2) ** 2) * .9 * edge)
    return _done(out, x0, y0, res)

# ── King Jeroboam ────────────────────────────────────────────────────────────
def _gold(b, k=1.0, glow=0.):
    """Gold in firelight: deeper shadows, a hard shine on everything that faces the light."""
    al = b[..., 3:] / 255; v = b[..., :3].max(2, keepdims=True) / np.maximum(b[..., 3:], 1); o = b.copy(); o[..., :3] = np.clip(b[..., :3] * np.float32([1.14, 1.02, .78]) * (.66 + .62 * v + glow) * k, 0, 255 * al); return o

def _run(im, q):
    """The calf at a run: the four legs take turns, bent at the knee as they come forward."""
    a = im[:, 110:-110]; big = np.zeros_like(im); g = np.pad(a, ((0, 0), (110, 110), (0, 0))); h, w = g.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); top = 428.; parts = []
    for lo, hi, ph in ((20, 262, q), (262, 376, q + 2.5), (376, 498, q + 3.5), (498, 700, q + .9)): m = np.clip((xx - 110 - lo) / 2 + .5, 0, 1) * np.clip((hi - xx + 110) / 2 + .5, 0, 1) * (yy > top); parts.append((g * m[..., None], ph))
    for i in (0, 2, 1, 3):
        part, ph = parts[i]; u = np.clip((yy - top) / (h - top), 0, 1); sw = np.sin(ph); lift = max(np.cos(ph), 0); dx = 92 * sw * u ** 1.15 + 62 * lift * np.clip(u - .42, 0, 1) * 1.5; dy = -62 * lift * u ** 1.5; layer = cv2.remap(part, (xx - dx).astype(np.float32), (yy - dy).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT); big = layer + big * (1 - layer[..., 3:] / 255)
    body = g * np.clip((top + 10 - yy) / 12, 0, 1)[..., None]; return body + big * (1 - body[..., 3:] / 255)

def goldcalf(f, tint=None):
    """The golden calf comes down from its altar and charges, head low, with the sacred fire still on its back."""
    im = _load("jeroboam", "calf"); h, w = im.shape[:2]; im = np.pad(im, ((0, 10), (110, 110), (0, 0))); res = 5.0; x0, x1, y0, y1 = -50, 36, -32, 46; floor = 41.; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(CALF, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1); fine, big = roll(_noise(H, W, 7 * res, 631, .5), 2), roll(_noise(H, W, 18 * res, 632, .5), 1)
    run = _run(im, q); k = 65. / h; hop = 3.0 * np.abs(np.sin(q)); ang = np.radians(4 + 3.2 * np.sin(q + .5)); b = _put(run, H, W, x0, y0, res, (0, floor + 1 - hop), k, ang, (110 + w * .52, h - 4.), flip=True); al = b[..., 3] / 255
    t = np.clip((4 - x) / 52, 0, 1); d = np.abs(y + 2 + big * 5 * t) / (25 * (1 - t) ** .5 + .5); fl = np.clip((1.15 - d) / .7 + .6 * fine * (.3 + t) - 1.0 * t ** 1.3, 0, 1.2) * np.clip((14 - x) / 16, 0, 1); _over(out, r[1], np.clip(fl, 0, 1) * .55 * edge); _over(out, _ramp(np.clip(fl * .74 - .08 * t, .05, .86), r), np.clip(fl * 1.3 - .12, 0, 1) * .86 * edge)
    _over(out, (186, 150, 100) if not tint else r[2], np.exp(-((y - floor + 1) / 5.5) ** 2) * np.clip((20 - x) / 22, 0, 1) * np.clip((x + 48) / 14, 0, 1) * np.clip(.6 + .45 * fine, 0, 1) * .8 * edge); _over(out, r[2], np.clip(_blur(al, 2.4 * res) * 1.4, 0, .75) * edge); _over(out, (46, 20, 2), np.clip(_blur(al, .35 * res) * 1.6, 0, 1) * edge); _lay(out, _gold(b, 1.12, .06 + .05 * np.sin(q)), edge)
    sh = np.exp(-(((x - y * .5) - (-46 + 92 * (f / N))) / 4.5) ** 2); _over(out, r[6], al * sh * .5 * edge); u, v = (w * .52 - 138) * k, (152 - h + 4.) * k; ex, ey = u * np.cos(ang) - v * np.sin(ang), floor + 1 - hop + u * np.sin(ang) + v * np.cos(ang); e = np.hypot(x - ex, y - ey); _over(out, r[4], np.exp(-(e / 2.4) ** 2) * .8 * edge); _over(out, r[6], np.exp(-(e / .9) ** 2) * edge); rng = np.random.default_rng(633)
    for i in range(12): p = (rng.uniform(0, 1) + f / N) % 1; px, py = 6 - 54 * p, rng.uniform(-22, 34) - 6 * p; _over(out, r[5], np.clip((1.3 * (1 - p) + .15 - np.hypot(x - px, y - py)) * 2.2, 0, 1) * edge)
    return _done(out, x0, y0, res)

def hornsun(f, tint=None):
    """The bronze head of his staff let loose: a calf with the sun between its horns, burning as it flies."""
    im = _load("jeroboam", "staffhead"); h, w = im.shape[:2]; res = 4.6; x0, x1, y0, y1 = -62, 32, -33, 31; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(CALF, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1, 5); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1); fine, big = roll(_noise(H, W, 7.5 * res, 651, .6), 2), roll(_noise(H, W, 18 * res, 652, .6), 1); t = np.clip((6 - x) / 62, 0, 1)
    d = np.abs(y + big * 5 * t) / (24 * (1 - t) ** .62 + .5); fl = np.clip((1.18 - d) / .62 + .42 * fine * (.3 + t) - 1.0 * t ** 1.3, 0, 1.2) * np.clip((14 - x) / 16, 0, 1); _over(out, (156, 16, 18) if not tint else r[1], np.clip(fl * 1.1, 0, 1) * .8 * edge); _over(out, r[2], np.exp(-(np.hypot(x - 1, y) / 23) ** 2) * .7 * edge); _over(out, _ramp(np.clip(fl * .70 - .12 * t, .05, .80), r), np.clip(fl * 1.4 - .42, 0, 1) * .88 * edge)
    a = np.radians(9 + 7 * np.sin(q)); c, s = np.cos(a), np.sin(a); k = 50. / h; b = _put(im, H, W, x0, y0, res, (1, 1), k, a, (w * .5, h * .5)); al = b[..., 3] / 255; _over(out, r[3], np.clip(_blur(al, 1.7 * res) * 1.6, 0, .85) * edge); _over(out, (44, 18, 4), np.clip(_blur(al, .3 * res) * 1.7, 0, 1) * edge); _lay(out, _gold(b, 1.22, .12 + .05 * np.sin(q * 2)), edge)
    at = lambda px, py: (1 + ((px - w * .5) * c - (py - h * .5) * s) * k, 1 + ((px - w * .5) * s + (py - h * .5) * c) * k); sx, sy = at(w * .497, h * .335); g = np.hypot(x - sx, y - sy); _over(out, r[4], al * np.exp(-(g / 7.5) ** 2) * (.55 + .2 * np.sin(q * 2)) * edge); _over(out, r[6], np.exp(-(g / 1.9) ** 2) * .95 * edge)      # the sun on its brow is lit
    for px, py in ((.405, .715), (.725, .700)): ex, ey = at(w * px, h * py); e = np.hypot(x - ex, y - ey); _over(out, r[3], np.exp(-(e / 2.4) ** 2) * .9 * edge); _over(out, r[6], np.exp(-(e / 1.0) ** 2) * edge)
    rng = np.random.default_rng(653)
    for i in range(12): p = (rng.uniform(0, 1) + f / N) % 1; px, py = 0 - 56 * p, rng.uniform(-19, 19) * (1 + .3 * p); _over(out, r[5], np.clip((1.3 * (1 - p) + .15 - np.hypot(x - px, y - py)) * 2.3, 0, 1) * edge)
    return _done(out, x0, y0, res)

def bethel(f, tint=None):
    """The calf of Bethel rises through the floor on its altar, the fire stands up round it, and it blazes until nothing else can be seen."""
    n = FRAMES["bethel"]; res = 2.5; x0, x1, y0, y1 = -112, 112, -214, 22; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(CALF, tint); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, x0, x1, y0, y1 + 8, 8); fade = 1 - _S((f - n + 5.) / 4.6); im = _load("jeroboam", "idol"); h, w = im.shape[:2]; n1 = np.roll(_noise(H, W, 13 * res, 641, .5), -int(f * 5 * res), 0); n2 = np.roll(_noise(H, W, 30 * res, 642, .6), -int(f * 3 * res), 0); g = np.hypot(x, (y - 5) * 4.2); op = _S((f + 1.) / 4.); rng = np.random.default_rng(643)
    L = 172.; up = 1 - np.exp(-((f + .6) * .5) ** 1.7) if f < 9 else 1.; cy = 8 - L * .78 + L * (1 - up); blaze = _S((f - 9.) / 4.) * fade; _over(out, r[1], np.clip(1.1 - g / (42 + 62 * op), 0, 1) * .85 * fade * edge); cr = _cracks(H, W, x0, y0, res, 0, 7, 11, 104, .16, 644, op); _over(out, r[3], np.clip(_blur(cr, 2.2 * res) * 1.9, 0, .95) * fade * edge); _over(out, r[5], cr * fade * edge)
    th = np.arctan2(y - cy, x); rad = np.hypot(x, y - cy); rays = np.clip(np.sin(th * 14 + f * .16) * 1.4 + np.sin(th * 9 - f * .11) * .8 - .55, 0, 1) * np.exp(-(rad / (60 + 40 * blaze)) ** 2); V = _S((1 - rad / 112) / .6) * edge; _over(out, r[2], np.exp(-(rad / 74) ** 2) * (.30 + .42 * blaze) * up * fade * V); _over(out, r[4], rays * blaze * .85 * V)
    for s in (-1, 1):      # a wall of fire on either side of the altar
        bx = s * (70 - 6 * blaze); ht = (30 + 112 * _S((f - 3.) / 7.)) * (1 + .12 * np.sin(f * 1.1 + s)); u = np.clip((8 - y) / ht, 0, 1.2); wd = 23 * np.clip(1 - u, 0, 1) ** .6 + .5; d = np.abs(x - bx + n2 * 12 * u) / wd; fl = np.clip((1.12 - d) / .6 + .7 * n1 * (.3 + u) - 1.25 * u ** 1.7, 0, 1.2) * np.clip((13 - y - 5 * np.abs(n1)) / 9, 0, 1) * op * fade; _over(out, r[1], np.clip(fl, 0, 1) * .55 * edge); _over(out, _ramp(np.clip(fl * .78 - .12 * u, .05, .9), r), np.clip(fl * 1.3 - .1, 0, 1) * .9 * edge)
    shake = .8 * np.exp(-max(f - 5, 0) / 2.) * np.sin(f * 2.9); b = _put(im, H, W, x0, y0, res, (shake, 8 + L * (1 - up)), L / h, 0., (w * .5, h - 2.)); al = b[..., 3] / 255; mask = np.clip((9 - y) / 2, 0, 1) * fade; _over(out, r[3], np.clip(_blur(al, 3.4 * res) * 1.2, 0, .8) * mask * edge); _over(out, (40, 18, 4), np.clip(_blur(al, .6 * res) * 1.6, 0, 1) * mask * edge); b = _gold(b, 1.08, .05 + .34 * blaze * np.clip((8 - L * .36 - y) / 20, 0, 1)[..., None]); _lay(out, b, mask * edge)
    top = np.clip((8 - L * .40 - y) / 8, 0, 1); _over(out, r[6], al * top * np.exp(-(((x - y * .4) - (-80 + 24 * (f - 6))) / 9) ** 2) * .7 * mask * edge); _over(out, r[5], np.clip(_blur(al * top, 1.2 * res), 0, 1) * (.18 + .5 * np.exp(-((f - 15.) / 2.4) ** 2)) * blaze * edge)
    px, py = 72, 88; ex, ey = (px - w * .5) * L / h + shake, 8 + L * (1 - up) + (py - h + 2) * L / h; _over(out, r[4], np.exp(-(np.hypot(x - ex, y - ey) / 5) ** 2) * blaze * edge); _over(out, r[6], _twinkle(x, y, ex, ey, 16 + 3 * np.sin(f)) * blaze * edge)
    if f < 9:
        _over(out, (196, 158, 104) if not tint else r[2], np.exp(-((x / (48 + 5 * f)) ** 2 + ((y - 5) / (8 + 1.4 * f)) ** 2)) * np.clip(.75 + .45 * n1, 0, 1) * np.exp(-f / 4.5) * edge)
        for i in range(20): vx, vy, z = rng.normal(0, 9), -rng.uniform(9, 22), rng.uniform(1.4, 3.8); _chip(out, x0, y0, res, np.sign(vx) * 34 + vx * f, 4 + vy * f * .8 + 1.1 * f * f, z * 2.2, i + f * .5, i, np.clip((9 - f) / 4, 0, 1) * (y < 9) * edge, (1.15, 1.0, .74))
    else: rng.random(60)
    for i in range(26): p = (rng.uniform(0, 1) + f / 11.) % 1; px, py = rng.uniform(-86, 86) + 8 * np.sin(p * 6 + i), 6 - 196 * p; _over(out, r[5], np.clip((1.7 * (1 - p) + .2 - np.hypot(x - px, y - py)) * 1.8, 0, 1) * op * fade * edge)
    return _done(out, x0, y0, res)
