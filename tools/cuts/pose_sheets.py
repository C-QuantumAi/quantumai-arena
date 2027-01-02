#!/usr/bin/env python3
"""Pose sheets -> in-game frames, for fighters drawn on the 58-pose checklist.

    python3 tools/cuts/pose_sheets.py cut <id>       cut every figure out (art/<id>/v3/<pose>.webp)
    python3 tools/cuts/pose_sheets.py scale <id>     work out how big each figure is drawn, relative to the first
    (<id>:edition = a second set of sheets in art/<id>/edition/, worn by the fighter's QuantumAI and Divine editions)
    python3 tools/cuts/pose_sheets.py spec <id>      write specs/<id>.json "drawn", "loops" and "reach"

art/<id>/v3/poses.json says what is on the sheets:
    sheets  [{"file": "sheet-1-movement.jpg", "poses": [names in reading order]}, ...]
            (a sheet with a clear background, .webp or .png, is used as it is: none of the settings about paper apply)
    unit    pixels per game unit of the first pose
    scale   {pose: drawn size relative to the first pose}   (from "scale", corrected by hand if needed)
    axis    {pose: x of the fighter's centre line}          } in pixels of the cut-out divided by
    ground  {pose: y of the floor, if not the lowest pixel} } the pose's scale
    waist   {pose: y of the belt, for poses that breathe}   }
    gaps    {pose: [[x, y], ...]}  paper showing through gaps closed off by the outline (cut-out pixels
            before trimming, i.e. from the figure's box on the sheet)
    pale    {pose: [[x, y], ...]}  soft grey paper between dark shapes, thinned out instead of cut (as gaps)
    erase   {pose: [[[x, y], ...], ...]}  outlines around faded, smudged bits to drop (as gaps)
    trail   {pose: [[[x, y], ...], ...]}  outlines around a painted motion trail: kept, but see-through (as gaps)
    keep    {pose: [[x, y], ...]}  points on parts drawn apart from the body, such as a dropped knife (as gaps)
    light   {pose: [[x, y, r], ...]}  glowing cubes / orbs, for a fighter with painted light around him: with it
            present, warm light painted on the paper becomes see-through light (as gaps)
    flames  true for a fighter with painted fire ("green": wisps of green light, "blue": a cold glow, lightning and bowstrings,
            "light": blue and golden light together ("dull" {pose: [[[x, y], ...], ...]}: white hair and cream cloth to leave out of it,
            "core" the same way: a white-hot heart too wide to be found by itself, "void": paper between two glows that looks like one);
            "blue62": only light fainter than that, for glowing blades that must stay solid; "flames_in" sets it for single poses): what has no ink line fades out instead of ending in paper
    exact   true where gaps lie inside each other (wheels, rings, chain links): each point clears only the patch it is the centre of
    corners true to clear the last slivers of paper in tight corners between feathers, hair and cape
    solid   {pose: [[[x, y], ...], ...]}  outlines of white cloth or pale steel that must not be taken for paper (as gaps)
    slips   {pose: [[x, y], ...]}  slips of paper between strands of hair or in small tears of the cape, thinned out (as gaps)
    soft    true for rendered sheets without ink lines: edges and hair are un-mixed from the paper (see cut_soft)
    hold    {pose: [[[x, y], ...], ...]}  outlines of parts that stay solid in a soft cut, such as the shine on a head of hair (as gaps)
    claws   {pose: [[x, y, degrees], ...]}  fingertips that grow a glowing claw (pixels of the cut-out)
    specks  true for a fighter with nothing white on him: clears the last pinpricks of paper ("edge": only those
            open to the outside, for polished armour)
    flip    [poses]  drawn the wrong way round (mirrored after cutting)
    graft   {new pose: {"base": pose, "parts": [...]}}  a drawing made from two others (see graft)
    armed   {new pose: {"base": pose, "cut": [...], "at": [x, y], "hand": [...]}}  a knife hand given a pistol (see armed)
    reach   {pose: [x0, y0, x1, y1]}  the blade / fist / boot that hits (same units as axis)
  and, for fighters who carry light with them (all optional, same units as axis):
    blade   {pose: [hilt x, hilt y, tip x, tip y]}
    fire    {"still": file, "swing": file, "axis": [hilt, tip in the file], "swings": {pose: 1 / -1}, "size": {pose: n}}
            painted fire laid along the blade; "swing" is the fire with a trail, on the side given
    far     0-1, how much darker to make the far wing and limbs that are drawn faded towards the paper
    unfade  0-1, how much of the white mixed into the tail and far limbs to take out again (or a dict, see unfade)
    unfade_in  {pose: [{"poly": [...], "amount", "near", ...}]}  the same for one faded limb or weapon, inside its outline
    halo    {pose: [x, y of the crown, tilt of the head in degrees (+ = bowed)]}
    blue_suit  true for a fighter in blue: the automatic swing of blue cloth would move his legs, so only `sway` moves
    sway    {pose: [{"root": [x, y], "deg": n, "poly": [...]}]}  wings that beat with the breath
MOVES below says which drawing plays in which animation frame; it is the same for every fighter on
the checklist. "moves" in poses.json replaces single frames (null = the fighter has no such frame) and
"loops" whole animations.
"""
import json, os, sys
import cv2, numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet_cells as SC

OUT = 4.5    # px per game unit in the sprite file (charforge RIG_OUT)
LOW = 58     # uppercuts and rising attacks also catch the chest of someone standing in front, not only the air above him
NEAR = 16    # an attack hits from here on, not only at its far end: the arm or leg behind it counts at touching distance

# ── cutting ──────────────────────────────────────────────────────────────────
def figures(a):
    """Boxes of the figures on a white sheet in reading order: [(component id, x, y, w, h)], labels"""
    fg = cv2.morphologyEx(SC._fg(a, "white"), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg, 8)
    big = [i for i in range(1, n) if st[i, 4] > 20000]
    big.sort(key=lambda i: st[i, 1] + st[i, 3])
    rows = []
    for i in big:       # figures of one row stand on about the same line
        foot = st[i, 1] + st[i, 3]
        if rows and abs(foot - np.median([st[j, 1] + st[j, 3] for j in rows[-1]])) < 0.1 * a.shape[0]:
            rows[-1].append(i)
        else:
            rows.append([i])
    return [(i, *map(int, st[i, :4])) for r in rows for i in sorted(r, key=lambda i: st[i, 0])], lab

def figures_clear(a):
    """The same for a sheet that is already cut out (a picture with a clear background): nothing to guess, the figures are what is there."""
    solid = (a[..., 3] > 24).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(solid, connectivity=8)
    big = sorted((i for i in range(1, n) if st[i, 4] > 20000), key=lambda i: st[i, 1] + st[i, 3]); rows = []
    for i in big:
        foot = st[i, 1] + st[i, 3]
        if rows and abs(foot - np.median([st[j, 1] + st[j, 3] for j in rows[-1]])) < 0.1 * a.shape[0]: rows[-1].append(i)
        else: rows.append([i])
    own = np.zeros(n, np.int32); own[big] = big
    near = np.stack([cv2.distanceTransform((lab != i).astype(np.uint8), cv2.DIST_L2, 5) for i in big])
    for i in range(1, n):       # a strand of hair, a coin or a line of movement drawn apart goes with the figure it is next to
        if own[i] or st[i, 4] < 12: continue
        x, y, w, h = st[i, :4]; q = near[:, y:y + h, x:x + w][:, lab[y:y + h, x:x + w] == i].min(1)
        if q.min() < 60: own[i] = big[int(q.argmin())]
    mine = own[lab]; out = []
    for i in (i for r in rows for i in sorted(r, key=lambda i: st[i, 0])):
        ys, xs = np.nonzero(mine == i); out.append((i, int(xs.min()), int(ys.min()), int(np.ptp(xs)) + 1, int(np.ptp(ys)) + 1))
    return out, mine

def cut_clear(a, mine, fig, pad=4):
    """One figure of such a sheet: its own pixels with their own edges, trimmed."""
    me, x, y, w, h = fig; x0, y0 = max(0, x - pad), max(0, y - pad); s = np.s_[y0:y + h + pad, x0:x + w + pad]; c = a[s].copy(); m = (mine[s] == me).astype(np.uint8); other = (mine[s] > 0) & (m == 0)
    c[(cv2.dilate(m, np.ones((5, 5), np.uint8)) == 0) | other, 3] = 0; c[c[..., 3] < 4] = 0; ys, xs = np.nonzero(c[..., 3] > 8)
    return Image.fromarray(c[ys.min():ys.max() + 1, xs.min():xs.max() + 1], "RGBA")

def torn(im, ember=False):
    """Paper still seen through small tears in a wing or a cloak becomes clear; with `ember` the white rim painted round a burning
    blade turns to gold light that fades out (poses.json: "torn": true, "ember": true)."""
    a = np.asarray(im.convert("RGBA")).astype(np.float32); c, al = a[..., :3].copy(), a[..., 3].copy(); lo = c.min(2); ch = c.max(2) - lo; k3 = np.ones((3, 3), np.uint8)
    n, l, st, _ = cv2.connectedComponentsWithStats(((lo > 200) & (ch < 42) & (al > 200)).astype(np.uint8), connectivity=8)
    for i in range(1, n):
        x, y, w, h, ar = st[i]
        if ar < 3 or ar > 260: continue
        x0, y0, x1, y1 = max(0, x - 6), max(0, y - 6), x + w + 6, y + h + 6; m = (l[y0:y1, x0:x1] == i).astype(np.uint8); ring = (cv2.dilate(m, k3, iterations=4) > 0) & (cv2.dilate(m, k3, iterations=2) == 0) & (al[y0:y1, x0:x1] > 200); cc = c[y0:y1, x0:x1]
        if ring.sum() < 8: continue
        md = np.median(cc[ring], 0); peak = np.sort(cc.min(2)[m > 0])[-max(1, ar // 4):].mean()
        if not ((peak > (208 if md[0] - md[1] > 30 else 224) and md.max() - md.min() > 13 and md.max() < 222) or (peak > 244 and ar >= 9 and md.max() < 190)): continue
        near = cv2.dilate(m, k3) > 0; w_ = np.clip((cc.min(2) - md.min()) / max(1., 250 - md.min()), 0, 1) * near; fix = near & (w_ > .12); un = (cc - 255 * w_[..., None]) / np.maximum(1 - w_, .12)[..., None]; cc[fix] = np.where(w_[fix][:, None] > .8, md * .55, un[fix]).clip(0, 255); al[y0:y1, x0:x1] *= 1 - w_
    if ember:
        fire = ((c[..., 0] > 190) & (c[..., 0] - c[..., 2] > 95) & (al > 120)).astype(np.uint8); fire = cv2.morphologyEx(fire, cv2.MORPH_OPEN, k3); zone = cv2.dilate(fire, np.ones((19, 19), np.uint8)) > 0; big = cv2.connectedComponentsWithStats(zone.astype(np.uint8)); keep = np.zeros_like(zone)
        for i in range(1, big[0]):
            if fire[big[1] == i].sum() > 420: keep |= big[1] == i
        solid = cv2.morphologyEx((al > 90).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); al = np.where(keep & (cv2.dilate(solid, k3) == 0), 0, al); rim = keep & (cv2.erode((al > 60).astype(np.uint8), np.ones((7, 7), np.uint8)) == 0) & (al > 0); pale = np.clip((c.min(2) - 128) / 110., 0, 1) * rim * (c[..., 0] > 200); g = np.float32([255, 196, 92]); c = c * (1 - .85 * pale[..., None]) + g * .85 * pale[..., None]; al = al * (1 - .55 * pale)
    return Image.fromarray(np.dstack([c, al]).clip(0, 255).round().astype(np.uint8), "RGBA")

def fringe(im):
    """Paper mixed into tassels and frayed cloth is taken out again, in thin parts only (poses.json: "fringe": true)."""
    a = np.asarray(im.convert("RGBA")).astype(np.float32); c, al = a[..., :3], a[..., 3]; m = (al > 110).astype(np.uint8); e = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))
    thin = cv2.dilate(m & (1 - cv2.morphologyEx(m, cv2.MORPH_OPEN, e)), np.ones((5, 5), np.uint8)) > 0
    # the white shut in between two strands makes the whole tassel look solid: look for strands by their dark lines as well
    dark = cv2.GaussianBlur((c.max(2) < 150).astype(np.float32) * (al > 110), (0, 0), 4); edge = cv2.dilate((al < 60).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (35, 35))) > 0; thin |= edge & (dark > .22)
    lo = c.min(2); ch = c.max(2) - lo; w = np.clip((lo - 158) / 62., 0, 1) * np.clip((46 - ch) / 18., 0, 1) * thin
    body = ((al > 150) & (w <= .05)).astype(np.float32); cream = body * (lo > 150); g = lambda q: cv2.GaussianBlur(q, (0, 0), 6); w *= g(cream) / np.maximum(g(body), 1e-3) < .16
    n, l, st, _ = cv2.connectedComponentsWithStats((w > .05).astype(np.uint8), connectivity=8); k3 = np.ones((3, 3), np.uint8)
    for i in range(1, n):      # light cloth stays: too big for a gap between strands, or light all round
        x, y, ww, hh, ar = st[i]; x0, y0 = max(0, x - 6), max(0, y - 6); s = np.s_[y0:y + hh + 6, x0:x + ww + 6]; q = (l[s] == i).astype(np.uint8); ring = (cv2.dilate(q, k3, iterations=4) > 0) & (q == 0) & (al[s] > 150)
        if ar < 4 or ar > 60 or (ring.sum() > 6 and np.median(lo[s][ring]) > 138): w[l == i] = 0
    c = np.where((w > .05)[..., None], ((c - 250 * w[..., None]) / np.maximum(1 - w, .2)[..., None]).clip(40, 255), c)
    return Image.fromarray(np.dstack([c, al * (1 - w)]).clip(0, 255).round().astype(np.uint8), "RGBA")

def cut_figure(a, lab, fig, others, gaps=(), pad=6, pale=(), erase=(), specks=False, trail=(), keep=(), light=None, flames=False, corners=False, solid=(), slips=(), dull=(), core=(), void=(), exact=False):
    """One figure as RGBA: only its own pixels, paper made clear, edge pixels unmixed from white."""
    me, x, y, w, h = fig
    if len(trail): pad = 44
    if len(keep): pad = 70
    if light is not None or flames: pad = 14
    H, W = a.shape[:2]
    x0, y0, x1, y1 = max(0, x - pad), max(0, y - pad), min(W, x + w + pad), min(H, y + h + pad)
    c = a[y0:y1, x0:x1].astype(np.float32); L = lab[y0:y1, x0:x1]
    mine = cv2.dilate((L == me).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    near_other = cv2.dilate(np.isin(L, others).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    c[near_other & ~mine] = 255
    d = 255 - c.min(2); sat = c.max(2) - c.min(2)
    near = (d < 22) & (sat < 22)
    _, l = cv2.connectedComponents(near.astype(np.uint8), connectivity=4)
    border = set(np.unique(np.concatenate([l[0], l[-1], l[:, 0], l[:, -1]]))) - {0}
    bg = np.isin(l, list(border)) & near
    for poly in dull: bg[cv2.fillPoly(np.zeros(d.shape, np.uint8), [np.int32(poly) + [x - x0, y - y0]], 1) > 0] = False
    if light is not None:       # painted light (halo, flames, glowing cubes): warm, bright and open to the paper
        q = cv2.GaussianBlur(c, (0, 0), .8); dq = 255 - q.min(2); warm = (q[..., 0] - q[..., 2] > 5) & (q.max(2) > 228) & (q[..., 0] >= q[..., 1] - 3) & (q[..., 1] >= q[..., 2] - 3) & (dq < 125) & (dq >= 7) & ~(near_other & ~mine)
        _, l = cv2.connectedComponents((near | warm).astype(np.uint8), connectivity=4); lit = np.isin(l, list(set(np.unique(np.concatenate([l[0], l[-1], l[:, 0], l[:, -1]]))) - {0})) & warm
        seed = cv2.morphologyEx(lit.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))); lit &= cv2.dilate(seed, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (57, 57))) > 0
        lit &= cv2.dilate(cv2.morphologyEx(lit.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), np.ones((3, 3), np.uint8)) > 0        # not the bright rims of feathers next to it
        _, l = cv2.connectedComponents((near | lit).astype(np.uint8), connectivity=4); bg = np.isin(l, list(set(np.unique(np.concatenate([l[0], l[-1], l[:, 0], l[:, -1]]))) - {0})) & near
    n, l, st, _ = cv2.connectedComponentsWithStats(((d < 14) & (sat < 10) & ~bg).astype(np.uint8), connectivity=8)
    left = [tuple(g) for g in gaps]; taken = set()
    if exact:       # rings inside rings: several patches share a centre, so each point takes its own patch and no other
        mid = np.array([[x0 + st[i, 0] + st[i, 2] // 2 - x, y0 + st[i, 1] + st[i, 3] // 2 - y] for i in range(1, n)]).reshape(-1, 2)
        for g in list(left):
            for j in np.flatnonzero(np.abs(mid - g).max(1) == 0):
                if j not in taken and st[j + 1, 4] >= 6:
                    bg |= (cv2.dilate((l == j + 1).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & (d < 40); taken.add(j); left.remove(g); break
    for i in range(1, n):
        if exact and i - 1 in taken: continue
        gx, gy = x0 + st[i, 0] + st[i, 2] // 2 - x, y0 + st[i, 1] + st[i, 3] // 2 - y
        hit = [g for g in left if abs(gx - g[0]) <= 7 and abs(gy - g[1]) <= 7]
        if hit and st[i, 4] >= 6:
            bg |= (cv2.dilate((l == i).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & (d < 40)
            left = [g for g in left if g not in hit]
    for g in list(left):        # greyer than paper: a small light patch at that very spot
        u, v = int(g[0] + x - x0), int(g[1] + y - y0); _, q, sq, _ = cv2.connectedComponentsWithStats(((d < 64) & (sat < 30) & ~bg).astype(np.uint8), connectivity=8)
        w = q[max(0, v - 4):v + 5, max(0, u - 4):u + 5]; w = w[w > 0]
        if w.size and sq[int(np.bincount(w).argmax()), 4] < 500:
            bg |= q == int(np.bincount(w).argmax()); left.remove(g)
    if left:
        print("   gap not found:", left)
    if light is not None:       # paper between the golden prongs that hold a cube
        n, l, st, cen = cv2.connectedComponentsWithStats(((d < 14) & (sat < 12) & ~bg).astype(np.uint8), connectivity=8); gold = cv2.GaussianBlur(c[..., 0] - c[..., 2], (0, 0), 4)
        for i in range(1, n):
            if 5 <= st[i, 4] < 260 and any(.85 * r < np.hypot(cen[i][0] - (u + x - x0), cen[i][1] - (v + y - y0)) < 1.75 * r for u, v, r in light) and gold[l == i].mean() > 26: bg |= (cv2.dilate((l == i).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & (d < 40)
    k3 = np.ones((3, 3), np.uint8); cold = None; both = flames == "light"; flames = "blue" if both else flames; cap = float(flames[4:] or 999) if str(flames).startswith("blue") else 999
    if str(flames).startswith("blue"):        # blue light on the paper (a glow, lightning, a bowstring): all of it that is open to the paper becomes see-through light
        qs = cv2.GaussianBlur(c, (0, 0), .5); inked = cv2.dilate((qs.max(2) < 188).astype(np.uint8), k3) > 0; pale_ = (255 - c.min(2) < cap) & (qs.max(2) > 205) & (qs[..., 2] - qs[..., 0] > 5) & (qs[..., 1] - qs[..., 0] > 2) & ~(near_other & ~mine) & ~inked
        shut_ = np.zeros(d.shape, bool)
        for poly in dull: shut_ |= cv2.fillPoly(np.zeros(d.shape, np.uint8), [np.int32(poly) + [x - x0, y - y0]], 1) > 0
        if both:        # and golden light the same way
            pale_ |= (qs.max(2) > 205) & (qs[..., 0] - qs[..., 2] > 6) & (qs[..., 0] >= qs[..., 1] - 2) & (qs[..., 1] - qs[..., 2] > 2) & ~(near_other & ~mine) & ~inked
            pale_ &= ~shut_      # white hair and cream cloth are not light
        front = bg.copy(); peak = np.where(front, 0, 999).astype(np.float32); dq = 255 - qs.min(2)      # peak: the strongest light crossed on the way in from the paper
        for _ in range(70):     # up to the brightest line of a stroke and no further (what a drawn line shuts in is solid light), unless only a faint glow was crossed
            low = cv2.erode(np.where(front, peak, 999).astype(np.float32), k3); now = ~front & (pale_ | (near & ~inked)) & ~shut_ & (low < 900) & ((dq >= low - 1.5) | (low < 72))
            if not now.any(): break
            front |= now; peak[now] = np.maximum(dq[now], low[now])
        n, l, st, _ = cv2.connectedComponentsWithStats((~front & (dq < 78)).astype(np.uint8), connectivity=8)       # crumbs of paper left inside the light
        for i in range(1, n):
            if st[i, 4] < 26: m = l == i; g = (cv2.dilate(m.astype(np.uint8), k3) > 0) & ~m; front |= m & (front[g].mean() > .7)
        cold = front & ~bg; flames = False; cold |= bg & (cv2.dilate(cv2.morphologyEx(cold.astype(np.uint8), cv2.MORPH_OPEN, k3), np.ones((17, 17), np.uint8)) > 0) & (dq > 4)      # and the last breath of it on the paper
    if flames:      # painted fire has no ink line: from the paper inwards it only gets stronger, up to its hottest line
        ds = cv2.GaussianBlur(d, (0, 0), .7); qs = cv2.GaussianBlur(c, (0, 0), .7)
        fire = (qs[..., 0] > 200) & (qs[..., 0] >= qs[..., 1] - 2) & (qs[..., 1] >= qs[..., 2] - 2) & (qs[..., 0] - qs[..., 2] > 4) & ~(near_other & ~mine)
        hot = fire & (d > 70) & (qs[..., 0] > 240) & (qs[..., 0] - qs[..., 2] > 70); size, reach_, dark = 280, 61, 200
        if flames == "green":       # wisps of green light round a staff
            top = qs[..., 1]; fire = (top > 176) & (top >= qs[..., 0] - 5) & (top - qs[..., 2] > 3) & (top - qs[..., 0] < 90) & ~(near_other & ~mine); hot = fire & (top > 188) & (top - np.minimum(qs[..., 2], qs[..., 0]) > 34); size, reach_, dark = 24, 35, 168
        _, l, st, _ = cv2.connectedComponentsWithStats(hot.astype(np.uint8), connectivity=8)
        hot = np.isin(l, [i for i in range(1, len(st)) if st[i, 4] > size]); zone = cv2.dilate(hot.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (reach_, reach_))) > 0; fire &= zone
        inked = cv2.dilate((qs.max(2) < dark).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        n, l, st, _ = cv2.connectedComponentsWithStats(((d < 21) & (sat < 20) & ~bg & zone).astype(np.uint8), connectivity=8)       # paper closed in by flames
        for i in range(1, n):
            if st[i, 4] >= 3 and inked[l == i].mean() < (1.1 if flames == "green" else .4): bg |= l == i
        cream = (ds < 48) & (qs.max(2) - qs.min(2) < 25)      # glow on the paper; a pale blade is yellower
        front = bg.copy(); lvl = np.where(front, ds, 999).astype(np.float32); fringe = np.zeros(d.shape, bool)
        for _ in range(22):
            low = cv2.erode(np.where(front, lvl, 999).astype(np.float32), k3); now = ~front & fire & ~inked & (low < 900) & ((ds >= low - .6) | cream) & (ds < 175)
            if not now.any(): break
            front |= now; fringe |= now; lvl[now] = np.where(cream[now], ds[now], np.maximum(ds[now], low[now]))
        peak = cv2.dilate(np.where(fire, ds, 0).astype(np.float32), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17))); peak = np.maximum(cv2.GaussianBlur(peak, (0, 0), 3), 60)
    al = np.ones_like(d); al[bg] = 0
    ink = cv2.dilate(d, np.ones((5, 5), np.uint8))      # the outline's colour nearby: what a solid edge pixel looks like
    ring = (bg if cold is None else bg | cold).astype(np.uint8); outer = np.zeros_like(d)
    for _ in range(3):      # from the paper inwards; whatever lies behind the ink line is solid, however light it is
        grown = cv2.dilate(ring, k3); now = (grown > 0) & (ring == 0)
        al[now] = np.maximum(np.clip((d[now] - 6) / np.maximum(ink[now] * .92 - 6, 12), 0, 1), outer[now])
        lvl = np.where(now, al, 0).astype(np.float32); outer = cv2.dilate(np.where(lvl > .75, 1, lvl).astype(np.float32), k3); ring = grown
    if len(pale):
        al = np.maximum(al, cv2.morphologyEx(al.astype(np.float32), cv2.MORPH_CLOSE, k3) * ~bg)     # pinholes in bright steel
    rgb = np.clip(np.where(al[..., None] > .03, (c - (1 - al[..., None]) * 255) / np.maximum(al[..., None], .03), 0), 0, 255)
    if cold is not None:
        t = np.clip((d - 5) / 195 * 1.7, 0, 1)[..., None]; un = np.clip((c - (1 - t) * 255) / np.maximum(t, .05), 0, 255); al = np.where(cold, t[..., 0], al); rgb = np.where(cold[..., None], un, rgb)
        if both:        # the white heart of a bolt is as white as the paper: known by the light that lies close on either side of it
            sharp = cv2.dilate((cv2.morphologyEx(dq.astype(np.float32), cv2.MORPH_GRADIENT, k3) > 15).astype(np.uint8), k3) > 0; shine = np.where(pale_ & sharp, np.minimum(dq, 150), 0).astype(np.float32); el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)); shut = cv2.morphologyEx(cv2.copyMakeBorder(shine, 30, 30, 30, 30, cv2.BORDER_REFLECT), cv2.MORPH_CLOSE, el)[30:-30, 30:-30]; dull_ = inked.copy()
            for poly in dull: dull_ |= cv2.fillPoly(np.zeros(d.shape, np.uint8), [np.int32(poly) + [x - x0, y - y0]], 1) > 0
            heart = np.clip((shut - dq - 14) / 34, 0, 1) * np.clip((shut - 30) / 34, 0, 1) * (dq < 110) * ~dull_ * (cold | bg | (near & ~inked))
            for poly in core: heart = np.maximum(heart, cv2.GaussianBlur(cv2.fillPoly(np.zeros(d.shape, np.uint8), [np.int32(poly) + [x - x0, y - y0]], 1).astype(np.float32), (0, 0), 5) * np.clip((60 - dq) / 40, 0, 1) * ~dull_)
            for poly in void: heart[cv2.fillPoly(np.zeros(d.shape, np.uint8), [np.int32(poly) + [x - x0, y - y0]], 1) > 0] = 0
            heart = np.minimum(cv2.GaussianBlur(heart, (0, 0), 1.1) * 1.15, 1); k_ = heart[..., None]; rgb = rgb * (1 - k_) + np.minimum(c + 12, 255) * k_; al = np.maximum(al, heart); cold = cold | (heart > .06)
        if both: v = np.arange(y0, y1)[:, None]; u = np.arange(x0, x1)[None]; al = np.where(cold, al * np.clip((np.minimum(np.minimum(v, H - 1 - v), np.minimum(u, W - 1 - u)) - 2) / 30, 0, 1), al)      # lightning that runs off the sheet fades out
        by = (cv2.dilate(cold.astype(np.uint8), k3) > 0) & ~cold & ~bg & (sat > 24) & (c.max(2) > 150) & (t[..., 0] > al); al[by] = t[by, 0]; rgb[by] = un[by]      # no specks where light meets a solid line
    if flames:
        t = np.clip((ds - 7) / (np.minimum(peak, 185) * .86 - 7), 0, 1)[..., None]; un = np.clip((c - (1 - t) * 255) / np.maximum(t, .06), 0, 255); al = np.where(fringe, t[..., 0], al); rgb = np.where(fringe[..., None], un, rgb)
    if len(pale):       # paper under a soft shadow, or a feather fading out: the dark colour next to it, thinned by how pale it is
        _, l = cv2.connectedComponents(((d < 100) & (sat < 34)).astype(np.uint8), connectivity=8)
        ids, disc = set(), np.zeros(d.shape, np.uint8)
        for gx, gy in pale:
            u, v = int(gx + x - x0), int(gy + y - y0); w = l[max(0, v - 3):v + 4, max(0, u - 3):u + 4]
            ids |= {int(np.bincount(w[w > 0]).argmax())} if (w > 0).any() else set(); cv2.circle(disc, (u, v), 24, 1, -1)
        soft = np.isin(l, list(ids)) & ((cv2.dilate(bg.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0) | (disc > 0))
        dark = np.minimum(cv2.erode(c, np.ones((5, 5), np.uint8)), np.float32([112, 118, 130])); ds = cv2.GaussianBlur(d, (0, 0), .8)
        al[soft] = np.clip((ds[soft] - 10) / (245 - dark.min(2)[soft]), 0, 1); rgb[soft] = dark[soft]
    for poly in erase:      # a far limb the painter left smudged: only its faded grey goes, never the dark inks around it
        m = np.zeros(d.shape, np.uint8); cv2.fillPoly(m, [np.int32(poly) + [x - x0, y - y0]], 1); q = (m > 0) & (cv2.GaussianBlur(c.min(2), (0, 0), 1) > 58); al[cv2.dilate(q.astype(np.uint8), k3) * m > 0] = 0
    if light is not None:       # how far it is from white says how strong it shines; the paper mixed into it comes out again
        yy, xx = np.mgrid[0:d.shape[0], 0:d.shape[1]].astype(np.float32); core = np.zeros_like(d); wide = np.zeros(d.shape, bool)
        for cx, cy, r in light: q = np.hypot(xx - (cx + x - x0), yy - (cy + y - y0)); core = np.maximum(core, np.clip((r * .90 - q) / (r * .14), 0, 1)); wide |= q < r * 1.45
        dense = cv2.morphologyEx(cv2.GaussianBlur(d, (0, 0), 1.2), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))); core *= np.clip((dense - 24) / 26, 0, 1)      # its own outline, not a disc around it
        pale_ = (c.min(2) > 150) & (c.max(2) > 226) & (c[..., 0] >= c[..., 2] - 4); lit |= wide & pale_ & (cv2.dilate((lit | bg).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0) & ~bg; lit |= (core > .3) & pale_
        n, l, st, _ = cv2.connectedComponentsWithStats(lit.astype(np.uint8), connectivity=8); lit &= ~np.isin(l, [i for i in range(1, n) if st[i, 4] < 90])
        soft = cv2.GaussianBlur(d, (0, 0), 1.6) * .6 + cv2.GaussianBlur(d, (0, 0), .7) * .4; t = np.clip((soft - 8) / 46, 0, 1); t = t ** 1.25; un = np.clip((c - (1 - t[..., None]) * 255) / np.maximum(t[..., None], .08), 0, 255); un[..., 2] = np.minimum(un[..., 2], 40 + .72 * c[..., 2])
        b = c[..., 2]; fine = np.clip(.42 + (b - cv2.GaussianBlur(b, (0, 0), 6)) / 52, 0, 1); fine = np.maximum(fine, np.clip((c.min(2) - 226) / 20, 0, 1))[..., None]      # the drawing inside a cube: bright lines over amber
        cube = np.float32([247, 184, 82]) * (1 - fine) + np.float32([255, 250, 212]) * fine; k_ = core[..., None]; glow = cube * k_ + un * (1 - k_)
        al = np.where(lit, np.maximum(t, core * (.80 + .20 * fine[..., 0])), al); rgb = np.where(lit[..., None], glow, rgb); al = np.where((cv2.dilate(lit.astype(np.uint8), k3) > 0) & ~lit & ~bg, np.maximum(al, .9), al)
    if specks == "edge":        # bright glints on the metal stay: only what lies open to the paper and is as pale as it goes
        for _ in range(3):
            n, l, st, _ = cv2.connectedComponentsWithStats(((rgb.min(2) > 142) & (rgb.max(2) - rgb.min(2) < 40) & (al > .1)).astype(np.uint8), connectivity=8); by = cv2.dilate((al <= .1).astype(np.uint8), k3) > 0
            for i in range(1, n):
                m = l == i
                if st[i, 4] < 70 and (by & m).any(): al[(cv2.dilate(m.astype(np.uint8), k3) > 0) & (rgb.min(2) > 105)] = 0
    elif specks:      # nothing on this fighter is white: pinpricks of paper between the inks go
        n, l, st, _ = cv2.connectedComponentsWithStats(((rgb.min(2) > 165) & (rgb.max(2) - rgb.min(2) < 30) & (al > .3)).astype(np.uint8), connectivity=8)
        for i in range(1, n):
            if st[i, 4] < 14: al[(cv2.dilate((l == i).astype(np.uint8), k3) > 0) & (rgb.min(2) > 120)] = 0
    if corners:     # the last paper in tight corners between feathers, hair and cape: small, pale, open to the outside and set in dark inks
        n, l, st, _ = cv2.connectedComponentsWithStats(((d < 62) & (sat < 27) & (al > .3)).astype(np.uint8), connectivity=8); by = cv2.dilate((al <= .3).astype(np.uint8), k3) > 0
        for i in range(1, n):
            if st[i, 4] > 130: continue
            u, v, q, t = st[i, :4]; win = (slice(max(0, v - 4), v + t + 4), slice(max(0, u - 4), u + q + 4)); m = l[win] == i; g = (cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0) & ~m & (al[win] > .3)
            if (by[win] & m).sum() < 2 or not g.any() or np.median(d[win][g]) < 96 or np.percentile(d[win][g], 25) < 72: continue
            a_ = np.clip((d[win] - 9) / (np.median(d[win][g]) * .95), 0, 1); al[win] = np.where(m, np.minimum(al[win], a_), al[win]); rgb[win] = np.where(m[..., None], c[win][g].mean(0), rgb[win])
    if len(slips):      # paper left between strands of hair and in tears of the cape, marked by hand: thinned by how pale it is
        n, l, st, _ = cv2.connectedComponentsWithStats(((rgb.min(2) > 140) & (rgb.max(2) - rgb.min(2) < 34) & (al > .25)).astype(np.uint8), connectivity=8)
        for gx, gy in slips:
            u, v = int(gx + x - x0), int(gy + y - y0); q = l[max(0, v - 3):v + 4, max(0, u - 3):u + 4]; q = q[q > 0]
            if not q.size: continue
            m = l == int(np.bincount(q).argmax())
            if m.sum() > 260: continue
            m = cv2.dilate(m.astype(np.uint8), k3) > 0; g = (cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0) & ~m & (al > .5) & (rgb.min(2) < 140)
            if g.sum() < 3: al[m] = np.minimum(al[m], np.clip((d[m] - 9) / 190, 0, 1)); continue
            al[m] = np.minimum(al[m], np.clip((d[m] - 9) / max(np.median(d[g]) * .95 - 9, 40), 0, 1)); rgb[m] = np.where((rgb[m].min(1) > 110)[:, None], np.median(rgb[g], axis=0), rgb[m])
    for poly in solid:      # white cloth or a pale blade taken for paper
        m = cv2.fillPoly(np.zeros(d.shape, np.uint8), [np.int32(poly) + [x - x0, y - y0]], 1) > 0; al[m] = 1; rgb[m] = c[m]
    streak = np.zeros(d.shape, np.float32)
    for poly in trail:      # a motion trail painted on the paper: light, and as clear as the paper shows through it
        m = np.zeros(d.shape, np.uint8); cv2.fillPoly(m, [np.int32(poly) + [x - x0, y - y0]], 1)
        n, l, st, _ = cv2.connectedComponentsWithStats((d > 150).astype(np.uint8), connectivity=8); ink_ = np.isin(l, [i for i in range(1, n) if st[i, 4] > 400]).astype(np.uint8)
        q = (m > 0) & (cv2.dilate(ink_, k3) == 0); streak[q] = np.clip((d[q] - 5) / 85, 0, 1) * .85; al[q] = 0; rgb[q] = (222, 234, 250)
        q = (m > 0) & (ink_ == 0) & (cv2.dilate(ink_, k3) > 0); t = np.clip(d[q] / np.maximum(ink[q], 1), .02, 1); al[q] = np.where(t > .3, t, 0); rgb[q] = np.clip((c[q] - (1 - t[:, None]) * 255) / t[:, None], 0, 255)
    _, l, st, _ = cv2.connectedComponentsWithStats((al > .12).astype(np.uint8), connectivity=8)
    own = {1 + int(np.argmax(st[1:, 4]))} | {int(l[int(v + y - y0), int(u + x - x0)]) for u, v in keep}      # a dropped weapon lies apart from the body
    if flames is True:      # sparks: the bigger ones stay, as specks of fire
        for i in range(1, len(st)):
            m = l == i
            if i not in own and 14 <= st[i, 4] < 400 and (fire | (d < 60))[m].mean() > .8 and (zone & m).any():
                own.add(i); al[m] = np.clip((ds[m] - 8) / max(ds[m].max() * .8, 24), 0, 1); rgb[m] = (255, 176, 84)
    al[~np.isin(l, list(own - {0})) & (True if light is None else ~lit)] = 0; al = np.maximum(al, streak)
    out = np.dstack([rgb, al * 255]).round().astype(np.uint8)
    ys, xs = np.nonzero(out[..., 3] > 8); cut_figure.at = (int(x0 + xs.min() - x), int(y0 + ys.min() - y))      # where the trimmed picture sits in the figure's box
    return Image.fromarray(out[ys.min():ys.max() + 1, xs.min():xs.max() + 1], "RGBA")

def cut_soft(a, lab, fig, others, gaps=(), u=1.0, hold=()):
    """One figure as RGBA from a rendered (not inked) sheet: its edges, rim light and hair fade softly into the paper.
    How much paper is mixed into a pixel is worked out from the solid colour just inside it (for hair: the hair's own
    grey), so strands come out see-through instead of white. u = how big the figure is drawn; hold: areas left solid."""
    me, x, y, w, h = fig; pad = 14; H, W = a.shape[:2]
    x0, y0, x1, y1 = max(0, x - pad), max(0, y - pad), min(W, x + w + pad), min(H, y + h + pad)
    c = a[y0:y1, x0:x1].astype(np.float32); L = lab[y0:y1, x0:x1]
    mine = cv2.dilate((L == me).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    c[(cv2.dilate(np.isin(L, others).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0) & ~mine] = 255; c[~mine] = 255
    d = 255 - c.min(2); sat = c.max(2) - c.min(2); near = (d < 13) & (sat < 11)
    n, l, st, _ = cv2.connectedComponentsWithStats(near.astype(np.uint8), connectivity=8)
    edge = set(np.unique(np.concatenate([l[0], l[-1], l[:, 0], l[:, -1]]))) - {0}
    paper = np.isin(l, list(edge)) & near; ring = np.zeros(d.shape, bool)
    # hair: a big neutral grey area (the white of the dress is bluer, skin and lining are coloured)
    q = cv2.GaussianBlur(c, (0, 0), 1.2); grey = (np.abs(q[..., 0] - q[..., 2]) < 13) & (np.abs(q[..., 0] - q[..., 1]) < 9) & (q.min(2) > 96) & ~paper
    core = cv2.morphologyEx((grey & (q.max(2) < 212)).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    k, l2, s2, _ = cv2.connectedComponentsWithStats(core, connectivity=8); core = np.isin(l2, [i for i in range(1, k) if s2[i, 4] > 900 * u * u])
    r = int(round(15 * u)); hair = grey & (cv2.dilate(core.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))) > 0)
    for i in range(1, n):       # paper closed in: gaps marked by hand, and slits between strands of hair
        if i in edge or st[i, 4] < 2: continue
        m = l == i; gx, gy = x0 + st[i, 0] + st[i, 2] // 2 - x, y0 + st[i, 1] + st[i, 3] // 2 - y
        if any(abs(gx - g[0]) <= 7 and abs(gy - g[1]) <= 7 for g in gaps):
            if st[i, 4] < 1400 * u * u:      # a small opening: the paper blurs into its edge, so take the pale ring with it
                for _ in range(int(round(5 * u))): m = m | ((cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & (d < 54) & (sat < 19))
                ring |= m
            paper |= m
    dist = cv2.distanceTransform((~paper).astype(np.uint8), cv2.DIST_L2, 5)
    def spread(ok, sig):       # the colour of the solid places, carried outwards
        o = np.zeros_like(c); got = np.zeros(d.shape, bool)
        for s in sig:
            g = cv2.GaussianBlur(ok.astype(np.float32), (0, 0), s); v = cv2.GaussianBlur(c * ok[..., None], (0, 0), s) / np.maximum(g, 1e-5)[..., None]; m = (g > .012) & ~got; o[m] = v[m]; got |= m
        return o
    R = 8.5 * u; big = cv2.dilate(dist, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(R) + 1,) * 2))
    q = c.min(2); hair |= (cv2.dilate(((q > 120) & (sat < 26) & (big < 4.6 * u) & (dist > .5)).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & (sat < 34) & (big < 4.6 * u)      # single strands and lace ends
    solid = ~hair & (dist >= .78 * np.minimum(R, big)) & (dist > 1.4)
    F = spread(solid, [s * u for s in (1.6, 3, 6, 12, 30)])
    hs = core & (dist > 7 * u) & (d > 62); Fh = spread(hs if hs.sum() > 200 else core, [s * u for s in (5, 10, 20, 45)])
    Fh[Fh.max(2) < 1] = np.median(c[hs if hs.sum() > 200 else core], 0) if core.any() else 170
    hw = cv2.GaussianBlur(hair.astype(np.float32), (0, 0), 1.2 * u)[..., None]; F = F * (1 - hw) + Fh * hw
    def mix(F):
        v = 255 - F; return np.clip(((255 - c) * v).sum(2) / np.maximum((v * v).sum(2), 1), 0, 1)
    pale = (F.min(2) > 95).astype(np.float32); wide = 2.6 * u + (R - 2.6 * u) * cv2.GaussianBlur(pale, (0, 0), 1.5)      # skin and white cloth glow at the edge; gloves, boots and red cloth end sharply, and keep their shine
    al = mix(F); zone = np.clip((wide + 1.5 - dist) / 1.5, 0, 1); al = 1 - (1 - al) * zone * ~hair
    lift = np.clip((dist - 3 * u) / (20 * u), 0, 1); Fl = Fh + (248 - Fh) * (lift * .9)[..., None]       # deep inside the hair a light strand is a shine, not paper
    al = np.where(hair, mix(Fl), al); al = np.clip((al - .05) / .87, 0, 1); al[paper] = 0
    if ring.any(): g = cv2.GaussianBlur((~ring).astype(np.float32), (0, 0), .8); al = np.where(cv2.dilate(ring.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0, np.minimum(al, np.clip(g * 1.5 - .45, 0, 1)), al)
    for poly in hold:
        m = np.zeros(d.shape, np.uint8); cv2.fillPoly(m, [np.int32(np.float32(poly) + [x - x0, y - y0])], 1); al = np.maximum(al, np.clip((dist - 1.2) / 1.6, 0, 1) * cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2))
    A = al[..., None]; rgb = np.clip((c - (1 - A) * 255) / np.maximum(A, .2), 0, 255); t = np.clip((A - .25) / .45, 0, 1); rgb = F * (1 - t) + rgb * t
    k, l, st, _ = cv2.connectedComponentsWithStats((al > .12).astype(np.uint8), connectivity=8)
    if k > 2: al[~np.isin(l, [i for i in range(1, k) if st[i, 4] > 160 * u * u])] = 0
    out = np.dstack([rgb, al * 255]).round().clip(0, 255).astype(np.uint8); out[al <= .01] = 0
    ys, xs = np.nonzero(out[..., 3] > 8); cut_figure.at = (int(x0 + xs.min() - x), int(y0 + ys.min() - y))
    return Image.fromarray(out[ys.min():ys.max() + 1, xs.min():xs.max() + 1], "RGBA")

def claws(im, tips, u, tone=(226, 26, 58)):
    """Long glowing claws on the fingertips. tips: [x, y, degrees (0 = right, 90 = down)] in the pixels of the picture."""
    q, L, w = 6, 19 * u, 3.1 * u; a = np.asarray(im).astype(np.float32); pad = int(L + 12 * u); a = cv2.copyMakeBorder(a, 0, 0, 0, pad, cv2.BORDER_CONSTANT); H, W = a.shape[:2]
    a[..., :3] *= a[..., 3:] / 255; glow = np.zeros((H, W), np.float32)
    for x, y, deg in tips:
        t = np.radians(deg); D = np.float32([np.cos(t), np.sin(t)]); N = np.float32([-D[1], D[0]]); bend = 1 if D[0] >= 0 else -1      # curving down, like a cat's
        bx, by = int(max(0, x - L * 1.5)), int(max(0, y - L * 1.5)); n = int(3 * L); m = np.zeros((n * q, n * q, 2), np.float32)
        s = np.linspace(-.28, 1, 24)[:, None]; mid = np.float32([x - bx, y - by]) + D * L * s + N * bend * L * .20 * np.clip(s, 0, 1) ** 2; half = w * np.clip(1 - np.clip(s, 0, 1) ** 1.5, .04, 1) * np.clip(1 + s * 2.2, .5, 1)
        out = [np.int32(np.concatenate([mid + N * half, (mid - N * half)[::-1]]) * q)]; core = [np.int32(np.concatenate([mid - N * bend * half * .1, (mid - N * bend * half * .75)[::-1]]) * q)]
        c0, c1 = np.zeros((n * q, n * q), np.uint8), np.zeros((n * q, n * q), np.uint8); cv2.fillPoly(c0, out, 255, cv2.LINE_AA); cv2.fillPoly(c1, core, 255, cv2.LINE_AA)
        c0, c1 = (cv2.resize(v, (n, n), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 for v in (c0, c1)); yy, xx = np.mgrid[0:n, 0:n]; k = np.clip(((xx + bx - x) * D[0] + (yy + by - y) * D[1]) / L, 0, 1)[..., None]
        rgb = np.float32([44, 6, 14]) * (1 - k) ** 2 + np.float32(tone) * (1 - (1 - k) ** 2); rgb = rgb + (np.float32([255, 214, 206]) - rgb) * (c1[..., None] * (.35 + .55 * k))
        x1, y1 = min(W, bx + n), min(H, by + n); h_, w_ = y1 - by, x1 - bx; c0 = c0[:h_, :w_, None]; v = a[by:y1, bx:x1]; v[:] = np.dstack([rgb[:h_, :w_], np.full((h_, w_), 255, np.float32)]) * c0 + v * (1 - c0); glow[by:y1, bx:x1] = np.maximum(glow[by:y1, bx:x1], c0[..., 0])
    g = (cv2.GaussianBlur(glow, (0, 0), 4.5 * u) * .85)[..., None]; a = a + np.dstack([np.broadcast_to(np.float32(tone), (H, W, 3)), np.full((H, W), 255, np.float32)]) * g * (1 - a[..., 3:] / 255)
    al = a[..., 3:]; a[..., :3] = np.where(al > 1, a[..., :3] * 255 / np.maximum(al, 1), 0); xs = np.nonzero(al[..., 0].max(0) > 6)[0]
    return Image.fromarray(a[:, :xs.max() + 1].round().clip(0, 255).astype(np.uint8), "RGBA")

def graft(d, base, parts):
    """A drawing the sheets do not have, made from two that they do: painted pieces (`poly` cut from `pose`) laid
    behind or over `base`, each from its `root` to `to`, pointing `dir` degrees (0 = forward, + = down), stretched."""
    a = np.asarray(Image.open(os.path.join(d, base + ".webp")).convert("RGBA")).astype(np.float32); a[..., :3] *= a[..., 3:] / 255; h, w = a.shape[:2]
    R = max(int(g["to"][0] + g["reach"] * 1.35) for g in parts) + 8; T = max(0, max(int(g["reach"] * .8 - g["to"][1]) for g in parts)); B = 60
    pad = lambda x: cv2.copyMakeBorder(x, T, B, 0, max(0, R - w), cv2.BORDER_CONSTANT); body = pad(a); H, W = body.shape[:2]; out = np.zeros_like(body)
    over = lambda x, y: y + x * (1 - y[..., 3:] / 255)
    for front in (False, True):
        for g in [q for q in parts if bool(q.get("front")) == front]:
            q = np.asarray(Image.open(os.path.join(d, g["pose"] + ".webp")).convert("RGBA")).astype(np.float32); q[..., :3] *= q[..., 3:] / 255
            m = np.zeros(q.shape[:2], np.uint8); cv2.fillPoly(m, [np.int32(g["poly"])], 255, cv2.LINE_AA); q *= cv2.GaussianBlur(m, (0, 0), .7)[..., None] / 255.
            r, t = np.float32(g["root"]), np.float32(g["tip"]); u = (t - r) / np.hypot(*(t - r)); v = np.float32([-u[1], u[0]]) * (-1 if g.get("flip") else 1)
            k = g["reach"] / np.hypot(*(t - r)); e = np.radians(g["dir"]); U = np.float32([np.cos(e), np.sin(e)]); V = np.float32([-U[1], U[0]])
            A = k * np.outer(U, u) + g.get("wide", k) * np.outer(V, v); M = np.float32(np.hstack([A, (np.float32(g["to"]) + [0, T] - A @ r)[:, None]]))
            out = over(out, np.clip(cv2.warpAffine(q, M, (W, H), flags=cv2.INTER_CUBIC), 0, 255))
        if not front: out = over(out, body)
    al = out[..., 3:]; out[..., :3] = np.where(al > 1, np.clip(out[..., :3] * 255 / np.maximum(al, 1), 0, 255), 0); ys, xs = np.nonzero(al[..., 0] > 6); x0, y0 = int(xs.min()), int(ys.min())
    return Image.fromarray(out[y0:ys.max() + 1, x0:xs.max() + 1].round().astype(np.uint8), "RGBA"), -x0, T - y0

def armed(d, base, cut, at, hand, k=1.0, ink=()):
    """`base` with its knife cut away (`cut`: outlines) and a pistol in the fist: the grip goes behind the fingers
    (`hand`: outlines), the slide lies on top. `at` = top rear corner of the slide."""
    sys.path.insert(0, os.path.join(ROOT, "tools")); import hdfx
    a = np.asarray(Image.open(os.path.join(d, base + ".webp")).convert("RGBA")).astype(np.float32); a[..., :3] *= a[..., 3:] / 255; g, gx, gy = hdfx.pistol(); a = cv2.copyMakeBorder(a, 0, 0, 0, max(0, int(at[0] + (g.shape[1] - gx) * k) + 4 - a.shape[1]), cv2.BORDER_CONSTANT); h, w = a.shape[:2]
    area = lambda polys: cv2.GaussianBlur(cv2.fillPoly(np.zeros((h, w), np.uint8), [np.int32(p) for p in polys], 255, cv2.LINE_AA), (0, 0), .6).astype(np.float32)[..., None] / 255
    a *= 1 - area(cut)
    if len(ink):        # the outline the cut took away
        m = cv2.GaussianBlur(cv2.polylines(np.zeros((h, w), np.uint8), [np.int32(ink)], False, 255, 3, cv2.LINE_AA), (0, 0), .5).astype(np.float32)[..., None] / 255; a = np.dstack([np.full((h, w, 3), 14, np.float32) * m, 255 * m]) + a * (1 - m)
    over = lambda x, y: y + x * (1 - y[..., 3:] / 255); gun = cv2.warpAffine(g, np.float32([[k, 0, at[0] - gx * k], [0, k, at[1] - gy * k]]), (w, h), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    o = np.clip(over(over(a, np.clip(gun, 0, 255)), a * area(hand)), 0, 255); al = o[..., 3:]; o[..., :3] = np.where(al > 1, np.clip(o[..., :3] * 255 / np.maximum(al, 1), 0, 255), 0); ys, xs = np.nonzero(al[..., 0] > 6)
    return Image.fromarray(o[ys.min():ys.max() + 1, xs.min():xs.max() + 1].round().astype(np.uint8), "RGBA")

def sunk(im, floor, ax, deep, u):
    """The figure `deep` px into the floor: what is below it is gone, and a pool of shadow lies where it stands. `u` = px per unit."""
    a = np.asarray(im).astype(np.float32); a[..., :3] *= a[..., 3:] / 255; line = int(round(floor - deep)); rx, ry = int(50 * u), int(6.5 * u)
    L, Rr = max(0, int(rx * 1.25 - ax)), max(0, int(ax + rx * 1.25 - a.shape[1])); a = a[:max(1, min(a.shape[0], line + int(2 * u)))]
    a = cv2.copyMakeBorder(a, max(0, int(ry * 1.6) - line), max(0, line + int(ry * 1.7) - a.shape[0]), L, Rr, cv2.BORDER_CONSTANT); T = max(0, int(ry * 1.6) - line)
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(np.float32); cy, cx = line + T, ax + L; f = np.clip((cy + 1.5 * u - yy) / (4 * u), 0, 1)[..., None]
    pool = np.clip(1.25 - np.hypot((xx - cx) / rx, (yy - cy) / ry), 0, 1); pool = (np.clip(pool * 2.2, 0, 1) * .92)[..., None] * 255; a = a * f; a = a + np.concatenate([pool * 0 + pool * .035] * 3 + [pool], 2) * (1 - a[..., 3:] / 255)
    al = a[..., 3:]; a[..., :3] = np.where(al > 1, np.clip(a[..., :3] * 255 / np.maximum(al, 1), 0, 255), 0)
    return Image.fromarray(a.round().astype(np.uint8), "RGBA"), L, T

def breathe(im, waist, k, depth, sway, wings=(), cape=True):
    """The same drawing at another point of the breath: everything above the waist rises by up to
    `depth` px, the hem of the cape (blue cloth) swings by up to `sway` px and `wings` turn a little
    about their root."""
    a = np.asarray(im).astype(np.uint8); h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t = np.clip((waist - yy) / max(waist * .55, 1), 0, 1); rise = t * t * (3 - 2 * t) * depth * k
    hsv = cv2.cvtColor(a[..., :3], cv2.COLOR_RGB2HSV)
    blue = ((hsv[..., 0] > 98) & (hsv[..., 0] < 125) & (hsv[..., 1] > 90) & (a[..., 3] > 128)).astype(np.uint8)
    blue = cv2.morphologyEx(blue, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    cloth = cv2.GaussianBlur(cv2.dilate(blue, np.ones((25, 25), np.uint8)).astype(np.float32), (0, 0), 10)
    low = np.clip((yy - waist * .55) / max(h - waist * .55, 1), 0, 1)
    swing = cloth * low * sway * k * bool(cape)
    pm = a.astype(np.float32); pm[..., :3] *= pm[..., 3:] / 255
    beat = max([np.sin(np.radians(abs(g) * k)) * max(np.hypot(x - r[0], y - r[1]) for x, y in q) for r, g, q in wings] or [0])
    pad = int(depth + 3 + beat); pm = cv2.copyMakeBorder(pm, pad, 0, pad, pad, cv2.BORDER_CONSTANT)
    H, W = pm.shape[:2]; gy, gx = np.mgrid[0:H, 0:W].astype(np.float32)
    for root, deg, poly in wings:
        m = np.zeros((h, w), np.float32); cv2.fillPoly(m, [np.int32(poly)], 1.0); m = cv2.GaussianBlur(m, (0, 0), 9)
        r = np.radians(deg * k); ux, uy = xx - root[0], yy - root[1]
        swing += m * ((np.cos(r) - 1) * ux + np.sin(r) * uy); rise += m * (-np.sin(r) * ux + (np.cos(r) - 1) * uy)
    dx = cv2.copyMakeBorder(swing, pad, 0, pad, pad, cv2.BORDER_REPLICATE); dy = cv2.copyMakeBorder(rise, pad, 0, pad, pad, cv2.BORDER_REPLICATE)
    o = cv2.remap(pm, gx + dx, gy + dy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
    o = np.clip(o, 0, 255); al = o[..., 3:]; o[..., :3] = np.where(al > 1, np.clip(o[..., :3] * 255 / np.maximum(al, 1), 0, 255), 0)
    o = o.round().astype(np.uint8)
    if not wings:
        return Image.fromarray(o, "RGBA"), pad, pad
    ys, xs = np.nonzero(o[..., 3] > 6); y0, x0 = int(ys.min()), int(xs.min())
    return Image.fromarray(o[y0:ys.max() + 1, x0:xs.max() + 1], "RGBA"), pad - x0, pad - y0

def deepen(im, far, blade, s):
    """Far wings and limbs are drawn faded towards the white paper; on a dark stage they would shine.
    `far` = how much darker the faded, bluish parts get (0-1). The blade is left alone."""
    a = np.asarray(im).astype(np.float32); al = a[..., 3] / 255; w = cv2.GaussianBlur(al, (0, 0), 2.5 * s) + 1e-3
    lum = cv2.GaussianBlur(a[..., :3].mean(2) * al, (0, 0), 2.5 * s) / w; blue = cv2.GaussianBlur((a[..., 2] - a[..., 0]) * al, (0, 0), 2.5 * s) / w
    t = np.clip((lum - 62) / 34, 0, 1) * np.clip((blue - 4) / 7, 0, 1)
    if blade:
        m = np.zeros(al.shape, np.uint8); g, q = [tuple(int(v * s) for v in blade[i:i + 2]) for i in (0, 2)]; cv2.line(m, g, q, 255, int(44 * s)); t *= 1 - cv2.GaussianBlur(m, (0, 0), 4 * s) / 255.
    a[..., :3] *= 1 - (far * t)[..., None]
    return Image.fromarray(a.round().astype(np.uint8), "RGBA")

def unfade(im, amount, s):
    """Tail and far limbs drawn washed out towards the white paper get their ink back: how light the darkest line
    nearby is tells how much white was mixed in; `amount` (0-1) of it is taken out.
    Or {"amount", "veil": [r, g, b] the colour of the mist if it is not white, "ink": how light the lines are
    where nothing is faded, "near": how far to look for a dark line, "tint": how much greener than red bare metal
    is, so that plain grey plates far from any line are not taken for faded ones}."""
    o = dict(dict(veil=[255, 255, 255], ink=14, near=9), **(amount if isinstance(amount, dict) else dict(amount=amount))); V = np.float32(o["veil"])
    a = np.asarray(im).astype(np.float32); mn = a[..., :3].min(2); mn[a[..., 3] < 128] = 255; r = max(3, int(round(o["near"] * s))); k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    f = cv2.GaussianBlur(np.minimum(cv2.dilate(cv2.erode(mn, k), k), 150), (0, 0), 1.6 * s); f = np.clip((f - o["ink"]) / V.min(), 0, .45)
    if "tint" in o:
        w = (a[..., 3] > 128).astype(np.float32); g = cv2.GaussianBlur((a[..., 1] - a[..., 0]) * w, (0, 0), 7 * s) / (cv2.GaussianBlur(w, (0, 0), 7 * s) + 1e-3)
        f = np.minimum(f, np.clip((g - o["tint"]) / (V[1] - V[0] - o["tint"]), 0, 1))
    f = (f * o["amount"])[..., None]
    a[..., :3] = np.clip((a[..., :3] - V * f) / (1 - f), 0, 255); return Image.fromarray(a.round().astype(np.uint8), "RGBA")

# ── light: burning blades and halos ───────────────────────────────────────────
_files = {}
def _premul(path):
    if path not in _files:
        a = np.asarray(Image.open(path).convert("RGBA")).astype(np.float32); a[..., :3] *= a[..., 3:] / 255; _files[path] = a
    return _files[path]

def _halo(r):
    """A golden ring seen from just below, `r` px from the middle to the side, with a soft glow (premultiplied)."""
    q = 4; n = int(r * 1.5); c = n * q
    ring = np.zeros((2 * c, 2 * c), np.uint8); cv2.ellipse(ring, (c, c), (int(r * q), int(r * .235 * q)), 0, 0, 360, 255, max(1, int(r * .125 * q)), cv2.LINE_AA)
    core = np.zeros_like(ring); cv2.ellipse(core, (c, c), (int(r * q), int(r * .235 * q)), 0, 0, 360, 255, max(1, int(r * .05 * q)), cv2.LINE_AA)
    ring, core = (cv2.resize(x, (2 * n, 2 * n), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 for x in (ring, core))
    glow = np.clip(cv2.GaussianBlur(ring, (0, 0), r * .13) * .8, 0, .5)
    al = np.maximum(ring, glow)[..., None]; hot = cv2.GaussianBlur(core, (0, 0), .8)[..., None]
    col = np.float32([246, 206, 104]) * (1 - hot) + np.float32([255, 246, 206]) * hot
    return np.dstack([col * al, al * 255]), n

def dress(im, cfg, d, name, s, step):
    """Lays the fire along the blade and the halo over the head. `s` = px of this drawing per px of the
    first pose; `step` picks one of four shapes of the fire so it flickers. Returns image, padding x, y."""
    fire, blade = cfg.get("fire"), cfg.get("blade", {}).get(name); halo = cfg.get("halo", {}).get(name)
    if not (fire and blade) and not halo:
        return im, 0, 0
    P = int(max(170 * s, .9 * np.hypot(blade[2] - blade[0], blade[3] - blade[1]) * s if blade else 0))
    a = np.asarray(im).astype(np.float32); a[..., :3] *= a[..., 3:] / 255
    a = cv2.copyMakeBorder(a, P, P, P, P, cv2.BORDER_CONSTANT); H, W = a.shape[:2]
    def over(b):
        a[:] = b + a * (1 - b[..., 3:] / 255)
    if fire and blade:
        side = fire.get("swings", {}).get(name); size = fire.get("size", {}).get(name, 1.0)
        src = _premul(os.path.join(d, fire["swing" if side else "still"])); hx, hy, tx, _ = fire["axis"]; L = tx - hx
        flip = side or (1 if step % 2 == 0 else -1); wide = size * (1.0 if step < 2 else 1.16)
        G = np.float32(blade[:2]) * s + P; D = (np.float32(blade[2:]) - np.float32(blade[:2])) * s / L; N = np.float32([-D[1], D[0]]) * flip * wide
        M = np.float32([[D[0], N[0], 0], [D[1], N[1], 0]]); M[:, 2] = G - M[:, :2] @ np.float32([hx, hy])
        if np.hypot(*D) < .7:       # shrinking a lot: soften first so the flames don't sparkle
            src = cv2.GaussianBlur(src, (0, 0), .35 / np.hypot(*D))
        f = np.clip(cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR), 0, 255)
        near = cv2.GaussianBlur(cv2.resize(f[..., 3] / 255, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), (0, 0), 6 * s)
        near = np.clip(cv2.resize(near, (W, H), interpolation=cv2.INTER_LINEAR) * .55, 0, .3)[..., None]
        body = a[..., 3:] / 255     # firelight on the robe
        a[..., :3] = a[..., :3] * (1 - near) + np.minimum(a[..., :3] * np.float32([1.06, .88, .62]) + np.float32([22, 6, 0]) * body, 255 * body) * near
        over(f)
    if halo:
        r, n = _halo(42 * s); t = np.radians(halo[2]); cx, cy = halo[0] * s + P, halo[1] * s + P
        cx, cy = cx + (np.sin(t) * 20 - np.cos(t) * 6) * s, cy + (-np.cos(t) * 20 - np.sin(t) * 6) * s
        M = cv2.getRotationMatrix2D((n, n), 7 - halo[2], 1.0); M[0, 2] += cx - n; M[1, 2] += cy - n
        over(np.clip(cv2.warpAffine(r, M, (W, H), flags=cv2.INTER_LINEAR), 0, 255))
    al = a[..., 3:]; a[..., :3] = np.where(al > 1, np.clip(a[..., :3] * 255 / np.maximum(al, 1), 0, 255), 0)
    ys, xs = np.nonzero(al[..., 0] > 6); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return Image.fromarray(a[y0:y1, x0:x1].round().astype(np.uint8), "RGBA"), P - int(x0), P - int(y0)

# ── which drawing plays where ────────────────────────────────────────────────
# pose names: see the pose sheet checklist. "pose~N" tilts it N degrees back (+) or forward (-) about the
# feet, "pose@N" about the waist (tumbling in the air), "pose^N" lifts it N units, "pose*k" is step k of
# its breath (0-3), "pose%N" sinks it N units into its own shadow.
MOVES = {
    "5-0": "stand1", "5-1": "stand2", "6": "crouch", "10": "crouch", "12-0": "crouch", "12-1": "stand2",
    "40-0": "crouch", "40-1": "jump1", "47-0": "crouch", "47-1": "stand2", "105": "jump3~6",
    "120": "guard", "130": "guard", "131": "guard", "140": "guardlow", "150": "guard~5", "151": "guard~2",
    "152": "guardlow~5", "153": "guardlow~2", "154": "rise2", "155": "rise2", "170": "timeover", "175": "timeover",
    "187": "jump1", "188-0": "stand1", "188-1": "stand2",
    # entrances: lion salute, dash in, march and slam, hero landing, power up
    "186-0": "enter2", "186-1": "win1", "186-2": "enter2", "186-3": "stand2",
    "190-0": "getup", "190-1": "crouch", "190-2": "taunt", "190-3": "stand1", "190-4": "stand2",
    "192": "jump3", "193-0,193-3,193-6,193-9": "enter1", "193-1,193-7": "walk2", "193-2,193-8": "walk3",
    "193-4,193-10": "walk4", "193-5,193-11": "walk1", "193-12": "hp1", "193-13": "hp3", "193-14": "guard", "193-15": "stand2",
    "194": "rush", "197-0": "dash", "197-1": "dash", "197-2": "crouch",
    "191-13": "guard", "191-14": "stand2",
    # normals
    "200-0,200-1": "lp1", "200-2": "lp2", "200-3": "guard",
    "210-0,210-1": "mp1", "210-2": "mp2", "210-3": "mp1",
    "220-0": "hp1", "220-1": "hp2", "220-2": "hp3", "220-3": "guard",
    "230-0,230-1,230-3": "lk1", "230-2": "lk2", "240-0,240-1,240-3": "mk1", "240-2": "mk2",
    "250-0,250-1": "hk1", "250-2": "hk2", "250-3": "hk3",
    "260-0": "lp1", "260-1": "hp1", "260-2,260-3": "hp3",
    "270-0": "sweep1", "270-1": "hk1", "270-2": "hk2", "270-3": "hk3",
    "400-0,400-2": "upper1", "400-1": "clp", "410-0,410-2": "upper1", "410-1": "clp~-4",
    "420-0": "upper1", "420-1": "upper2", "420-2": "crouch",
    "430-0,430-2": "upper1", "430-1": "sweep2", "440-0,440-2": "crouch", "440-1": "sweep2",
    "450-0": "sweep1", "450-1": "sweep2", "450-2": "sweep1",
    "600-0,600-2": "jump3", "600-1": "airp", "610-0": "final", "610-1": "airh", "610-2": "jump3",
    "630-0,630-2": "jump3", "630-1": "airk", "640-0": "jump2", "640-1": "airk", "640-2": "jump3",
    "700": "hp2", "710": "guard",
    # throw, specials, super, finisher
    "800": "grab", "810-0": "grab", "810-1,810-2": "toss",
    "1000-0": "rise1", "1000-1": "rise2", "1000-2,1000-3": "upper2", "1000-4": "jump3", "1000-5": "crouch",
    "1100-0": "hk1", "1100-1": "hk2", "1100-2": "hk3",
    "1200-0,1200-1": "proj1", "1200-2": "proj2", "1200-3": "proj1",
    "3000-0": "power", "3000-1": "lp2", "3000-2": "mp2", "3000-3": "hp3", "3000-4": "mk2", "3000-5": "upper2", "3000-6": "jump3", "3000-7": "crouch",
    "3100-0": "power", "3100-1": "rush", "3100-2": "final", "3100-3": "hp3", "3100-4": "guard",
    "3110-0": "lp2", "3110-1": "mp2", "3110-2": "mk2", "3110-3": "hp3", "3110-4": "toss", "3110-5": "hk2", "3110-6": "clp", "3110-7": "hp2",
    "3110-8": "rise1", "3110-9": "upper2", "3110-10": "final", "3110-11": "airh", "3110-12": "getup",
    # getting hit
    "5000-0": "hithigh~4", "5000-1,5000-2": "hithigh~2", "5001-0": "hithigh~6", "5001-1": "hithigh~3", "5002-0": "hithigh~8", "5002-1": "hithigh~4",
    "5005-0": "hithigh~2", "5005-1": "hithigh~-3", "5005-2": "guard",
    "5010-0": "hitlow~-4", "5010-1,5010-2": "hitlow~-2", "5011-0": "hitlow~-6", "5011-1": "hitlow~-3", "5012-0": "hitlow~-8", "5012-1": "hitlow~-4",
    "5015-0": "hitlow~-1", "5015-1": "hitlow~2", "5015-2": "guard",
    "5020-0,5025-0": "getup~7", "5020-1,5021,5022,5025-1": "getup~3",
    "5030-0": "launched", "5030-1": "launched@8", "5035-0": "launched@14", "5035-1": "launched@20", "5035-2": "launched@26",
    "5050-0": "launched@32", "5050-1": "launched@38", "5050-2": "launched@44", "5050-3": "launched@40", "5051-0": "launched@48", "5051-1": "launched@54",
    "5040-0,5040-1": "launched@20", "5040-2,5040-3": "launched@8", "5040-4,5040-5": "jump2", "5040-6,5040-7": "jump3",
    "5210-0,5210-1": "launched@20", "5210-2,5210-3": "launched@8", "5210-4,5210-5": "jump2", "5210-6,5210-7": "jump3",
    "5070-0": "hitlow~8", "5070-1": "launched@30", "5070-2": "launched@50", "5080-0": "launched@10", "5080-1": "launched@30", "5080-2": "launched@50",
    "5090": "launched@24", "5160": "launched@62",
    "5100": "lying^3", "5170": "lying^3", "5101-0": "lying^2", "5101-1": "lying", "5110": "lying", "5150": "lying",
    "5120-0": "lying", "5120-1": "defeated", "5120-2": "getup", "5120-3": "crouch",
    "5200-0": "defeated", "5200-1": "getup", "5200-2": "crouch", "5200-3": "stand2",
    "5900": "stand2",
}
# animations whose frames are replaced outright: [(pose, ticks), ...]; -1 = hold
def _breath(p, t):
    return [(f"{p}*0", t), (f"{p}*1", t), (f"{p}*2", t), (f"{p}*3", t + 2), (f"{p}*2", t), (f"{p}*1", t)]
LOOPS = {
    "0": _breath("stand2", 8), "11": _breath("crouch", 9),
    "20": [("walk1", 5), ("walk2", 5), ("walk3", 5), ("walk4", 5)],
    "21": [("walk4", 6), ("walk3", 6), ("walk2", 6), ("walk1", 6)],
    "41": [("jump1", 10), ("jump2", -1)], "42": [("jump1", 10), ("jump2", -1)], "43": [("jump1", 10), ("jump2", -1)],
    "44": [("jump2", 6), ("jump3", -1)], "45": [("jump2", 6), ("jump3", -1)], "46": [("jump3", -1)],
    "100": [("dash", 4), ("rush^2", 4), ("dash^1", 4), ("rush^3", 4)],
    "180": _breath("win1", 9), "181": _breath("win2", 9),
    # powering up, then the third win pose
    "182": [("stand2", 6)] + [("power" if i % 2 else "power^1", 4) for i in range(10)] + [("win3", -1)],
    "195": [("guard", 3), ("power", 3), ("power^1", 3)], "196": [("power^1", 3), ("power", 3)],
    "5300": [("dizzy~2", 9), ("dizzy", 7), ("dizzy~-2", 9), ("dizzy", 7)],
}
for _i in range(13):
    MOVES[f"191-{_i}"] = "power" if _i % 2 else "power^1"

# ── commands ─────────────────────────────────────────────────────────────────
def load(cid):
    cid, _, edition = cid.partition(":")      # "shoshana:edition" = the look her QuantumAI and Divine editions wear
    d = os.path.join(ROOT, "art", cid, "edition" if edition else "v3")
    return d, json.load(open(os.path.join(d, "poses.json")))

def cmd_cut(cid):
    d, cfg = load(cid)
    for sh in cfg["sheets"]:
        im = Image.open(os.path.join(d, sh["file"])); clear = im.mode == "RGBA"; a = np.asarray(im if clear else im.convert("RGB"))
        figs, lab = figures_clear(a) if clear else figures(a)
        if len(figs) != len(sh["poses"]):
            sys.exit(f"{sh['file']}: found {len(figs)} figures, poses.json names {len(sh['poses'])}")
        for f, name in zip(figs, sh["poses"]):
            im = cut_clear(a, lab, f) if clear else cut_soft(a, lab, f, [g[0] for g in figs if g[0] != f[0]], cfg.get("gaps", {}).get(name, ()), cfg["scale"].get(name, 1), cfg.get("hold", {}).get(name, ())) if cfg.get("soft") else cut_figure(a, lab, f, [g[0] for g in figs if g[0] != f[0]], cfg.get("gaps", {}).get(name, ()), pale=cfg.get("pale", {}).get(name, ()), erase=cfg.get("erase", {}).get(name, ()), specks=cfg.get("specks", False), trail=cfg.get("trail", {}).get(name, ()), keep=cfg.get("keep", {}).get(name, ()), light=cfg["light"].get(name, ()) if "light" in cfg else None, flames=cfg.get("flames_in", {}).get(name, cfg.get("flames", False)), corners=cfg.get("corners", False), exact=cfg.get("exact", False), solid=cfg.get("solid", {}).get(name, ()), slips=cfg.get("slips", {}).get(name, ()), dull=cfg.get("dull", {}).get(name, ()), core=cfg.get("core", {}).get(name, ()), void=cfg.get("void", {}).get(name, ()))
            if cfg.get("torn"): im = torn(im, cfg.get("ember", False))
            if cfg.get("fringe"): im = fringe(im)
            if name in cfg.get("claws", {}): im = claws(im, cfg["claws"][name], cfg["scale"].get(name, 1))
            im.save(os.path.join(d, name + ".webp"), quality=96, method=5, alpha_quality=100)
            print(name, im.size)
    for name in cfg.get("flip", ()):
        f = os.path.join(d, name + ".webp"); Image.open(f).transpose(Image.FLIP_LEFT_RIGHT).save(f, quality=96, method=5, alpha_quality=100)
    for name, g in cfg.get("armed", {}).items():
        armed(d, **g).save(os.path.join(d, name + ".webp"), quality=96, method=5, alpha_quality=100)
    for name, g in cfg.get("graft", {}).items():
        im, dx, dy = graft(d, g["base"], g["parts"]); im.save(os.path.join(d, name + ".webp"), quality=96, method=5, alpha_quality=100); print(name, im.size, "offset", dx, dy)

def cmd_scale(cid):
    """Every pair of drawings votes on their relative size (matching armour and face details)."""
    d, cfg = load(cid)
    names = [p for s in cfg["sheets"] for p in s["poses"]]
    sift = cv2.SIFT_create(3000, contrastThreshold=0.02); F = {}
    for n in names:
        im = Image.open(os.path.join(d, n + ".webp")).convert("RGBA"); g = Image.new("RGBA", im.size, (128, 128, 128, 255)); g.alpha_composite(im)
        F[n] = sift.detectAndCompute(np.asarray(g.convert("L")), (np.asarray(im)[:, :, 3] > 128).astype(np.uint8) * 255)
    bf = cv2.FlannBasedMatcher(dict(algorithm=1, trees=4), dict(checks=48)); R, Y, W = [], [], []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            (ka, da), (kb, db) = F[names[i]], F[names[j]]
            g = [m for m, n in bf.knnMatch(da, db, k=2) if m.distance < .75 * n.distance]
            if len(g) < 14: continue
            M, inl = cv2.estimateAffinePartial2D(np.float32([ka[m.queryIdx].pt for m in g]), np.float32([kb[m.trainIdx].pt for m in g]), ransacReprojThreshold=7, maxIters=3000)
            s = np.hypot(M[0, 0], M[1, 0]) if M is not None else 0
            if s < .5 or s > 2 or inl.sum() < 14: continue
            r = np.zeros(len(names)); r[j], r[i] = 1, -1; R.append(r); Y.append(np.log(s)); W.append(np.sqrt(inl.sum()))
    R, Y, W = np.array(R), np.array(Y), np.array(W)
    A = np.vstack([R * W[:, None], np.eye(len(names))[:1] * 1e3]); b = np.append(Y * W, 0); w = np.ones(len(b))
    for _ in range(15):
        x = np.linalg.lstsq(A * w[:, None], b * w, rcond=None)[0]; w[:-1] = 1 / np.maximum(np.abs(R @ x - Y), .01) ** .5
    print(json.dumps({n: round(float(np.exp(v)), 3) for n, v in zip(names, x)}))

def cmd_spec(cid):
    d, cfg = load(cid)
    cid, _, edition = cid.partition(":")
    if edition:     # same moves, frame for frame, as the plain look: only the pictures differ
        cfg = dict(cfg, **{k: load(cid)[1].get(k, {}) for k in ("moves", "loops")})
    unit, scale = cfg["unit"], cfg["scale"]
    global OUT; OUT = json.load(open(os.path.join(ROOT, "specs", cid + ".json"))).get("rig_out", OUT)
    split = lambda m: {k: v for keys, v in m.items() for k in keys.split(",")}
    moves = {k: v for k, v in dict(split(MOVES), **split(cfg.get("moves", {}))).items() if v}; loops = dict(LOOPS, **{k: [tuple(f) for f in v] for k, v in cfg.get("loops", {}).items()})
    made = {}; order = [p for sh in cfg["sheets"] for p in sh["poses"]] + list(cfg.get("graft", {})) + list(cfg.get("armed", {}))
    def drawing(ref):
        """'pose', 'pose~tilt', 'pose@tumble', 'pose^lift', 'pose*breath' -> charforge drawn entry"""
        name, extra = ref, {}
        for ch, key in (("%", "sink"), ("~", "tilt"), ("@", "tumble"), ("^", "lift"), ("*", "breath")):
            if ch in name:
                name, v = name.split(ch); extra[key] = float(v)
        s = scale[name]; step = int(extra.get("breath", 0)); deep = extra.get("sink", 0); fn = name + (f"-b{step}" if step else "") + (f"-s{int(deep)}" if deep else "")
        if fn not in made:
            im = Image.open(os.path.join(d, name + ".webp")).convert("RGBA"); px = py = 0; k = 1.0; h = im.height
            if unit * s < OUT:     # a figure drawn small: enlarge it cleanly instead of leaving that to the game
                k = OUT / (unit * s); im = SC.hd_upscale(im, k); h = im.height
            if cfg.get("unfade"): im = unfade(im, cfg["unfade"], s * k)
            for o in cfg.get("unfade_in", {}).get(name, ()):       # one faded limb or weapon, inside its outline
                a = np.asarray(im).astype(np.float32); m = np.zeros(a.shape[:2], np.float32); cv2.fillPoly(m, [(np.float32(o["poly"]) * s * k).astype(np.int32)], 1); m = cv2.GaussianBlur(m, (0, 0), 3 * s * k)[..., None]
                im = Image.fromarray((np.asarray(unfade(im, {q: v for q, v in o.items() if q != "poly"}, s * k)).astype(np.float32) * m + a * (1 - m)).round().astype(np.uint8), "RGBA")
            if cfg.get("far"):
                im = deepen(im, cfg["far"], cfg.get("blade", {}).get(name), s * k)
            plain = im; im, px, py = dress(im, cfg, d, name, s * k, step if "breath" in extra else order.index(name) % 4)
            lit = im is not plain or bool(cfg.get("far") or cfg.get("unfade") or name in cfg.get("unfade_in", {}))
            if step:
                at = lambda q: (q[0] * s * k + px, q[1] * s * k + py)
                wings = [(at(w["root"]), w["deg"], [at(q) for q in w["poly"]]) for w in cfg.get("sway", {}).get(name, ())]
                im, bx, by = breathe(im, cfg["waist"][name] * s * k + py, step / 3, 5.0 * s * k, 5.0 * s * k, wings, not cfg.get("blue_suit")); px += bx; py += by
            if deep:
                fl = cfg.get("ground", {}).get(name); fl = fl * s * k if fl is not None else h - 1.5 * k; im, bx, by = sunk(im, fl + py, cfg["axis"][name] * s * k + px, deep * unit * s * k, unit * s * k); px += bx; py += by
            if k != 1.0 or step or lit or deep:
                fn_ = fn + ("" if step or deep else "-hd"); im.save(os.path.join(d, "frames", fn_ + ".webp"), quality=96, method=5, alpha_quality=100); path = f"frames/{fn_}.webp"
            else:
                path = name + ".webp"
            made[fn] = (path, k, px, py, h)
        path, k, px, py, h = made[fn]
        floor = cfg.get("ground", {}).get(name)
        floor = floor * s * k if floor is not None else h - 1.5 * k
        ground = floor + py - deep * unit * s * k
        e = dict(image=os.path.relpath(os.path.join(d, path), ROOT), ppu=round(unit * s * k, 4), ground=round(ground + extra.get("lift", 0) * unit * s * k, 1), axis_x=round(cfg["axis"][name] * s * k + px, 1))
        if extra.get("tilt"): e["tilt"] = extra["tilt"]
        if extra.get("tumble"): e["tilt"] = extra["tumble"]; e["pivot"] = 62      # turn about the waist, 62 units up
        if name in cfg.get("reach", {}):
            x0, y0, x1, y1 = cfg["reach"][name]; g = floor / (s * k); ax = cfg["axis"][name]
            e["reach"] = [min(NEAR, round((x0 - ax) / unit, 1)), round((y0 - g) / unit, 1), round((x1 - ax) / unit, 1), round((y1 - g) / unit, 1)]
            if name in ("rise2", "upper2"): e["reach"][3] = max(e["reach"][3], -LOW)
        return e
    os.makedirs(os.path.join(d, "frames"), exist_ok=True)
    for f in os.listdir(os.path.join(d, "frames")): os.remove(os.path.join(d, "frames", f))
    drawn, by = {}, {}
    for keys, ref in moves.items():
        by.setdefault(ref, []).append(keys)
    for ref, keys in by.items():
        drawn[",".join(keys)] = drawing(ref)
    spec_path = os.path.join(ROOT, "specs", cid + ".json"); spec = json.load(open(spec_path))
    look = spec.setdefault("edition", {}) if edition else spec
    look["drawn"] = drawn
    look["loops"] = {no: [dict(drawing(ref), ticks=t) for ref, t in fr] for no, fr in loops.items()}
    json.dump(spec, open(spec_path, "w"), indent=2, ensure_ascii=False); open(spec_path, "a").write("\n")
    used = {r.split("~")[0].split("@")[0].split("^")[0].split("*")[0].split("%")[0] for r in list(moves.values()) + [f[0] for v in loops.values() for f in v]}
    print(f"{cid}: {len(drawn)} drawn entries, {len(look['loops'])} loops; poses not used:", sorted(set(cfg["axis"]) - used) or "none")

if __name__ == "__main__":
    {"cut": cmd_cut, "scale": cmd_scale, "spec": cmd_spec}[sys.argv[1]](sys.argv[2])
