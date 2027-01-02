"""The destination sign of Mempool Station, in the game's own look.

The painting came with the sign of a real New York subway line. This takes it off the panel and letters our own:
To Genesis Block, with a hexagon and a block in it where the line's letter was. Run once on a fresh painting:

  python3 tools/signpaint.py art/stages-hd/mempool.jpg
"""
import os, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
X0, Y0, X1, Y1 = 668, 111, 1212, 340         # the panel between its frame and the falling numbers
Z = 4

def clean(a):
    """the empty panel: its own light, carried across where the letters were, with its own grain"""
    p = a[Y0:Y1, X0:X1].astype(np.float32); r, g, b = p[..., 0], p[..., 1], p[..., 2]
    letter = ((r > 84) | ((b - g > 62) & (b > 120))).astype(np.uint8)         # white letters, and the saturated blue of the disc
    m = cv2.dilate(letter, np.ones((9, 9), np.uint8)) > 0
    k = (~m).astype(np.float32); out = np.zeros_like(p); w = np.zeros(k.shape, np.float32)
    for s in (9, 22, 60):        # near light first, then from further away where there is none near
        b = cv2.GaussianBlur(k, (0, 0), s); c = cv2.GaussianBlur(p * k[..., None], (0, 0), s) / np.maximum(b, 1e-4)[..., None]; t = np.clip(b * 3, 0, 1) * (1 - w); out += c * t[..., None]; w += t
    out += c * (1 - w)[..., None]; flat = cv2.GaussianBlur(p * k[..., None], (0, 0), 3) / np.maximum(cv2.GaussianBlur(k, (0, 0), 3), 1e-3)[..., None]; grain = (p - flat)[~m].std(0)
    out = cv2.GaussianBlur(out, (0, 0), 6) + cv2.GaussianBlur(np.random.default_rng(5).normal(0, 1, p.shape).astype(np.float32), (0, 0), .8) * grain * 1.6
    soft = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.5)[..., None]; W = p.shape[1]; side = ~m[:, W - 10:]; gap = cv2.GaussianBlur(((p - out)[:, W - 10:] * side[..., None]).sum(1) / np.maximum(side.sum(1), 1)[:, None], (0, 0), sigmaX=.1, sigmaY=14)
    out += gap[:, None] * (np.clip((np.arange(W) - (W - 190)) / 180, 0, 1) ** 1.5)[None, :, None]         # up to the brightness beside it
    c = np.clip(soft * 1.6, 0, 1); return p * (1 - c) + out * c, cv2.dilate(letter, np.ones((5, 5), np.uint8))

def letters():
    W, H = X1 - X0, Y1 - Y0; im = Image.new("L", (W * Z, H * Z), 0); d = ImageDraw.Draw(im); f = ImageFont.truetype(os.path.join(ROOT, "font", "Roboto", "Roboto-CondBold.ttf"), 70 * Z); x = 20 * Z
    for t, y in (("To Genesis Block", 42), ("Late nights", 116), ("on local track", 190)): d.text((x, y * Z), t, font=f, fill=255, anchor="lm")
    hx = Image.new("L", im.size, 0); h = ImageDraw.Draw(hx); cx, cy, R = x + d.textlength("Late nights", font=f) + 54 * Z, 116 * Z, 35 * Z
    pts = lambda r, turn=0: [(cx + r * np.cos(np.radians(60 * i + turn)), cy + r * np.sin(np.radians(60 * i + turn))) for i in range(6)]
    h.line(pts(R) + pts(R)[:2], fill=255, width=int(4.2 * Z), joint="curve"); b = pts(R * .58, 30); h.line(b + b[:2], fill=255, width=int(3 * Z), joint="curve")
    for i in (1, 3, 5): h.line([(cx, cy), (b[i][0], 2 * cy - b[i][1])], fill=255, width=int(3 * Z))
    return [np.asarray(i.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255 for i in (im, hx)]

def main(path):
    a = np.asarray(Image.open(path).convert("RGB")).copy(); p, old = clean(a); t, h = letters(); H = t.shape[0]
    glow = lambda m, s, g, c: cv2.GaussianBlur(m, (0, 0), s)[..., None] * g * np.float32(c)
    p = p + glow(t, 7, .30, (60, 150, 200)) + glow(h, 9, 1.1, (30, 190, 235)) + glow(h, 3, .5, (30, 190, 235))
    ink = np.linspace(1.04, .90, H, dtype=np.float32)[:, None, None] * np.float32([196, 226, 238]); t, h = cv2.GaussianBlur(t, (0, 0), .7)[..., None], cv2.GaussianBlur(h, (0, 0), .7)[..., None]
    p = p * (1 - t * .96) + ink * t * .96; p = p * (1 - h) + np.float32([120, 238, 255]) * h
    H, W = t.shape[:2]; y, x = np.mgrid[:H, :W]; e = np.clip(np.minimum(np.minimum(x, W - 1 - x) / 14, np.minimum(y, H - 1 - y) / 5), 0, 1)[..., None]; e = np.maximum(e, old[..., None]); p = a[Y0:Y1, X0:X1] * (1 - e) + p * e          # no seam at the edge of the panel
    a[Y0:Y1, X0:X1] = p.round().clip(0, 255).astype(np.uint8)
    Image.fromarray(a).save(path, quality=95, subsampling=0)

if __name__ == "__main__": main(sys.argv[1])
