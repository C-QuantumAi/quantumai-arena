"""256-colour pictures that still look like the painting.

reduce(RGBA image) -> palette image with see-through edges. The colours are chosen for this one picture (k-means in a
colour space close to what the eye sees), so quiet golds, browns and skin tones keep their hue, and a small spot of a
rare colour (a purple stone) gets an entry of its own. The general-purpose octree in Pillow rounds them all towards
grey. Edge pixels get their own share of the palette, by colour and by how see-through they are, so thin outlines and
blades stay clean. A light error diffusion inside the figure keeps cloth and skin smooth instead of stepped.

soft(RGBA image) -> PNG bytes, for light: glows, fire, smoke. Here every pixel is see-through to some degree, so colour and
cover are reduced together, by what is seen (colour times cover), with more steps in the dark where the eye sees them.

The heavy loops are in palette8.c, compiled once with gcc into the temp folder.
"""
import cv2, ctypes, hashlib, numpy as np, os, struct, subprocess, tempfile, zlib
from PIL import Image

EDGE = 80       # palette entries kept for see-through edge pixels
BLEND = .6      # how much of the colour error goes on to the neighbours (0: none, grain grows with it)
MOVES = 24      # entries moved to the worst-served colours at the end of the search

def _lib():
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "palette8.c"); so = os.path.join(tempfile.gettempdir(), "palette8-%s.so" % hashlib.sha1(open(src, "rb").read()).hexdigest()[:12])
    if not os.path.exists(so):
        tmp = f"{so}.{os.getpid()}"; subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", src, "-o", tmp, "-lm"], check=True); os.replace(tmp, so)
    return ctypes.CDLL(so)
_C = _lib()
_f = lambda a: np.ascontiguousarray(a, np.float32)
_p = lambda a: a.ctypes.data_as(ctypes.c_void_p)

def _lab(rgb):
    return cv2.cvtColor((np.asarray(rgb, np.float32) / 255).reshape(-1, 1, 3), cv2.COLOR_RGB2Lab).reshape(-1, 3) * np.float32([1, 1.35, 1.35])       # hue counts more than lightness

def _near(x, c):
    x, c = _f(x), _f(c); out = np.zeros(len(x), np.int32); _C.nearest(_p(x), len(x), _p(c), len(c), x.shape[1], _p(out)); return out

def _means(x, w, k, seed=1, rounds=14, moves=0):
    """Weighted k-means of the colours x (each used w times)."""
    if len(x) <= k: return x
    rng = np.random.default_rng(seed); c = x[[int(rng.integers(len(x)))]]; d = ((x - c[0]) ** 2).sum(1); sw = np.sqrt(w)
    for _ in range(k - 1):        # spread the first guesses out
        p = d * sw; s = p.sum()
        if s <= 0: break
        i = min(int(np.searchsorted(np.cumsum(p, dtype=np.float64), rng.random() * float(p.sum(dtype=np.float64)))), len(x) - 1); c = np.vstack([c, x[i]]); d = np.minimum(d, ((x - x[i]) ** 2).sum(1))
    x, w, c = _f(x), _f(w), _f(c).copy(); _C.kmeans(_p(x), _p(w), len(x), _p(c), len(c), x.shape[1], rounds, moves); return c

def reduce(im, colors=256):
    a = np.asarray(im.convert("RGBA")); h, w = a.shape[:2]; al = a[..., 3]; solid, edge = al >= 250, (al > 2) & (al < 250); out = np.zeros((h, w), np.uint8); pal, tr = [(0, 0, 0)], [0]
    if edge.any():      # colour (as it shows, weighted by its cover) and see-through together
        e = a[edge].astype(np.float32); cov = e[:, 3:] / 255; f = np.hstack([_lab(e[:, :3]) * cov, e[:, 3:] * .34]); u, n = np.unique((f * 2).round() / 2, axis=0, return_counts=True); c = _means(u.astype(np.float32), n.astype(np.float32), min(EDGE, max(8, len(u))), rounds=10, moves=12)
        i = _near(f, c); n = np.maximum(np.bincount(i, cov[:, 0], len(c)), 1e-3); col = np.stack([np.bincount(i, cov[:, 0] * e[:, j], len(c)) for j in range(3)], 1) / n[:, None]; av = np.bincount(i, e[:, 3], len(c)) / np.maximum(np.bincount(i, minlength=len(c)), 1)
        out[edge] = 1 + i; pal += [tuple(v) for v in col]; tr += list(np.minimum(av, 254))
    if solid.any():
        s = a[solid][:, :3]; u, n = np.unique(s >> 1, axis=0, return_counts=True); u = (u.astype(np.float32) * 2 + .5); k = colors - len(pal); x = _lab(u); c = _means(x, (np.sqrt(n) * 3).astype(np.float32), k, moves=MOVES)
        i = _near(x, c); g = np.maximum(np.bincount(i, n, len(c)), 1e-3); col = np.stack([np.bincount(i, n * u[:, j], len(c)) for j in range(3)], 1) / g[:, None]; cl = _f(_lab(np.clip(np.round(col), 0, 255)))
        idx = np.zeros((h, w), np.uint8); L = _f(_lab(a[..., :3].reshape(-1, 3))); m = np.ascontiguousarray(solid, np.uint8); _C.diffuse(_p(L), _p(m), h, w, _p(cl), len(cl), ctypes.c_float(BLEND), ctypes.c_float(6), _p(idx)); out[solid] = len(pal) + idx[solid]; pal += [tuple(q) for q in col]; tr += [255] * len(col)
    p = Image.fromarray(out, "P"); p.putpalette(np.clip(np.round(np.float32(pal)), 0, 255).astype(np.uint8).tobytes()); p.info["transparency"] = bytes(int(np.clip(round(v), 0, 255)) for v in tr); return p

def _png(idx, pal, tr):
    """A palette PNG with a filter per row: soft light shrinks a good deal more with them."""
    h, w = idx.shape; a = idx.astype(np.int16); z16 = np.zeros_like; L = z16(a); L[:, 1:] = a[:, :-1]; U = z16(a); U[1:] = a[:-1]; C = z16(a); C[1:, 1:] = a[:-1, :-1]
    p = L + U - C; pa, pb, pc = abs(p - L), abs(p - U), abs(p - C); pae = np.where((pa <= pb) & (pa <= pc), L, np.where(pb <= pc, U, C))
    f = np.stack([a, a - L, a - U, a - (L + U) // 2, a - pae]).astype(np.uint8); k = np.minimum(f, 256 - f.astype(np.int16)).sum(2).argmin(0); best = None
    for rows, how in ((np.hstack([np.zeros((h, 1), np.uint8), idx]), 0), (np.hstack([k[:, None].astype(np.uint8), f[k, np.arange(h)]]), 1)):
        z = zlib.compressobj(9, 8, 15, 9, zlib.Z_FILTERED if how else zlib.Z_DEFAULT_STRATEGY); b = z.compress(rows.tobytes()) + z.flush()
        if best is None or len(b) < len(best): best = b
    ch = lambda t, b: struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))
    return b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 3, 0, 0, 0)) + ch(b"PLTE", pal.tobytes()) + ch(b"tRNS", tr.tobytes()) + ch(b"IDAT", best) + ch(b"IEND", b"")

def soft(im, colors=256, gamma=.62):
    a = np.asarray(im.convert("RGBA")); h, w = a.shape[:2]; m = a[..., 3] > 1; e = a[m].astype(np.float32); cov = e[:, 3:] / 255
    f = np.hstack([255 * (e[:, :3] * cov / 255) ** gamma, 255 * cov ** gamma * .55]).astype(np.float32); q = (f / 2).round().astype(np.int64); q, at, n = np.unique(q[:, 0] << 24 | q[:, 1] << 16 | q[:, 2] << 8 | q[:, 3], return_inverse=True, return_counts=True); u = full = np.stack([q >> j & 255 for j in (24, 16, 8, 0)], 1) * 2
    if len(u) > 9000: s = np.random.default_rng(7).choice(len(u), 9000, replace=False, p=np.sqrt(n) / np.sqrt(n).sum()); u, n = u[s], n[s]       # enough to find the colours
    c = _means(u.astype(np.float32), np.sqrt(n).astype(np.float32), min(colors - 1, len(u)), rounds=10, moves=12); c = c[np.argsort(c.sum(1))]; i = _near(full, c)[at]; k = np.maximum(np.bincount(i, minlength=len(c)), 1); seen = e[:, :3] * cov
    al = np.clip(np.bincount(i, e[:, 3], len(c)) / k, 1, 255); col = np.stack([np.bincount(i, seen[:, j], len(c)) for j in range(3)], 1) / k[:, None] / (al[:, None] / 255); idx = np.zeros((h, w), np.uint8); idx[m] = i + 1
    return _png(idx, np.vstack([[0, 0, 0], col]).round().clip(0, 255).astype(np.uint8), np.concatenate([[0], al]).round().astype(np.uint8))
