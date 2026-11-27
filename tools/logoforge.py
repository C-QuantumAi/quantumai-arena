"""Builds data/arena/logo.sff (the startup logo) from art/logo/qai-logo.jpg.

The logo is shown by the storyboard data/arena/logo.def (system.def: logo.storyboard).
Usage: python3 tools/logoforge.py   (run from the repo root)
"""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from charforge import write_sffv2

SRC, OUT = "art/logo/qai-logo.jpg", "data/arena/logo.sff"
H_PX = 800          # sprite height in pixels; the storyboard draws it at scale .25 (4 px per unit) = 200 units tall

def main():
    im = Image.open(SRC).convert("RGB")
    a = np.asarray(im).astype(np.int32)
    # JPEG noise: pull the near-black background to true black so it blends with the black screen
    a = np.clip(a - 10, 0, 255) * 255 // 245
    lum = a.max(axis=2)
    ys, xs = np.where(lum > 14)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    pad = 24
    box = (max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad))
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).crop(box)
    w = round(img.width * H_PX / img.height)
    img = img.resize((w, H_PX), Image.LANCZOS).convert("RGBA")
    write_sffv2(OUT, [(0, 0, img, w // 2, H_PX // 2)])   # axis at the centre
    print(f"{OUT}: {w}x{H_PX}")

if __name__ == "__main__":
    main()
