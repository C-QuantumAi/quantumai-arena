"""Paints a ball of light with four long and four short rays (Archangel Michael's Light of the Host).
    python3 tools/cuts/starlight.py out.webp
Gold on purpose: the QuantumAI Edition turns it blue (render_fx in charforge.py)."""
import sys, cv2, numpy as np
from PIL import Image
N = 512; yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); x, y = (xx - N / 2 + .5) / (N / 2), (yy - N / 2 + .5) / (N / 2); r = np.hypot(x, y); a = np.arctan2(y, x)
ray = lambda ang, w, L: np.exp(-((x * -np.sin(ang) + y * np.cos(ang)) / (w * np.clip(1 - np.abs(x * np.cos(ang) + y * np.sin(ang)) / L, .02, 1))) ** 2) * np.clip(1 - np.abs(x * np.cos(ang) + y * np.sin(ang)) / L, 0, 1) ** .8
L = np.maximum.reduce([ray(k * np.pi / 2, .055, .98) for k in range(2)]); S = np.maximum.reduce([ray(np.pi / 4 + k * np.pi / 2, .040, .66) for k in range(2)])
core = np.clip(1.25 - r / .27, 0, 1); shell = np.exp(-((r - .36) / .030) ** 2) * (.62 + .38 * np.cos(a * 8) ** 2); halo = np.exp(-(r / .40) ** 2) * .55 * np.clip((1 - r) * 3, 0, 1); dots = np.exp(-((r - .46) / .020) ** 2) * np.clip(np.cos(a * 16) * 3 - 2, 0, 1) * .8
heat = np.clip(core * 1.1 + L * 1.05 + S * .8 + shell * .75 + dots, 0, 1.4); al = np.clip(heat * 1.25 + halo, 0, 1)
ramp = np.float32([[255, 150, 40], [255, 196, 84], [255, 232, 160], [255, 252, 236], [255, 255, 255]]); t = np.clip(heat, 0, 1) * 4; i = np.clip(t.astype(int), 0, 3); f = (t - i)[..., None]; rgb = ramp[i] * (1 - f) + ramp[i + 1] * f
Image.fromarray(np.dstack([rgb, al * 255]).round().clip(0, 255).astype(np.uint8), "RGBA").resize((256, 256), Image.LANCZOS).save(sys.argv[1], quality=95)
