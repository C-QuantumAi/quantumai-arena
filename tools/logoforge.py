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
H_PX = 800          # sprite height of the fallback logo.sff (drawn at scale .25 = 200 units tall)
# one logo per screen-height tier (the logo is drawn 200 of the 240 screen units tall, i.e. 5/6 of the screen height)
TIERS = {"720": 600, "1080": 900, "1440": 1200, "2160": 1800}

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
    src = img.convert("RGBA")
    def make(path, hpx):
        wpx = round(src.width * hpx / src.height)
        write_sffv2(path, [(0, 0, src.resize((wpx, hpx), Image.LANCZOS), wpx // 2, hpx // 2)])   # axis at the centre
        print(f"{path}: {wpx}x{hpx}")
    make(OUT, H_PX)
    for name, hpx in TIERS.items():
        make(f"data/arena/logo_{name}.sff", hpx)
        d = open("data/arena/logo.def").read()
        d = d.replace("spr = logo.sff", f"spr = logo_{name}.sff").replace("layer0.scale = .25, .25", f"layer0.scale = {200 / hpx:.5f}, {200 / hpx:.5f}")
        open(f"data/arena/logo_{name}.def", "w").write(d)

if __name__ == "__main__":
    main()
