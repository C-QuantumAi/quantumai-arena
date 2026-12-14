"""Cut one figure out of a character turnaround sheet that already has a transparent
background (labels and neighbouring figures dropped), scaled 2x for the rig builder.

    python3 tools/cuts/sheet_cut.py SHEET X0 Y0 X1 Y1 OUT.png [flip]
X0..Y1: a box around the figure (its feet must be the lowest pixels inside the box).
flip: mirror the figure (fighters face right; some sheets draw the side view facing left)."""
import sys
import numpy as np, cv2
from PIL import Image

src, x0, y0, x1, y1, out = sys.argv[1], *map(int, sys.argv[2:6]), sys.argv[6]
im = Image.open(src).convert('RGBA').crop((x0, y0, x1, y1))
a = np.array(im)
m = (a[:, :, 3] > 20).astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
main = 1 + int(np.argmax(st[1:, 4]))
bx, by, bw, bh = st[main, :4]
keep = np.zeros(n, bool); keep[main] = True
for i in range(1, n):
    x, y, w, h, area = st[i]
    if i == main or area < 40:
        continue
    # pieces of the figure: within its width (halo above the head, flames, sparks), never
    # below its feet; anything poking in from the side belongs to the next figure on the sheet
    if y + h <= by + bh + 2 and x >= bx - 4 and x + w <= bx + bw + 4:
        keep[i] = True
mask = keep[lab]
mask = cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
a[:, :, 3] = np.where(mask, a[:, :, 3], 0)
# trim to the figure and scale up 2x (the rig builder is tuned for big paintings)
ys, xs = np.nonzero(a[:, :, 3] > 8)
pad = 40
cx0, cy0, cx1, cy1 = max(0, xs.min() - pad), max(0, ys.min() - pad), min(a.shape[1], xs.max() + pad), ys.max() + 6
img = Image.fromarray(a[cy0:cy1, cx0:cx1], 'RGBA')
img = img.resize((img.width * 2, img.height * 2), Image.LANCZOS)
if len(sys.argv) > 7 and sys.argv[7] == "flip":
    img = img.transpose(Image.FLIP_LEFT_RIGHT)
img.save(out)
print(out, img.size, 'feet bottom y =', img.height - 12)
