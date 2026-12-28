"""256-colour pictures that still look like the painting.

reduce(RGBA image) -> palette image with see-through edges. The colours are chosen for this one picture (k-means in a
colour space close to what the eye sees), so quiet golds, browns and skin tones keep their hue. The general-purpose
octree in Pillow rounds them all towards grey. Edge pixels get their own share of the palette, by colour and by how
see-through they are. No dither: with colours this close it only adds grain.
"""
import cv2, numpy as np
from PIL import Image

EDGE = 40       # palette entries kept for see-through edge pixels

def _lab(rgb):
    return cv2.cvtColor((np.asarray(rgb, np.float32) / 255).reshape(-1, 1, 3), cv2.COLOR_RGB2Lab).reshape(-1, 3) * np.float32([1, 1.35, 1.35])       # hue counts more than lightness

def _means(x, w, k, seed=1, rounds=14):
    """Weighted k-means of the colours x (each used w times)."""
    if len(x) <= k: return x
    rng = np.random.default_rng(seed); c = x[[int(rng.integers(len(x)))]]; d = ((x - c[0]) ** 2).sum(1)
    for _ in range(k - 1):        # spread the first guesses out
        p = d * np.sqrt(w); c = np.vstack([c, x[int(rng.choice(len(x), p=p / p.sum()))]]) if p.sum() > 0 else c; d = np.minimum(d, ((x - c[-1]) ** 2).sum(1))
    m = cv2.BFMatcher(cv2.NORM_L2)
    for _ in range(rounds):
        i = np.fromiter((q.trainIdx for q in m.match(x, c.astype(np.float32))), int, len(x)); n = np.bincount(i, w, len(c)); s = np.stack([np.bincount(i, w * x[:, j], len(c)) for j in range(x.shape[1])], 1)
        c = np.where(n[:, None] > 0, s / np.maximum(n, 1e-6)[:, None], c).astype(np.float32)
    return c

def reduce(im, colors=256):
    a = np.asarray(im.convert("RGBA")); h, w = a.shape[:2]; al = a[..., 3]; solid, edge = al >= 250, (al > 2) & (al < 250); out = np.zeros((h, w), np.uint8); pal, tr = [(0, 0, 0)], [0]
    if edge.any():      # colour (as it shows, weighted by its cover) and see-through together
        e = a[edge].astype(np.float32); cov = e[:, 3:] / 255; f = np.hstack([_lab(e[:, :3]) * cov, e[:, 3:] * .34]); u, n = np.unique((f * 2).round() / 2, axis=0, return_counts=True); c = _means(u.astype(np.float32), n.astype(np.float32), EDGE, rounds=8)
        i = np.fromiter((q.trainIdx for q in cv2.BFMatcher(cv2.NORM_L2).match(f.astype(np.float32), c)), int, len(f)); n = np.maximum(np.bincount(i, cov[:, 0], len(c)), 1e-3); col = np.stack([np.bincount(i, cov[:, 0] * e[:, j], len(c)) for j in range(3)], 1) / n[:, None]; av = np.bincount(i, e[:, 3], len(c)) / np.maximum(np.bincount(i, minlength=len(c)), 1)
        out[edge] = 1 + i; pal += [tuple(v) for v in col]; tr += list(av)
    if solid.any():
        s = a[solid][:, :3]; u, n = np.unique(s >> 1, axis=0, return_counts=True); u = (u.astype(np.float32) * 2 + .5); k = colors - len(pal); x = _lab(u); c = _means(x, np.minimum(n, 400).astype(np.float32), k)
        m = cv2.BFMatcher(cv2.NORM_L2); i = np.fromiter((q.trainIdx for q in m.match(x, c)), int, len(x)); g = np.maximum(np.bincount(i, n, len(c)), 1e-3); col = np.stack([np.bincount(i, n * u[:, j], len(c)) for j in range(3)], 1) / g[:, None]; cl = _lab(col)
        px, back = np.unique(s, axis=0, return_inverse=True); i = np.fromiter((q.trainIdx for q in m.match(_lab(px), cl)), int, len(px)); out[solid] = len(pal) + i[back.ravel()]; pal += [tuple(q) for q in col]; tr += [255] * len(col)
    p = Image.fromarray(out, "P"); p.putpalette(np.clip(np.round(np.float32(pal)), 0, 255).astype(np.uint8).tobytes()); p.info["transparency"] = bytes(int(np.clip(round(v), 0, 255)) for v in tr); return p
