"""Light and fire painted per pixel for the archangels: the herald's call and the trumpet blast (Gabriel), the breath of
life (Raphael), the fireball and the jet of fire (Uriel).
render(kind, frame, tint) -> (RGBA image, axis x, axis y, pixels per game unit). frame >= 100: the wide one of a finisher.
A fighter uses them through "paint" in his spec: {"orb": "fireball", "beam": "firebeam"}."""
import numpy as np
from hexfx import _ramp, _tinted, _noise, _grid, _over, _done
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

def render(kind, frame, tint=None):
    if frame >= 100: return hornblast(frame - 100, tint, True) if kind == "hornblast" else globals()[kind](frame - 100, tint)
    return globals()[kind](frame, tint)
