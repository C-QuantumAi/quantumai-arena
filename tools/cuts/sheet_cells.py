"""Find the figures on a turnaround / pose sheet (a grid of views with a label under each)
and cut one out with its background removed.

    find_rows(img, bg)        -> rows of figures: [[{"col", "box", "cx"}...], ...] top to bottom
    cut(img, box, bg, flip)   -> RGBA cut-out, trimmed

bg is "white" (white paper) or "dark" (a smooth grey studio backdrop). Figures are found as
connected blobs; the label under each figure is left out because it sits below the figure's
feet with a gap. Effects (glows, sparks) attached to a figure come with it.
"""
import numpy as np, cv2
from PIL import Image

def _fg(a, bg):
    if bg == "white":
        mn = a.min(2).astype(np.int16); mx = a.max(2).astype(np.int16)
        return ((mn < 226) | ((mx - mn) > 28)).astype(np.uint8)
    est = _dark_bg(a)
    d = np.sqrt(((a.astype(np.float32) - est) ** 2).sum(2))
    return (d > 26).astype(np.uint8)

def _dark_bg(a):
    """Smooth estimate of a grey studio backdrop: per-pixel median of a coarse grid, blurred."""
    h, w = a.shape[:2]
    sm = cv2.resize(a, (w // 16, h // 16), interpolation=cv2.INTER_AREA)
    # backdrop is grey: drop coloured / bright cells (the figures) before smoothing
    g = sm.astype(np.float32)
    sat = g.max(2) - g.min(2)
    m = (sat < 14).astype(np.uint8)
    est = sm.copy()
    for c in range(3):
        ch = sm[:, :, c].astype(np.float32)
        num = cv2.blur(ch * m, (9, 9)); den = cv2.blur(m.astype(np.float32), (9, 9))
        est[:, :, c] = np.clip(num / np.maximum(den, 1e-3), 0, 255)
    est = cv2.GaussianBlur(est, (0, 0), 3)
    return cv2.resize(est, (w, h), interpolation=cv2.INTER_LINEAR).astype(np.float32)

def find_rows(img, bg="white", ncols=5, min_frac=0.12):
    a = np.asarray(img.convert("RGB"))
    H, W = a.shape[:2]
    fg = _fg(a, bg)
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(fg, 8)
    comps = [dict(i=i, x=st[i, 0], y=st[i, 1], w=st[i, 2], h=st[i, 3], a=st[i, 4], cx=cen[i, 0], cy=cen[i, 1]) for i in range(1, n)]
    big = max(c["a"] for c in comps)
    bodies = [c for c in comps if c["a"] > min_frac * big and c["h"] > 60]
    bodies.sort(key=lambda c: c["cy"])
    rows = []
    for b in bodies:
        if rows and abs(b["cy"] - np.mean([r["cy"] for r in rows[-1]])) < 0.45 * np.median([r["h"] for r in rows[-1]]):
            rows[-1].append(b)
        else:
            rows.append([b])
    out = []
    for r in rows:
        top = min(c["y"] for c in r); bot = max(c["y"] + c["h"] for c in r)
        rh = bot - top
        figs = {}
        for b in r:
            col = int(b["cx"] / W * ncols)
            if col not in figs or b["a"] > figs[col]["a"]:
                figs[col] = b
        row = []
        for col, b in sorted(figs.items()):
            x0c, x1c = col * W / ncols, (col + 1) * W / ncols
            y0, y1 = b["y"], b["y"] + b["h"]
            box = [b["x"], y0, b["x"] + b["w"], y1]
            for c in comps:
                if c["i"] == b["i"] or c["a"] < 12:
                    continue
                if not (x0c <= c["cx"] < x1c):
                    continue
                # attached effects / detached pieces between the figure's head and feet (labels sit lower)
                if c["cy"] < y0 - 0.25 * rh or c["y"] > y1 + 4:
                    continue
                if c["y"] + c["h"] <= y0 + 3 and c["h"] < 45:
                    continue   # the label of the row above
                if c["h"] < 40 and c["y"] > y1 - 0.06 * rh and c["w"] > 2.5 * c["h"]:
                    continue   # a text line
                box = [min(box[0], c["x"]), min(box[1], c["y"]), max(box[2], c["x"] + c["w"]), max(box[3], c["y"] + c["h"])]
            row.append(dict(col=col, box=box, cx=float(b["cx"]), feet=int(y1)))
        out.append(row)
    return out

def cut(img, box, bg="white", flip=False, pad=6, feet=None):
    a = np.asarray(img.convert("RGB"))
    H, W = a.shape[:2]
    x0, y0, x1, y1 = box
    x0 = max(0, x0 - pad); y0 = max(0, y0 - pad); x1 = min(W, x1 + pad); y1 = min(H, y1 + pad)
    c = a[y0:y1, x0:x1].astype(np.float32)
    h, w = c.shape[:2]
    if bg == "white":
        d = 255.0 - c.min(2)                     # how far from white
        sat = c.max(2) - c.min(2)
        near = (d < 22) & (sat < 22)
        soft_hi = 70.0
        bgcol = np.full(3, 255.0, np.float32)
        ref = None
    else:
        est = _dark_bg(a)[y0:y1, x0:x1]
        d = np.sqrt(((c - est) ** 2).sum(2))
        near = d < 20
        soft_hi = 48.0
        ref = est
    # background = near-backdrop pixels connected to the crop's border
    nb = near.astype(np.uint8)
    n, lab = cv2.connectedComponents(nb, connectivity=4)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bgm = np.isin(lab, list(border)) & near
    # light pixels touching the background (anti-aliasing, glows): soft alpha from distance
    light = (d < soft_hi).astype(np.uint8)
    n2, lab2 = cv2.connectedComponents(light | bgm.astype(np.uint8), connectivity=8)
    touch = set(np.unique(lab2[bgm])) - {0}
    soft = np.isin(lab2, list(touch)) & ~bgm & (d < soft_hi)
    if bg == "white":
        # paper showing through gaps the outline encloses (between an arm and the body, inside a
        # bowstring): flat pure white, unlike highlights on white cloth, which are shaded
        enc = ((d < 9) & (sat < 10) & ~bgm).astype(np.uint8)
        n4, lab4, st4, _ = cv2.connectedComponentsWithStats(enc, 4)
        for i in range(1, n4):
            if st4[i, 4] < 60:
                continue
            reg = lab4 == i
            if d[reg].std() < 3.0 and d[reg].mean() < 6:
                bgm |= cv2.dilate(reg.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        bgm &= (d < 22)
    alpha = np.full((h, w), 255.0, np.float32)
    alpha[bgm] = 0
    alpha[soft] = np.clip((d[soft] - 8) / (soft_hi - 8), 0, 1) * 255
    # un-mix the backdrop out of soft pixels
    af = (alpha / 255.0)[:, :, None]
    if bg == "white":
        rgb = np.where(af > 0.02, (c - (1 - af) * 255.0) / np.maximum(af, 0.02), c)
    else:
        rgb = np.where(af > 0.02, (c - (1 - af) * ref) / np.maximum(af, 0.02), c)
    rgb = np.clip(rgb, 0, 255)
    # anything below the feet line (floor shadow, the label) goes
    if feet is not None:
        fy = feet - y0 + 2
        if 0 < fy < h:
            alpha[fy:] = 0
    # keep the figure and what is attached to it; drop specks
    m = (alpha > 30).astype(np.uint8)
    n3, lab3, st3, _ = cv2.connectedComponentsWithStats(m, 8)
    if n3 > 1:
        keep = np.zeros(n3, bool)
        bigi = 1 + int(np.argmax(st3[1:, 4]))
        keep[bigi] = True
        for i in range(1, n3):
            if st3[i, 4] > 0.004 * st3[bigi, 4]:
                keep[i] = True
        alpha[~keep[lab3] & (alpha > 0)] = 0
    out = Image.fromarray(np.dstack([rgb, alpha]).astype(np.uint8), "RGBA")
    bb = out.getbbox()
    if bb:
        out = out.crop(bb)
    if flip:
        out = out.transpose(Image.FLIP_LEFT_RIGHT)
    return out


def cut_grabcut(img, cell, label_h=34, iters=6):
    """Photo-like figure on a studio backdrop (each cell its own panel): GrabCut inside the
    cell, the label strip at the bottom excluded. Returns a trimmed RGBA cut-out."""
    a = np.asarray(img.convert("RGB"))
    x0, y0, x1, y1 = cell
    c = a[y0:y1 - label_h, x0:x1].copy()
    h, w = c.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    rect = (6, 6, w - 12, h - 10)
    bgd = np.zeros((1, 65), np.float64); fgd = np.zeros((1, 65), np.float64)
    cv2.grabCut(c, mask, rect, bgd, fgd, iters, cv2.GC_INIT_WITH_RECT)
    m = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 1, 0).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    if n > 1:
        bigi = 1 + int(np.argmax(st[1:, 4]))
        keep = np.zeros(n, bool); keep[bigi] = True
        for i in range(1, n):
            if st[i, 4] > 0.02 * st[bigi, 4]:
                keep[i] = True
        m = keep[lab].astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    al = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.8) * 255
    out = Image.fromarray(np.dstack([c, al.astype(np.uint8)]), "RGBA")
    bb = out.getbbox()
    return out.crop(bb) if bb else out

def cut_studio(img, cell, label_h=34, deg=3):
    """Figure on a smooth grey studio backdrop: fit the backdrop as a smooth surface (a low
    order polynomial in x, y per channel) to the pixels that are not the figure, then keep
    what differs from it. GrabCut gives the first guess of the figure."""
    a = np.asarray(img.convert("RGB"))
    x0, y0, x1, y1 = cell
    x0 += 5; x1 -= 5; y0 += 4
    c = a[y0:y1 - label_h, x0:x1].astype(np.float32)
    h, w = c.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    bgd = np.zeros((1, 65), np.float64); fgd = np.zeros((1, 65), np.float64)
    cv2.grabCut(c.astype(np.uint8), mask, (6, 6, w - 12, h - 10), bgd, fgd, 5, cv2.GC_INIT_WITH_RECT)
    fg0 = ((mask == 1) | (mask == 3)).astype(np.uint8)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    X = xx / w - 0.5; Y = yy / h - 0.5
    terms = [np.ones_like(X)]
    for i in range(1, deg + 1):
        for j in range(i + 1):
            terms.append((X ** (i - j)) * (Y ** j))
    A = np.stack([t.ravel() for t in terms], 1)
    sat = c.max(2) - c.min(2)
    bgsel = (cv2.dilate(fg0, np.ones((15, 15), np.uint8)) == 0)
    for _ in range(3):
        idx = np.flatnonzero(bgsel.ravel())
        if len(idx) > 40000:
            idx = idx[:: len(idx) // 40000]
        est = np.zeros_like(c)
        for ch in range(3):
            coef, *_ = np.linalg.lstsq(A[idx], c.reshape(-1, 3)[idx, ch], rcond=None)
            est[:, :, ch] = (A @ coef).reshape(h, w)
        d = np.sqrt(((c - est) ** 2).sum(2)) + 0.8 * sat
        bgsel = d < 14
    al = np.clip((d - 16) / 16.0, 0, 1)
    # floor shadow beside the feet: grey and darker than the backdrop, in the bottom band
    rows = np.nonzero((al > 0.3).any(1))[0]
    if len(rows):
        fb = rows.max(); band = int(0.07 * (fb - rows.min()))
        val = c.max(2)
        shadow = (yy >= fb - band) & (sat < 16) & (val < est.max(2) - 4)
        al[shadow] = 0
    m = (al > 0.3).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    if n > 1:
        bigi = 1 + int(np.argmax(st[1:, 4]))
        keep = np.zeros(n, bool); keep[bigi] = True
        for i in range(1, n):
            if st[i, 4] > 0.01 * st[bigi, 4]:
                keep[i] = True
        m = keep[lab].astype(np.uint8)
    # fill pin holes inside the figure
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    al = np.where(cv2.dilate(m, np.ones((3, 3), np.uint8)) > 0, al, 0)
    al = np.where(cv2.erode(m, np.ones((3, 3), np.uint8)) > 0, 1.0, al)
    rgb = np.clip(np.where(al[:, :, None] > 0.05, (c - (1 - al[:, :, None]) * est) / np.maximum(al[:, :, None], 0.05), c), 0, 255)
    out = Image.fromarray(np.dstack([rgb, al * 255]).astype(np.uint8), "RGBA")
    bb = out.getbbox()
    return out.crop(bb) if bb else out

def hd_upscale(im, k):
    """Upscale a cut-out by k: premultiplied Lanczos (no dark fringes), then a light unsharp
    mask to bring back edge crispness the resize softens."""
    im = im.convert("RGBA")
    a = np.asarray(im).astype(np.float32)
    al = a[:, :, 3:4] / 255.0
    pm = np.dstack([a[:, :, :3] * al, a[:, :, 3:4]])
    W, H = round(im.width * k), round(im.height * k)
    up = cv2.resize(pm, (W, H), interpolation=cv2.INTER_LANCZOS4)
    up = np.clip(up, 0, 255)
    alu = up[:, :, 3:4] / 255.0
    rgb = np.where(alu > 0.004, up[:, :, :3] / np.maximum(alu, 0.004), 0)
    rgb = np.clip(rgb, 0, 255)
    blur = cv2.GaussianBlur(rgb, (0, 0), 0.6 * k)
    rgb = np.clip(rgb + 0.55 * (rgb - blur), 0, 255)
    return Image.fromarray(np.dstack([rgb, up[:, :, 3:4]]).astype(np.uint8), "RGBA")
