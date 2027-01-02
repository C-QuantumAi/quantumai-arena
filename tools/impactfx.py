#!/usr/bin/env python3
"""The effects every fighter shares, painted per pixel: hit sparks, blade cuts, burning arcs, shock rings, dust, beams of light
and fire, energy balls, explosions, pillars, auras. They take the fighter's own colour (or the colour of the edition).
render(kind, frame, accent, look) -> (RGBA image, axis x, axis y, pixels per game unit), used by charforge.py.
Run as a script it paints data/fightfx.sff: the sparks, guard flashes and power-up lights of the engine itself."""
import os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hexfx import _ramp, _noise, _grid, _over, _done
from fallenfx import _edge, _blur, _twinkle, _S
FIRE = np.float32([[26, 4, 0], [130, 20, 0], [224, 74, 6], [255, 146, 30], [255, 208, 96], [255, 242, 190], [255, 255, 250]])
COAL = np.float32([[6, 2, 6], [34, 8, 20], [104, 18, 22], [206, 58, 22], [255, 132, 52], [255, 208, 140], [255, 246, 226]])
GOLD = np.float32([[40, 14, 0], [140, 64, 4], [230, 138, 20], [255, 198, 62], [255, 230, 140], [255, 248, 214], [255, 255, 252]])
STEEL = np.float32([[4, 12, 40], [16, 52, 130], [48, 118, 220], [110, 180, 255], [180, 218, 255], [228, 242, 255], [255, 255, 255]])
N = 8      # frames in a loop

def ramp(c):
    """A fighter's colour as light: from its deep shadow to white."""
    t = np.float32(c[:3]); hot = t + (255 - t) * .5; dk = lambda k: t * k * np.float32([1, 1 if t[1] >= t.max() - 1 else .52 + .48 * k, 1])      # shadows run to the deeper side of the colour: gold to amber, sky to sea
    return np.float32([dk(.10), dk(.40), dk(.80), np.minimum(t * 1.04 + 4, 255), hot, t + (255 - t) * .84, [255, 255, 255]])

def _rays(x, y, rays):
    """Tapered needles of light: (angle, from, to, width) each; the sum, clipped."""
    o = np.zeros(x.shape, np.float32)
    for a, r0, r1, w in rays:
        if r1 - r0 < .3 or w <= .05: continue
        u, v = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a); t = (u - r0) / (r1 - r0); k = (t > 0) & (t < 1); tap = np.where(k, np.clip(t * 4.5, 0, 1) ** .6 * np.clip(1 - t, 0, 1) ** .55, 0) + 1e-3; o = np.maximum(o, np.exp(-(v / (w * tap)) ** 2) * k)
    return o

def _streaks(out, x, y, edge, r, rng, count, t, reach, size=1.0, fall=.0, col=5, spread=(0, 2 * np.pi), at=(0, 0)):
    """Sparks thrown out from a blow: short bright lines that slow down and drop."""
    for _ in range(count):
        a, v, z, late = rng.uniform(*spread), rng.uniform(.45, 1.0) * reach, rng.uniform(.5, 1.15) * size, rng.uniform(.75, 1.2); u = min(t * late, 1.0)
        if u >= 1: continue
        d = v * (1 - (1 - u) ** 2.2); px, py = at[0] + np.cos(a) * d, at[1] + np.sin(a) * d + fall * u * u; vx, vy = np.cos(a) * v * 2.2 * (1 - u) ** 1.2, np.sin(a) * v * 2.2 * (1 - u) ** 1.2 + 2 * fall * u; l = np.hypot(vx, vy) + 1e-3; L = .055 * l + .3; dx, dy = vx / l, vy / l; s, n = (x - px) * dx + (y - py) * dy, -(x - px) * dy + (y - py) * dx
        m = np.clip((z * (1 - u) ** .5 - np.hypot(np.clip(np.abs(s) - L, 0, None), n)) * 2.6, 0, 1); _over(out, r[3], np.exp(-(np.hypot(np.clip(np.abs(s) - L, 0, None), n) / (2.2 * z)) ** 2) * .5 * (1 - u) * edge); _over(out, r[col], m * edge)

def hit(f, n, r, size=1.0, rays=13, ring=False, seed=11, res=4.5, half=48):
    """A blow lands: a white-hot point, needles of light round it, sparks thrown off, and on the hardest a ring of pressure."""
    B = half * size; x, y, H, W = _grid(-B, B, -B, B, res); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, -B, B, -B, B, 5); t = (f + .35) / n; x_, y_ = x / size, y / size; rr = np.hypot(x_, y_); rng = np.random.default_rng(seed); die = np.clip(1 - t, 0, 1)
    _over(out, r[2], np.exp(-(rr / (20 + 14 * t)) ** 2) * .72 * die ** 1.1 * edge); _over(out, r[3], np.exp(-(rr / (12 + 6 * t)) ** 2) * .85 * die ** 1.3 * edge)
    L = [(k * 2 * np.pi / rays + rng.uniform(-.17, .17), rng.choice([.55, .75, 1.0], p=[.4, .35, .25]) * rng.uniform(.85, 1.1)) for k in range(rays)]; go = lambda l, a: (a, 44 * l * np.clip(t * 1.25 - .12, 0, 1) ** .8 * .92, 44 * l * min(1, .46 + 1.5 * t), (2.7 if l > .7 else 1.9) * die ** .75)
    m = _rays(x_, y_, [go(l, a) for a, l in L]); _over(out, r[3], np.clip(_blur(m, 1.5 * res * size) * 1.7, 0, .85) * die ** .5 * edge); _over(out, r[5], m * np.clip(1.25 * die ** .6, 0, 1) * edge); _over(out, r[6], np.clip(m * 1.7 - .8, 0, 1) * np.clip(1.3 * die, 0, 1) * edge)
    if ring: R = 12 + 33 * (1 - (1 - t) ** 2); q = np.exp(-((rr - R) / (2.1 * die + .35)) ** 2) * die ** .9; _over(out, r[3], np.clip(_blur(q, 1.2 * res) * 1.2, 0, .7) * edge); _over(out, r[5], q * .9 * edge)
    c = np.exp(-(rr / (9.5 * die ** .8 + .6)) ** 2) * np.clip(1.6 * die - .1, 0, 1); _over(out, r[5], c * edge); _over(out, r[6], np.clip(c * 1.9 - .45, 0, 1) * edge)
    if t < .5: _over(out, r[6], _twinkle(x_, y_, 0, 0, 40 * (1 - t), .5) * (1 - 2 * t) * edge)
    _streaks(out, x_, y_, edge, r, rng, 12 + 8 * ring, t, 46, .95, 9); return _done(out, -B, -B, res)

def spark(f, r, look): return hit(f, 6, r, 1.0, 12, seed=23)

def slashx(f, r, look):
    """Two blade cuts crossing: each a long lens of light that opens, burns along its edge and closes again."""
    res = 4.5; B = 64; x, y, H, W = _grid(-B, B, -B, B, res); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, -B, B, -B, B, 5); t = (f + .5) / 7; die = np.clip(1 - t, 0, 1); rng = np.random.default_rng(31)
    for i, (a, late) in enumerate(((np.pi * .25, 0), (-np.pi * .25, .10))):
        u = np.clip((t - late) / (1 - late), 0, 1); L = 24 + 38 * (1 - (1 - u) ** 2.4); s, v = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a); v = v - (s / 60) ** 2 * 5 * (1 if i else -1); head = -L + 2 * L * min(1, u * 3.4 + .35); lens = np.clip(1 - (s / L) ** 2, 0, 1) ** .8 * np.clip((head - s) / 9, 0, 1); w = 4.8 * (1 - u) ** .9 * lens + 1e-3; m = np.exp(-(v / w) ** 2) * (lens > .01)
        _over(out, r[2], np.exp(-(v / (w * 3.0 + 1e-3)) ** 2) * (lens > .01) * .8 * die ** .7 * edge); _over(out, r[3], np.exp(-(v / (w * 1.7)) ** 2) * (lens > .01) * .95 * np.clip(1.4 * die, 0, 1) * edge); _over(out, r[6], np.clip(m * 1.5 - .25, 0, 1) * np.clip(1.5 * die, 0, 1) * edge)
        for _ in range(7): q = rng.uniform(-.8, .8) * L; _streaks(out, x, y, edge, r, rng, 1, t, 15, .8, 7, at=(q * np.cos(a), q * np.sin(a)))
    c = np.hypot(x, y); _over(out, r[5], np.exp(-(c / (10 * die + .5)) ** 2) * die * edge); _over(out, r[6], _twinkle(x, y, 0, 0, 34 * die + .5) * die * edge); return _done(out, -B, -B, res)

def arc(f, r, look):
    """A burning crescent: the path of a blade with the fire still on it."""
    r = FIRE; res = 4.5; B = 62; x, y, H, W = _grid(-B, B, -B, B, res); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, -B, B, -B, B, 5); t = (f + .5) / 6; die = np.clip(1 - t, 0, 1); R = 31 + 27 * t; rr = np.hypot(x, y); th = np.degrees(np.arctan2(y, x)); mid = -90 + 14 * t; d = (th - mid + 180) % 360 - 180; span = 64 + 12 * min(1, t * 3); tap = np.clip(1 - (d / span) ** 2, 0, 1); n1 = np.roll(_noise(H, W, 7 * res, 41, .8), int(f * 5 * res), 0); n2 = np.roll(_noise(H, W, 18 * res, 42, .8), int(f * 3 * res), 0)
    inn = R - rr; w = 9.5 * tap ** .8 * (1 - .45 * t); body = np.clip((inn + 2) / 3, 0, 1) * np.clip(1.15 - inn / np.maximum(w * (1.1 + .30 * n1 + .25 * n2), .1), 0, 1) * (tap > .01); _over(out, r[1], np.clip(body * 1.3, 0, 1) * .55 * die ** .6 * edge); _over(out, _ramp(np.clip(.9 - .55 * inn / np.maximum(w, .1) + .10 * n1 - .30 * t, .12, .96), r), np.clip(body * 1.6, 0, 1) * np.clip(1.5 * die, 0, 1) * edge)
    e = np.exp(-((rr - R + .6) / (1.5 * tap + .1)) ** 2) * (tap > .01) * tap ** .4; _over(out, r[4], np.exp(-((rr - R) / (4.2 * tap + .1)) ** 2) * (tap > .01) * tap * .7 * die * edge); _over(out, r[6], e * np.clip(1.6 * die, 0, 1) * edge); rng = np.random.default_rng(43)
    for _ in range(14): a = np.radians(mid + rng.uniform(-.85, .85) * span); _streaks(out, x, y, edge, r, rng, 1, t, 17, .8, -6, at=(np.cos(a) * R, np.sin(a) * R), spread=(a - .5, a + 1.6))
    return _done(out, -B, -B, res)

def burst(f, r, look):
    """A wave of light going out from a hit: a torn ring, needles standing on it, and the flash it came from."""
    res = 3.6; B = 82; x, y, H, W = _grid(-B, B, -B, B, res); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, -B, B, -B, B, 6); t = (f + .5) / 8; die = np.clip(1 - t, 0, 1); rr = np.hypot(x, y); th = np.arctan2(y, x); R = 9 + 64 * (1 - (1 - t) ** 1.9); nz = _noise(H, W, 9 * res, 51, 1.0); wob = 2.2 * np.sin(th * 7 + 1) * t + 1.4 * np.sin(th * 13 - f) * t; q = rr - R - wob
    _over(out, r[2], np.exp(-(rr / (R * .9 + 4)) ** 2) * .50 * die ** 1.3 * edge); _over(out, r[2], np.exp(-(q / (8 * die + 2)) ** 2) * .75 * die ** .7 * edge); inner = np.clip(1 + q / (R * .55 + 1), 0, 1) * (q < 0); _over(out, r[3], inner ** 2.2 * np.clip(.55 + .45 * nz, 0, 1) * .75 * die * edge); ring = np.exp(-(q / (2.0 * die + .5)) ** 2) * np.clip(.78 + .30 * nz, 0, 1); _over(out, r[4], ring * die ** .6 * edge); _over(out, r[6], np.clip(ring * 1.5 - .55, 0, 1) * die ** .7 * edge)
    rng = np.random.default_rng(52); m = _rays(x, y, [(k * np.pi / 7 + rng.uniform(-.12, .12), R * rng.uniform(.55, .8), R * rng.uniform(1.02, 1.28) + 3, 1.9 * die ** .8) for k in range(14)]); _over(out, r[5], m * die ** .5 * edge); c = np.exp(-(rr / (15 * die ** 1.4 + .6)) ** 2) * np.clip(1.5 * die - .35, 0, 1); _over(out, r[6], c * edge); _streaks(out, x, y, edge, r, rng, 18, t, 76, 1.05, 10); return _done(out, -B, -B, res)

def ring(f, r, look):
    """A ring of pressure running out flat over the floor, dust lifted along its edge."""
    res = 3.4; X, Y = 112, 27; x, y, H, W = _grid(-X, X, -Y, Y, res); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, -X, X, -Y, Y, 4); t = (f + .5) / 9; die = np.clip(1 - t, 0, 1); R = 12 + 90 * (1 - (1 - t) ** 1.7); rr = np.hypot(x, y / .18); nz = _noise(H, W, 11 * res, 61, .6); q = rr - R; front = np.clip(.72 + y / 14, .35, 1)
    _over(out, r[1], np.exp(-(rr / (R * .95)) ** 4) * .40 * die * edge); _over(out, r[2], np.exp(-(q / (16 * die + 4)) ** 2) * .7 * die ** .7 * front * edge); lift = np.exp(-((y + 3.5 * die - np.sqrt(np.clip(1 - (x / R) ** 2, 0, 1)) * R * .18) / 4.2) ** 2) * (np.abs(x) < R) * np.clip(.35 + .5 * nz, 0, 1); _over(out, r[4], lift * .45 * die * edge); m = np.exp(-(q / (4.2 * die + 1.6)) ** 2); _over(out, r[4], m * die ** .5 * front * edge); _over(out, r[6], np.clip(m * 1.6 - .7, 0, 1) * die ** .6 * front * edge); return _done(out, -X, -Y, res)

DUSTY = ((150, 142, 132), (198, 190, 178), (236, 230, 220))
def dust(f, r, look):
    """Dust kicked up off the floor: it swells, thins and drifts."""
    res = 4.0; X0, X1, Y0, Y1 = -46, 46, -34, 6; x, y, H, W = _grid(X0, X1, Y0, Y1, res); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, X0, X1, Y0, Y1 + 4, 5); t = (f + .6) / 6; die = np.clip(1 - t, 0, 1); n1 = np.roll(_noise(H, W, 8 * res, 71, 1.), -int(f * 2.4 * res), 0); n2 = _noise(H, W, 17 * res, 72, 1.); d = np.zeros((H, W), np.float32); rng = np.random.default_rng(73)
    for k in range(9): px, s = rng.uniform(-15, 15) * (1 + 1.2 * t), rng.uniform(4.5, 8) * (.55 + 1.0 * t); py = -3 - rng.uniform(1, 13) * t; d = np.maximum(d, np.exp(-(((x - px) / (s * 1.35)) ** 2 + ((y - py) / s) ** 2)))
    d = np.clip(d * 1.35 + .24 * n1 * d + .18 * n2 * d - .18 - .30 * t, 0, 1) * np.clip((3 - y) / 3, 0, 1); n1 = np.minimum(n1, 2); _over(out, DUSTY[0], np.clip(d * 1.5, 0, 1) * .62 * die ** .8 * edge); _over(out, DUSTY[1], np.clip(d * 1.7 - .35 + .16 * n1, 0, 1) * .62 * die ** .8 * edge); _over(out, DUSTY[2], np.clip(d * 1.6 - .75 + .25 * n1 - (y + 8) / 40, 0, 1) * .6 * die * edge); return _done(out, X0, Y0, res)

def warp(f, r, look):
    """A shaft of light comes down where he is about to stand, strikes the floor and breaks up into sparks."""
    res = 2.6; X, Y0, Y1 = 66, -262, 10; x, y, H, W = _grid(-X, X, Y0, Y1, res); out = np.zeros((H, W, 4), np.float32); edge = np.clip(np.minimum(x + X, X - x) / 8, 0, 1) * np.clip((Y1 - y) / 4, 0, 1); n = 12; down = min(1, (f + 1) / 3.6) ** 1.4; fade = 1 if f < 6 else max(0., 1 - (f - 5) / 6.5); foot = Y0 + 258 * down; w = 20 * (1 if f < 5 else max(.10, 1 - (f - 4) / 7.2)); n1 = np.roll(_noise(W, H, 16 * res, 81, 3.2).T, int(f * 26 * res), 0); n2 = np.roll(_noise(W, H, 44 * res, 82, 2.6).T, int(f * 15 * res), 0); tip = np.clip((foot - y) / 16, 0, 1); d = np.abs(x + n2 * 1.6) / w
    _over(out, r[2], np.exp(-(d / 1.65) ** 2) * .62 * fade * tip * edge); _over(out, r[3], np.clip(1.15 - d, 0, 1) * np.clip(.72 + .28 * n1, 0, 1) * .85 * fade * tip * edge); _over(out, r[5], np.exp(-(d / .50) ** 2) * np.clip(.86 + .2 * n1, 0, 1) * fade * tip * edge); _over(out, r[6], np.exp(-(d / .25) ** 2) * fade * tip * edge); _over(out, r[6], np.exp(-(np.hypot(x / 1.3, y - foot + 6) / 13) ** 2) * (down < 1) * edge)
    if f >= 3: u = (f - 3) / 9; R = 12 + 48 * (1 - (1 - u) ** 2); g = np.hypot(x, y / .20); _over(out, r[2], np.exp(-(g / (R * 1.05)) ** 2) * .9 * fade * edge); q = np.exp(-((g - R) / (7 * (1 - u) + 1.5)) ** 2); _over(out, r[5], q * (1 - u) ** .6 * edge); _over(out, r[6], np.exp(-(np.hypot(x / 2.2, y) / (9 * fade + .5)) ** 2) * fade * edge); rng = np.random.default_rng(83); _streaks(out, x, y, edge, r, rng, 26, u + .04, 92, 1.1, 26, spread=(np.pi * 1.12, np.pi * 1.88))
    return _done(out, -X, Y0, res)

def _burn(x, y, H, W, res, f, n, seed, cell=10):
    """Turbulence for a loop of fire running to the right."""
    roll = lambda a, s: np.roll(a, int(round(W * f * s / n)), 1); return roll(_noise(H, W, cell * .8 * res, seed, 2.4), 2), roll(_noise(H, W, cell * 1.7 * res, seed + 1, 2.0), 1)

def beam(f, r, look):
    """What comes out of eyes, mouths and hands. Light: a white line in a sleeve of colour with two threads wound round it.
    Fire (look 'fire'): a breath that leaves narrow and opens into rolling flame."""
    res = 2.5; X0, X1, Y = -16, 304, 31; x, y, H, W = _grid(X0, X1, -Y, Y, res); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, X0, X1, -Y, Y, 7); q = f / N * 2 * np.pi; fine, big = _burn(x, y, H, W, res, f, N, 91)
    if look == "fire":
        t = np.clip((x + 6) / 300, 0, 1); w = 3.5 + 21 * t ** .62; d = np.abs(y + big * 3.2 * t ** .5) / w; end = np.clip((292 + big * 12 - x) / 52, 0, 1) * np.clip((x + 9) / 8, 0, 1); fl = np.clip((1.18 - d) / .62 + .52 * fine * (.35 + .8 * t) + .25 * big * t - .18 * t, 0, 1.25) * end; _over(out, r[1], np.clip(fl * 1.1, 0, 1) * .8 * edge); _over(out, _ramp(np.clip(fl * .72 - .16 * t + .16 * np.clip(1 - d, 0, 1), .08, .95), r), np.clip(fl * 1.6 - .28, 0, 1) * .95 * edge)
        _over(out, r[5], np.exp(-(y / (2.6 + 4 * t)) ** 2) * np.clip(1 - t * 1.25, 0, 1) * end * np.clip(.8 + .3 * fine, 0, 1) * edge); _over(out, r[6], np.exp(-(np.hypot((x - 1) / 1.6, y) / 6) ** 2) * edge)
    else:
        end = np.clip((294 + big * 8 - x) / 34, 0, 1) * np.clip((x + 9) / 10, 0, 1); w = 13 * np.clip((x + 10) / 24, .02, 1) ** .5 * (1 + .05 * np.sin(x * .11 - q * 2)); d = np.abs(y + big * .8) / w; _over(out, r[1], np.clip(1.5 - d * .9, 0, 1) * .55 * end * edge); _over(out, r[2], np.clip(1.25 - d, 0, 1) * np.clip(.72 + .30 * fine, 0, 1) * .9 * end * edge); _over(out, r[3], np.clip(1.05 - d * 1.5, 0, 1) * np.clip(.85 + .25 * fine, 0, 1) * end * edge)
        for s in (1, -1): h = np.sin(x * .082 - q * 2 + (s > 0) * np.pi) * w * .86; dep = np.cos(x * .082 - q * 2 + (s > 0) * np.pi); _over(out, r[5], np.exp(-((y - h) / (1.1 + .4 * dep)) ** 2) * (.62 + .3 * dep) * end * edge)
        core = np.exp(-(y / (4.1 + .7 * np.sin(x * .15 - q * 3))) ** 2); _over(out, r[5], np.clip(_blur(core.astype(np.float32), 1.4 * res) * 1.1, 0, .9) * end * edge); _over(out, r[6], core * end * edge); rng = np.random.default_rng(93)
        for _ in range(22): p = (rng.uniform(0, 1) + f / N * rng.choice([1, 2])) % 1; px, py = 300 * p - 6, rng.uniform(-15, 15); _over(out, r[6], np.clip((.5 - np.hypot(np.clip(np.abs(x - px) - 3, 0, None), y - py)) * 2.6, 0, 1) * np.clip(p * 9, 0, 1) * np.clip((1 - p) * 6, 0, 1) * edge)
        _over(out, r[4], np.exp(-(np.hypot(x - 1, y) / 15) ** 2) * .95 * edge); _over(out, r[6], _twinkle(x, y, 1, 0, 25 + 3 * np.sin(q * 2), .1 * np.sin(q)) * edge)
    return _done(out, X0, -Y, res)

def orb(f, r, look, k=1.0):
    """The thrown energy of a fighter. 'lion': a ball of gold fire behind the edge of a blade; 'dawn': a small sun; 'soul': a pale
    flame round a hollow of shadow; 'coal': a black ember, cracked and burning inside; otherwise a ball of bright plasma."""
    res = 4.4; X0, X1, Y = -58, 32, 30; x, y, H, W = _grid(X0 * k, X1 * k, -Y * k, Y * k, res); edge = _edge(x, y, X0 * k, X1 * k, -Y * k, Y * k, 5); x, y = x / k, y / k; out = np.zeros((H, W, 4), np.float32); q = f / N * 2 * np.pi; roll = lambda a, s: np.roll(a, -int(round(W * f * s / N)), 1); fine, big = roll(_noise(H, W, 5 * res * k, 101, 2.3), 2), roll(_noise(H, W, 12 * res * k, 102, 2.0), 1); cx, R = 6., 14.; c = np.hypot(x - cx, y); th = np.arctan2(y, x - cx); u, v = (x - cx) / R, y / R; z = np.sqrt(np.clip(1 - u * u - v * v, 0, 1)); ball = np.clip((R - c) * 1.8 + .5, 0, 1)
    t = np.clip((cx - x) / 62, 0, 1); d = np.abs(y + big * 4.2 * t) / (R * 1.08 * (1 - t) ** .58 + .4); tail = np.clip((1.16 - d) / .62 + .50 * fine * (.3 + t) - 1.0 * t ** 1.25, 0, 1.2) * np.clip((cx + 9 - x) / 12, 0, 1); glow = np.exp(-(c / 21) ** 2); rng = np.random.default_rng(103)
    # the skin of the ball: turbulence wrapped round a sphere, turning as it flies
    lon = np.arcsin(np.clip(u / np.sqrt(np.clip(1 - v * v, 1e-3, 1)), -1, 1)); sh = _noise(256, 256, 34, 104, 1.0); sx, sy = ((lon / np.pi + .5) * 128 - f / N * 256) % 256, (v * .5 + .5) * 150 + 50; skin = cv2.remap(sh, sx.astype(np.float32), sy.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    if look == "soul":
        _over(out, r[1], np.clip(tail, 0, 1) * .75 * edge); _over(out, _ramp(np.clip(tail * .70 - .10 * t, .05, .82), r), np.clip(tail * 1.4 - .28, 0, 1) * .9 * edge); _over(out, r[2], glow * .8 * edge); fl = np.clip((1.10 - c / (R * (1 + .10 * np.sin(th * 5 + q * 2) + .09 * np.sin(th * 3 - q)))) * 3.5, 0, 1); _over(out, _ramp(np.clip(.55 + .16 * skin + .30 * (1 - z), .1, .97), r), fl * edge)
        _over(out, r[5], np.exp(-((c - R * .80) / 2.3) ** 2) * np.clip(.62 + .45 * skin, 0, 1) * .9 * edge); hol = np.clip(1.15 - np.hypot((x - cx - 1) / 8.6, y / 7.6) + .18 * skin, 0, 1); _over(out, (18, 4, 10), np.clip(hol * 2.6, 0, 1) * .93 * edge); sw = np.exp(-(np.abs(np.sin(th * 1.5 - c * .46 + q * 2)) / .16) ** 2) * (c < 9); _over(out, r[4], sw * np.clip(c / 8, 0, 1) * .75 * edge); _over(out, r[6], np.exp(-(np.hypot(x - cx, y) / 1.7) ** 2) * (.75 + .25 * np.sin(q * 2)) * edge)
    elif look == "coal":
        _over(out, (16, 8, 14), np.clip(tail * 1.25, 0, 1) * .88 * edge); _over(out, r[3], np.clip(tail * 1.1 - .78 + .3 * fine, 0, 1) * .8 * edge); _over(out, r[2], glow * .85 * edge); cr = np.exp(-(np.abs(skin) / .13) ** 2); lit = np.clip(.5 * z - .35 * v - .2 * u, 0, 1); _over(out, np.float32([34, 24, 28]) + np.float32([66, 52, 54]) * lit[..., None], ball * edge); _over(out, r[2], ball * np.exp(-(np.abs(skin) / .34) ** 2) * .85 * edge); _over(out, _ramp(.62 + .30 * np.sin(q + skin), r), ball * cr * edge); _over(out, r[4], np.exp(-((c - R) / 1.5) ** 2) * np.clip(.35 + u * .6, 0, 1) * edge)
    else:
        _over(out, r[1], np.clip(tail, 0, 1) * .65 * edge); _over(out, _ramp(np.clip(tail * .76 - .08 * t, .05, .88), r), np.clip(tail * 1.35 - .22, 0, 1) * .88 * edge); _over(out, r[2], glow * .85 * edge)
        if look == "dawn":
            ry = np.clip(np.sin(th * 12 + q) * .6 + np.sin(th * 7 - q) * .5, 0, 1) * np.exp(-((c - R) / 9) ** 2) * (c > R * .8); _over(out, r[5], ry * .9 * edge); _over(out, _ramp(np.clip(.72 + .10 * skin + .22 * z, 0, 1), r), ball * edge); _over(out, r[6], np.exp(-(c / 8.5) ** 2) * edge); tw = _twinkle(x, y, cx, 0, 29 + 2 * np.sin(q * 2), .06 * np.sin(q)); _over(out, r[6], tw * edge)
            hl = np.hypot((x - cx) / .32, y); _over(out, r[5], np.exp(-((hl - 22) / 1.6) ** 2) * .55 * edge)
        else:
            sw = np.sin(th * 3 + c * .42 - q * 3); _over(out, _ramp(np.clip(.50 + .17 * skin + .10 * sw + .24 * (1 - z), .1, .96), r), ball * edge); _over(out, r[5], np.exp(-((c - R) / 1.5) ** 2) * .9 * edge); arcs = np.exp(-(np.abs(skin + .35 * np.sin(q)) / .10) ** 2) * ball; _over(out, r[6], arcs * .85 * edge); _over(out, r[6], np.exp(-(c / 6.2) ** 2) * edge)
            if look == "lion":      # the blade in front of it: a crescent, white along its edge
                bx, BR = cx - 17, 37.; cc = np.hypot(x - bx, y); a = np.arctan2(y, x - bx); tp = np.clip(1 - (a / .82) ** 2, 0, 1); inn = BR + 2 - cc; cres = np.clip(inn / 1.0, 0, 1) * np.clip(1 - inn / (7.5 * tp + .01), 0, 1) * (tp > .01); _over(out, r[3], np.exp(-((cc - BR) / (4.6 * tp + .1)) ** 2) * tp ** .5 * .8 * edge); _over(out, r[4], np.clip(cres * 1.6, 0, 1) * edge); _over(out, r[6], np.exp(-((cc - BR - .9) / (1.25 * tp ** .5 + .05)) ** 2) * (tp > .01) * tp ** .3 * edge)
    for _ in range(12): p = (rng.uniform(0, 1) + f / N) % 1; px, py = cx - 62 * p, rng.uniform(-12, 12) * (1 + .5 * p); _over(out, r[5], np.clip((1.25 * (1 - p) + .15 - np.hypot(x - px, y - py)) * 2.3, 0, 1) * edge)
    return _done(out, X0 * k, -Y * k, res)

def explosion(f, r, look):
    """A fireball: white inside for a moment, then rolling orange, then the smoke it leaves."""
    r = FIRE; res = 3.2; X, Y0, Y1 = 92, -158, 10; x, y, H, W = _grid(-X, X, Y0, Y1, res); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, -X, X, Y0, Y1 + 6, 8); t = (f + .5) / 11; R = 22 + 56 * (1 - (1 - t) ** 2.3); cy = -14 - 34 * t; n1 = np.roll(_noise(H, W, 11 * res, 111, 1.), -int(f * 2.5 * res), 0); n2 = np.roll(_noise(H, W, 26 * res, 112, 1.), -int(f * 1.6 * res), 0); d = np.hypot(x / 1.08, (y - cy) / np.where(y > cy, .55, 1.0)) / R; body = np.clip((1.08 - d + .15 * n1 + .15 * n2) * 2.6, 0, 1) * np.clip((6 - y) / 6, 0, 1); heat = np.clip(1.22 - .74 * d + .13 * n1 + .10 * n2 - 1.25 * t, 0, 1); fade = 1 - _S((t - .62) / .38)
    smoke = np.clip(.30 + .16 * n1 + .12 * n2 - (y - cy) / (3.2 * R), .05, .8); _over(out, np.float32([40, 34, 32]) + np.float32([118, 104, 96]) * smoke[..., None], body * .90 * fade * edge); _over(out, r[1], np.clip(heat * 2.2 - .2, 0, 1) * body * edge); _over(out, _ramp(np.clip(heat * 1.02, 0, 1), r), np.clip(heat * 2.6 - .62, 0, 1) * body * edge); _over(out, r[2], np.exp(-d ** 2 * 1.1) * .55 * np.clip(1 - 1.5 * t, 0, 1) * edge)
    if t < .30: _over(out, r[6], np.exp(-(d / (.95 - 1.9 * t)) ** 2) * (1 - t / .30) * edge)
    rng = np.random.default_rng(113); _streaks(out, x, y, edge, r, rng, 30, t * 1.05, 118, 1.5, 44, spread=(np.pi * 1.04, np.pi * 1.96), at=(0, -12)); return _done(out, -X, Y0, res)

def _column(f, n, r, X, top, seed, width, once=True, dark=False):
    """A standing column of fire; `dark` burns black with only its edges alight."""
    res = 2.8; Y1 = 10; x, y, H, W = _grid(-X, X, -top, Y1, res); out = np.zeros((H, W, 4), np.float32); edge = np.clip(np.minimum(x + X, X - x) / 7, 0, 1) * np.clip((Y1 - y) / 4, 0, 1) * (np.clip((y + top) / 10, 0, 1) if once else 1); per = H if not once else None; rollv = lambda a, s: np.roll(a, -int(round(H * f * s / n)) if not once else -int(f * 11 * s * res), 0); n1, n2 = rollv(_noise(W, H, 11 * res, seed, 2.3).T, 2), rollv(_noise(W, H, 30 * res, seed + 1, 1.9).T, 1)
    rise = min(1, (f + 1) / 3.5) if once else 1; fade = 1 if (not once or f < n * .55) else max(0., 1 - (f - n * .55) / (n * .42)); h = (top - 12) * rise; u = np.clip((8 - y) / h, 0, 1.3); w = width * (1.25 - .45 * np.clip(u, 0, 1)) * (1 if not once else np.clip(1.25 - u, 0, 1) ** .45) * (1 + .45 * np.exp(-u * 9)); d = np.abs(x + n2 * 4.5 * np.clip(u * 2, 0, 1)) / np.maximum(w, .1); fl = np.clip((1.15 - d) / .60 + .48 * n1 * (.4 + .5 * u) + .2 * n2 - (1.15 * u ** 2.2 if once else 0), 0, 1.3) * fade
    if dark: _over(out, r[2], np.clip(fl * 1.2, 0, 1) * .7 * edge); _over(out, r[4], np.clip(fl * 1.8 - .25, 0, 1) * .9 * edge); _over(out, (14, 4, 12), np.clip(fl * 2.0 - .95, 0, 1) * .97 * edge); _over(out, r[3], np.exp(-((fl - .55) / .09) ** 2) * .8 * edge)
    else: _over(out, r[1], np.clip(fl, 0, 1) * .75 * edge); _over(out, _ramp(np.clip(fl * .80 - .14 * np.clip(u, 0, 1), .06, .97), r), np.clip(fl * 1.5 - .2, 0, 1) * .95 * edge); _over(out, r[6], np.exp(-(d / .36) ** 2) * np.clip(1 - u * (.9 if once else .0), 0, 1) * fade * .9 * edge)
    g = np.hypot(x, y / .2); _over(out, r[3], np.exp(-(g / (width * 2.3 * rise)) ** 2) * .8 * fade * edge); _over(out, r[5], np.exp(-(g / (width * 1.1 * rise)) ** 2) * (.25 if dark else .9) * fade * edge); rng = np.random.default_rng(seed + 2)
    for _ in range(20): p = (rng.uniform(0, 1) + f / (n if not once else 9.)) % 1; px, py = rng.uniform(-1.5, 1.5) * width * (.5 + p) + 3 * np.sin(p * 7), 4 - (top - 20) * p * rise; _over(out, r[5], np.clip((1.7 * (1 - p) + .2 - np.hypot(x - px, y - py)) * 1.7, 0, 1) * fade * edge)
    return _done(out, -X, -top, res)
def fireburst(f, r, look): return _column(f, 13, FIRE, 68, 196, 121, 20)
def pillar(f, r, look): return _column(f, 4, COAL if look == "coal" else GOLD, 50, 262, 131, 21, once=False, dark=look == "coal")

def smoke(f, r, look):
    """Black smoke standing out of a pool of shadow, embers of his colour carried up in it."""
    res = 2.8; X, Y0, Y1 = 70, -160, 10; x, y, H, W = _grid(-X, X, Y0, Y1, res); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, -X, X, Y0, Y1 + 4, 8); rollv = lambda a, s: np.roll(a, -int(round(H * f * s / N)), 0); n1, n2 = rollv(_noise(W, H, 13 * res, 141, 1.3).T, 1), rollv(_noise(W, H, 34 * res, 142, 1.3).T, 1); u = np.clip((8 - y) / 150, 0, 1.1); w = 27 + 19 * np.sin(np.pi * np.clip(u * 1.05, 0, 1)); d = np.abs(x + n2 * 7 * u) / w; s = np.clip((1.12 - d) * 1.9 + .42 * n1 + .30 * n2 - 1.5 * u ** 2.6, 0, 1) * np.clip(u * 9, 0, 1)
    _over(out, (10, 4, 14), np.clip(s * 1.2, 0, 1) * .88 * edge); _over(out, np.float32([60, 46, 66]), np.clip(s * 1.1 - .62 + .30 * n1 - x / 210, 0, 1) * .55 * edge); _over(out, r[2], np.exp(-((s - .30) / .10) ** 2) * .30 * edge); g = np.hypot(x, y / .17); _over(out, (4, 1, 6), np.clip(1.25 - g / 56, 0, 1) * .95 * edge); _over(out, r[2], np.exp(-((g - 54) / 5) ** 2) * .55 * edge); rng = np.random.default_rng(143)
    for _ in range(16): p = (rng.uniform(0, 1) + f / N) % 1; px, py = rng.uniform(-36, 36) + 5 * np.sin(p * 7), 2 - 140 * p; e = np.hypot(x - px, y - py); _over(out, r[3], np.exp(-(e / 2.6) ** 2) * np.sin(np.pi * p) * .8 * edge); _over(out, r[5], np.clip((1.1 - e) * 2, 0, 1) * np.sin(np.pi * p) * edge)
    return _done(out, -X, Y0, res)

def rays(f, r, look):
    """Light standing behind a fighter: soft beams that turn slowly, and a ring going out."""
    res = 2.4; B = 100; x, y, H, W = _grid(-B, B, -B, B, res); out = np.zeros((H, W, 4), np.float32); rr, th = np.hypot(x, y), np.arctan2(y, x); edge = np.clip((B - 3 - rr) / 22, 0, 1); q = f / N; a = th + q * 2 * np.pi / 16; b = np.clip(np.cos(a * 16) * .5 + .30 + .35 * np.cos(a * 32 + 1), 0, 1) * np.exp(-(rr / 62) ** 2); _over(out, r[2], np.exp(-(rr / 56) ** 2) * .42 * edge); _over(out, r[4], b * .62 * edge); _over(out, r[5], np.exp(-(rr / 24) ** 2) * .62 * edge)
    R = 20 + 76 * q; _over(out, r[5], np.exp(-((rr - R) / 2.6) ** 2) * (1 - q) * .8 * edge); return _done(out, -B, -B, res)

def ember(f, r, look):
    """Embers thrown up out of a fire."""
    r = FIRE; res = 4.0; X, Y0, Y1 = 38, -62, 46; x, y, H, W = _grid(-X, X, Y0, Y1, res); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, -X, X, Y0, Y1, 4); t = (f + .4) / 6; rng = np.random.default_rng(151)
    for _ in range(17): px0, v, z, sw = rng.uniform(-26, 26), rng.uniform(40, 92), rng.uniform(.7, 1.7), rng.uniform(0, 6); px, py = px0 * (1 + .25 * t) + 3 * np.sin(t * 6 + sw), 40 - v * t ** .8; k = np.clip((1 - t) * 1.5, 0, 1) * rng.uniform(.7, 1); e = np.hypot(x - px, (y - py) * .8); _over(out, r[2], np.exp(-(e / (3.2 * z)) ** 2) * .65 * k * edge); _over(out, r[4], np.clip((z - e) * 2.2, 0, 1) * k * edge); _over(out, r[6], np.clip((z * .5 - e) * 2.5, 0, 1) * k * edge)
    return _done(out, -X, Y0, res)

def aura(f, r, look):
    """Power standing round a fighter: tongues of light that start at the floor, run up past the shoulders and come to points, clear in the middle."""
    res = 3.0; X, Y0, Y1 = 60, -178, 9; x, y, H, W = _grid(-X, X, Y0, Y1, res); out = np.zeros((H, W, 4), np.float32); edge = np.clip(np.minimum(x + X, X - x) / 6, 0, 1) * np.clip((y - Y0) / 8, 0, 1) * np.clip((Y1 - y) / 5, 0, 1); rollv = lambda a, s: np.roll(a, -int(round(H * f * s / N)), 0); n1, n2 = rollv(_noise(W, H, 7 * res, 161, 2.6).T, 2), rollv(_noise(W, H, 20 * res, 162, 2.0).T, 1); u = (5 - y) / 168; uc = np.clip(u, 0, 1)
    wide = lambda q: 33 * np.clip(1 - np.clip(q, 0, 1) ** 2.4, 0, 1) ** .75 * np.clip(.78 + q * .9, 0, 1); inn = wide(uc) - np.abs(x + n2 * 1.0) - 90 * np.clip(u - .97, 0, 1); rt = np.random.default_rng(164)
    for i in range(22):      # the tongues: rooted in the light, leaning out, curling in again at the point
        s, c = 1 if i % 2 else -1, rt.choice([1, 1, 2]); p = (i / 22. * 1.0 + rt.uniform(0, .05) + c * f / N) % 1; L = rt.uniform(26, 46) * (.55 + .6 * np.sin(np.pi * min(1, p * 1.1))); root = 5 - 168 * p * .86; t = np.clip((root - y) / L, 0, 1); cx = s * (wide(p) * .80 * (1 - .18 * t) + (11 * np.sin(np.pi * .62 * t) + 2.5 * np.sin(p * 9 + i)) * (1 - .5 * p)); hw = rt.uniform(5.5, 8.5) * (1 - t) ** .75 * np.clip((root + 6 - y) / 10, 0, 1); inn = np.maximum(inn, np.where((y < root + 6) & (y > root - L), hw - np.abs(x - cx - n1 * .9 * t), -99))
    inn = cv2.GaussianBlur(inn.clip(-30, 60).astype(np.float32), (0, 0), .55 * res) + .9 * n1; rim = np.clip(inn / 1.3, 0, 1); band = rim * np.exp(-np.clip(inn, 0, None) / 6.5); deep = rim * np.exp(-np.clip(inn, 0, None) / 15); k = np.clip(u * 14, 0, 1)
    _over(out, r[2], np.exp(-np.clip(-inn, 0, None) / 4.5) * .42 * k * edge); _over(out, r[2], deep * .55 * k * edge); _over(out, r[3], np.clip(band * 1.25, 0, 1) * .85 * k * edge); _over(out, r[5], np.clip(band * 1.7 - .78 + .12 * n1, 0, 1) * .95 * k * edge); _over(out, r[6], np.exp(-((inn - 1.5) / 1.1) ** 2) * .55 * k * edge); g = np.hypot(x, (y - 1) / .2); _over(out, r[3], np.exp(-((g - 34) / 7) ** 2) * .6 * edge); rng = np.random.default_rng(163)
    for _ in range(12): p = (rng.uniform(0, 1) + f / N) % 1; s = rng.choice([-1, 1]); px, py = s * rng.uniform(20, 46) * (1 - .3 * p), 2 - 168 * p; _over(out, r[6], np.clip((.9 - np.hypot(x - px, np.clip(np.abs(y - py) - 2.2, 0, None))) * 2, 0, 1) * np.sin(np.pi * p) * edge)
    return _done(out, -X, Y0, res)

def muzzle(f, r, look):
    """Fire at the mouth of a gun."""
    r = FIRE; res = 5.0; X0, X1, Y = -14, 52, 22; x, y, H, W = _grid(X0, X1, -Y, Y, res); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, X0, X1, -Y, Y, 4); k = 1.0 if f == 0 else .74; n1 = _noise(H, W, 4 * res, 171 + f, 1.9); t = np.clip(x / (43 * k), 0, 1); w = 8.5 * k * np.clip(np.sin(np.pi * np.clip(t * .92 + .08, 0, 1)), 0, 1) ** .8 + .1; fl = np.clip((1.15 - np.abs(y) / w) / .6 + .4 * n1 - .8 * t ** 2, 0, 1.2) * (x > -2); _over(out, r[2], np.exp(-(np.hypot(x - 8, y * 1.3) / (17 * k)) ** 2) * .85 * edge)
    _over(out, _ramp(np.clip(fl * .8, .08, .96), r), np.clip(fl * 1.5 - .2, 0, 1) * edge); _over(out, r[5], _rays(x, y, [(a + .2 * f, 2, L * k, 2.1) for a, L in ((-1.05, 19), (1.05, 19), (-.5, 25), (.5, 25), (-1.9, 11), (1.9, 11))]) * edge); _over(out, r[6], np.exp(-(np.hypot((x - 2) / 1.5, y) / (6 * k)) ** 2) * edge); return _done(out, X0, -Y, res)
def muzzle2(f, r, look): return muzzle(1, r, look)
def tracer(f, r, look):
    """A rifle round: a hot point and the line it burns in the air."""
    r = FIRE; res = 5.0; X0, X1, Y = -40, 20, 8; x, y, H, W = _grid(X0, X1, -Y, Y, res); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, X0, X1, -Y, Y, 2.5); t = np.clip((14 - x) / 52, 0, 1); k = (x < 16); w = 1.9 * (1 - t) ** .8 + .05; _over(out, r[2], np.exp(-(y / (w * 2.6 + .1)) ** 2) * (1 - t) * k * .8 * edge); _over(out, r[4], np.exp(-(y / w) ** 2) * (1 - t) ** .6 * k * edge); _over(out, r[6], np.exp(-(np.hypot((x - 11) / 3.6, y) / 1.7) ** 2) * edge); return _done(out, X0, -Y, res)

def parry(f, r, look):
    """A blow turned aside: a wall of light for an instant, and the blow running off it in sparks."""
    r = STEEL; res = 4.5; B = 54; x, y, H, W = _grid(-B, B, -B, B, res); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, -B, B, -B, B, 5); t = (f + .5) / 8; die = 1 - t; rr = np.hypot(x, y); R = 12 + 35 * (1 - (1 - t) ** 2); q = np.exp(-((rr - R) / (2.4 * die + .4)) ** 2); _over(out, r[2], np.exp(-(rr / (R + 3)) ** 4) * .36 * die * edge); _over(out, r[3], np.clip(_blur(q, 1.6 * res) * 1.4, 0, .8) * die ** .6 * edge); _over(out, r[6], q * die ** .6 * edge); _over(out, r[5], _rays(x, y, [(np.pi / 2 * i + .785 * (i > 3), 0, (44 if i < 4 else 24) * min(1, .5 + t), 2.8 * die) for i in range(8)]) * die ** .5 * edge); _over(out, r[6], np.exp(-(rr / (9 * die + .5)) ** 2) * die * edge); _streaks(out, x, y, edge, r, np.random.default_rng(181), 16, t, 50, .95, 8); return _done(out, -B, -B, res)

KINDS = {k: globals()[k] for k in "spark slashx arc burst ring dust warp beam orb explosion fireburst pillar smoke rays ember aura muzzle muzzle2 tracer parry".split()}
_memo = {}
def render(kind, frame, accent, look=""):
    """The same effect in the same colour is painted once and shared."""
    two = kind == "orb2"; k = (kind, frame, tuple(int(v) for v in accent[:3]), look)
    if k not in _memo: r = COAL if look == "coal" and kind in ("orb", "orb2", "beam") and accent is None else ramp(accent); _memo[k] = orb(frame, r, look, .84) if two else KINDS[kind](frame, r, look)
    im, ax, ay, res = _memo[k]; return im.copy(), ax, ay, res

# ── the engine's own effects (data/fightfx.sff) ──────────────────────────────
def guard(f, n=12):
    """A blow stopped: a curved plate of blue light in front of the guard, ringing."""
    r = STEEL; res = 5.0; X0, X1, Y = -26, 34, 40; x, y, H, W = _grid(X0, X1, -Y, Y, res); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, X0, X1, -Y, Y, 4); t = (f + .4) / n; die = 1 - t; R = 30 + 9 * t; cx = -24 + 8 * t; c = np.hypot(x - cx, y * (1 - .1 * t)); a = np.arctan2(y, x - cx); tp = np.clip(1 - (a / (1.02 + .12 * t)) ** 2, 0, 1); hexa = np.clip(np.cos(y * .62) * np.cos(a * 14), 0, 1); q = np.exp(-((c - R) / (2.3 * die * tp + .35)) ** 2) * tp ** .5
    _over(out, r[2], np.exp(-((c - R) / 7) ** 2) * tp * .75 * die * edge); _over(out, r[3], np.clip(1 - np.abs(c - R + 5) / 6, 0, 1) * tp * (.35 + .65 * hexa) * .65 * die ** 1.2 * edge); _over(out, r[5], q * die ** .5 * edge); _over(out, r[6], np.clip(q * 1.7 - .7, 0, 1) * die ** .6 * edge); _over(out, r[6], np.exp(-(np.hypot(x - 5, y) / (10 * die ** 1.6 + .4)) ** 2) * die ** 1.2 * edge); _streaks(out, x, y, edge, r, np.random.default_rng(191), 11, t, 34, .8, 6, spread=(-1.3, 1.3), at=(5, 0)); return _done(out, X0, -Y, res)

def wall(f, size, n=15):
    """Thrown against a wall: a ring standing upright and the plaster coming off it."""
    res = 5.0; X0, X1, Y = -14 * size, 44 * size, 44 * size; x, y, H, W = _grid(X0, X1, -Y, Y, res); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, X0, X1, -Y, Y, 4); t = (f + .4) / n; die = 1 - t; x, y = x / size, y / size; R = 9 + 29 * (1 - (1 - t) ** 2); g = np.hypot(x / .22, y); nz = _noise(H, W, 8 * res, 201, 1.); q = np.exp(-((g - R) / (4 * die + .8)) ** 2); _over(out, DUSTY[1], np.exp(-((g - R) / 11) ** 2) * np.clip(.6 + .4 * nz, 0, 1) * .6 * die * edge); _over(out, DUSTY[2], q * die ** .5 * edge); _over(out, (255, 255, 250), np.clip(q * 1.6 - .7, 0, 1) * die ** .6 * edge); _streaks(out, x, y, edge, np.float32([[90, 82, 74]] * 3 + [[196, 186, 172]] * 2 + [[246, 240, 230]] * 2), np.random.default_rng(202), int(12 * size), t, 40, 1.1, 14, spread=(-1.1, 1.1)); return _done(out, X0 * size if 0 else X0, -Y, res)

def charge(f, level, n=30):
    """Power drawn in: lines of light falling to one point, the point filling, then the burst."""
    r = STEEL; size = (.78, 1.0, 1.16)[level]; res = 3.6; B = 76 * size; x, y, H, W = _grid(-B, B, -B, B, res); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, -B, B, -B, B, 6); x, y = x / size, y / size; rr = np.hypot(x, y); t = (f + .5) / n; rng = np.random.default_rng(211 + level); L = []
    for _ in range(16 + 7 * level):
        a, t0, s = rng.uniform(0, 2 * np.pi), rng.uniform(-.05, .48), rng.uniform(.14, .22); u = (t - t0) / s
        if 0 < u < 1: r1 = 72 * (1 - u) ** 1.2 + 3; L.append((a, max(r1 - 26 * np.sin(np.pi * u), 2), r1, 1.9 * np.sin(np.pi * u) ** .6))
    m = _rays(x, y, L); _over(out, r[2], np.clip(_blur(m, 1.6 * res) * 1.8, 0, .8) * edge); _over(out, r[6], m * edge); g = np.clip(t / .5, 0, 1) ** 1.5 * (1 - _S((t - .52) / .22)); R = 3 + 15 * g; _over(out, r[2], np.exp(-(rr / (R * 2.4)) ** 2) * .85 * g * edge); _over(out, r[4], np.exp(-(rr / (R * 1.1)) ** 2) * np.clip(g * 1.6, 0, 1) * edge); _over(out, r[6], np.exp(-(rr / (R * .62)) ** 2) * np.clip(g * 1.8, 0, 1) * edge)
    for i in range(level + 1):
        v = (t - .50 - .09 * i) / .42
        if 0 < v < 1: Rr = 8 + 60 * (1 - (1 - v) ** 2); q = np.exp(-((rr - Rr) / (2.8 * (1 - v) + .5)) ** 2); _over(out, r[3], np.clip(_blur(q, 1.6 * res) * 1.3, 0, .8) * (1 - v) * edge); _over(out, r[6], q * (1 - v) ** .7 * edge)
    v = (t - .50) / .3
    if 0 < v < 1: _over(out, r[6], _twinkle(x, y, 0, 0, 72 * (1 - v), .4) * (1 - v) * edge); _over(out, r[5], np.exp(-(rr / (22 * (1 - v) + 1)) ** 2) * (1 - v) * edge)
    return _done(out, -B, -B, res)

def blood(f, size, n):
    """Drops, dark and wet, thrown the way the blow went."""
    res = 5.0; X0, X1, Y0, Y1 = -12 * size, 44 * size, -24 * size, 30 * size; x, y, H, W = _grid(X0, X1, Y0, Y1, res); out = np.zeros((H, W, 4), np.float32); x, y = x / size, y / size; t = (f + .5) / n; rng = np.random.default_rng(221)
    for _ in range(int(20 * size + 6)): a, v, z = rng.normal(-.25, .55), rng.uniform(8, 40), rng.uniform(.6, 2.1); px, py = np.cos(a) * v * (1 - (1 - t) ** 1.8), np.sin(a) * v * (1 - (1 - t) ** 1.8) + 20 * t * t; d = np.hypot((x - px) * .8, y - py); k = np.clip((1 - t) * 2.2, 0, 1); _over(out, (74, 2, 6), np.clip((z - d) * 2.4, 0, 1) * k); _over(out, (176, 18, 20), np.clip((z * .62 - np.hypot(x - px + .3, y - py + .4)) * 2.4, 0, 1) * k); _over(out, (255, 170, 160), np.exp(-(np.hypot(x - px + z * .3, y - py + z * .35) / (z * .22)) ** 2) * k * .8)
    return _done(out, X0, Y0, res)

def powerup(f):
    """Rings of gold running out over the floor: fifteen frames to start, seven that repeat."""
    r = GOLD; res = 3.2; X, Y = 120, 24; x, y, H, W = _grid(-X, X, -Y, Y, res); out = np.zeros((H, W, 4), np.float32); edge = _edge(x, y, -X, X, -Y, Y, 4); g = np.hypot(x, y / .135)
    for i in range(-3, 4):
        v = (f - 15) / 7. + i if f >= 15 else (f - 15) / 7. + i; p = v / 3.
        if not 0 < p < 1 or (f < 15 and v * 7 > f + 1): continue
        R = 108 * p ** .8; q = np.exp(-((g - R) / (8 * (1 - p) + 2)) ** 2); k = np.sin(np.pi * p) ** .6; _over(out, r[2], np.exp(-((g - R) / 20) ** 2) * .5 * k * edge); _over(out, r[4], q * k * edge); _over(out, r[6], np.clip(q * 1.6 - .8, 0, 1) * k * edge)
    _over(out, r[3], np.exp(-(g / 34) ** 2) * min(1, f / 8.) * .7 * edge); return _done(out, -X, -Y, res)

def fightfx(data):
    """Repaint the engine's effect file. The floor dust (60-62, 120) was painted before and is kept as it is."""
    import struct, io
    from PIL import Image
    from charforge import write_sffv2
    d = open(os.path.join(data, "fightfx.sff"), "rb").read(); so, n, po, pn, lo, ln, to, tn = struct.unpack_from("<IIIIIIII", d, 36); S, A = [], []
    for i in range(n):
        g, num, w, h, ax, ay, link, fmt, dep, off, l, pl, fl = struct.unpack_from("<HHHHhhHBBIIHH", d, so + 28 * i); b = (to if fl & 1 else lo) + off
        if g in (60, 61, 62, 120): S.append((g, num, Image.open(io.BytesIO(d[b + 4:b + l])).convert("RGBA"), ax, ay))
    def add(no, title, frames, tick, mode, loops=()):
        A.append(f"; {title}\n[Begin Action {no}]")
        for i, (im, ax, ay, res) in enumerate(frames):
            if i in loops: A.append("LoopStart")
            S.append((no, i, im, ax, ay)); k = round(1 / res, 5); A.append(f"{no},{i}, 0,0, {tick}, , {mode}, {k}, {k}")
        A.append("")
    add(0, "Light hit spark", [hit(i, 7, GOLD, .74, 9, seed=3) for i in range(7)], 2, "A"); add(1, "Medium hit spark", [hit(i, 7, GOLD, .98, 12, seed=5) for i in range(7)], 2, "A"); add(2, "Strong hit spark", [hit(i, 8, GOLD, 1.24, 15, seed=7) for i in range(8)], 2, "A"); add(3, "Very strong hit spark", [hit(i, 9, GOLD, 1.42, 17, True, seed=9) for i in range(9)], 2, "A")
    for no, t, s in ((10, "Weak", .7), (11, "Medium", 1.0), (12, "Strong", 1.35)): add(no, t + " blood hit spark", [blood(i, s, 9) for i in range(9)], 2, "")
    add(40, "Guard spark", [guard(i, 8) for i in range(8)], 2, "A"); old = open(os.path.join(data, "fightfx.air"), encoding="utf-8").read(); import re
    for no, t in ((60, "Small ground shockwave"), (61, "Medium ground shockwave"), (62, "Strong ground shockwave")): A.append(f"; {t}\n" + re.search(r"\[Begin Action %d\]\n(?:[^\[;]*\n)*" % no, old).group(0).strip() + "\n")
    for no, t, s in ((70, "Light", .8), (71, "Medium", 1.0), (72, "Strong", 1.25)): add(no, t + " wall-hit shockwave", [wall(i, s, 8) for i in range(8)], 2, "")
    for no, l in ((100, 0), (101, 1), (102, 2)): add(no, f"Level {l + 1} super effect", [charge(i, l, 16) for i in range(16)], 2, "A")
    A.append("; Small floor dust\n" + re.search(r"\[Begin Action 120\]\n(?:[^\[;]*\n)*", old).group(0).strip() + "\n"); add(130, "Power up effect", [powerup(i) for i in range(22)], 1, "A1", loops=(0, 15))
    write_sffv2(os.path.join(data, "fightfx.sff"), sorted(S, key=lambda s: (s[0], s[1]))); open(os.path.join(data, "fightfx.air"), "w", encoding="utf-8").write("; Fight effects of the engine, painted by tools/impactfx.py (QuantumAI Arena)\n; group, image, x, y, ticks, flip, blend, scale, scale\n\n" + "\n".join(A)); print("fightfx:", len(S), "sprites", os.path.getsize(os.path.join(data, "fightfx.sff")) // 1024, "KB")

if __name__ == "__main__":
    fightfx(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data"))
