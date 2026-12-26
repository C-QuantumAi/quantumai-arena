"""Effect sprites painted per pixel (light, noise, soft edges) instead of from shapes: the hand grenade and its blast.
render(kind, frame) -> (RGBA image, axis x, axis y, pixels per game unit)."""
import cv2, numpy as np
from PIL import Image

GRENADE_FRAMES, BLAST_FRAMES = 8, 14

def _over(dst, rgb, a):
    a = a[..., None]; dst[..., :3] = rgb * a + dst[..., :3] * (1 - a); dst[..., 3:] = a + dst[..., 3:] * (1 - a)

def _grenade():
    """A round fragmentation grenade like the one General Theodore holds: olive body with a seam, steel fuze and lever."""
    q, n = 4, 88; S = n * q; yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); out = np.zeros((S, S, 4), np.float32); cx, cy, r = S * .5, S * .59, 21.5 * q
    aa = lambda d: np.clip(.5 - d / 2, 0, 1)
    def poly(pts, w=0):
        m = np.zeros((S, S), np.uint8); p = [np.int32(np.float32(pts) * q)]; cv2.fillPoly(m, p, 255, cv2.LINE_AA)
        if w: cv2.polylines(m, p, True, 255, int(w * q), cv2.LINE_AA)
        return m.astype(np.float32) / 255
    ink = np.float32([14, 16, 12])
    lever = [(40, 10), (62, 13), (66, 20), (70, 44), (66, 45), (61, 23), (42, 21)]; neck = [(36, 18), (52, 18), (54, 32), (34, 32)]; cap = [(33, 11), (47, 8), (52, 19), (34, 20)]
    ell = np.hypot((xx - cx) / 1.0, (yy - cy) / 1.06) - r
    for pts in (lever, neck, cap): _over(out, ink, poly(pts, 4.5))
    _over(out, ink, aa(ell - 2.4 * q))
    grey = lambda g: np.stack([g * 118 + 34, g * 120 + 36, g * 122 + 38], 2)
    _over(out, grey(np.clip(1.15 - (xx / q - 36) / 26, 0, 1) ** 1.4), poly(neck)); _over(out, grey(np.clip(1.1 - np.abs(xx / q - 40) / 12, .1, 1)), poly(cap))
    _over(out, grey(np.clip(1.0 - (yy / q - 10) / 46, .15, 1)), poly(lever))
    nx, ny = (xx - cx) / r, (yy - cy) / (r * 1.06); nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1)); lit = np.clip(-.52 * nx - .60 * ny + .61 * nz, 0, 1)
    rng = np.random.default_rng(3); g = cv2.GaussianBlur(rng.normal(0, 1, (S, S)).astype(np.float32), (0, 0), q * .7); g /= g.std()
    base = np.float32([92, 98, 58]) * (.30 + .90 * lit)[..., None] * (1 + .05 * g)[..., None] + np.float32([210, 214, 160]) * (np.clip(lit, 0, 1) ** 12 * .24)[..., None]
    seam = np.exp(-((yy - cy - 2.5 * q - 9 * q * (1 - nz)) / (1.1 * q)) ** 2); base = base * (1 - .75 * seam)[..., None]
    _over(out, np.clip(base, 0, 255), aa(ell))
    a = out[..., 3:]; rgb = np.where(a > 1e-3, out[..., :3] / np.maximum(a, 1e-3), 0); pm = cv2.resize(np.dstack([rgb * a, a * 255]), (n, n), interpolation=cv2.INTER_AREA)
    return pm

def _noise(shape, cell, seed):
    rng = np.random.default_rng(seed); f = np.zeros(shape, np.float32)
    for k in range(5):
        s = max(1.5, cell / 2 ** k); h, w = int(shape[0] / s) + 3, int(shape[1] / s) + 3; f += cv2.resize(rng.normal(0, 1, (h, w)).astype(np.float32), None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)[:shape[0], :shape[1]] * .55 ** k
    return f / f.std()

_blast = []
def _blasts(res=2.25):
    W, H = int(190 * res), int(170 * res); cx, cy = W / 2, H * .60; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); dx, dy = (xx - cx) / res, (yy - cy) / res
    big, fine = _noise((H + 200, W), 60 * res / 2.25, 11), _noise((H + 200, W), 22 * res / 2.25, 12); ang = np.arctan2(dy, dx); rng = np.random.default_rng(5)
    ramp = np.float32([[18, 14, 13], [70, 22, 10], [190, 52, 10], [250, 128, 24], [255, 206, 92], [255, 247, 214], [255, 255, 250]]); sparks = [(rng.uniform(-3.1, .05), rng.uniform(2.6, 6.2), rng.uniform(.6, 1.5)) for _ in range(34)]
    for f in range(BLAST_FRAMES):
        t = f / (BLAST_FRAMES - 1); roll = int(26 * res * t); n1, n2 = big[60 + roll:60 + roll + H], fine[40 + 2 * roll:40 + 2 * roll + H] if 2 * roll + 40 + H <= H + 200 else fine[:H]
        R = 50 * (1 - (1 - min(1, t * 1.9)) ** 3) + 9 + 8 * t; lift = 16 * t * t; d = np.hypot(dx, (dy + lift) * (1.0 + .10 * t)) / R + .13 * n1 + .06 * n2
        body = np.clip((1.02 - d) / .22, 0, 1); heat = np.clip((1.12 - d * .92) * 1.5 - t * 1.95 + .10 * n2, 0, 1); heat = np.maximum(heat, np.clip(1.4 - f * .75, 0, 1) * np.clip(1.25 - d, 0, 1))
        x = heat * (len(ramp) - 1); i = np.clip(x.astype(int), 0, len(ramp) - 2); fr = (x - i)[..., None]; col = ramp[i] * (1 - fr) + ramp[i + 1] * fr
        smoke = np.float32([58, 53, 50]) * (.75 + .22 * n2 - .25 * dy / 60)[..., None]; col = np.where(heat[..., None] > .14, col, col * (heat / .14)[..., None] + np.clip(smoke, 12, 120) * (1 - heat / .14)[..., None])
        fade = np.clip(1.55 - 1.6 * t, 0, 1); a = body * np.maximum(heat ** .5, .80 * fade) * (1 if t < .55 else np.clip(1 - (t - .55) / .45, 0, 1) ** .8)
        glow = np.exp(-np.hypot(dx, dy) ** 2 / (2 * (R * .80) ** 2)) * np.clip(.75 - t * 1.6, 0, 1) * np.clip(np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy)) / (34 * res), 0, 1); ca = a + glow * (1 - a); col = (col * a[..., None] + np.float32([255, 150, 50]) * (glow * (1 - a))[..., None]) / np.maximum(ca, 1e-3)[..., None]
        pm = np.dstack([np.clip(col, 0, 255) * ca[..., None], ca * 255]).astype(np.float32)
        if f < 10:      # splinters and earth thrown out, falling back
            hot = np.zeros((H, W, 3), np.uint8); al = np.zeros((H, W), np.uint8)
            for th, v, w in sparks:
                p = lambda s: (int((cx + np.cos(th) * v * s * 5.2 * res)), int((cy + (np.sin(th) * v * s * 5.2 + 1.1 * s * s) * res))); s = f * .72 + .7
                cv2.line(al, p(max(0, s - .75)), p(s), int(255 * (1 - f / 11)), max(1, int(w * res * .8)), cv2.LINE_AA)
            sa = cv2.GaussianBlur(al, (0, 0), .5).astype(np.float32)[..., None] / 255; pm = np.dstack([np.float32([255, 214, 120]) * sa, sa * 255]).astype(np.float32) + pm * (1 - sa)
        _blast.append(pm)

def _image(pm):
    a = pm[..., 3:]; rgb = np.where(a > .5, np.clip(pm[..., :3] * 255 / np.maximum(a, .5), 0, 255), 0); return Image.fromarray(np.dstack([rgb, a]).round().clip(0, 255).astype(np.uint8), "RGBA")

def render(kind, frame):
    if kind == "grenade":
        g = _grenade(); n = g.shape[0]; M = cv2.getRotationMatrix2D((n / 2 - .5, n * .54), -360 / GRENADE_FRAMES * frame, .84); return _image(cv2.warpAffine(g, M, (n, n), flags=cv2.INTER_LINEAR)), n // 2, int(n * .54), 4.5
    if not _blast: _blasts()
    pm = _blast[frame]; return _image(pm), pm.shape[1] // 2, int(pm.shape[0] * .60), 2.25

def pistol():
    """A dark steel sidearm in the inked style of the pose sheets, pointing right: (premultiplied float image, x and y of
    the top rear corner of the slide). 1 px = 1 px of a fighter drawn 640 px tall."""
    q, W, H = 6, 100, 94; S = lambda pts: [np.int32(np.float32(pts) * q)]; yy, xx = np.mgrid[0:H * q, 0:W * q].astype(np.float32) / q; out = np.zeros((H * q, W * q, 4), np.float32)
    def mask(pts, grow=0.):
        m = np.zeros(out.shape[:2], np.uint8); cv2.fillPoly(m, S(pts), 255, cv2.LINE_AA)
        if grow: cv2.polylines(m, S(pts), True, 255, int(2 * grow * q), cv2.LINE_AA)
        return m.astype(np.float32) / 255
    slide = [(10, 12), (14, 9), (80, 9), (84, 11), (84, 27), (10, 27)]; frame = [(12, 26), (76, 26), (76, 33), (52, 34), (30, 40), (14, 36)]
    grip = [(13, 32), (34, 32), (28, 82), (4, 81), (9, 48)]; guard = [(34, 32), (56, 32), (54, 45), (48, 49), (34, 47)]; hole = [(37, 35), (51, 35), (50, 43), (46, 45), (37, 44)]
    sight = [(13, 5), (18, 5), (18, 10), (12, 10)]; front = [(77, 5), (80, 5), (81, 10), (76, 10)]; parts = [grip, guard, frame, slide, sight, front]; ink = np.float32([13, 15, 18])
    for p in parts: _over(out, ink, mask(p, 2.1))
    out *= (1 - mask(hole))[..., None]; _over(out, ink, np.clip(mask(hole, 1.6) - mask(hole), 0, 1)); shade = lambda a, b, c: np.float32(b) * (1 - a[..., None]) + np.float32(c) * a[..., None]
    for p, a, lo, hi in ((guard, np.clip((46 - yy) / 14, 0, 1), (40, 44, 50), (74, 80, 88)), (grip, np.clip((30 - xx) / 24, 0, 1), (34, 32, 32), (66, 62, 60)), (frame, np.clip((38 - yy) / 12, 0, 1), (44, 48, 54), (82, 88, 96)),
                         (slide, np.clip((27 - yy) / 17, 0, 1) ** 1.3, (62, 68, 76), (138, 146, 156)), (sight, yy * 0, (60, 64, 70), (0, 0, 0)), (front, yy * 0, (60, 64, 70), (0, 0, 0))):
        _over(out, shade(a, lo, hi), mask(p) * (1 - mask(hole)) if p is guard else mask(p))
    line = lambda a, b, col, w, al: _over(out, np.float32(col), cv2.line(np.zeros(out.shape[:2], np.uint8), tuple(int(v * q) for v in a), tuple(int(v * q) for v in b), 255, max(1, int(w * q)), cv2.LINE_AA).astype(np.float32) / 255 * al)
    line((15, 10.6), (80, 10.6), (214, 222, 232), 1.2, .8); line((11, 26.6), (83, 26.6), ink, 1.2, .9); line((44, 13), (60, 13), (24, 27, 31), 5, .55)
    for i in range(5): line((15 + 2.6 * i, 13), (14 + 2.6 * i, 25), (22, 25, 29), .9, .8)
    for i in range(8): line((11 - .6 * i, 40 + 5 * i), (31 - .6 * i, 38 + 5 * i), (18, 17, 17), 1, .6)
    a = out[..., 3:]; return cv2.resize(np.dstack([np.where(a > 1e-3, out[..., :3] / np.maximum(a, 1e-3), 0) * a, a * 255]), (W, H), interpolation=cv2.INTER_AREA), 10, 9
