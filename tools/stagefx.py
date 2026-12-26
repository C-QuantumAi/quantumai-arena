#!/usr/bin/env python3
"""
QuantumAI Arena — stagefx: the data behind the living stages.

A stage painting stays one picture; a shader (data/arena/stagefx/*.frag) moves it on the graphics card.
This file makes what the shader needs to know about the picture:
  flow   RG = which way and how fast each part moves (0.5 = still, +-1 = VMAX px/s of the painting)
         B  = where the water is
  mask   R = sky that moves, G = light in the clouds (for the light beams), B = open ground (for vapor)
  noise  RGB = three tiling cloud noises, for the vapor
Directions come from the painting itself: water runs along the streaks the artist drew (structure tensor),
and a few guide arrows per stage only say which way along the streak.
"""
import numpy as np, cv2
VMAX = 220.0
DS = 4            # data textures are a quarter of the painting

def poly(shape, pts, ds=DS):
    m = np.zeros((shape[0] // ds, shape[1] // ds), np.uint8)
    cv2.fillPoly(m, [np.int32(np.array(pts, float) / ds)], 255, cv2.LINE_AA); return m.astype(np.float32) / 255

def streaks(img, sigma=4.0):
    """unit vectors along the painted streaks, and how clear they are (0-1)"""
    g = cv2.GaussianBlur(cv2.resize(cv2.cvtColor(img, cv2.COLOR_RGB2GRAY), (img.shape[1] // DS, img.shape[0] // DS), interpolation=cv2.INTER_AREA).astype(np.float32), (0, 0), .8)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1); b = lambda a: cv2.GaussianBlur(a, (0, 0), sigma)
    xx, yy, xy = b(gx * gx), b(gy * gy), b(gx * gy); d = np.sqrt((xx - yy) ** 2 + 4 * xy * xy); th = .5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2
    return np.cos(th), np.sin(th), d / (xx + yy + 1e-3)

def field(shape, guides, power=3.0):
    """smooth field through guide arrows (x, y, vx, vy) in painting pixels and px/s"""
    h, w = shape[0] // DS, shape[1] // DS; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) * DS; n = np.zeros((h, w), np.float32); u, v = n.copy(), n.copy()
    for x, y, vx, vy in guides:
        k = 1 / (((xx - x) ** 2 + (yy - y) ** 2) ** (power / 2) + 4e4); n += k; u += k * vx; v += k * vy
    return u / n, v / n

def flow(img, areas):
    """areas: [(mask, guides, how strongly to follow the streaks)]"""
    tx, ty, c = streaks(img); U = np.zeros_like(tx); V = U.copy(); W = U.copy() + 1e-4
    for m, guides, follow in areas:       # guides: arrows, or a ready-made (u, v) field
        u, v = guides if isinstance(guides, tuple) else field(img.shape, guides); sp = np.hypot(u, v) + 1e-3; s = np.where(tx * u + ty * v < 0, -1, 1); k = np.clip(c * 1.4, 0, 1) * follow
        a, b = u / sp * (1 - k) + tx * s * k, v / sp * (1 - k) + ty * s * k; a, b = cv2.GaussianBlur(a, (0, 0), 3), cv2.GaussianBlur(b, (0, 0), 3); q = np.hypot(a, b) + 1e-3
        U += m * a / q * sp; V += m * b / q * sp; W += m
    return U / np.maximum(W, 1), V / np.maximum(W, 1)

def cut(img, inside, band=9, it=3):
    """tightens a rough outline to the painting's own edges (GrabCut on the quarter-size picture)"""
    m = (inside > .5).astype(np.uint8); k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * band + 1, 2 * band + 1)); pad = lambda f, x: f(cv2.copyMakeBorder(x, band, band, band, band, cv2.BORDER_REPLICATE), k)[band:-band, band:-band]
    g = np.where(pad(cv2.erode, m) > 0, cv2.GC_FGD, np.where(pad(cv2.dilate, m) == 0, cv2.GC_BGD, np.where(m > 0, cv2.GC_PR_FGD, cv2.GC_PR_BGD))).astype(np.uint8)
    small = cv2.resize(img, (m.shape[1], m.shape[0]), interpolation=cv2.INTER_AREA); cv2.setRNGSeed(3)
    cv2.grabCut(small, g, None, np.zeros((1, 65)), np.zeros((1, 65)), it, cv2.GC_INIT_WITH_MASK); o = np.isin(g, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)
    return cv2.morphologyEx(o, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(np.float32)

def pack(r, g, b): return np.dstack([np.clip(np.round(x * 255), 0, 255).astype(np.uint8) for x in (r, g, b)] + [np.full(r.shape, 255, np.uint8)])

def tiling_noise(n=256, seed=5):
    out = []
    for ch in range(3):
        rng = np.random.default_rng(seed + ch); f = np.fft.fftfreq(n) * n; k = np.hypot(*np.meshgrid(f, f)); amp = np.where((k > 1.5) & (k < 60), 1 / np.maximum(k, 1) ** (1.55 + .15 * ch), 0)
        a = np.real(np.fft.ifft2(amp * np.exp(2j * np.pi * rng.random((n, n))))); r = np.argsort(np.argsort(a.ravel())).reshape(n, n) / (n * n - 1); out.append(r.astype(np.float32))   # flat histogram
    return pack(*out)
