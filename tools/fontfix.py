"""Merges the overlapping strokes of a TrueType font's letters into single outlines.

The game's text renderer cancels out areas where two strokes of a letter overlap, which left holes and spikes in the
Cinzel lettering (the middle of a "+", the tops of M, A and T). Every glyph is filled the way the font means it
(non-zero winding), traced again at 1/8 of a font unit and written back. Widths, spacing and kerning are untouched.
Usage: python3 tools/fontfix.py font/Cinzel/Cinzel-Black.ttf font/Cinzel/Cinzel-Bold.ttf   (run from the repo root)
"""
import sys
import cv2
import numpy as np
from fontTools.pens.basePen import BasePen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

K = 8       # pixels per font unit

class Flat(BasePen):
    """Outlines as polygons, curves cut into short lines."""
    def __init__(self, gs): super().__init__(gs); self.out = []
    def _moveTo(self, p): self.out.append([p])
    def _lineTo(self, p): self.out[-1].append(p)
    def _qCurveToOne(self, c, p):
        a = self._getCurrentPoint(); n = max(4, int(np.hypot(p[0] - a[0], p[1] - a[1]) / 6))
        for i in range(1, n + 1): t = i / n; self.out[-1].append(((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * c[0] + t * t * p[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * c[1] + t * t * p[1]))
    def _closePath(self): pass
    def _endPath(self): pass

def area(q): x, y = q[:, 0], q[:, 1]; return .5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))

def merge(polys):
    P = [np.float64(q) for q in polys if len(q) > 2]; lo = np.floor(np.min([q.min(0) for q in P], 0)) - 2; hi = np.ceil(np.max([q.max(0) for q in P], 0)) + 2
    W, H = [int(v) for v in (hi - lo) * K]; wind = np.zeros((H, W), np.int8); m = np.zeros((H, W), np.uint8); odd = np.zeros((H, W), np.uint8)
    for q in P:
        m[:] = 0; cv2.fillPoly(m, [np.int32(np.round((q - lo) * K * 16))], 1, shift=4); wind += m.astype(np.int8) * (1 if area(q) > 0 else -1); odd ^= m
    solid = (wind != 0).astype(np.uint8)
    if cv2.erode(cv2.absdiff(solid, odd), np.ones((5, 5), np.uint8)).sum() == 0: return None        # nothing overlaps: leave the letter alone
    C, tree = cv2.findContours(solid, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); out = []
    for c, h in zip(C, tree[0]):
        q = cv2.approxPolyDP(c, 2.2, True)[:, 0].astype(np.float64) / K + lo + (.5 / K)
        if len(q) < 3 or abs(area(q)) < 4: continue
        hole = h[3] >= 0
        if (area(q) > 0) != hole: q = q[::-1]       # outlines clockwise, holes the other way
        out.append(q)
    return out

for path in sys.argv[1:]:
    f = TTFont(path); gs = f.getGlyphSet(); glyf = f["glyf"]; new = {}
    for n in f.getGlyphOrder():
        g = glyf[n]
        if g.numberOfContours == 0: continue
        pen = Flat(gs); gs[n].draw(pen)
        if len(pen.out) < 2: continue
        r = merge(pen.out)
        if r is None: continue
        t = TTGlyphPen(None)
        for q in r:
            q = [tuple(int(v) for v in np.round(p)) for p in q]; q = [p for i, p in enumerate(q) if p != q[i - 1]]
            if len(q) < 3: continue
            t.moveTo(q[0]); [t.lineTo(p) for p in q[1:]]; t.closePath()
        new[n] = t.glyph()
    for n, g in new.items():
        adv, _ = f["hmtx"][n]; glyf[n] = g; g.recalcBounds(glyf); f["hmtx"][n] = (adv, g.xMin)
    f.save(path); print(path, len(new), "letters merged of", len(f.getGlyphOrder()))
