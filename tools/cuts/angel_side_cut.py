# Cuts the side view of the Angel of Death out of his turnaround sheet (art/angel/turnaround.jpg)
# into art/angel/cutout-side.png (white paper keyed out, ground smoke and letters removed, 2x).
# Run from the repo root: python3 tools/cuts/angel_side_cut.py
import numpy as np, cv2
from PIL import Image
im = np.asarray(Image.open('art/angel/turnaround.jpg').convert('RGB')).astype(np.float32)
X0, Y0, X1, Y1 = 1080, 360, 1560, 1200
c = im[Y0:Y1, X0:X1].copy()
H, W = c.shape[:2]
# colour-to-alpha against the white sheet: keeps soft feather edges and thin smoke
a = np.clip((255.0 - c.min(axis=2)) / 255.0, 0, 1)
a = np.clip((a - 0.06) / 0.94, 0, 1)
rgb = np.where(a[..., None] > 1e-3, (c - 255.0 * (1 - a[..., None])) / np.maximum(a[..., None], 1e-3), 0)
rgb = np.clip(rgb, 0, 255)
yy, xx = np.mgrid[0:H, 0:W]
gx, gy = xx + X0, yy + Y0
# the neighbouring figure's wing (3/4 back view) on the right
a[(gx > 1468) & (gy < 1010)] = 0
# ground smoke and glowing letters around the feet: only the dark feet stay
lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
low = gy > 1088
feet = (lum < 75) & (a > 0.55)
a[low & ~feet] = 0
# smoke haze elsewhere: very faint grey -> gone, so the silhouette is clean
sat = rgb.max(axis=2) - rgb.min(axis=2)
a[(a < 0.35) & (sat < 30)] = 0
# letters above the feet line (gold, thin) on the left, outside the body
gold = (rgb[..., 0] > 150) & (rgb[..., 2] < 120) & (gx < 1290) & (gy > 940)
a[gold] = 0
# opaque body: everything clearly darker than the paper is solid; only a thin edge band
# keeps the soft colour-to-alpha (feather tips, smoke wisps)
solid = (c.min(axis=2) < 150) & (a > 0)
solid = cv2.morphologyEx(solid.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0
solid &= c.min(axis=2) < 215          # closing must not turn paper gaps between feathers solid
inner = cv2.erode(solid.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
a = np.where(inner, 1.0, np.where(solid, np.maximum(a, 0.85 * (a > 0.25)), a * 0.75))
# ground smoke and letters left of the body near the floor: only dark robe tatters stay
lum2 = c @ np.array([0.299, 0.587, 0.114], np.float32)
a[(gy > 995) & (gx < 1275) & (lum2 > 70)] = 0
a[(gy > 1085) & ((gx < 1262) | (gx > 1440))] = 0
goldish = (c[..., 0] - c[..., 2] > 40) & (c[..., 0] > 110) & (gy > 1060)
# letters lying over the feet: paint them over with the boot around them
onfoot = goldish & (gx > 1285) & (gx < 1400) & (gy > 1130)
if onfoot.any():
    fix = cv2.inpaint(c.astype(np.uint8), cv2.dilate(onfoot.astype(np.uint8), np.ones((5, 5), np.uint8)), 6, cv2.INPAINT_TELEA).astype(np.float32)
    zone = cv2.dilate(onfoot.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    c[zone] = fix[zone]; rgb[zone] = fix[zone]
    a[zone] = 1.0
a[goldish & ~onfoot] = 0
# around the feet: the smoke goes, the dark boots and claws stay
lum3 = c @ np.array([0.299, 0.587, 0.114], np.float32)
zone = gy > 1120
dark = zone & (lum3 <= 62) & (a > 0.3)
dark = cv2.morphologyEx(dark.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
cs_, _ = cv2.findContours(dark, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
filled = np.zeros_like(dark)
cv2.drawContours(filled, [q for q in cs_ if cv2.contourArea(q) > 60], -1, 1, -1)
keepz = (filled > 0) & (c.min(axis=2) < 215)
a[zone & ~keepz] = 0
a[zone & keepz] = np.maximum(a[zone & keepz], 0.95)
rgb[zone & keepz] = c[zone & keepz]
rgb = np.where(inner[..., None], c, rgb)
# keep the main figure (and pieces close to it)
m = (a > 0.2).astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
big = 1 + np.argmax(st[1:, 4])
keep = np.zeros(n, bool); keep[big] = True
dist = cv2.distanceTransform((lab != big).astype(np.uint8), cv2.DIST_L2, 5)
for i in range(1, n):
    if i == big: continue
    ys, xs = np.nonzero(lab == i)
    if st[i, 4] > 30 and dist[ys, xs].min() < 6: keep[i] = True
km = keep[lab]
km = cv2.dilate(km.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
a = a * km
out = np.dstack([rgb, a * 255]).astype(np.uint8)
img = Image.fromarray(out, 'RGBA').resize((W * 2, H * 2), Image.LANCZOS)
img.save('art/angel/cutout-side.png')
