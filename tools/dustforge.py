#!/usr/bin/env python3
"""Soft ground dust in place of the engine's own low-resolution effects in data/fightfx.sff: the 12 x 9 pixel puff
(120) under a fighter who is pushed back or skids, and the rings on the floor (60, 61, 62) where one lands.

Drawn at 5 px per unit and shown at 1/5, so they are as sharp as the fighters. Safe to run again.   python3 tools/dustforge.py   (from the repo root)
"""
import io, os, re, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hexfx import _grid, _noise, _over, _done

SFF, AIR, RES, N = "data/fightfx.sff", "data/fightfx.air", 5.0, 11

def puff(f):
    x, y, H, W = _grid(-24, 24, -21, 5, RES); t = (f + 1) / N; big, fine = np.roll(_noise(H, W, 9 * RES, 71), -2 * f, 0), np.roll(_noise(H, W, 4 * RES, 72), -3 * f, 0); out = np.zeros((H, W, 4), np.float32); a = np.zeros((H, W), np.float32)
    for cx, cy, r in ((-7, 0, 5), (1, -1, 6.5), (8, 0, 4.6)):
        q = r * (.55 + .8 * t ** .6); d = np.hypot(x - cx * (1 + .7 * t), (y - cy + 1.2 + 6.5 * t * r / 6) * 1.25) / q; a = np.maximum(a, np.clip(1.15 - d + .24 * big + .12 * fine, 0, 1) ** 1.3)
    a *= np.clip((4.6 - y) / 3, 0, 1) * np.clip(np.minimum(np.minimum(x + 24, 24 - x), y + 21) / 5, 0, 1) * min(1, 1.25 * (1 - t) ** .8) * .62; lit = np.clip(.55 - (y + 4) / 26 + .12 * big, 0, 1)[..., None]
    _over(out, np.float32([150, 132, 110]) * (1 - lit) + np.float32([232, 220, 200]) * lit, a); return _done(out, -24, -21, RES)

def ring(f, n, r0, r1, rise=0.):
    """A ring of dust running outwards over the floor; `rise` = how high the dust is thrown behind it."""
    X, U = r1 + 16, 12 + rise; x, y, H, W = _grid(-X, X, -U - r1 * .16, r1 * .16 + 9, RES); t = (f + 1) / n; out = np.zeros((H, W, 4), np.float32); R = r0 + (r1 - r0) * t ** .7; big, fine = _noise(H, W, 10 * RES, 73), np.roll(_noise(H, W, 4 * RES, 74), 5 * f, 1)
    rad = np.hypot(x, y / .16) / R; dist = (rad - 1) * R; fade = (1 - t) ** .8; edge = np.clip(np.minimum(X - np.abs(x), y + U + r1 * .16) / 8, 0, 1)
    band = np.exp(-(np.where(dist > 0, dist / 2.2, dist / (4 + 9 * t))) ** 2); a = band * np.clip(.72 + .3 * big + .2 * fine, 0, 1.1) * .62
    side = np.sqrt(np.clip(1 - (x / (R + 3)) ** 2, 0, 1)); floor = .16 * R * side; high = (5 + rise * t ** .5) * (.35 + .65 * np.clip(np.abs(x) / R, 0, 1) ** 2); up = np.clip((floor - y) / np.maximum(high, 1), 0, 9)      # dust standing on the ring
    cloud = np.clip(1.1 - up + .34 * big + .16 * fine, 0, 1) ** 1.4 * (y < floor) * (np.abs(x) < R + 3) * np.clip((R + 3 - np.abs(x)) / 6, 0, 1) * (.30 if rise else .20); a = np.maximum(a, cloud) * fade * edge
    lit = np.clip(.62 + .16 * fine + .25 * band - up * .05, 0, 1)[..., None]; _over(out, np.float32([150, 132, 110]) * (1 - lit) + np.float32([244, 234, 216]) * lit, a); return _done(out, -X, -U - r1 * .16, RES)

DRAW = {120: puff, 60: lambda f: ring(f, 10, 9, 36), 61: lambda f: ring(f, 10, 11, 44), 62: lambda f: ring(f, 17, 26, 62, 24)}

def main():
    d = bytearray(open(SFF, "rb").read()); so, n = struct.unpack_from("<2I", d, 36); ld, ll = struct.unpack_from("<2I", d, 52); done = 0
    data = bytearray(d[ld:ld + ll])
    for i in range(n):
        p = so + 28 * i; g, k = struct.unpack_from("<2H", d, p)
        if g not in DRAW: continue
        im, ax, ay, _ = DRAW[g](k); b = io.BytesIO(); im.save(b, "PNG", optimize=True); png = b.getvalue()
        struct.pack_into("<HHHHhhHBBIIHH", d, p, g, k, im.width, im.height, ax, ay, 0, 12, 32, len(data), len(png) + 4, 0, 0); data += struct.pack("<I", len(png)) + png; done += 1
    struct.pack_into("<4I", d, 52, ld, len(data), ld + len(data), 0); open(SFF, "wb").write(bytes(d[:ld]) + bytes(data))
    s = open(AIR).read()
    for g in DRAW:
        i = s.index(f"[Begin Action {g}]"); j = s.index("[Begin Action", i + 5); s = s[:i] + re.sub(rf"^({g},\d+, 0,0, \d+).*$", rf"\1, , , {1 / RES:g}, {1 / RES:g}", s[i:j], flags=re.M) + s[j:]
    open(AIR, "w").write(s); print(done, "sprites,", len(data), "bytes")

if __name__ == "__main__":
    main()
