"""Light and fire painted per pixel for the archangels: the herald's call and the trumpet blast (Gabriel), the breath of
life (Raphael), the fireball and the jet of fire (Uriel); the stone and the burning mark of Cain; the rune wave of Nephilim; the
surge of Bulwark; the arrows of light of Cipher; the data packets of AXIS;
the ball of lightning of Volt; the flood of Noah; the sand and the sun of Ramses; the javelins of Titus; the arrows and the falling
tower of Nimrod; the serpent, the tablets' lightning and the closing sea of Moses; the sling stone and the star of David; the
javelin and the rockfall of Goliath. The powers of the fallen angels are in fallenfx.py, those of Samson and King Jeroboam in tribefx.py, those of the King of Cush and King Achish in kingsfx.py, those of King Shaul in shaulfx.py, those of
Yehuda Maccabee and King Antiochus IV in revoltfx.py, those of King Solomon, Ashmedai and King Agag in wisdomfx.py.
render(kind, frame, tint) -> (RGBA image, axis x, axis y, pixels per game unit). frame >= 100: the wide one of a finisher.
A fighter uses them through "paint" in his spec: {"orb": "fireball", "beam": "firebeam"}."""
import cv2, numpy as np
from hexfx import _ramp, _tinted, _noise, _grid, _over, _done, _poly
N = 8
FIRE = np.float32([[36, 4, 0], [150, 26, 2], [232, 76, 8], [255, 142, 28], [255, 204, 84], [255, 240, 176], [255, 255, 246]])
GOLD = np.float32([[60, 30, 0], [150, 84, 12], [226, 150, 40], [255, 198, 84], [255, 228, 148], [255, 246, 212], [255, 255, 250]])
LIFE = np.float32([[2, 40, 14], [16, 104, 44], [60, 176, 84], [128, 224, 122], [206, 248, 160], [244, 255, 214], [255, 255, 250]])
BOX = dict(hornblast=(-10, -20, 262, 46), firebeam=(-10, -17, 258, 17), sinai=(-10, -18, 262, 18))      # where a beam hits (units from its start)
BIG = dict(hornblast=(-10, -34, 300, 80))
_r = lambda ramp, tint: _tinted(tint) if tint else ramp
import fallenfx
from fallenfx import viper, gall, gallsword, axewheel, chains, star, starbeam, meteor, dagger, bladebed, darkstar, eagle, abyss, blacklion, saba, stele      # the fallen angels, Armilus and Queen Makeda
import tribefx
from tribefx import pillarstone, pillars, goldcalf, hornsun, bethel      # Samson and King Jeroboam
import kingsfx, shaulfx, revoltfx, wisdomfx, lotfx, bladesfx
from kingsfx import sunarrow, sunram, pyramid, bronzebird, rollshield, fivelords      # the King of Cush and King Achish
from shaulfx import hurledspear, evilspirit, firstcrown      # King Shaul
from revoltfx import burningshield, oiljar, eightspears, goldeagle, borrowedthunder, anchor      # Yehuda Maccabee and King Antiochus IV
from wisdomfx import sealring, shamir, sixsteps, burningskull, stolenring, onewing, amalekspear, sandbeast, ambush      # King Solomon, Ashmedai and King Agag
from lotfx import saltstone, brimstone, saltpillar      # Lot
from bladesfx import throwknife, locks, silver, leadshot, volley      # Delilah, Rossella
BOX.update(fallenfx.BOX)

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
FRAMES = dict(mark=16, tidal=18, sunrise=18, pila=16, babel=20, parting=20, magen=18, rockfall=20)      # effects that play once instead of looping
TICKS = dict(mark=3, tidal=3, sunrise=3, pila=3, babel=3, parting=3, magen=3, rockfall=3)
FRAMES.update(fallenfx.FRAMES); TICKS.update(fallenfx.TICKS); FRAMES.update(tribefx.FRAMES); TICKS.update(tribefx.TICKS); FRAMES.update(kingsfx.FRAMES); TICKS.update(kingsfx.TICKS); FRAMES.update(shaulfx.FRAMES); TICKS.update(shaulfx.TICKS); FRAMES.update(revoltfx.FRAMES); TICKS.update(revoltfx.TICKS); FRAMES.update(wisdomfx.FRAMES); TICKS.update(wisdomfx.TICKS); FRAMES.update(lotfx.FRAMES); TICKS.update(lotfx.TICKS); FRAMES.update(bladesfx.FRAMES); TICKS.update(bladesfx.TICKS)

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

def arcball(f, tint=None):
    """A ball of lightning thrown from Volt's open palm: a white core in a cage of arcs, sparks torn off behind it."""
    res = 3.8; x0, x1, y0, y1 = -44, 26, -24, 24; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(BOLT, tint); out = np.zeros((H, W, 4), np.float32); rng = np.random.default_rng(860 + f); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 6, 0, 1); rad = np.hypot(x - 4, y); blur = lambda m, s: cv2.GaussianBlur(m, (0, 0), s * res)
    fine = np.roll(_noise(H, W, 7 * res, 91, .5), -int(round(W * f * 2 / N)), 1); tail = np.clip(1 + (x - 2) / 46, 0, 1) * (x < 6); _over(out, r[2], np.exp(-(y / (10 * np.clip(tail, .1, 1))) ** 2) * tail * np.clip(.62 + .3 * fine, 0, 1) * edge); _over(out, r[2], np.exp(-(rad / 17) ** 2) * .85 * edge)
    _over(out, r[3], np.clip((13.5 - rad) / 4, 0, 1) * .75 * edge); _over(out, r[4], np.exp(-((rad - 12) / 1.7) ** 2) * (.7 + .3 * fine) * edge); arcs = np.zeros((H, W), np.float32)
    for k in range(7):      # arcs from the core to the shell and a little beyond
        a = k * 2 * np.pi / 7 + rng.uniform(-.4, .4); L = rng.uniform(12, 19); m = np.float32([4 + 7 * np.cos(a + .3), 7 * np.sin(a + .3)]); arcs = np.maximum(arcs, _bolt([(4, 0), m, (4 + L * np.cos(a), L * np.sin(a))], H, W, x0, y0, res, rng, .26, .95))
    for k in range(3): a = rng.uniform(-8, 0); arcs = np.maximum(arcs, _bolt([(a, rng.uniform(-6, 6)), (a - 14, rng.uniform(-9, 9)), (a - rng.uniform(22, 32), rng.uniform(-9, 9))], H, W, x0, y0, res, rng, .2, .7))
    _over(out, r[4], np.clip(blur(arcs, 1.1) * 2.2, 0, .9) * edge); _over(out, r[6], np.clip(arcs * 1.1, 0, 1) * edge); _over(out, r[5], np.clip((8 - rad) / 3, 0, 1) * edge); _over(out, r[6], np.clip((5.6 - rad) / 2.2, 0, 1) * edge)
    for k in range(6): px, py = rng.uniform(-36, 16), rng.uniform(-15, 15); _over(out, r[6], np.clip(1.5 - np.hypot(x - px, y - py) * 1.8, 0, 1) * edge)
    return _done(out, x0, y0, res)

SEA = np.float32([[4, 22, 34], [10, 56, 74], [24, 104, 122], [70, 158, 170], [146, 208, 210], [214, 240, 238], [255, 255, 255]])

def _breaker(x, y, H, W, h, floor, res, roll, r, out, edge, front, length, seed):
    """A wave running to the right: hollow face, a lip curling over it, foam on the crest and along the floor. `h` high, `front` = where its foot is."""
    n1, n2 = roll(_noise(H, W, .34 * h * res, seed, .8), 1), roll(_noise(H, W, .085 * h * res, seed + 1, .8), 2); v = (floor - y) / h; up = np.clip(v, 0, 1.6); S = lambda z: np.clip(z, 0, 1) ** 2 * (3 - 2 * np.clip(z, 0, 1))
    face = front - h * (.12 + .46 * np.sin(np.clip(v / .80, 0, 1) * np.pi) ** .8 * np.clip(1.15 - v, 0, 1)) + h * .20 * S((v - .62) / .3)      # hollow below, thrown forward at the top
    cx = front - .30 * h; back = np.clip(1 - np.clip((cx - x) / length, 0, 1) ** 1.8, 0, 1); lip = np.clip(1 - np.clip((x - cx) / (.44 * h), 0, 1) ** 2.4, 0, 1); top = np.where(x < cx, back, lip) * (1 + .055 * n1 * np.clip((x - cx + length) / (.5 * length), 0, 1))
    body = S((v + .01) / .03) * S((top - v) / .06) * S((face - x) / (.06 * h) + .5) * S((x - cx + length) / (.10 * h)); depth = np.clip(top - v, 0, 1)
    along = (x - face) / h; streak = np.sin(along * 23 + v * 5 + n1 * 1.3) * .5 + .5; streak2 = np.sin(along * 51 - v * 9 + n1 * 2.2) * .5 + .5      # water drawn up the hollow face
    col = np.clip(.15 + .30 * up + (.17 * streak ** 2 + .09 * streak2 ** 3) * (.35 + up) + .03 * n2 + .24 * np.exp(-(along / .13) ** 2) * up, .05, .78); _over(out, _ramp(col, r), body * .95 * edge)
    crest = np.exp(-(depth / (.085 + .035 * n1.clip(-1.4, 1.4))) ** 2) * S((v - .10) / .35); foot = np.exp(-((v - .035) / (.055 + .02 * n1.clip(-1, 1))) ** 2) * S((front + .16 * h - x) / (.16 * h)) * S((x - cx + 1.12 * length) / (.35 * length)); foam = np.clip((crest * body + foot) * (1.05 + .42 * n2), 0, 1); _over(out, r[5], foam * .8 * edge); _over(out, r[6], S(foam * 1.5 - .55) * edge)
    lipx, lipy = front - .11 * h, floor - .75 * h; q = np.hypot((x - lipx) / 1.2, y - lipy) / (.20 * h); a = np.arctan2(y - lipy, x - lipx); part = S((np.cos(a + .55) + .70) / 1.1); curl = np.exp(-((q - 1 + .09 * n2 + .05 * n1) / (.24 + .10 * part)) ** 2) * part; _over(out, r[4], np.clip(curl * 1.15, 0, .92) * edge); _over(out, r[6], S(curl * (1.05 + .45 * n2) * 1.15 - .22) * edge)

def flood(f, tint=None):
    """The water Noah's hammer calls up: a breaking wave running along the ground."""
    res = 3.6; x0, x1, y0, y1 = -66, 40, -50, 27; floor = 18; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(SEA, tint); out = np.zeros((H, W, 4), np.float32); rng = np.random.default_rng(870 + f); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 5, 0, 1); roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1)
    _over(out, r[1], np.exp(-((y - floor - 1) / 3.5) ** 2) * np.clip((x + 60) / 30, 0, 1) * np.clip((30 - x) / 12, 0, 1) * .5 * edge); _breaker(x, y, H, W, 50 + 3 * np.sin(f / N * 2 * np.pi), floor, res, roll, r, out, edge, 27, 62, 95)
    for k in range(26):     # drops thrown off the crest
        px, py, s = rng.uniform(-24, 34), floor - rng.uniform(22, 62), rng.uniform(.5, 1.5); _over(out, r[6], np.clip(s + .5 - np.hypot(x - px, (y - py)) * 1.5, 0, 1) * .9 * edge)
    return _done(out, x0, y0, res)

def tidal(f, tint=None):
    """The flood itself: one great wave rises, breaks and falls away."""
    n = FRAMES["tidal"]; t = (f + .5) / n; res = 2.1; x0, x1, y0, y1 = -170, 170, -188, 16; floor = 0; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(SEA, tint); out = np.zeros((H, W, 4), np.float32); rng = np.random.default_rng(890 + f); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 10, 0, 1)
    rise = np.clip(t / .34, 0, 1); rise = rise * rise * (3 - 2 * rise); fall = np.clip((t - .55) / .45, 0, 1); h = 26 + 138 * rise * (1 - fall ** 1.4 * .92); roll = lambda a, s: np.roll(np.roll(a, -int(round(W * f * s * .055)), 1), -int(round(H * f * .02 * s)), 0); _breaker(x, y, H, W, h, floor, res, roll, r, out, edge, -30 + 150 * t, 120 + 60 * t, 97)
    out *= 1 - np.clip((t - .72) / .28, 0, 1) ** 1.3
    for k in range(int(70 * rise)):
        a = rng.uniform(0, 1); px, py, s = -30 + 150 * t - rng.uniform(-.55, 1.0) * h, floor - h * rng.uniform(.55, 1.28) * (1 - .4 * fall), rng.uniform(.8, 2.8); _over(out, r[6], np.clip(s + .4 - np.hypot(x - px, y - py) * .9, 0, 1) * .85 * (1 - fall) * edge)
    return _done(out, x0, y0, res)

SAND = np.float32([[58, 36, 16], [112, 76, 38], [164, 120, 66], [204, 162, 100], [230, 196, 138], [248, 226, 180], [255, 248, 224]])
SUN = np.float32([[88, 26, 0], [176, 70, 4], [232, 128, 12], [255, 184, 44], [255, 222, 116], [255, 244, 196], [255, 255, 248]])

def khamsin(f, tint=None):
    """The desert wind of Ramses: a whirling pillar of sand crossing the ground."""
    res = 3.0; x0, x1, y0, y1 = -46, 46, -78, 45; floor = 40; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(SAND, tint); out = np.zeros((H, W, 4), np.float32); rng = np.random.default_rng(920); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 6, 0, 1); q = f / N * 2 * np.pi
    up = np.clip((floor - y) / 108, 0, 1); cx = 5 * np.sin(up * 5.2 + q) * (.35 + up) + 4 * up; w = 5.5 + 25 * up ** 1.15 + 1.6 * np.sin(up * 17 - q * 2); u = (x - cx) / w; ang = np.arcsin(np.clip(u, -1, 1)); n = np.roll(_noise(H, W, 5 * res, 101, 5), int(W * f / N), 1); big = _noise(H, W, 16 * res, 102, 1.2)
    turn = np.sin(ang * 2.2 + up * 26 - q * 2 + big * .7); turn2 = np.sin(ang * 4.1 - up * 47 - q * 3 + big); edge_ = np.clip((1.10 + .06 * n - np.abs(u)) / .30, 0, 1) * np.clip((floor + 1 - y) / 2, 0, 1) * np.clip((.90 + .07 * n + .05 * big - up) / .20, 0, 1)
    lit = np.clip(.50 + .22 * turn + .13 * turn2 + .18 * np.cos(ang + .7) - .10 * up + .06 * n, .06, .96); _over(out, _ramp(lit, r), edge_ * np.clip(.74 + .22 * turn + .12 * turn2, .30, 1) * edge)
    _over(out, r[5], np.clip(turn * .9 - .55, 0, 1) * edge_ * .8 * edge); base = np.exp(-((y - floor + 4) / 6.5) ** 2) * np.exp(-((x) / 30) ** 2) * np.clip(.7 + .3 * n, 0, 1); _over(out, r[3], base * .85 * edge)
    for k in range(30):     # grains and small stones carried round
        a0, h_, s = rng.uniform(0, 6.28), rng.uniform(.02, .98), rng.uniform(.5, 1.5); a = a0 + q * (1 if k % 3 else 2); W_ = 7 + 29 * h_; px = 5 * np.sin(h_ * 5.2 + q) * (.35 + h_) + 4 * h_ + W_ * np.cos(a); py = floor - 108 * h_ + 2.5 * np.sin(a); _over(out, r[1] if np.sin(a) < 0 else r[5], np.clip(s + .4 - np.hypot((x - px) / 1.7, y - py) * 1.6, 0, 1) * edge)
    return _done(out, x0, y0, res)

def _disc(x, y, R, q, r, out, edge, k=1.0, H=0, W=0, res=1, seed=103):
    """A burning sun of radius R: white heart, boiling gold, tongues of fire round its rim."""
    rad, a = np.hypot(x, y), np.arctan2(y, x); n = _noise(H, W, .45 * R * res, seed); rim = R * (1 + .16 * np.sin(a * 9 + q * 2 + 1.5 * np.sin(a * 4 - q)) + .10 * np.sin(a * 17 - q * 3)); _over(out, r[2], np.exp(-(np.clip(rad - R * .8, 0, None) / (R * .62)) ** 2) * .62 * k * edge)
    _over(out, r[3], np.clip((rim * 1.10 - rad) / (R * .16), 0, 1) * .92 * k * edge); heat = np.clip(1.02 - .52 * (rad / R) ** 2 + .10 * n, .3, 1); _over(out, _ramp(heat, r), np.clip((R - rad) / (R * .10), 0, 1) * k * edge); _over(out, r[6], np.clip((R * .46 - rad) / (R * .3), 0, 1) * k * edge)

def sundisk(f, tint=None):
    """A winged sun sent forward (Ramses)."""
    res = 3.6; x0, x1, y0, y1 = -50, 34, -30, 30; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(SUN, tint); out = np.zeros((H, W, 4), np.float32); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 6, 0, 1); q = f / N * 2 * np.pi; fine = np.roll(_noise(H, W, 8 * res, 105, .5), -int(round(W * f * 2 / N)), 1); t = np.clip((6 - x) / 52, 0, 1)
    _over(out, r[2], np.clip((1.05 - np.abs(y) / (13 * (1 - t) ** .7 + .5)) / .5 + .3 * fine * (.3 + t) - .6 * t, 0, 1) * (x < 10) * .8 * edge); beat = 1 + .10 * np.sin(q)
    for s in (-1, 1):       # wings of three rows of feathers, swept back
        for k in range(8):
            a = np.radians(118 + k * 8.5); L = (25 - 1.5 * k) * beat; c, d = np.cos(a), np.sin(a) * s; p = np.float32([(6 + 4 * c, 4 * d), (6 + .55 * L * c - 2.6 * d * s * s, .55 * L * d + 2.6 * c * s), (6 + L * c, L * d), (6 + .62 * L * c + 1.6 * d, .62 * L * d - 1.6 * c)]); m = _poly((H, W), p, x0, y0, res); _over(out, r[0], cv2.dilate(m, np.ones((3, 3), np.uint8)) * .75 * edge); _over(out, r[3 + (k % 2)], m * edge); _over(out, r[5], cv2.erode(m, np.ones((5, 5), np.uint8)) * .55 * edge)
    _disc(x - 6, y, 11.5, q, r, out, edge, 1, H, W, res); return _done(out, x0, y0, res)

def sunrise(f, tint=None):
    """The sun of Ramses comes down: it blazes up, rays turn round it, and it goes out in a ring of gold."""
    n = FRAMES["sunrise"]; t = (f + .5) / n; res = 2.2; R0 = 118; x, y, H, W = _grid(-R0, R0, -R0, R0, res); r = _r(SUN, tint); out = np.zeros((H, W, 4), np.float32); edge = np.clip((R0 - np.maximum(np.abs(x), np.abs(y))) / 12, 0, 1); rad, a = np.hypot(x, y), np.arctan2(y, x); grow = 1 - (1 - np.clip(t / .3, 0, 1)) ** 3; fade = 1 - np.clip((t - .55) / .45, 0, 1); q = f * .42
    rays = np.clip(np.cos(a * 12 + q * .5) * .5 + .5, 0, 1) ** 5 * .8 + np.clip(np.cos(a * 7 - q * .35 + 1) * .5 + .5, 0, 1) ** 8 * .6; L = 104 * grow; _over(out, r[3], rays * np.clip(1 - rad / L, 0, 1) ** .8 * np.clip((rad - 14) / 14, 0, 1) * .85 * fade * edge); _over(out, r[2], np.exp(-(rad / (52 * grow + 1)) ** 2) * .6 * fade * edge); _disc(x, y, 34 * grow * (1 - .55 * (1 - fade)) + 1, q, r, out, edge, fade, H, W, res)
    ring = 26 + 84 * np.clip((t - .18) / .6, 0, 1); _over(out, r[5], np.exp(-((rad - ring) / (3.4 * (1.2 - t))) ** 2) * (t > .18) * np.clip(1.4 - 1.5 * t, 0, 1) * edge); return _done(out, -R0, -R0, res)

def _pilum(x, y, H, W, x0, y0, res, out, edge, r, glow, at=(0, 0), ang=0., s=1.0):
    """One Roman javelin, its point `at`, flying along `ang`: ash shaft, long iron shank, barbed point."""
    c, n = np.cos(ang), np.sin(ang); T = lambda pts: [(at[0] + (u * c - v * n) * s, at[1] + (u * n + v * c) * s) for u, v in pts]; k3 = np.ones((3, 3), np.uint8)
    parts = [([(-66, -1.15), (-25, -1.35), (-25, 1.35), (-66, 1.15)], (126, 82, 44), (190, 138, 84)), ([(-27, -1.9), (-20, -1.7), (-20, 1.7), (-27, 1.9)], (92, 58, 34), (176, 134, 70)), ([(-20, -.62), (-6, -.5), (-6, .5), (-20, .62)], (92, 96, 104), (206, 212, 220)), ([(0, 0), (-7.5, -2.5), (-6, 0), (-7.5, 2.5)], (108, 112, 122), (236, 240, 246)), ([(-66, 0), (-73, -1.9), (-71, 0), (-73, 1.9)], (110, 24, 20), (196, 60, 44))]
    whole = np.zeros((H, W), np.float32)
    for p, _, _ in parts: whole = np.maximum(whole, _poly((H, W), T(p), x0, y0, res))
    if glow: _over(out, r[3], np.clip(cv2.GaussianBlur(whole, (0, 0), 2.4 * res) * 2.8, 0, .85) * edge); _over(out, r[5], np.clip(cv2.GaussianBlur(whole, (0, 0), .9 * res) * 1.6, 0, .8) * edge)
    _over(out, (22, 15, 12), cv2.dilate(whole, k3) * edge)
    for p, lo, hi in parts: m = _poly((H, W), T(p), x0, y0, res); _over(out, lo, m * edge); up = _poly((H, W), T([(u, v * .55 - .28) for u, v in p]), x0, y0, res); _over(out, hi, up * .85 * edge)

def pilum(f, tint=None):
    """A Roman javelin thrown by Titus, with the air it cuts. In an edition it burns with that edition's light."""
    res = 3.6; x0, x1, y0, y1 = -72, 26, -11, 11; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(SUN, tint); out = np.zeros((H, W, 4), np.float32); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 4, 0, 1); q = f / N * 2 * np.pi
    n = np.roll(_noise(H, W, 2.2 * res, 107, 9), -int(round(W * f * 2 / N)), 1); _over(out, (236, 240, 248), np.exp(-(y / 4.2) ** 2) * np.clip((n - .3) * .7, 0, 1) * np.clip((x + 70) / 30, 0, 1) * np.clip((14 - x) / 30, 0, 1) * .5 * edge); _pilum(x, y, H, W, x0, y0, res, out, edge, r, bool(tint), (20, .5 * np.sin(q)), np.radians(.8) * np.sin(q)); return _done(out, x0, y0, res)

def pila(f, tint=None):
    """The volley of the legion: javelins fall out of the sky, strike and stand quivering in the ground."""
    n = FRAMES["pila"]; res = 2.4; x0, x1, y0, y1 = -96, 96, -170, 12; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(SUN, tint); out = np.zeros((H, W, 4), np.float32); rng = np.random.default_rng(131); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 6, 0, 1); fade = 1 - np.clip((f - n + 4.5) / 4, 0, 1); d_ = _noise(H, W, 8 * res, 133)
    for k in range(9):
        gx, lean, hit = -72 + 18 * k + rng.uniform(-6, 6), np.radians(74 + rng.uniform(-9, 9)), 1 + (k * 5 % 9) * .55; gap = max(0., hit - f); gy = 3 + (k % 3) * 2.2; p = (gx - np.cos(lean) * gap * 62, gy - np.sin(lean) * gap * 62); shake = np.radians(3.4) * np.sin((f - hit) * 2.6) * np.exp(-(f - hit) * .45) if gap == 0 else 0
        if p[1] > y0 - 70: _pilum(x, y, H, W, x0, y0, res, out, edge * (np.clip((gy + 1 - y) / 1.5, 0, 1) if gap == 0 else 1), r, bool(tint), (p[0] + 5 * np.cos(lean) * (gap == 0), p[1] + 5 * np.sin(lean) * (gap == 0)), lean + shake, .98)
        if gap == 0 and f - hit < 5: u = (f - hit) / 5; _over(out, np.float32([206, 178, 138]), np.exp(-(((x - gx) / (6 + 15 * u)) ** 2 + ((y - gy + 5 * u) / (3 + 6 * u)) ** 2)) * np.clip(.8 + .4 * d_, 0, 1) * (1 - u) * .85 * edge)
    return _done(out * fade, x0, y0, res)

def strike(f, tint=None):
    """Lightning out of the sky: it flashes twice, forks, and lights up the ground where it lands."""
    res = 3.0; x0, x1, y0, y1 = -48, 48, -262, 10; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(BOLT, tint); out = np.zeros((H, W, 4), np.float32); rng = np.random.default_rng(940 + f // 2); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), y1 - y) / 6, 0, 1); a = (1, 1, .62, 1, .9, .6, .34, .14)[f]; blur = lambda m, s: cv2.GaussianBlur(m, (0, 0), s * res)
    p = [np.float32([rng.uniform(-10, 10), -266])] + [np.float32([rng.uniform(-15, 15) * (1 - k / 9), -266 + 266 * k / 8]) for k in range(1, 8)] + [np.float32([0, 0])]; main = np.zeros((H, W), np.float32); thin = np.zeros_like(main)
    for u, v in zip(p[:-1], p[1:]): main = np.maximum(main, _bolt([v, u], H, W, x0, y0, res, rng, .16, 2.3))
    for k in (1, 3, 4, 6): s = rng.choice([-1, 1]); L = rng.uniform(26, 46); thin = np.maximum(thin, _bolt([p[k], p[k] + [s * L * .45, L * .55], p[k] + [s * L * .8, L * 1.25]], H, W, x0, y0, res, rng, .22, 1.1))
    _over(out, r[2], np.clip(blur(main, 5.5) * 4.2 + blur(thin, 3) * 1.6, 0, .85) * a * edge); _over(out, r[4], np.clip(blur(main, 1.8) * 2.6 + blur(thin, 1.1) * 1.8, 0, .95) * a * edge); _over(out, r[5], thin * a * edge); _over(out, r[6], np.clip(main * 1.2, 0, 1) * a * edge)
    _over(out, r[3], np.exp(-((x / 34) ** 2 + (y / 7) ** 2)) * .8 * a * edge); _over(out, r[6], np.exp(-((x / 15) ** 2 + (y / 4) ** 2)) * a * edge); return _done(out, x0, y0, res)

def _shaft(H, W, x0, y0, res, out, edge, r, glow, parts, at=(0, 0), ang=0.):
    """A thrown weapon made of `parts` [(outline, dark, light)], its point `at`, flying along `ang`."""
    c, n = np.cos(ang), np.sin(ang); T = lambda pts: [(at[0] + u * c - v * n, at[1] + u * n + v * c) for u, v in pts]; whole = np.zeros((H, W), np.float32)
    for p, _, _ in parts: whole = np.maximum(whole, _poly((H, W), T(p), x0, y0, res))
    if glow: _over(out, r[3], np.clip(cv2.GaussianBlur(whole, (0, 0), 2.4 * res) * 2.8, 0, .85) * edge); _over(out, r[5], np.clip(cv2.GaussianBlur(whole, (0, 0), .9 * res) * 1.6, 0, .8) * edge)
    _over(out, (22, 15, 12), cv2.dilate(whole, np.ones((3, 3), np.uint8)) * edge)
    for p, lo, hi in parts: _over(out, lo, _poly((H, W), T(p), x0, y0, res) * edge); m = np.mean([v for _, v in p]); _over(out, hi, _poly((H, W), T([(u, m + (v - m) * .5 - .25) for u, v in p]), x0, y0, res) * .85 * edge)

HUNT = [([(-34, -.85), (6, -.85), (6, .85), (-34, .85)], (112, 74, 40), (186, 138, 86)), ([(20, 0), (9, -4.2), (5, -1.2), (5, 1.2), (9, 4.2)], (146, 104, 46), (250, 224, 150)), ([(3, -1.5), (7, -1.3), (7, 1.3), (3, 1.5)], (84, 54, 32), (150, 106, 62)),
        ([(-24, -.6), (-31, -5), (-40, -5), (-34, -.6)], (118, 108, 100), (228, 220, 208)), ([(-24, .6), (-31, 5), (-40, 5), (-34, .6)], (96, 86, 78), (196, 186, 172))]
KIDON = [([(-70, -1.5), (-22, -1.8), (-22, 1.8), (-70, 1.5)], (92, 56, 34), (156, 104, 64)), ([(-24, -2.7), (-15, -2.3), (-15, 2.3), (-24, 2.7)], (96, 66, 36), (190, 148, 86)), ([(4, 0), (-10, -5.2), (-17, -2), (-17, 2), (-10, 5.2)], (126, 84, 34), (244, 206, 122)), ([(-70, -1.9), (-75, -1.9), (-75, 1.9), (-70, 1.9)], (120, 88, 44), (226, 184, 104))]

def _air(x, y, H, W, res, f, seed, w, x0, x1):
    n = np.roll(_noise(H, W, 2.2 * res, seed, 9), -int(round(W * f * 2 / N)), 1); return np.exp(-(y / w) ** 2) * np.clip((n - .3) * .7, 0, 1) * np.clip((x - x0) / 30, 0, 1) * np.clip((x1 - x) / 30, 0, 1) * .55

def huntarrow(f, tint=None):
    """A hunting arrow of Nimrod: reed shaft, bronze point, grey feathers."""
    res = 4.0; x0, x1, y0, y1 = -48, 30, -10, 10; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(SUN, tint); out = np.zeros((H, W, 4), np.float32); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 3, 0, 1); q = f / N * 2 * np.pi
    _over(out, (236, 240, 248), _air(x, y, H, W, res, f, 109, 3.6, -46, 16) * edge); _shaft(H, W, x0, y0, res, out, edge, r, bool(tint), HUNT, (0, .35 * np.sin(q)), np.radians(1.2) * np.sin(q)); return _done(out, x0, y0, res)

def kidon(f, tint=None):
    """The javelin of bronze that Goliath carries between his shoulders."""
    res = 3.6; x0, x1, y0, y1 = -80, 28, -12, 12; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(SUN, tint); out = np.zeros((H, W, 4), np.float32); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 3, 0, 1); q = f / N * 2 * np.pi
    _over(out, (236, 240, 248), _air(x, y, H, W, res, f, 111, 5, -78, 18) * edge); _shaft(H, W, x0, y0, res, out, edge, r, bool(tint), KIDON, (18, .5 * np.sin(q)), np.radians(.8) * np.sin(q)); return _done(out, x0, y0, res)

def _boulder(x, y, R, a, res, out, k, seed=0, lo=(46, 36, 30), hi=(222, 202, 172)):
    """A lump of rock of radius R turned by `a`, cut into flat faces; the light stays where it is."""
    m = (np.abs(x) < R * 1.35) & (np.abs(y) < R * 1.35); ys, xs = np.where(m.any(1))[0], np.where(m.any(0))[0]
    if not len(ys) or not len(xs): return
    w = (slice(ys[0], ys[-1] + 1), slice(xs[0], xs[-1] + 1)); o = out[w]; k = k[w]; x, y = x[w] / R, y[w] / R; u, v = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a); rng = np.random.default_rng(int(seed * 1000) + 7)
    z, face, G = np.full(x.shape, 9., np.float32), np.zeros(x.shape, int), []
    for i in range(34):     # planes round a ball: the nearest one is the face you see
        th, h = i * 2.39996 + rng.uniform(-.35, .35), 1 - (i + .5) / 24; s = np.sqrt(max(1 - h * h, 0)); d = rng.uniform(.84, 1.0); nx, ny, nz = s * np.cos(th), s * np.sin(th), max(h, .03)
        if h < -.02: break
        p = (d - nx * u - ny * v) / nz; near = p < z; z = np.where(near, p, z); face[near] = i; X, Y = nx * np.cos(a) - ny * np.sin(a), nx * np.sin(a) + ny * np.cos(a); G.append(np.clip(.36 - .38 * X - .62 * Y + .34 * nz + rng.uniform(-.05, .05), .04, 1))
    inside = np.clip(z * res * R * .25 + .5, 0, 1); body = (z > 0).astype(np.float32); body = cv2.GaussianBlur(body, (0, 0), .6); ink = cv2.dilate(body, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))); g = np.float32(G)[face]; g = cv2.GaussianBlur(g, (0, 0), max(.5, .035 * R * res)); n = _noise(256, 256, 7, 175)[(np.arange(x.shape[0]) % 256)[:, None], (np.arange(x.shape[1]) + int(seed * 40)) % 256]
    e = cv2.dilate(face.astype(np.uint8), np.ones((3, 3), np.uint8)) != cv2.erode(face.astype(np.uint8), np.ones((3, 3), np.uint8)); g = np.clip(g + .045 * n - .10 * cv2.GaussianBlur(e.astype(np.float32), (0, 0), .7), 0, 1)[..., None]; _over(o, (20, 14, 10), ink * k); _over(o, np.float32(lo) * (1 - g) + np.float32(hi) * g, body * k)

def slingstone(f, tint=None):
    """One of the five smooth stones out of the brook: it spins so fast that the air closes behind it."""
    res = 4.0; x0, x1, y0, y1 = -52, 18, -13, 13; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(GOLD, tint); out = np.zeros((H, W, 4), np.float32); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 4, 0, 1); a = f / N * 2 * np.pi
    t = np.clip(-x / 50, 0, 1); w = 7.5 * (1 - t) ** .8 + .4; swirl = .5 + .5 * np.sin(x * .55 + y * .35 + a * 2); _over(out, r[3], np.exp(-(y / (w * 1.15)) ** 2) * (1 - t) ** 1.5 * np.clip((5 - x) / 9, 0, 1) * .55 * edge); _over(out, r[5], np.exp(-((np.abs(y) - w * .75) / 1.1) ** 2) * (1 - t) * np.clip((3 - x) / 8, 0, 1) * (.35 + .5 * swirl) * edge)
    u, v = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a); e = np.hypot(u / 8.4, v / 6.8); z = np.sqrt(np.clip(1 - (x / 8.4) ** 2 - (y / 7.6) ** 2, 0, 1)); g = np.clip(.30 + .62 * z - .34 * x / 8.4 - .55 * y / 7.6 + .06 * np.sin(u * 1.1 + 2) * np.sin(v * .9), 0, 1)[..., None]
    _over(out, (22, 18, 16), np.clip((1.13 - e) * 26, 0, 1) * edge); _over(out, np.float32([62, 62, 66]) * (1 - g) + np.float32([236, 230, 218]) * g, np.clip((1 - e) * 26, 0, 1) * edge); _over(out, (150, 140, 128), np.exp(-((v + .8 * np.sin(u * .5)) / .6) ** 2) * (e < .93) * .6 * edge); return _done(out, x0, y0, res)

def rockfall(f, tint=None):
    """The hillside of Elah comes down: boulders fall, crash and stay lying in their dust."""
    n = FRAMES["rockfall"]; res = 2.4; x0, x1, y0, y1 = -110, 110, -186, 16; x, y, H, W = _grid(x0, x1, y0, y1, res); out = np.zeros((H, W, 4), np.float32); rng = np.random.default_rng(171); fade = 1 - np.clip((f - n + 4.5) / 4, 0, 1); edge = np.clip(np.minimum(x - x0, x1 - x) / 6, 0, 1); d_ = _noise(H, W, 9 * res, 173); dust = np.zeros((H, W), np.float32); L = []
    for k in range(13):
        R = (27, 15, 20, 12, 24, 10, 17, 13, 9, 15, 11, 8, 12)[k]; L.append((-64 + 128 * ((k * 5) % 13) / 12 + rng.uniform(-5, 5), R, .8 + k * .72, rng.uniform(0, 6), rng.choice([-1, 1]), rng.uniform(0, 6)))
    for gx, R, hit, a, s, seed in sorted(L, key=lambda q: -q[1]):
        gap = hit - f; gy = 6 - R * .72
        if gap > 0: cy = gy - gap * 44; cx = gx + s * gap * 1.5; ang = a + s * gap * .35
        else: j = min(1., -gap / 3); b = np.sin(j * np.pi) * R * .35; cy = gy - b; cx = gx + s * j * 5; ang = a - s * j * .3
        if cy > y0 - R: _boulder(x - cx, y - cy, R, ang, res, out, edge * np.clip((9 - y) / 2, 0, 1), seed)
        if -7 < gap <= 0: u = -gap / 7; dust = np.maximum(dust, np.exp(-(((x - gx) / (R * (1 + 1.6 * u))) ** 2 + ((y - 4 + 9 * u) / (R * (.35 + .7 * u))) ** 2)) * (1 - u) * np.clip(.8 + .35 * d_, 0, 1))
    _over(out, np.float32([206, 178, 138]), dust * .85 * edge); return _done(out * fade, x0, y0, res)

def babel(f, tint=None):
    """The tower falls: courses of mud brick and blue glazed tile come down and break into a heap."""
    n = FRAMES["babel"]; res = 2.4; x0, x1, y0, y1 = -110, 110, -192, 14; x, y, H, W = _grid(x0, x1, y0, y1, res); out = np.zeros((H, W, 4), np.float32); rng = np.random.default_rng(191); fade = 1 - np.clip((f - n + 4.5) / 4, 0, 1); edge = np.clip(np.minimum(x - x0, x1 - x) / 6, 0, 1); d_ = _noise(H, W, 9 * res, 193); dust = np.zeros((H, W), np.float32)
    CO = (((92, 58, 34), (164, 112, 70), (206, 160, 110)), ((104, 70, 42), (182, 132, 84), (222, 180, 130)), ((20, 44, 92), (38, 86, 158), (110, 160, 214)), ((112, 76, 24), (196, 146, 54), (244, 212, 124)))
    for k in range(46):
        hit = .6 + k * .235; w, h = rng.uniform(13, 25), rng.uniform(7, 11); gx = rng.normal(0, 30 + k * .35); a = rng.uniform(-.9, .9); pile = max(0, 34 - abs(gx) * .55) * (k / 46) ** .8; gy = 4 - h * .45 - pile; s = rng.choice([-1, 1]); spin = rng.uniform(.15, .5) * s; col = CO[(0, 1, 0, 2, 1, 0, 3, 1)[k % 8]]; gap = hit - f
        if gap > 0: cy = gy - gap * 40; cx = gx - s * gap * 1.6; ang = a + spin * gap
        else: j = min(1., -gap / 2.5); cy = gy - np.sin(j * np.pi) * 5; cx = gx + s * j * 3; ang = a * (1 - .5 * j)
        if y0 - 20 < cy:
            c, q = np.cos(ang), np.sin(ang); P = lambda pts: _poly((H, W), [(cx + u * c - v * q, cy + u * q + v * c) for u, v in pts], x0, y0, res, 2); dp = 3.4 if c > 0 else -3.4; E = edge * np.clip((8 - y) / 2, 0, 1)
            _over(out, (24, 16, 12), P([(-w / 2 - .8, -h / 2 - .8), (-w / 2 + 2.6, -h / 2 - dp - .8), (w / 2 + 3.6, -h / 2 - dp - .8), (w / 2 + 3.6, h / 2 - dp + .8), (w / 2 + .8, h / 2 + .8), (-w / 2 - .8, h / 2 + .8)]) * E); _over(out, col[2], P([(-w / 2, -h / 2), (-w / 2 + 3, -h / 2 - dp), (w / 2 + 3, -h / 2 - dp), (w / 2, -h / 2)]) * E); _over(out, col[0], P([(w / 2, -h / 2), (w / 2 + 3, -h / 2 - dp), (w / 2 + 3, h / 2 - dp), (w / 2, h / 2)]) * E); _over(out, np.float32(col[1]) * (1 + .10 * np.clip(d_, -1.5, 1.5))[..., None], P([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]) * E)
        if -6 < gap <= 0: u = -gap / 6; dust = np.maximum(dust, np.exp(-(((x - gx) / (14 * (1 + 1.6 * u))) ** 2 + ((y - gy - 4 + 10 * u) / (7 + 9 * u)) ** 2)) * (1 - u) * np.clip(.8 + .35 * d_, 0, 1))
    _over(out, np.float32([214, 184, 142]), dust * .72 * edge); return _done(out * fade, x0, y0, res)

def magen(f, tint=None):
    """The shield of David: a six-pointed star of gold is drawn in the air line by line, blazes, and bursts."""
    n = FRAMES["magen"]; res = 2.5; R0 = 96; x, y, H, W = _grid(-R0, R0, -R0, R0, res); r = _r(GOLD, tint); out = np.zeros((H, W, 4), np.float32); edge = np.clip((R0 - np.maximum(np.abs(x), np.abs(y))) / 10, 0, 1); rad, a = np.hypot(x, y), np.arctan2(y, x); cut = np.clip((f + 1) / 7, 0, 1); t = np.clip((f - 10) / 7, 0, 1); k = 1 + .05 * np.sin(f * 1.3) * (f > 6) + .42 * t ** .7; fade = (1 - t) ** 1.2; R = 58 * k
    m = np.zeros((H, W), np.uint8); P = lambda ang: (np.float32([R * np.cos(np.radians(ang)), R * np.sin(np.radians(ang))]) + R0) * res * 16
    for s in (-90, 90):
        for i in range(3):
            q = np.clip(cut * 3.4 - i, 0, 1)
            if q > 0: p0, p1 = P(s + 120 * i), P(s + 120 * (i + 1)); p1 = p0 + (p1 - p0) * q; cv2.line(m, tuple(map(int, p0)), tuple(map(int, p1)), 255, max(1, int(2.5 * res)), cv2.LINE_AA, 4)
    line = m.astype(np.float32) / 255; ring = np.exp(-((rad - R * 1.13) / 1.8) ** 2) * np.clip((cut * 1.15 - ((a + np.pi / 2) % (2 * np.pi)) / (2 * np.pi)) / .08, 0, 1); line = np.maximum(line, ring * .85); blur = lambda z, s: cv2.GaussianBlur(z, (0, 0), s * res)
    rays = np.clip(np.cos(a * 12 + f * .10) * .5 + .5, 0, 1) ** 6; _over(out, r[2], np.exp(-(rad / (R * .95)) ** 2) * .50 * cut * fade * edge); _over(out, r[4], rays * np.clip(1 - rad / 94, 0, 1) * np.clip((rad - 8) / 20, 0, 1) * .55 * np.clip((f - 4) / 3, 0, 1) * fade * edge)
    _over(out, r[2], np.clip(blur(line, 4.5) * 2.4, 0, .9) * fade * edge); _over(out, r[3], np.clip(blur(line, 1.7) * 1.9, 0, 1) * fade * edge); _over(out, r[5], line * fade * edge); _over(out, r[6], np.clip(line * 1.3 - .3, 0, 1) * fade * edge); flash = np.exp(-((f - 8.5) / 1.6) ** 2); _over(out, r[6], np.exp(-(rad / 30) ** 2) * flash * .95 * edge)
    _over(out, r[5], np.exp(-((rad - 30 - 62 * t) / (3.4 * (1.3 - t))) ** 2) * (t > 0) * (1 - t) * edge); return _done(out, -R0, -R0, res)

def sinai(f, tint=None):
    """The lightning of the tablets: it leaps straight out from the stone, forking as it goes."""
    res = 2.6; x0, x1, y0, y1 = -18, 284, -40, 40; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(BOLT, tint); out = np.zeros((H, W, 4), np.float32); rng = np.random.default_rng(970 + f); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 8, 0, 1); blur = lambda m, s: cv2.GaussianBlur(m, (0, 0), s * res); main, thin = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
    for k, (amp, w) in enumerate(((7, 2.6), (13, 1.5), (13, 1.3))):
        p = [np.float32([0, 0])] + [np.float32([264 * j / 7 + rng.uniform(-8, 8), rng.uniform(-amp, amp) * min(1, j / 2.5)]) for j in range(1, 8)]
        for u, v in zip(p[:-1], p[1:]): main = np.maximum(main, _bolt([u, v], H, W, x0, y0, res, rng, .10, w) if k else _bolt([v, u], H, W, x0, y0, res, rng, .10, w))
        for j in rng.choice(np.arange(1, 7), 3, replace=False): s = rng.choice([-1, 1]); L = rng.uniform(22, 40); thin = np.maximum(thin, _bolt([p[j], p[j] + [L * .5, s * L * .35], p[j] + [L, s * L * .75]], H, W, x0, y0, res, rng, .22, .9))
    _over(out, r[1], np.exp(-(y / 15) ** 2) * np.clip((x + 12) / 18, 0, 1) * np.clip((276 - x) / 60, 0, 1) * .5 * edge); _over(out, r[2], np.clip(blur(main, 5) * 3.4 + blur(thin, 3) * 1.5, 0, .85) * edge); _over(out, r[4], np.clip(blur(main, 1.7) * 2.4 + blur(thin, 1.1) * 1.7, 0, .95) * edge); _over(out, r[5], thin * edge); _over(out, r[6], np.clip(main * 1.15, 0, 1) * edge)
    _over(out, r[4], np.exp(-(np.hypot(x, y) / 15) ** 2) * .9 * edge); _over(out, r[6], np.exp(-(np.hypot(x, y) / 8.5) ** 2) * edge); return _done(out, x0, y0, res)

_snake = []
def serpent(f, tint=None):
    """The staff of Moses turned into a serpent, cut from his own sheet (art/moses/v3/serpent.webp): it glides over the ground and rears its head."""
    import os
    from PIL import Image
    if not _snake: s = np.asarray(Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "art", "moses", "v3", "serpent.webp")).convert("RGBA")).astype(np.float32); s[..., :3] *= s[..., 3:] / 255; _snake.append(s)
    s = _snake[0]; h, w = s.shape[:2]; res = 4.5; x0, x1, y0, y1 = -34, 34, -18, 45; floor = 41; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(GOLD, tint); out = np.zeros((H, W, 4), np.float32); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 3, 0, 1); q = f / N * 2 * np.pi; k = h / 50.
    up = np.clip((floor - y) / 50, 0, 1.2); dx = 3.6 * np.sin(q) * up ** 1.6 + 1.2 * np.sin(q * 2 + up * 5) * (1 - up).clip(0, 1); dy = .9 * np.cos(q) * up; big = _noise(H, W, 9 * res, 177)
    dust = np.exp(-((y - floor + 2) / 4.2) ** 2) * np.clip((x + 33) / 14, 0, 1) * np.clip((8 - x) / 26, 0, 1) * np.clip(.7 + .4 * np.roll(big, -int(round(W * f / N)), 1), 0, 1); _over(out, (206, 182, 146), dust * .6 * edge)
    im = cv2.remap(s, ((x - dx) * k + w * .47).astype(np.float32), ((y - dy - floor) * k + h - 7).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0).clip(0, 255); al = im[..., 3] / 255
    glow = np.clip(cv2.GaussianBlur(al, (0, 0), 2.2 * res) * 1.7, 0, 1) * (.75 if tint else .32); _over(out, r[4], glow * edge); a = al[..., None]; out[..., :3] = im[..., :3] + out[..., :3] * (1 - a); out[..., 3:] = im[..., 3:] + out[..., 3:] * (1 - a); return _done(out, x0, y0, res)

def parting(f, tint=None):
    """The sea closes: a wall of water stands up on either side, both fall inwards, and they meet in a tower of spray."""
    n = FRAMES["parting"]; t = (f + .5) / n; res = 2.1; X = 176; x0, x1, y0, y1 = -X, X, -188, 16; x, y, H, W = _grid(x0, x1, y0, y1, res); r = _r(SEA, tint); rng = np.random.default_rng(990 + f); edge = np.clip(np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y)) / 10, 0, 1); out = np.zeros((H, W, 4), np.float32); S = lambda z: np.clip(z, 0, 1) ** 2 * (3 - 2 * np.clip(z, 0, 1))
    rise, run, fall = S(t / .26), S((t - .22) / .34), S((t - .60) / .40); h = 20 + 132 * rise * (1 - .93 * fall); front = -66 + 104 * run
    for side in (0, 1):
        lay = np.zeros((H, W, 4), np.float32); roll = lambda a, s: np.roll(np.roll(a, -int(round(W * f * s * .05)) - side * 37, 1), -int(round(H * f * .02 * s)), 0); _breaker(x, y, H, W, h * (1 if side else .95), 0, res, roll, r, lay, np.clip((y - y0) / 10, 0, 1) * np.clip((y1 - y) / 10, 0, 1) * np.clip((x1 - x) / 10, 0, 1), front, 190, 97 + side * 4)
        lay = lay[:, ::-1] if side else lay; a = lay[..., 3:] / 255; out = lay + out * (1 - a)
    e = edge[..., None]; out *= e; meet = np.clip((t - .46) / .16, 0, 1) * (1 - fall); n1 = _noise(H, W, 13 * res, 181, .4); up = np.clip(-y / 178, 0, 1); w = 20 + 26 * up + 6 * n1; _over(out, r[5], np.exp(-(x / w) ** 2) * np.clip((meet * 1.1 - up) / .3, 0, 1) * np.clip(.62 + .34 * n1, 0, 1) * .9 * edge); _over(out, r[6], np.exp(-(x / (w * .55)) ** 2) * np.clip((meet - up) / .35, 0, 1) * np.clip(.55 + .4 * np.roll(n1, 31, 1), 0, 1) * edge)
    out *= 1 - np.clip((t - .74) / .26, 0, 1) ** 1.3
    for k in range(int(80 * rise)):
        if rng.random() < .55 * meet + .12: px, py = rng.normal(0, 34), -rng.uniform(10, 178) * max(meet, .2)
        else: s = rng.choice([-1, 1]); px, py = s * (rng.uniform(-10, 100) - front), -h * rng.uniform(.6, 1.2)
        z = rng.uniform(.8, 2.6); _over(out, r[6], np.clip(z + .4 - np.hypot(x - px, y - py) * .9, 0, 1) * .85 * (1 - fall) * edge)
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
