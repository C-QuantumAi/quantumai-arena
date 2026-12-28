"""Light and fire painted per pixel for the archangels: the herald's call and the trumpet blast (Gabriel), the breath of
life (Raphael), the fireball and the jet of fire (Uriel); the stone and the burning mark of Cain; the rune wave of Nephilim.
render(kind, frame, tint) -> (RGBA image, axis x, axis y, pixels per game unit). frame >= 100: the wide one of a finisher.
A fighter uses them through "paint" in his spec: {"orb": "fireball", "beam": "firebeam"}."""
import numpy as np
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
