"""Light and fire painted per pixel for the archangels: the herald's call and the trumpet blast (Gabriel), the breath of
life (Raphael), the fireball and the jet of fire (Uriel); the stone and the burning mark of Cain; the rune wave of Nephilim; the
surge of Bulwark; the arrows of light of Cipher; the data packets of AXIS.
render(kind, frame, tint) -> (RGBA image, axis x, axis y, pixels per game unit). frame >= 100: the wide one of a finisher.
A fighter uses them through "paint" in his spec: {"orb": "fireball", "beam": "firebeam"}."""
import cv2, numpy as np
from hexfx import _ramp, _tinted, _noise, _grid, _over, _done, _poly
N = 8
FIRE = np.float32([[36, 4, 0], [150, 26, 2], [232, 76, 8], [255, 142, 28], [255, 204, 84], [255, 240, 176], [255, 255, 246]])
GOLD = np.float32([[60, 30, 0], [150, 84, 12], [226, 150, 40], [255, 198, 84], [255, 228, 148], [255, 246, 212], [255, 255, 250]])
LIFE = np.float32([[2, 40, 14], [16, 104, 44], [60, 176, 84], [128, 224, 122], [206, 248, 160], [244, 255, 214], [255, 255, 250]])
BOX = dict(hornblast=(-10, -20, 262, 46), firebeam=(-10, -17, 258, 17))      # where a beam hits (units from its start)
BIG = dict(hornblast=(-10, -34, 300, 80))
_r = lambda ramp, tint: _tinted(tint) if tint else ramp

def fireball(f, tint=None):
    """A ball of fire flying right, its flames streaming behind."""
    res = 3.0; x, y, H, W = _grid(-52, 28, -25, 25, res); r = _r(FIRE, tint); roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1)
    big, fine = roll(_noise(H, W, 20 * res, 3, .6), 1), roll(_noise(H, W, 8 * res, 4, .55), 2); t = np.clip((8 - x) / 56, 0, 1); yw = y + big * 5.6 * t + fine * 2.6 * t
    w = np.where(x > 8, np.sqrt(np.clip(225 - (x - 8) ** 2, 0, None)), 15 * (1 - t) ** .62 + 1.5 * (1 - t)); d = np.abs(yw) / np.maximum(w, .1)
    flame = np.clip((1.12 - d) / .5 + .32 * fine * (.3 + t) - .62 * t, 0, 1.3); out = np.zeros((H, W, 4), np.float32)
    edge = np.clip(np.minimum(np.minimum(x + 52, 28 - x), np.minimum(y + 25, 25 - y)) / 8, 0, 1); _over(out, r[2], np.exp(-(((x + 2) / 25) ** 2 + (y / 14) ** 2)) * .6 * edge)
    core = np.hypot(x - 8, y * 1.05); heat = np.clip(.34 + .46 * np.clip(1 - d, 0, 1) + .15 * fine + .09 * big - .26 * t + .42 * np.clip(1.15 - core / 11, 0, 1), .1, 1)
    _over(out, _ramp(np.minimum(flame * .95, heat), r), np.clip(flame * 2.1, 0, 1) * edge); return _done(out, -52, -25, res)

def firebeam(f, tint=None):
    """A jet of fire roaring out to the right."""
    res = 2.6; x0, x1, y0, y1 = -16, 284, -36, 34; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(FIRE, tint); roll = lambda a, s: np.roll(a, int(round(W * f * s / N)), 1)
    big, fine = roll(_noise(H, W, 34 * res, 11, .5), 1), roll(_noise(H, W, 11 * res, 12, .45), 2); t = np.clip(x / 262, 0, 1); grow = np.clip((x + 9) / 30, 0, 1) ** .6
    w = grow * (8.5 + 10 * t ** .7); yw = y + (big * 5.5 + fine * 1.8) * np.clip(x / 60, 0, 1) + 3.0 * t; d = np.abs(yw) / np.maximum(w, .1); end = np.clip((272 + big * 10 + fine * 6 - x) / 46, 0, 1)
    flame = np.clip((1.18 - d) / .46 + .42 * fine * (.25 + t), 0, 1.4) * end * (grow > 0); out = np.zeros((H, W, 4), np.float32); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 9, 0, 1)
    _over(out, r[2], np.exp(-(y / (w + 2)) ** 2) * .42 * end * np.clip((x + 14) / 16, 0, 1) * edge); heat = np.clip(.36 + .56 * np.clip(1.05 - d, 0, 1) + .15 * fine + .08 * big - .22 * t, .12, 1)
    _over(out, _ramp(np.minimum(flame * .95, heat), r), np.clip(flame * 2, 0, 1) * edge); _over(out, r[6], np.exp(-((x / 13) ** 2 + (y / 9) ** 2)) * .95 * edge); return _done(out, x0, y0, res)

def _arcs(x, y, f, gap, reach, half, drop, thick):
    """Rings of sound opening out from (0, 0): brightness of the rings and of the air between them."""
    rad = np.hypot(x, y); a = np.arctan2(y - drop * np.clip(rad / reach, 0, 1), np.maximum(x, .01)); u = np.abs(a) / half; side = np.clip((1.06 - u) / .22, 0, 1)
    ph = (rad / gap - f / N) % 1; near = np.minimum(ph, 1 - ph) * gap; fade = np.clip(1.08 - rad / reach, 0, 1) ** .55 * np.clip((x + 2) / 6, 0, 1); w = thick * (1 + rad / reach)
    return np.exp(-(near / w) ** 2) * side * fade * (1 - .45 * u ** 2), side * fade, u, rad, fade

def hornblast(f, tint=None, big=False):
    """The blast of a trumpet: golden rings of sound in a widening cone of light."""
    res = 1.9 if big else 2.4; k = 1.35 if big else 1.0; x0, x1, y0, y1 = -14, 316 if big else 278, -66 * k, 96 * k; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(GOLD, tint); out = np.zeros((H, W, 4), np.float32); reach = x1 - 6
    ring, air, u, rad, fade = _arcs(x, y, f, 38 * k, reach, .27 * k, 22 * k, 2.7 * k); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 10, 0, 1)
    rays = np.clip(np.cos(u * 9.5) * 1.3 - .55, 0, 1) * air; _over(out, r[2], air * .30 * edge); _over(out, r[4], rays * .26 * edge); _over(out, r[3], np.clip(ring * 1.5, 0, 1) * .85 * edge); _over(out, _ramp(.55 + .45 * ring, r), ring ** 2.2 * edge)
    core = np.exp(-(y / (5.5 * k)) ** 2) * np.clip(1 - x / (110 * k), 0, 1) * np.clip((x + 6) / 8, 0, 1); _over(out, r[5], core * .8 * edge); _over(out, r[6], np.exp(-((x / (12 * k)) ** 2 + (y / (11 * k)) ** 2)) * .95 * edge); return _done(out, x0, y0, res)

def herald(f, tint=None):
    """The herald's call: a pulse of sound flying right, crescent behind crescent."""
    res = 3.6; x0, x1, y0, y1 = -40, 30, -34, 34; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(GOLD, tint); out = np.zeros((H, W, 4), np.float32); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 7, 0, 1); beat = np.sin(f / N * 2 * np.pi)
    _over(out, r[2], np.exp(-(((x - 4) / 22) ** 2 + (y / 21) ** 2)) * .5 * edge)
    for i, (cx, R, w) in enumerate(((-24, 46 + beat, 3.1), (-30, 41 - beat * .7, 2.4), (-34, 34 + beat * .5, 1.8), (-37, 26, 1.3))):
        a = np.arctan2(y, x - cx); c = np.clip(1.05 - np.abs(a) / (.62 - i * .05), 0, 1) ** .6; b = np.exp(-((np.hypot(x - cx, y) - R) / (w * c + .2)) ** 2) * (c > 0) * (1 - .17 * i); _over(out, r[3], np.clip(b * 1.5, 0, 1) * .65 * edge); _over(out, _ramp(.6 + .4 * b, r), b ** 1.8 * edge)
    spark = np.exp(-(y / 1.6) ** 2) * np.clip(1 - np.abs(x - 14) / 16, 0, 1) + np.exp(-((x - 14) / 1.6) ** 2) * np.clip(1 - np.abs(y) / 20, 0, 1); _over(out, r[6], np.clip(spark, 0, 1) * (.75 + .2 * beat) * edge); return _done(out, x0, y0, res)

def lifelight(f, tint=None):
    """The breath of life: a ball of green light, ribbons and leaves turning round it."""
    res = 3.6; x0, x1, y0, y1 = -40, 30, -29, 29; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(LIFE, tint); out = np.zeros((H, W, 4), np.float32); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 6, 0, 1); rad = np.hypot(x, y); a = np.arctan2(y, x); q = f / N * 2 * np.pi
    tail = np.exp(-(y / (9 * np.clip(1 + x / 40, .05, 1))) ** 2) * np.clip(1 + x / 38, 0, 1) * (x < 4) * (.8 + .2 * np.sin(x * .5 + q)); _over(out, r[2], tail * .55 * edge); _over(out, r[3], np.exp(-(rad / 17) ** 2) * .7 * edge)
    for k in range(2):
        s = np.abs(((a - rad * .16 - q / 2 - k * np.pi + np.pi) % (2 * np.pi)) - np.pi) * rad; _over(out, r[4], np.exp(-(s / 2.1) ** 2) * np.clip((21 - rad) / 7, 0, 1) * np.clip(rad / 6, 0, 1) * .85 * edge)
    _over(out, r[5], np.clip((10.5 - rad) / 3.2, 0, 1) * .9 * edge); _over(out, r[6], np.clip((7 - rad) / 3.2, 0, 1) * edge)
    for k in range(5):      # leaves: an outline, two halves and a bright vein
        t = q / 5 + k * 2 * np.pi / 5; cx, cy = 19 * np.cos(t), 17 * np.sin(t); d = t + np.pi / 2 + .35; u, v = (x - cx) * np.cos(d) + (y - cy) * np.sin(d), -(x - cx) * np.sin(d) + (y - cy) * np.cos(d); w = 2.9 * np.clip(1 - (u / 6.4) ** 2, 0, 1) ** .8
        m = np.clip((w - np.abs(v)) * 1.6 + .25, 0, 1) * (np.abs(u) < 6.4); _over(out, r[0], np.clip((w + .8 - np.abs(v)) * 1.6, 0, 1) * (np.abs(u) < 6.9) * (w > 0)); _over(out, np.where((v > 0)[..., None], r[2], r[3]), m); _over(out, r[5], np.exp(-(v / .45) ** 2) * m * .8)
    return _done(out, x0, y0, res)

DUST = np.float32([[30, 20, 12], [74, 52, 34], [122, 92, 62], [166, 134, 96], [206, 178, 138], [232, 212, 180], [250, 240, 222]])
BLOOD = np.float32([[24, 0, 0], [96, 4, 4], [176, 14, 10], [236, 40, 22], [255, 112, 64], [255, 196, 150], [255, 246, 236]])
FRAMES = dict(mark=16)      # effects that play once instead of looping
TICKS = dict(mark=3)

def stone(f, tint=None):
    """A stone from the field (Cain), tumbling, with dust torn off behind it. In an edition the dust glows."""
    res = 3.6; x0, x1, y0, y1 = -46, 24, -22, 22; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(DUST, tint); out = np.zeros((H, W, 4), np.float32); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 6, 0, 1)
    roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1); big = roll(_noise(H, W, 15 * res, 31, .7), 1); t = np.clip((4 - x) / 48, 0, 1); d = np.abs(y + big * 4 * t) / (11 * (1 - t) ** .5 + 1.5); puff = np.clip((1.1 - d) / .7 + .34 * big, 0, 1) * (1 - t) ** 1.1 * np.clip((5 - x) / 8, 0, 1)
    _over(out, _ramp(np.clip(.52 + .16 * big, 0, 1), r), puff * (.8 if tint else .62) * edge); a = f / N * 2 * np.pi; u, v = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a)
    rad, th = np.hypot(u, v), np.arctan2(v, u)      # its own shape turns with it, the light stays where it is
    R = 11.2 + 1.1 * np.cos(2 * th + .5) + .8 * np.cos(3 * th + 2) + .55 * np.cos(5 * th + 1) + .3 * np.cos(9 * th); body = np.clip((R - rad) * res * .8, 0, 1); ink = np.clip((R + 1 - rad) * res * .8, 0, 1)
    bump = sum(q * np.sin(u * fx + v * fy + ph) for fx, fy, ph, q in ((.55, .3, 0, .9), (-.35, .62, 2, .9), (1.1, -.7, 1, .5), (.8, 1.4, 4, .4), (2.3, .9, 3, .2), (-1.7, 2.4, 5, .2))); z = np.sqrt(np.clip(R ** 2 - rad ** 2, .5, None)) + np.floor(bump * 1.6) / 1.6 * 1.5
    gy, gx = np.gradient(z, 1 / res); nz = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1); g = np.clip((.52 * gx + .72 * gy + .62) * nz * .95 + .20, 0, 1)[..., None]; _over(out, (20, 14, 10), ink * edge)
    _over(out, np.float32([44, 36, 31]) * (1 - g) + np.float32([214, 196, 168]) * g, body); return _done(out, x0, y0, res)

RUNE = np.float32([[30, 12, 4], [120, 52, 14], [204, 104, 30], [246, 164, 62], [255, 210, 126], [255, 240, 204], [255, 253, 244]])
GLYPHS = (((0, -7, 4, -2), (4, -2, 0, 3), (0, 3, -4, -2), (-4, -2, 0, -7), (0, 3, 0, 7)), ((-4, -6, 4, -6), (-4, -6, -4, 6), (4, -6, 4, 6), (0, -1, 0, 3)), ((-4, -6, 0, -2), (0, -2, 4, -6), (-4, 1, 0, 5), (0, 5, 4, 1)))      # invented carvings, not letters of any real rune row
def runewave(f, tint=None):
    """The cut of a runed greatsword sent forward (Nephilim): a crescent of amber light, its runes burning behind it."""
    res = 3.3; x0, x1, y0, y1 = -50, 26, -43, 43; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(RUNE, tint); out = np.zeros((H, W, 4), np.float32); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 7, 0, 1); q = f / N * 2 * np.pi
    roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1); big, fine = roll(_noise(H, W, 13 * res, 51, .35), 1), roll(_noise(H, W, 5 * res, 52, .3), 2); beat = np.sin(q)
    front = 16 - y ** 2 / (74 + 3 * beat); tip = np.clip(1.04 - (np.abs(y) / 38) ** 2.2, 0, 1); u = front - x      # u: how far behind the cutting edge
    thick = 11.5 * tip + .01; blade = np.clip(u * 1.4 + .6, 0, 1) * np.clip((thick - u) / 3.4, 0, 1) * (tip > .02); trail = np.exp(-np.clip(u, 0, None) / (17 * tip + 1)) * (u > -.5) * tip * np.clip(.62 + .34 * big + .22 * fine, 0, 1.2)
    _over(out, r[1], np.exp(-(np.clip(u - 5, 0, None) / 20) ** 2) * np.exp(-(np.clip(-u, 0, None) / 5) ** 2) * tip ** .6 * .5 * edge); _over(out, r[2], trail * .8 * edge); heat = np.clip(.93 - .52 * u / thick + .07 * fine, .3, 1); _over(out, _ramp(heat, r), blade * edge)
    _over(out, r[6], np.exp(-((u - .9) / 1.15) ** 2) * tip ** .5 * edge)
    for k, g in enumerate(GLYPHS):
        cy = (k - 1) * 19; cx = 16 - cy ** 2 / 74 - 23 - (k % 2) * 2 + 1.3 * np.sin(q + k * 2.1); d = np.full((H, W), 99., np.float32)
        for ax, ay, bx, by in g:
            ax, ay, bx, by = (v * 1.06 for v in (ax, ay, bx, by)); t = np.clip(((x - cx - ax) * (bx - ax) + (y - cy - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1); d = np.minimum(d, np.hypot(x - cx - ax - t * (bx - ax), y - cy - ay - t * (by - ay)))
        lit = .88 + .12 * np.sin(q + k * 1.7); _over(out, r[0], np.exp(-(d / 3.1) ** 2) * .55 * edge); _over(out, r[3], np.exp(-(d / 1.9) ** 2) * .85 * lit * edge); _over(out, r[6], np.clip(1.5 - d * 1.35, 0, 1) * lit * edge)
    return _done(out, x0, y0, res)

BOLT = np.float32([[2, 12, 34], [6, 46, 104], [18, 104, 190], [54, 168, 240], [128, 216, 255], [206, 242, 255], [255, 255, 255]])

def _bolt(pts, H, W, x0, y0, res, rng, rough, w):
    """A jagged stroke of lightning through `pts` (units), thinner towards its end -> 0-1 mask."""
    p = [np.float32(q) for q in pts]
    for k in range(4):      # break every piece in the middle and push the break sideways
        q = [p[0]]
        for a, b in zip(p[:-1], p[1:]):
            v = b - a; q += [(a + b) / 2 + np.float32([-v[1], v[0]]) * rng.uniform(-rough, rough), b]
        p = q
    m = np.zeros((H, W), np.uint8); z = [tuple(int(c) for c in ((q - [x0, y0]) * res * 16).round()) for q in p]; n = len(z) - 1
    for i in range(n): cv2.line(m, z[i], z[i + 1], 255, max(1, int(round(w * res * (1 - .6 * i / n)))), cv2.LINE_AA, 4)
    return m.astype(np.float32) / 255

def surge(f, tint=None):
    """The charge of Bulwark's hammer running along the ground: bolts leap up at its front and crawl along the floor behind it."""
    res = 3.6; x0, x1, y0, y1 = -62, 42, -46, 27; floor = 18; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(BOLT, tint); out = np.zeros((H, W, 4), np.float32); rng = np.random.default_rng(700 + f)
    edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 6, 0, 1); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1)
    fine = roll(_noise(H, W, 9 * res, 61, .5), 1); back = np.clip(1 + (x - 8) / 62, 0, 1) * np.clip((30 - x) / 12, 0, 1)
    _over(out, r[1], np.exp(-((y - floor) / 5.5) ** 2) * back * .75 * edge); _over(out, r[3], np.exp(-((y - floor + 1) / 2.4) ** 2) * back * np.clip(.7 + .3 * fine, 0, 1) * edge)      # the floor lights up under it
    wall = np.clip((floor + 1 - y) / 50, 0, 1); lean = x - 9 - 7 * wall; _over(out, r[2], np.exp(-(lean / (15 * (1 - .55 * wall))) ** 2) * (y < floor + 2) * (1 - wall) ** 1.1 * np.clip(.62 + .3 * fine, 0, 1) * edge)
    main, thin = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
    for k, (bx, top, w) in enumerate(((12, 40, 1.5), (2, 31, 1.15), (21, 25, 1.0), (-11, 19, .8))):      # standing bolts, tallest in front
        up = top * (.78 + .22 * np.sin(q * 2 + k * 2.3)); b = _bolt([(bx, floor), (bx + 4 + rng.uniform(-3, 3), floor - up * .5), (bx + 9 + rng.uniform(-5, 5), floor - up)], H, W, x0, y0, res, rng, .30, w); main = np.maximum(main, b)
        s = rng.uniform(.35, .65); a = np.float32([bx + 4 * s, floor - up * s]); thin = np.maximum(thin, _bolt([a, a + [rng.choice([-1, 1]) * rng.uniform(7, 13), -rng.uniform(4, 11)]], H, W, x0, y0, res, rng, .34, .55))
    for k in range(3):      # and what crawls along the floor behind them
        a = rng.uniform(-8, 6); b = _bolt([(a, floor - 1), (a - 20, floor - 1 - rng.uniform(1, 7)), (a - rng.uniform(36, 50), floor + rng.uniform(-3, 2))], H, W, x0, y0, res, rng, .16, .8); thin = np.maximum(thin, b)
    blur = lambda m, s: cv2.GaussianBlur(m, (0, 0), s * res)
    _over(out, r[2], np.clip(blur(main, 4.2) * 3.2 + blur(thin, 3) * 1.6, 0, .85) * edge); _over(out, r[4], np.clip(blur(main, 1.5) * 2.4 + blur(thin, 1.1) * 1.5, 0, .95) * edge); _over(out, r[5], np.clip(thin * 1.2, 0, 1) * edge); _over(out, r[6], np.clip(main * 1.15, 0, 1) * edge)
    _over(out, r[6], np.exp(-(((x - 12) / 12) ** 2 + ((y - floor + 1) / 3.2) ** 2)) * .95 * edge)
    for k in range(7):      # sparks thrown up
        px, py = rng.uniform(-34, 26), floor - rng.uniform(4, 40); _over(out, r[6], np.clip(1.6 - np.hypot(x - px, y - py) * 1.7, 0, 1) * edge)
    return _done(out, x0, y0, res)

QUAKE = 14      # frames of a hammer blow on the ground

def quake(f, tint=None, charge=None):
    """A blow that breaks the ground: cracks run out, dust is thrown up in a ring and lumps of rock fly and fall back.
    `charge` = colours of the light that burns in the cracks (the hammer of Bulwark)."""
    import dustforge
    res = 2.8; x0, x1, y0, y1 = -124, 124, -70, 22; x, y, H, W = _grid(x0, x1, y0, y1, res); out = np.zeros((H, W, 4), np.float32); t = (f + 1) / QUAKE; rng = np.random.default_rng(41); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 7, 0, 1)
    px = lambda p: [tuple(int(v) for v in ((np.float32(q) - [x0, y0]) * res * 16).round()) for q in p]
    grow, fade = min(1, (f + 1) / 4), np.clip((1 - t) * 2.2, 0, 1); m, tips = np.zeros((H, W), np.uint8), []
    for k in range(11):     # cracks, seen flat on the floor, forking once
        a = (k + rng.uniform(-.3, .3)) * 2 * np.pi / 11; L = rng.uniform(34, 66); side = rng.uniform(-1, 1); p = [np.float32([0, 0])]
        for s in range(1, 7): b = a + side * .22 * np.sin(s * 1.7) + rng.uniform(-.28, .28); p.append(p[-1] + np.float32([np.cos(b), np.sin(b) * .2]) * L / 6)
        q = px(p[:1 + max(1, int(round(6 * grow)))])
        for i in range(len(q) - 1): cv2.line(m, q[i], q[i + 1], 255, max(1, int(round(res * 1.15 * (1 - i / 7)))), cv2.LINE_AA, 4)
        fork = p[3] + np.float32([np.cos(a + .7 * np.sign(side)), np.sin(a + .7 * np.sign(side)) * .2]) * L * .3; tips.append(p[-1])
        if grow > .6: g = px([p[3], fork]); cv2.line(m, g[0], g[1], 255, 1, cv2.LINE_AA, 4)
    crack = m.astype(np.float32) / 255; blur = lambda s: cv2.GaussianBlur(crack, (0, 0), s * res); pit = np.clip(1.15 - np.hypot(x / 19, y / 4.4), 0, 1) * grow
    _over(out, (34, 26, 20), np.clip(blur(1.1) * 1.3 + pit * .8, 0, .72) * fade * edge); _over(out, (12, 8, 6), np.clip(crack * 1.2, 0, 1) * fade * edge)
    if charge is not None:
        c = np.clip(1.25 - t * 1.5, 0, 1); _over(out, charge[2], np.clip(blur(3.2) * 3.0 + pit * .5, 0, .8) * c * edge); _over(out, charge[4], np.clip(blur(.9) * 1.7, 0, .95) * c * edge); _over(out, charge[6], np.clip(crack * 1.1 + pit ** 2 * .8, 0, 1) * c * edge)
    old, dustforge.RES = dustforge.RES, res; ring, ax, ay, _ = dustforge.ring(f, QUAKE, 16, 104, 30); dustforge.RES = old      # dust, laid over the cracks
    r = np.asarray(ring).astype(np.float32); u, v = int(round(-x0 * res)) - ax, int(round(-y0 * res)) - ay; a = np.zeros((H, W), np.float32); c3 = np.zeros((H, W, 3), np.float32)
    sx, sy, dx, dy = max(0, -u), max(0, -v), max(0, u), max(0, v); h, w = min(r.shape[0] - sy, H - dy), min(r.shape[1] - sx, W - dx); a[dy:dy + h, dx:dx + w] = r[sy:sy + h, sx:sx + w, 3] / 255; c3[dy:dy + h, dx:dx + w] = r[sy:sy + h, sx:sx + w, :3]; _over(out, c3, a * edge)
    if charge is not None and f < 8:
        z = np.random.default_rng(900 + f); arcs = np.zeros((H, W), np.float32)
        for k in range(5): p = tips[int(z.integers(len(tips)))] * z.uniform(.2, .75); up = z.uniform(16, 44) * (1 - f / 9); arcs = np.maximum(arcs, _bolt([p, p + [z.uniform(-6, 6), -up * .5], p + [z.uniform(-12, 12), -up]], H, W, x0, y0, res, z, .3, 1.1))
        g = cv2.GaussianBlur(arcs, (0, 0), 3 * res); _over(out, charge[2], np.clip(g * 3.4, 0, .85) * edge); _over(out, charge[4], np.clip(cv2.GaussianBlur(arcs, (0, 0), 1.1 * res) * 2.2, 0, .95) * edge); _over(out, charge[6], arcs * edge)
    for k in range(17):     # lumps of the broken floor
        X, vx, vy, R, spin, a0 = rng.uniform(-20, 20), rng.uniform(-6.2, 6.2), -rng.uniform(5.5, 13.5), rng.uniform(1.5, 4.4), rng.uniform(-.5, .5), rng.uniform(0, 6); n = int(rng.integers(6, 9)); rad = R * rng.uniform(.72, 1.15, n); T = f + .6
        cx, cy = X + vx * T * .85, min(3.0, vy * T + .5 * 2.1 * T * T); ang = a0 + spin * (T if cy < 3 else 6) + np.arange(n) * 2 * np.pi / n; q = np.stack([cx + rad * np.cos(ang), cy + rad * np.sin(ang) * .9], 1); mid = np.float32([cx - R * .12, cy - R * .16]); al = np.clip((1 - t) * 3.2, 0, 1)
        _over(out, (22, 17, 14), cv2.dilate(_poly((H, W), q, x0, y0, res), np.ones((3, 3), np.uint8)) * al * edge)
        for i in range(n):      # every side catches the light its own way
            e = (q[i] + q[(i + 1) % n]) / 2 - mid; lit = np.clip(.5 - .5 * (e[0] * .45 + e[1] * .9) / (np.hypot(*e) + 1e-3), 0, 1); _over(out, np.float32([58, 48, 42]) * (1 - lit) + np.float32([186, 168, 146]) * lit, _poly((H, W), [q[i], q[(i + 1) % n], mid], x0, y0, res) * al * edge)
    return _done(out, x0, y0, res)

def quakebolt(f, tint=None):
    """The same blow struck by a charged hammer: lightning in the cracks."""
    return quake(f, tint, _r(BOLT, tint))

def lightarrow(f, tint=None):
    """An arrow of light from Cipher's bow, flying right: a white-hot shaft in a sheath of blue, sparks torn off behind it."""
    res = 3.8; x0, x1, y0, y1 = -46, 34, -15, 15; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(BOLT, tint); out = np.zeros((H, W, 4), np.float32); rng = np.random.default_rng(810 + f)
    edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 6, 0, 1); fine = np.roll(_noise(H, W, 8 * res, 81, .4), -int(round(W * f * 2 / N)), 1); back = np.clip((x + 44) / 34, 0, 1) * np.clip((28 - x) / 8, 0, 1); beat = 1 + .12 * np.sin(f / N * 4 * np.pi)
    _over(out, r[2], np.exp(-(y / (4.6 * beat)) ** 2) * back * np.clip(.62 + .2 * fine, 0, 1) * edge); _over(out, r[3], np.exp(-(np.hypot((x - 19) / 1.35, y) / 7.5) ** 2) * .7 * edge)
    shaft = _poly((H, W), [(-34, -.75), (15, -.9), (15, .9), (-34, .75)], x0, y0, res); head = _poly((H, W), [(30, 0), (12, -5.4), (15.5, 0), (12, 5.4)], x0, y0, res)
    fins = np.zeros((H, W), np.float32)
    for k in range(3):
        a = -32 + 4.6 * k
        for s in (-1, 1): fins = np.maximum(fins, _poly((H, W), [(a, 0), (a - 5, 3.9 * s), (a - 2.6, 3.9 * s), (a + 2.6, 0)], x0, y0, res))
    blur = lambda m, s: cv2.GaussianBlur(m, (0, 0), s * res); solid = np.maximum(np.maximum(shaft, head), fins)
    _over(out, r[4], np.clip(blur(solid, .75) * 1.9, 0, .95) * edge); _over(out, r[5], fins * edge); _over(out, r[6], np.maximum(shaft, head) * edge); _over(out, r[4], np.clip(head - _poly((H, W), [(26.5, 0), (15, -3.2), (17.5, 0), (15, 3.2)], x0, y0, res), 0, 1) * .75 * edge)
    for k in range(3):      # lightning licking round the shaft
        a = rng.uniform(-30, 10); s = rng.choice([-1, 1]); b = _bolt([(a, 0), (a - rng.uniform(4, 9), s * rng.uniform(4, 8)), (a - rng.uniform(12, 20), s * rng.uniform(2, 9))], H, W, x0, y0, res, rng, .3, .6); _over(out, r[3], np.clip(blur(b, .9) * 2, 0, .8) * edge); _over(out, r[6], b * .9 * edge)
    return _done(out, x0, y0, res)

def arrowfall(f, tint=None):
    """The same arrow, falling from the sky."""
    im, ax, ay, res = lightarrow(f, tint); return im.rotate(-90, expand=True), im.height - 1 - ay, ax, res

def packet(f, tint=None):
    """Packets of data cut loose by AXIS: a burning wire cube tumbling forward, smaller ones and streams of code behind it."""
    res = 3.6; x0, x1, y0, y1 = -58, 30, -29, 29; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(BOLT, tint); out = np.zeros((H, W, 4), np.float32); rng = np.random.default_rng(83)
    edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 6, 0, 1); q = f / N * 2 * np.pi; blur = lambda m, s: cv2.GaussianBlur(m, (0, 0), s * res)
    tail = np.clip(1 + (x - 4) / 58, 0, 1) * (x < 6); _over(out, r[3], np.exp(-(np.hypot(x - 5, y) / 15) ** 2) * .5 * edge); _over(out, r[2], np.exp(-(y / (11 * np.clip(tail, .15, 1))) ** 2) * tail * .5 * edge)
    code = np.zeros((H, W), np.uint8)
    for k in range(13):     # streams of code: short dashes running back
        yy = -15 + k * 2.5; shift = (f / N * 24 + k * 7.3) % 24
        for j in range(5):
            a = -4 - j * 12 - shift + 12; L = (3, 5.5, 2, 7)[(j + k) % 4]
            if a > 2: continue
            p = [tuple(int(v * 16) for v in ((np.float32(z) - [x0, y0]) * res)) for z in ((a, yy), (a - L, yy))]; cv2.line(code, p[0], p[1], 255, max(1, int(res * .5)), cv2.LINE_AA, 4)
    code = code.astype(np.float32) / 255 * np.clip(1 + (x + 4) / 50, 0, 1); _over(out, r[4], np.clip(blur(code, .8) * 1.6, 0, .8) * edge); _over(out, r[5], code * .9 * edge)
    def cube(cx, cy, R, a, b):
        v = np.float32([(i, j, k) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]) * R / 1.732; ca, sa, cb, sb = np.cos(a), np.sin(a), np.cos(b), np.sin(b)
        X, Y, Z = v[:, 0] * ca + v[:, 2] * sa, v[:, 1], -v[:, 0] * sa + v[:, 2] * ca; Y, Z = Y * cb - Z * sb, Y * sb + Z * cb; P = np.stack([cx + X, cy + Y], 1); hull = cv2.convexHull(np.float32(P))[:, 0]
        m = np.zeros((H, W), np.uint8); s = ((P - [x0, y0]) * res * 16).astype(int)
        for i in range(8):
            for j in range(i + 1, 8):
                if bin(i ^ j).count("1") == 1: cv2.line(m, tuple(map(int, s[i])), tuple(map(int, s[j])), int(150 + 105 * np.clip((Z[i] + Z[j]) / (2 * R) + .5, 0, 1)), max(1, int(round(res * R / 13))), cv2.LINE_AA, 4)
        return _poly((H, W), hull, x0, y0, res), m.astype(np.float32) / 255
    for cx, cy, R, w in ((-34, -8, 4.2, 1), (-27, 10, 5, 2), (-17, -13, 5.6, 1), (-14, 4, 6.4, 2), (6, 0, 15, 1)):      # a quarter turn per loop looks the same, so they tumble without a jump
        cy += 1.6 * np.sin(q * w + cx); face, wire = cube(cx, cy, R, q / 4 * w + cx, .5 + .25 * np.sin(q)); _over(out, r[2], np.clip(blur(wire, 2.2) * 2.6, 0, .8) * edge); _over(out, r[1], face * .55 * edge); _over(out, r[3], np.clip(face * .5 * (.6 + .4 * np.sin(y * 1.9 + q * 2)), 0, 1) * edge)
        _over(out, r[4], np.clip(blur(wire, .7) * 1.8, 0, .95) * edge); _over(out, r[6], np.clip(wire * 1.05, 0, 1) * edge)
    _over(out, r[6], np.exp(-(np.hypot(x - 6, y) / 4.2) ** 2) * .95 * edge); return _done(out, x0, y0, res)

def _mark(x, y, w):
    """How close a point is to the lines of Cain's mark, as it is cut into his forehead: a ring with a bar in it and seven hooked rays."""
    rad, a = np.hypot(x, y), np.arctan2(y, x); line = np.exp(-(((rad - 13) / w) ** 2)); line = np.maximum(line, np.exp(-(((x - 1.5 * np.sin(y * .22)) / w) ** 2)) * (np.abs(y) < 9))
    for k in range(7):
        t = k * 2 * np.pi / 7 - np.pi / 2; u, v = x * np.cos(t) + y * np.sin(t), -x * np.sin(t) + y * np.cos(t); s = np.clip((u - 13) / 17, 0, 1); line = np.maximum(line, np.exp(-(((v - 5.5 * s ** 2) / (w * (1.35 - s))) ** 2)) * np.clip((u - 12) / 2, 0, 1) * np.clip((31 - u) / 2, 0, 1))
    return line

def mark(f, tint=None):
    """The mark of Cain burning in the air: it is cut line by line, glares, and dies out."""
    res = 3.4; R = 46; x, y, H, W = _grid(-R, R, -R, R, res); r = _r(BLOOD, tint); out = np.zeros((H, W, 4), np.float32); cut = np.clip((f + 1) / 5, 0, 1); fade = 1 if f < 10 else 1 - (f - 9) / 7; k = 1 + .05 * np.sin(f * 1.4) + (.22 * (1 - cut)); x, y = x / k, y / k
    sweep = ((np.arctan2(y, x) + np.pi / 2) % (2 * np.pi)) / (2 * np.pi); on = np.clip((cut * 1.12 - sweep) / .06, 0, 1); n = _noise(H, W, 7 * res, 41); line = _mark(x + n * .35, y + np.roll(n, 40, 1) * .35, 1.55) * on; glow = _mark(x, y, 5.5) * on; edge = np.clip((R - np.maximum(np.abs(x), np.abs(y)) * k) / 8, 0, 1)
    _over(out, r[1], np.exp(-(np.hypot(x, y) / 25) ** 2) * .5 * cut * fade * edge); _over(out, r[2], glow * .62 * fade * edge); _over(out, r[3], np.clip(line * 1.7, 0, 1) * fade * edge); _over(out, _ramp(np.clip(.52 + .48 * line, 0, 1), r), line ** 2 * fade * (1 if 3 <= f < 11 else .8) * edge); return _done(out, -R, -R, res)

def render(kind, frame, tint=None):
    if frame >= 100: return hornblast(frame - 100, tint, True) if kind == "hornblast" else globals()[kind](frame - 100, tint)
    return globals()[kind](frame, tint)
