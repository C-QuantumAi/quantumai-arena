#!/usr/bin/env python3
"""
QuantumAI Arena — rigforge: animate a painted character from a single image.

A "cut-out" rig: the artwork (art/<id>/cutout.png, background removed) is cut
into parts along polygons in art/<id>/rig.json (torso + head, upper arms,
forearms, sword-with-hands, thighs, shins). Areas hidden behind arms and the
sword are filled by inpainting, and shins that leave the frame are extended
into boots. Each part is then posed to follow charforge's skeleton poses:

  - torso: hip offset and hip->neck lean of the pose;
  - legs: two-bone IK so feet stay planted (or kick where the pose kicks);
  - weapon: held in the front hand, moved by the pose's hand offset, angled by
    a lookup on the pose's arm angle (thrust, raise, overhead, slash);
  - arms: two-bone IK from the shoulders to the hands on the hilt (forearms
    may stretch a little rather than leave a gap).

The rest pose (charforge STAND) reproduces the source image exactly.
render(pose) returns the frame at `out` px per game unit plus its axis, a
hurt box and attack boxes in the same pixel space (the character's [Size]
xscale/yscale = 1/out brings them back to game units).

Needs Pillow, numpy and OpenCV (inpainting) at build time only.
"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def _ang(v):  # math angle (degrees, y up) of an image-space vector (y down)
    return math.degrees(math.atan2(-v[1], v[0]))


def _sub(a, b): return (a[0] - b[0], a[1] - b[1])
def _add(a, b): return (a[0] + b[0], a[1] + b[1])
def _mul(a, k): return (a[0] * k, a[1] * k)
def _len(v): return math.hypot(v[0], v[1])


def _rot(v, deg):  # rotate an image-space vector by a math angle (CCW on screen)
    r = math.radians(deg); c, s = math.cos(r), math.sin(r)
    return (c * v[0] + s * v[1], -s * v[0] + c * v[1])


def _seg_map(As, Bs, At, Bt, stretch=True):
    """Linear map taking segment As->Bs onto At->Bt (rotation, optional stretch
    along the segment; width preserved). Returns 2x2 matrix."""
    vs, vt = _sub(Bs, As), _sub(Bt, At)
    ls, lt = _len(vs) or 1.0, _len(vt) or 1.0
    e1 = (vs[0] / ls, vs[1] / ls); e2 = (-e1[1], e1[0])
    f1 = (vt[0] / lt, vt[1] / lt); f2 = (-f1[1], f1[0])
    k = lt / ls if stretch else 1.0
    return np.array([[k * f1[0] * e1[0] + f2[0] * e2[0], k * f1[0] * e1[1] + f2[0] * e2[1]],
                     [k * f1[1] * e1[0] + f2[1] * e2[0], k * f1[1] * e1[1] + f2[1] * e2[1]]])


def _rot_map(deg):
    r = math.radians(deg); c, s = math.cos(r), math.sin(r)
    return np.array([[c, s], [-s, c]])


def _bend(A, E, T):
    """Which side of the A->T line the middle joint E sits on (matches _ik)."""
    u = _sub(T, A); n = (-u[1], u[0])
    return 1 if (E[0] - A[0]) * n[0] + (E[1] - A[1]) * n[1] >= 0 else -1


def _ik(A, T, L1, L2, bend, max_stretch=1.3):
    """Two-bone IK in image space. Returns (elbow, end, k) where k >= 1 is the
    stretch applied when the target is out of reach."""
    d = _len(_sub(T, A)); reach = L1 + L2; k = 1.0
    if d > reach * 0.99999:
        k = min(max_stretch, d / (reach * 0.99999))
        L1, L2 = L1 * k, L2 * k
        if d > (L1 + L2) * 0.99999:
            T = _add(A, _mul(_sub(T, A), (L1 + L2) * 0.99999 / d)); d = (L1 + L2) * 0.99999
    d = max(d, abs(L1 - L2) + 1e-3)
    a = (L1 * L1 + d * d - L2 * L2) / (2 * d)
    h = math.sqrt(max(0.0, L1 * L1 - a * a))
    u = _mul(_sub(T, A), 1.0 / d); n = (-u[1], u[0])
    E = _add(_add(A, _mul(u, a)), _mul(n, h * bend))
    return E, T, k


def _knee_forward(A, T, L1, L2, bend):
    """Knees only bend one way. Pick the IK solution whose knee sits in front of
    (or above) the hip-to-foot line: forward is +x (every rig's art faces right),
    up is -y. A knee behind that line would be a leg bending backwards."""
    best = None
    for b in (bend, -bend):
        E, Tt, _ = _ik(A, T, L1, L2, b, 1.0)
        u = _sub(Tt, A); L = _len(u) or 1.0
        e = _sub(E, A); t = (e[0] * u[0] + e[1] * u[1]) / (L * L)
        off = (e[0] - u[0] * t, e[1] - u[1] * t)
        score = off[0] - off[1]           # forward (+x) and up (-y)
        if best is None or score > best[0]:
            best = (score, b)
    return best[1]


class Rig:
    def __init__(self, path, out=3, work=2):
        self.cfg = json.load(open(path))
        c = self.cfg
        self.S = c["px_per_unit"]                 # source px per game unit
        self.out = out                            # final px per game unit
        self.ws = out * work / self.S             # working scale (supersampled)
        self.work = work
        self.J = {k: tuple(v) for k, v in c["joints"].items()}
        self.rigid = c.get("rigid", True)          # bones keep their length (no stretch)
        self.robe = c.get("robe", False)           # long robe hides the legs: one cloth part that swings, no thigh/shin
        self._rd = None
        self.caps = c.get("joint_caps", False)      # rounded joint discs (old way; joints are now blended)
        self.ground = c["ground"]; self.axis_x = c["axis_x"]
        for side in ("f", "b"):
            ks = ("hip_" + side, "knee_" + side, "foot_" + side)
            if all(k in self.J for k in ks):
                H0, K0, F0 = (self.J[k] for k in ks)
                F0r = (F0[0], self.ground) if c.get("plant_feet") else F0
                u = _sub(F0r, H0); L = _len(u) or 1.0
                e = _sub(K0, H0); tt = (e[0] * u[0] + e[1] * u[1]) / (L * L)
                off = (e[0] - u[0] * tt, e[1] - u[1] * tt)
                if off[0] - off[1] < 0.5:
                    # knees bend only forward; a straight / locked-back painted knee becomes a
                    # pivot on the hip-foot line (nudged forward), so standing = the painting
                    n = (-u[1] / L, u[0] / L)
                    if n[0] - n[1] < 0:
                        n = (-n[0], -n[1])
                    self.J["knee_" + side] = (H0[0] + u[0] * tt + n[0] * 0.5, H0[1] + u[1] * tt + n[1] * 0.5)
        self._rest = None; self._bl = None; self._pm = {}; self.far_swap = False
        self._bone_of = {}
        self._build_parts(os.path.join(ROOT, c["source"]))

    # ── cutting ──────────────────────────────────────────────────────────
    def _build_parts(self, src_path):
        import cv2
        c = self.cfg; J = self.J
        im = Image.open(src_path).convert("RGBA")
        W0, H0 = im.size
        H = max(H0, self.ground + 60)
        canvas = Image.new("RGBA", (W0, H), (0, 0, 0, 0)); canvas.paste(im, (0, 0))
        rgba = np.array(canvas)
        alpha = rgba[:, :, 3] > 24

        def poly_mask(poly):
            m = Image.new("L", (W0, H), 0); ImageDraw.Draw(m).polygon([tuple(p) for p in poly], fill=255)
            return np.array(m) > 0

        parts = c["parts"]
        # bow strings and other glowing lines painted onto a part (drawn into the source first)
        for n, pdef in parts.items():
            if "string" in pdef:
                from PIL import ImageFilter
                (x1, y1), (x2, y2) = pdef["string"]
                col = tuple(pdef.get("string_color", (150, 230, 255, 255)))
                lay = Image.new("RGBA", (W0, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
                ld.line([(x1, y1), (x2, y2)], fill=col[:3] + (200,), width=14)
                lay = lay.filter(ImageFilter.GaussianBlur(6)); ImageDraw.Draw(lay).line([(x1, y1), (x2, y2)], fill=col, width=5)
                base = Image.fromarray(rgba, "RGBA"); base.alpha_composite(lay); rgba = np.array(base)
                pdef["poly"] = pdef["poly"] + []
        alpha = rgba[:, :, 3] > 24
        # erase glowing strokes (strings, lightning) left on the body inside these areas
        glow_erase = np.zeros_like(alpha)
        for poly in c.get("erase_glow", []):
            r_, g_, b_ = rgba[:, :, 0].astype(int), rgba[:, :, 1].astype(int), rgba[:, :, 2].astype(int)
            glow_erase |= poly_mask(poly) & (b_ > 150) & (b_ - r_ > 70)
        drop = np.zeros_like(alpha)
        owner = {}
        order = sorted([n for n in parts if parts[n]["bone"] != "none"], key=lambda n: -parts[n]["z"])
        taken = np.zeros_like(alpha)
        for n, p in parts.items():
            if p["bone"] == "none":
                drop |= poly_mask(p["poly"])
        polys = {n: poly_mask(parts[n]["poly"]) for n in order}
        for n in order:                       # highest z wins overlapping pixels
            m = polys[n] & alpha & ~taken & ~drop
            owner[n] = m; taken |= m
        def inpaint(mask_keep, hole, radius=7):
            """Fill `hole` from the surrounding colours."""
            if not hole.any():
                return rgba[:, :, :3].copy()
            bgr = cv2.cvtColor(rgba[:, :, :3], cv2.COLOR_RGB2BGR)
            k = 2   # inpaint at 1/2 size (soft fill, fast), then upsample the fill
            small = cv2.resize(bgr, (W0 // k, H // k), interpolation=cv2.INTER_AREA)
            hs = cv2.resize(hole.astype(np.uint8) * 255, (W0 // k, H // k), interpolation=cv2.INTER_NEAREST)
            hs = cv2.dilate(hs, np.ones((3, 3), np.uint8))
            # normalized convolution: local average of the kept colours only
            # (unlike Telea it does not drag thin bright edges into the hole)
            rr, bb = rgba[:, :, 0].astype(int), rgba[:, :, 2].astype(int)
            glowpx = (bb > 140) & (bb - rr > 60)          # neon details: don't smear them into fills
            keep_s = cv2.resize((mask_keep & ~hole & ~glowpx).astype(np.float32), (W0 // k, H // k), interpolation=cv2.INTER_AREA)
            num = cv2.GaussianBlur(small.astype(np.float32) * keep_s[:, :, None], (0, 0), 14)
            den = cv2.GaussianBlur(keep_s, (0, 0), 14)[:, :, None]
            avg = num / np.maximum(den, 1e-3)
            num2 = cv2.GaussianBlur(small.astype(np.float32) * keep_s[:, :, None], (0, 0), 40)
            den2 = cv2.GaussianBlur(keep_s, (0, 0), 40)[:, :, None]
            avg = np.where(den > 0.02, avg, num2 / np.maximum(den2, 1e-3))
            fill = cv2.resize(np.clip(avg, 0, 255).astype(np.uint8), (W0, H), interpolation=cv2.INTER_CUBIC)
            if c.get("fill_lift"):
                # light cloth: the local average picks up fold shadows and outlines and comes out
                # grey; pull it toward the cloth's own typical (lit) colour
                kp = bgr[mask_keep & ~hole]
                if len(kp) > 100:
                    lum_ = kp.astype(np.float32) @ np.array([0.114, 0.587, 0.299], np.float32)
                    sel = kp[(lum_ >= np.percentile(lum_, 55)) & (lum_ <= np.percentile(lum_, 85))]
                    if len(sel):
                        ref = sel.astype(np.float32).mean(axis=0)
                        f_ = float(c["fill_lift"])
                        fill = np.clip(fill.astype(np.float32) * (1 - f_) + ref * f_, 0, 255).astype(np.uint8)
            # put texture back: high-frequency detail from a clean patch of the kept region
            src = bgr.astype(np.float32)
            detail = src - cv2.GaussianBlur(src, (0, 0), 3)
            dist = cv2.distanceTransform(mask_keep.astype(np.uint8), cv2.DIST_L2, 5)
            yy, xx = np.unravel_index(np.argmax(dist), dist.shape)
            r = int(max(24, min(110, dist[yy, xx] * 0.7)))
            patch = detail[yy - r:yy + r, xx - r:xx + r]
            if patch.size:
                tile = np.concatenate([patch, patch[:, ::-1]], axis=1)
                tile = np.concatenate([tile, tile[::-1]], axis=0)
                reps = (H // tile.shape[0] + 1, W0 // tile.shape[1] + 1, 1)
                tex = np.tile(tile, reps)[:H, :W0]
                fill = np.clip(fill.astype(np.float32) + tex * float(c.get("fill_detail", 0.9)), 0, 255).astype(np.uint8)
            outc = bgr.copy(); outc[hole] = fill[hole]
            return cv2.cvtColor(outc, cv2.COLOR_BGR2RGB)

        def quilt(base, keep, hole, B=34, O=10, near=160, mix=0.5):
            """Fill `hole` with random overlapping blocks of the part's own surface (taken from
            rows near the hole, fully inside `keep`), brightness-matched to the smooth fill:
            reads as the same fabric or armour, not a smear or a repeating tile."""
            if hole.sum() < 1200:
                return base
            inner = cv2.erode(keep.astype(np.uint8), np.ones((B, B), np.uint8)) > 0
            ys, xs = np.nonzero(hole)
            y0h, y1h = ys.min(), ys.max()
            rows = np.zeros_like(inner); rows[max(0, y0h - near):y1h + near] = True
            cy, cx = np.nonzero(inner & rows)
            if len(cy) < 50:
                cy, cx = np.nonzero(inner)
            if len(cy) < 50:
                return base
            src = rgba[:, :, :3].astype(np.float32)
            yb0, xb0 = ys.min(), xs.min()
            hh, ww = y1h - yb0 + 1, xs.max() - xb0 + 1
            acc = np.zeros((hh + B, ww + B, 3), np.float32); wsum = np.zeros((hh + B, ww + B, 1), np.float32)
            ramp = np.minimum(np.minimum(np.arange(B) + 1, B - np.arange(B)), O).astype(np.float32) / O
            wb = (ramp[:, None] * ramp[None, :])[:, :, None]
            rng = np.random.default_rng(11)
            for by in range(0, hh, B - O):
                for bx in range(0, ww, B - O):
                    j = rng.integers(0, len(cy))
                    sy, sx = cy[j] - B // 2, cx[j] - B // 2
                    blk = src[sy:sy + B, sx:sx + B]
                    if blk.shape[:2] != (B, B):
                        continue
                    if rng.random() < 0.5: blk = blk[:, ::-1]
                    acc[by:by + B, bx:bx + B] += blk * wb; wsum[by:by + B, bx:bx + B] += wb
            q = acc / np.maximum(wsum, 1e-3)
            # only the fine detail (folds, weave, feathers) of the borrowed blocks is used;
            # the colour comes from the smooth fill, so no off-colour patches or squares
            detail = q - cv2.GaussianBlur(q, (0, 0), 5)
            dl = detail[ys - yb0, xs - xb0]
            smooth = base[ys, xs].astype(np.float32)
            # fade in from the hole's edge, so the seam doesn't show
            edge = cv2.distanceTransform(hole.astype(np.uint8), cv2.DIST_L2, 5)[ys, xs]
            w = (np.clip(edge / 8.0, 0, 1) * mix)[:, None]
            out = base.copy()
            out[ys, xs] = np.clip(smooth + np.clip(dl, -14, 14) * w, 0, 255).astype(np.uint8)
            return out

        def soften(img, hole, r=12):
            """Blur across the edge of a filled area, so a flat fill meets the painted cloth
            around it without a hard step."""
            if not hole.any():
                return img
            hu = hole.astype(np.uint8)
            dout = cv2.distanceTransform(1 - hu, cv2.DIST_L2, 5)
            din = cv2.distanceTransform(hu, cv2.DIST_L2, 5)
            d = np.where(hole, din, dout)
            w = np.clip(1 - d / r, 0, 1)[:, :, None]
            bl = cv2.GaussianBlur(img.astype(np.float32), (0, 0), r * 0.45)
            return np.clip(img.astype(np.float32) * (1 - w) + bl * w, 0, 255).astype(np.uint8)

        def main_pieces(m, frac=0.04):
            """Drop small disconnected bits (stray background / cape fragments)."""
            n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8)
            if n <= 2:
                return m
            areas = st[1:, cv2.CC_STAT_AREA]; big = areas.max()
            keep = np.zeros(n, bool); keep[1:] = areas >= big * frac
            return keep[lab]

        dil = lambda m, r: cv2.dilate(m.astype(np.uint8), np.ones((2 * r + 1, 2 * r + 1), np.uint8)) > 0
        front = np.zeros_like(alpha)          # parts drawn over the torso (arms, sword)
        for n in order:
            if not parts[n]["bone"].startswith("leg"):
                front |= owner[n]
        legs_any = np.zeros_like(alpha)
        for n in order:
            if parts[n]["bone"].startswith("leg"):
                legs_any |= owner[n]
        # carve with a margin, so edges and glow of the moving parts don't stay behind
        torso = alpha & ~dil(front, 12) & ~legs_any & ~drop & ~dil(glow_erase, 3)
        if "torso_clip" in c:   # keep only the body (drops background bits such as lightning arcs)
            torso &= poly_mask(c["torso_clip"])
        torso = main_pieces(torso)
        fill_poly = (np.any([poly_mask(q) for q in (c["torso_fill"] if isinstance(c["torso_fill"][0][0], list) else [c["torso_fill"]])], axis=0)) if "torso_fill" in c else (cv2.morphologyEx(torso.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((61, 61), np.uint8)) > 0)
        hole_t = fill_poly & ~torso & ~drop & ~legs_any
        if c.get("hole_in_outline"):   # fill only inside the body's outline, never over the background
            k = int(c["hole_in_outline"]) if c["hole_in_outline"] is not True else 61
            hole_t &= cv2.morphologyEx((torso | front).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((k, k), np.uint8)) > 0
            hole_t &= alpha | front
        elif c.get("hole_in_outline") is None:
            # default: the fill stays within the torso's own outline (gaps closed with a round
            # brush), so a hidden area never shows up as a straight-edged box
            # (the arms lay over the body, so under them is body; weapons and shields reach
            # out past it, so under them only the torso's own outline counts)
            k = int(c.get("hole_close", 0.09 * (self.ground - J["head_top"][1] if "head_top" in J else 1500)))
            kk = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k | 1, k | 1))
            arms = np.zeros_like(alpha)
            for n in order:
                if parts[n]["bone"].startswith(("upper", "fore")):
                    arms |= owner[n]
            ctx = torso | dil(arms, 12)
            if c.get("hole_close_legs"):        # the torso's fill may run down to the robe / legs below it
                ctx = ctx | (legs_any & alpha & ~front)
            hole_t &= cv2.morphologyEx(ctx.astype(np.uint8), cv2.MORPH_CLOSE, kk) > 0
            hole_t &= alpha
        if c.get("torso_span_fit") and hole_t.any():
            # the body's front edge behind a weapon: where the torso's outline is hidden (its
            # edge touches the weapon / arm), carry the visible edge across smoothly, and fill
            # no further than that line (no box sticking out where the blade used to be)
            occl = dil(front, 3)
            ys_ = np.nonzero(torso.any(axis=1))[0]
            R = np.full(H, np.nan)
            for y in ys_:
                xs_ = np.nonzero(torso[y])[0]
                xr = xs_.max()
                if not occl[y, min(W0 - 1, xr + 2)]:
                    R[y] = xr
            ok = ~np.isnan(R)
            if ok.sum() > 10:
                yy = np.arange(H)
                Ri = np.interp(yy, yy[ok], R[ok])
                k_ = 31
                Ri = np.convolve(np.pad(Ri, k_ // 2, mode="edge"), np.ones(k_) / k_, mode="valid")
                hole_t &= np.arange(W0)[None, :] <= Ri[:, None]
        body_span = None
        if c.get("span_fill"):
            # the body's outline row by row: from its back edge to its front edge. Where an
            # edge is hidden (an arm, a weapon or a wing lies over it), the edge is carried
            # across from the rows above and below, smoothly. Everything inside that outline
            # the arms / weapon covered is body, so it is filled there and nowhere else.
            occl = dil(front, 3)
            kept = alpha & ~front & ~drop
            rows_k = np.nonzero(kept.any(axis=1))[0]
            L = np.full(H, np.nan); R = np.full(H, np.nan)
            for y in rows_k:
                xs_ = np.nonzero(kept[y])[0]
                xl, xr = xs_.min(), xs_.max()
                if not occl[y, min(W0 - 1, xr + 3)]:
                    R[y] = xr
                if not occl[y, max(0, xl - 3)]:
                    L[y] = xl
            yy = np.arange(H)
            def fillin(E):
                ok = ~np.isnan(E)
                if ok.sum() < 10:
                    return None
                Ei = np.interp(yy, yy[ok], E[ok])
                k_ = 25
                return np.convolve(np.pad(Ei, k_ // 2, mode="edge"), np.ones(k_) / k_, mode="valid")
            Li, Ri = fillin(L), fillin(R)
            if Li is not None and Ri is not None:
                xx_ = np.arange(W0)[None, :]
                body_span = (xx_ >= Li[:, None]) & (xx_ <= Ri[:, None])
                body_span[:rows_k.min()] = False; body_span[rows_k.max() + 1:] = False
                hole_t = fill_poly & body_span & ~torso & ~drop & ~legs_any
        trgb = inpaint(torso, hole_t)
        if not c.get("fill_texture") and c.get("auto_texture", True):
            trgb = quilt(trgb, torso, hole_t)
        if c.get("fill_soften"):
            trgb = soften(trgb, hole_t, int(c["fill_soften"]))
        if c.get("fill_texture") and hole_t.any():
            # patterned clothing (camouflage): fill the hole with a real patch of the fabric,
            # tiled, matched to the surrounding brightness, instead of a smooth smear
            x0, y0, x1, y1 = c["fill_texture"]
            tex = rgba[y0:y1, x0:x1, :3].astype(np.float32)
            th, tw = tex.shape[:2]
            ys, xs = np.nonzero(hole_t)
            # random overlapping blocks of the fabric (patch quilting): no repeating tile grid
            B, O = 36, 10
            yb0, xb0 = ys.min(), xs.min()
            hh, ww = ys.max() - yb0 + 1, xs.max() - xb0 + 1
            acc = np.zeros((hh + B, ww + B, 3), np.float32); wsum = np.zeros((hh + B, ww + B, 1), np.float32)
            ramp = np.minimum(np.minimum(np.arange(B) + 1, B - np.arange(B)), O).astype(np.float32) / O
            wb = (ramp[:, None] * ramp[None, :])[:, :, None]
            rng = np.random.default_rng(7)
            for by in range(0, hh, B - O):
                for bx in range(0, ww, B - O):
                    sy = rng.integers(0, max(1, th - B)); sx = rng.integers(0, max(1, tw - B))
                    blk = tex[sy:sy + B, sx:sx + B]
                    if rng.random() < 0.5: blk = blk[:, ::-1]
                    bh, bw = blk.shape[:2]
                    acc[by:by + bh, bx:bx + bw] += blk * wb[:bh, :bw]; wsum[by:by + bh, bx:bx + bw] += wb[:bh, :bw]
            qarr = acc / np.maximum(wsum, 1e-3)
            patch = qarr[ys - yb0, xs - xb0]
            smooth = trgb[ys, xs].astype(np.float32)
            lum = lambda v: v @ np.array([0.299, 0.587, 0.114], np.float32)
            k = (lum(smooth) / max(1.0, float(lum(tex.reshape(-1, 3)).mean())))[:, None]
            if not c.get("fill_texture_match", True):     # take the fabric as it is (no brightness matching)
                k = np.ones_like(k)
            trgb = trgb.copy()
            trgb[ys, xs] = np.clip(patch * np.clip(k, 0.6, 1.2), 0, 255).astype(np.uint8)
        self._waist = None
        if c.get("waist_blend") and self.robe and hole_t.any() and legs_any.any():
            # torso over a robe: where both were hidden (behind the sword arm) the armour fill
            # fades into the robe's colours toward the waist, so the body reads as one piece
            seam = int(np.nonzero(legs_any.any(axis=1))[0].min())
            B = int(c.get("waist_band", 50))
            rk = legs_any & alpha & ~front
            band = np.zeros_like(alpha); band[max(0, seam - B):seam + B] = True
            rc = inpaint(rk, band & ~rk)
            ys_, xs_ = np.nonzero(hole_t & band)
            if len(ys_):
                w = np.clip((ys_ - (seam - B)) / float(B), 0, 1)[:, None] * 0.85
                trgb = trgb.copy()
                trgb[ys_, xs_] = (trgb[ys_, xs_] * (1 - w) + rc[ys_, xs_] * w).astype(np.uint8)
            self._waist = (seam, B, trgb.copy())
        tmask = torso | hole_t
        self.parts = {}
        self._add_part("torso", trgb, tmask, c.get("torso_z", 3), rgba)
        if "make_sword" in c:
            self._make_sword(c["make_sword"], W0, H)
        for ms in c.get("make_weapons", []):
            self._make_sword(ms, W0, H)

        _kr = int(c.get("hole_close", 0.09 * (self.ground - J["head_top"][1] if "head_top" in J else 1500))) | 1
        round_k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (_kr, _kr))
        _kb = int(c.get("robe_hole_close", _kr)) | 1
        robe_k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (_kb, _kb))
        robe_rgb, robe_m = None, np.zeros_like(alpha)
        robe_soft = None     # where the robe was filled behind a weapon (drawn see-through, like smoke)
        for n in order:
            bone = parts[n]["bone"]
            m = owner[n]
            prgb = rgba[:, :, :3]
            if bone.startswith("leg") and self.robe:
                sw_m = dil(owner.get("sword", np.zeros_like(alpha)), 16)
                ge = dil(glow_erase, 3)
                m = m & ~sw_m & ~ge
                hole = polys[n] & (alpha | sw_m | ge) & ~m & ~drop
                if c.get("hole_in_outline"):   # only fill inside the cloth's own outline (no slab where a blade stuck out)
                    hull = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((int(c['hole_in_outline']) if c['hole_in_outline'] is not True else 61,) * 2, np.uint8)) > 0
                    hole &= hull
                elif c.get("hole_in_outline") is None:
                    # a robe is one piece of cloth: under the weapon it is filled up to the
                    # cloth's convex outline (the blade may cross the whole robe)
                    mm = main_pieces(m)
                    if c.get("waist_blend"):    # the robe is as wide as the torso where they meet
                        seam_ = int(np.nonzero(legs_any.any(axis=1))[0].min())
                        tb = np.zeros_like(alpha); tb[max(0, seam_ - 40):seam_] = True
                        mm = mm | (tmask & tb)
                    elif c.get("torso_clip"):     # the robe hangs from the torso: its outline starts there
                        mm = mm | (poly_mask(c["torso_clip"]) & alpha & ~sw_m & ~ge & dil(m, 120))
                    pts = cv2.findNonZero(mm.astype(np.uint8))
                    hullm = np.zeros(m.shape, np.uint8)
                    if pts is not None:
                        cv2.fillPoly(hullm, [cv2.convexHull(pts)], 1)
                    hole &= (hullm > 0) | (cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, robe_k) > 0)

                if body_span is not None:
                    hole = polys[n] & body_span & ~m & ~drop
                if c.get("hole_rowspan"):      # fill only between the cloth's left and right edge on each row
                    mm = m.astype(bool)
                    hole &= np.maximum.accumulate(mm, axis=1) & np.maximum.accumulate(mm[:, ::-1], axis=1)[:, ::-1]
                prgb = inpaint(m, hole)
                if c.get("auto_texture", True):
                    prgb = quilt(prgb, m, hole)
                if c.get("fill_soften"):
                    prgb = soften(prgb, hole, int(c["fill_soften"]))
                if self._waist is not None and hole.any():
                    # the robe's own fill near the waist meets the torso's fill colours
                    seam, B, tr_ = self._waist
                    ys_, xs_ = np.nonzero(hole & (np.arange(H)[:, None] >= seam) & (np.arange(H)[:, None] < seam + B))
                    if len(ys_):
                        ref = tr_[max(0, seam - 2), xs_].astype(np.float32)
                        w = (1 - np.clip((ys_ - seam) / float(B), 0, 1))[:, None] * 0.6
                        prgb = prgb.copy()
                        prgb[ys_, xs_] = (prgb[ys_, xs_] * (1 - w) + ref * w).astype(np.uint8)
                if c.get("robe_hole_dark") and hole.any():   # fire/glow beside a weapon must not tint the fill behind it
                    g = prgb[hole].astype(np.float32); lum = g.mean(axis=1, keepdims=True)
                    prgb[hole] = np.clip((g * 0.35 + lum * 0.65) * float(c["robe_hole_dark"]), 0, 255).astype(np.uint8)
                if c.get("robe_hole_alpha") is not None:
                    robe_soft = hole if robe_soft is None else (robe_soft | hole)
                m = main_pieces(m | hole)
                if robe_rgb is None:
                    robe_rgb = prgb.copy()
                robe_rgb[m] = prgb[m]
                robe_m |= m
            elif bone.startswith("leg"):
                # fill where the sword covered the leg, then extend the shin into a boot
                sw_m = dil(owner.get("sword", np.zeros_like(alpha)), 16)
                ge = dil(glow_erase, 3)
                m = m & ~sw_m & ~ge
                hole = polys[n] & (alpha | sw_m | ge) & ~m & ~drop
                if c.get("hole_in_outline"):
                    hull = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((int(c['hole_in_outline']) if c['hole_in_outline'] is not True else 61,) * 2, np.uint8)) > 0
                    hole &= hull
                elif c.get("hole_in_outline") is None:
                    hole &= cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, round_k) > 0
                prgb = inpaint(m, hole)
                m = main_pieces(m | hole)
                prgb, m = self._extend_leg(prgb, m, n)
                self._split_leg(n, prgb, m, parts[n]["z"], rgba)
            else:
                self._bone_of[n] = bone
                if bone[:5] in ("upper", "fore_"):
                    sd = bone[-1]
                    limb = owner.get("upper_" + sd, np.zeros_like(alpha)) | owner.get("fore_" + sd, np.zeros_like(alpha))
                    jn = ("shoulder_" if bone.startswith("upper") else "elbow_") + sd
                    if jn in J and limb.any():
                        prgb, m = self._cap(prgb, m, limb, J[jn], 0.9 if bone.startswith("upper") else 1.0)
                self._add_part(n, prgb, m, parts[n]["z"], rgba)
        if robe_rgb is not None:
            ra = rgba
            if robe_soft is not None and robe_soft.any():
                f = float(c["robe_hole_alpha"])
                soft = cv2.GaussianBlur(robe_soft.astype(np.float32), (0, 0), 9)
                ra = rgba.copy()
                base = np.where(robe_soft, 255.0, ra[:, :, 3].astype(np.float32))
                ra[:, :, 3] = np.clip(base * (1 - soft * (1 - f)), 0, 255).astype(np.uint8)
                robe_m = robe_m & (ra[:, :, 3] > 6)
            self._finish_robe(ra, robe_rgb, robe_m, c.get("robe_z", 2), ra is rgba)
        if c.get("back_arm") and "upper_f" in self.parts and "shoulder_b" not in J:
            self._make_back_arm(c["back_arm"])
        if c.get("back_leg") and "thigh_f" in self.parts and "thigh_b" not in self.parts:
            self._make_back_leg(c["back_leg"])
        elif c.get("far_leg") == "mirror" and all(k in self.parts for k in ("thigh_f", "shin_f")):
            # front-facing art whose far leg is mostly hidden (behind a shield): the far leg is a
            # mirror image of the near one, so it is whole when the cover moves away
            xm = (J["hip_f"][0] + J["hip_b"][0]) / 2.0
            shade = float(c.get("far_leg_shade", 0.85))
            zb = min(self.parts[k]["z"] for k in ("thigh_b", "shin_b") if k in self.parts) if any(k in self.parts for k in ("thigh_b", "shin_b")) else 1
            for a_, b_ in (("thigh_f", "thigh_b"), ("shin_f", "shin_b")):
                src = self.parts[a_]
                px = np.array(src["img"].transpose(Image.FLIP_LEFT_RIGHT)).astype(np.float32)
                px[:, :, :3] *= shade
                im = Image.fromarray(np.clip(px, 0, 255).astype(np.uint8), "RGBA")
                offx = 2 * xm * self.ws - (src["off"][0] + im.width)
                self.parts[b_] = dict(img=im, off=(offx, src["off"][1]), z=zb + (0.5 if b_.startswith("shin") else 0), bone=b_)
                self._bone_of[b_] = b_
            for jn in ("hip", "knee", "foot"):
                J[jn + "_b"] = (2 * xm - J[jn + "_f"][0], J[jn + "_f"][1])
        elif (c.get("far_leg_swap", True) and not self.robe and all(k in self.parts for k in ("thigh_f", "shin_f"))
              and any(k in self.parts for k in ("thigh_b", "shin_b"))):
            # (a far leg whose thigh is hidden in the art has no thigh part at all)
            area = lambda n: float((np.array(self.parts[n]["img"].getchannel("A")) > 128).sum()) if n in self.parts else 0.0
            ratio = (area("thigh_b") + area("shin_b")) / max(1.0, area("thigh_f") + area("shin_f"))
            if ratio < c.get("back_leg_ratio", 0.55):
                # the far leg is mostly hidden in the art: standing shows the painting as it
                # is; once the legs move apart, a darker copy of the near leg is the far leg
                # (instead of a thin strip). The copy has its own joints (side "c").
                dx = J["hip_b"][0] - J["hip_f"][0]
                zb = min(self.parts[k]["z"] for k in ("thigh_b", "shin_b") if k in self.parts)
                self._make_back_leg({"shift": [dx, 0], "shade": 0.72, "z": zb}, sd="c")
                self.far_swap = True

    def _make_back_arm(self, cfg):
        """Art that shows one arm (the near one): copy it as the far arm, a little darker and
        behind the torso, so both fists work. It peeks out past the chest when it punches or guards."""
        J = self.J
        dx, dy = cfg.get("shift", [60, 8]); shade = cfg.get("shade", 0.7); z = cfg.get("z", 2.5)
        for a, b in (("upper_f", "upper_b"), ("fore_f", "fore_b")):
            if a not in self.parts:
                continue
            src = self.parts[a]
            im = src["img"].copy()
            px = np.array(im).astype(np.float32)
            px[:, :, :3] *= shade
            im = Image.fromarray(np.clip(px, 0, 255).astype(np.uint8), "RGBA")
            self.parts[b] = dict(img=im, off=(src["off"][0] + dx * self.ws, src["off"][1] + dy * self.ws), z=z + (0.1 if b == "fore_b" else 0), bone=b)
            self._bone_of[b] = b
        for jn in ("shoulder", "elbow", "wrist"):
            if jn + "_f" in J:
                J[jn + "_b"] = (J[jn + "_f"][0] + dx, J[jn + "_f"][1] + dy)

    def _make_back_leg(self, cfg, sd="b"):
        """Profile art where the far leg is hidden behind the near one: copy the near leg
        (thigh and shin) as the far leg, a little darker and offset, behind it."""
        J = self.J
        dx, dy = cfg.get("shift", [-30, 0]); shade = cfg.get("shade", 0.72); z = cfg.get("z", 1)
        for a, b in (("thigh_f", "thigh_" + sd), ("shin_f", "shin_" + sd)):
            if a not in self.parts:
                continue
            src = self.parts[a]
            px = np.array(src["img"].copy()).astype(np.float32)
            px[:, :, :3] *= shade
            im = Image.fromarray(np.clip(px, 0, 255).astype(np.uint8), "RGBA")
            self.parts[b] = dict(img=im, off=(src["off"][0] + dx * self.ws, src["off"][1] + dy * self.ws),
                                 z=z + (0.5 if b.startswith("shin") else 0), bone=b)
            self._bone_of[b] = b
        for jn in ("hip", "knee", "foot"):
            if jn + "_f" in J:
                J[jn + "_" + sd] = (J[jn + "_f"][0] + dx, J[jn + "_f"][1] + dy)

    def _finish_robe(self, rgba, rgb, m, z, opaque_fill=True):
        self._bone_of["robe"] = "robe"
        self._add_part("robe", rgb, m, z, rgba, opaque_fill)

    def _make_sword(self, ms, W0, H):
        """Paint a sword (for art that has none): blade from the guard along
        `angle`, gold guard and grip, optional glow. Adds guard/tip joints."""
        from PIL import ImageFilter
        J = self.J
        g = tuple(ms["grip"]); ang = math.radians(ms["angle"])
        u = (math.cos(ang), -math.sin(ang)); n = (-u[1], u[0])
        L, w = ms["length"], ms["width"]
        P = lambda a, b: (g[0] + u[0] * a + n[0] * b, g[1] + u[1] * a + n[1] * b)
        pad = int(w * 3)
        layer = Image.new("RGBA", (W0 + 2 * pad, H + 2 * pad), (0, 0, 0, 0))
        off = lambda q: (q[0] + pad, q[1] + pad)
        if ms.get("glow"):
            gl = Image.new("RGBA", layer.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(gl)
            gd.line([off(P(20, 0)), off(P(L, 0))], fill=tuple(ms["glow"]), width=int(w * 2.6))
            layer.alpha_composite(gl.filter(ImageFilter.GaussianBlur(w * 0.9)))
        if ms.get("arcs"):
            import random
            rnd = random.Random(ms.get("seed", 7))
            al = Image.new("RGBA", layer.size, (0, 0, 0, 0)); ad = ImageDraw.Draw(al)
            for _ in range(ms["arcs"]):
                pts = []; t = rnd.uniform(0.0, 0.3)
                while t < 1.05:
                    amp = ms.get("arc_amp", 1.6); pts.append(off(P(22 + (L - 22) * t, rnd.uniform(-amp, amp) * w)))
                    t += rnd.uniform(0.06, 0.14)
                ad.line(pts, fill=tuple(ms.get("arc_color", (180, 240, 255, 255))), width=max(2, int(w * 0.12)))
            layer.alpha_composite(al.filter(ImageFilter.GaussianBlur(w * 0.25)))
            layer.alpha_composite(al)
        d = ImageDraw.Draw(layer)
        if ms.get("head"):
            # spear: shaft, then a leaf-shaped head over the last `head` px
            hd = ms["head"]
            d.line([off(P(0, 0)), off(P(L - hd * 0.9, 0))], fill=tuple(ms["grip_color"]), width=int(w * 0.32))
            head = [P(L - hd, -w * 0.18), P(L - hd * 0.55, -w * 0.62), P(L, 0), P(L - hd * 0.55, w * 0.62), P(L - hd, w * 0.18)]
            d.polygon([off(q) for q in head], fill=tuple(ms["blade"]))
            d.line([off(P(L - hd, 0)), off(P(L * 0.995, 0))], fill=tuple(ms.get("edge", (255, 255, 255, 255))), width=max(2, int(w * 0.1)))
            arr = np.array(layer)[pad:pad + H, pad:pad + W0]
            m = arr[:, :, 3] > 8
            bone = ms.get("bone", "sword"); name = ms.get("name", bone)
            self._bone_of[name] = bone
            self._add_part(name, arr[:, :, :3], m, ms.get("z", 4.5), arr, opaque_fill=False)
            return
        blade = [P(22, -w / 2), P(L * 0.86, -w * 0.42), P(L, 0), P(L * 0.86, w * 0.42), P(22, w / 2)]
        d.polygon([off(q) for q in blade], fill=tuple(ms["blade"]))
        d.line([off(P(24, 0)), off(P(L * 0.95, 0))], fill=tuple(ms.get("edge", (255, 255, 255, 255))), width=max(2, int(w * 0.18)))
        # fuller shading on one half of the blade
        half = [P(22, 0), P(L * 0.86, 0), P(L * 0.86, w * 0.42), P(22, w / 2)]
        d.polygon([off(q) for q in half], fill=tuple(ms.get("shade", ms["blade"])))
        d.line([off(P(18, -w * 1.6)), off(P(18, w * 1.6))], fill=tuple(ms["guard"]), width=int(w * 0.5))
        for sgn in (-1, 1):
            q = P(18, sgn * w * 1.6); r = w * 0.32
            d.ellipse([off((q[0] - r, q[1] - r))[0], off((q[0] - r, q[1] - r))[1], off((q[0] + r, q[1] + r))[0], off((q[0] + r, q[1] + r))[1]], fill=tuple(ms["guard"]))
        d.line([off(P(-40, 0)), off(P(14, 0))], fill=tuple(ms["grip_color"]), width=int(w * 0.55))
        q = P(-44, 0); r = w * 0.38
        d.ellipse([q[0] - r + pad, q[1] - r + pad, q[0] + r + pad, q[1] + r + pad], fill=tuple(ms["guard"]))
        arr = np.array(layer)[pad:pad + H, pad:pad + W0]
        m = arr[:, :, 3] > 8
        bone = ms.get("bone", "sword")
        name = ms.get("name", bone)
        self._bone_of[name] = bone
        self._add_part(name, arr[:, :, :3], m, ms.get("z", 4.5), arr, opaque_fill=False)
        if not ms.get("set_joints", True):
            pass
        elif bone == "sword":
            J["guard"] = P(18, 0); J["tip"] = P(L, 0); J["grip_f"] = g
        else:
            J["guard_b"] = P(18, 0); J["tip_b"] = P(L, 0); J["grip_wb"] = g

    def _extend_leg(self, rgb, m, n):
        """The image ends mid-shin: stretch the last rows of the leg down to the
        foot and add a boot toe, so the leg reaches the ground."""
        J = self.J; side = n[-1]
        foot = J["foot_" + side]
        rows = np.where(m.any(axis=1))[0]
        if not len(rows):
            return rgb, m
        bottom = rows.max()
        if bottom >= foot[1] - 10:
            return rgb, m
        band = 90
        top = bottom - band
        cols = np.where(m[top:bottom + 1].any(axis=0))[0]
        x0, x1 = cols.min(), cols.max()
        strip_rgb = rgb[top:bottom + 1, x0:x1 + 1]
        strip_m = m[top:bottom + 1, x0:x1 + 1].astype(np.uint8) * 255
        newh = int(foot[1] - top)
        si = Image.fromarray(strip_rgb).resize((x1 - x0 + 1, newh), Image.BICUBIC)
        sm = Image.fromarray(strip_m).resize((x1 - x0 + 1, newh), Image.BILINEAR)
        # taper toward the ankle
        smn = np.array(sm).astype(np.float32)
        for yy in range(newh):
            t = yy / max(1, newh - 1)
            w = (x1 - x0 + 1)
            cut = int(w * 0.18 * t)
            smn[yy, :cut] = 0; smn[yy, w - cut:] = 0
        rgb = rgb.copy(); m = m.copy()
        region = (smn > 100)
        rgb[top:top + newh, x0:x1 + 1][region] = np.array(si)[region]
        m[top:top + newh, x0:x1 + 1] |= region
        # boot: shin colour darkened, toe pointing forward (+x): rounded toe cap, instep,
        # a lighter sole edge and a soft highlight, so it reads as a boot and not a black block
        col = np.array(si)[int(newh * 0.6):, :][region[int(newh * 0.6):, :]]
        base = (col.mean(axis=0) * 0.95 + np.array([8, 10, 18])).astype(np.float32) if len(col) else np.array([40, 30, 26], np.float32)
        fx, fy = foot
        u = self.S                                   # source px per game unit
        P = lambda a_, b_: (fx + a_ * u, fy - b_ * u)
        prof = [P(-5.2, 0.3), P(11.5, 0.3), P(14.2, 1.3), P(14.6, 2.7), P(12.6, 4.0), P(8.2, 5.3), P(3.4, 6.6), P(3.0, 9.0), P(-4.2, 9.0), P(-5.6, 5.0)]
        SS = 3
        Hh, Ww = rgb.shape[:2]
        mask = Image.new("L", (Ww * SS, Hh * SS), 0)
        ImageDraw.Draw(mask).polygon([(x_ * SS, y_ * SS) for x_, y_ in prof], fill=255)
        mask = mask.resize((Ww, Hh), Image.LANCZOS)
        bm = np.array(mask) > 90
        yy = np.arange(Hh, dtype=np.float32)[:, None]
        t = np.clip((yy - (fy - 9.0 * u)) / (9.0 * u), 0, 1)                    # 0 at the ankle, 1 at the sole
        lum = (1.18 - 0.55 * t)[:, :, None]
        bootrgb = np.clip(base[None, None, :] * lum, 0, 255)
        sole = (yy > fy - 1.5 * u)[:, :, None]
        bootrgb = np.where(sole, bootrgb * 0.55, bootrgb)
        hl = np.zeros((Hh, Ww), np.float32)                                      # highlight along the toe cap
        xs_ = np.arange(Ww, dtype=np.float32)[None, :]
        hl = np.exp(-(((yy - (fy - 3.6 * u)) / (0.7 * u)) ** 2)) * np.clip((xs_ - (fx + 1 * u)) / (6 * u), 0, 1) * np.clip((fx + 13 * u - xs_) / (3 * u), 0, 1)
        bootrgb = np.clip(bootrgb + hl[:, :, None] * 46, 0, 255)
        rgb = rgb.copy(); m = m.copy()
        rgb[bm] = bootrgb.astype(np.uint8)[bm]
        m |= bm
        return rgb, m

    def _hulls(self):
        """Outline points (source px) of the torso and wings parts, for floor contact."""
        if getattr(self, "_hull", None) is None:
            import cv2
            self._hull = {}
            for bone in ("torso", "wings"):
                acc = []
                for part in self.parts.values():
                    if part["bone"] != bone:
                        continue
                    a = (np.array(part["img"].getchannel("A")) > 128).astype(np.uint8)
                    cs, _ = cv2.findContours(a, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                    if cs:
                        pts = np.concatenate([c_.reshape(-1, 2) for c_ in cs]).astype(np.float64)
                        acc.append((pts + np.array(part["off"])) / self.ws)
                if acc:
                    pts = np.concatenate(acc)
                    if len(pts) > 600:
                        pts = pts[np.linspace(0, len(pts) - 1, 600).astype(int)]
                    self._hull[bone] = pts
        return self._hull

    def _drop_strays(self, m, name="", near=90, far=260, mid=0.03, tiny=0.002):
        """Loose bits (cape tatters, shadows, background crumbs) that would float free when the
        part moves: keep a piece only if it is big, or close to the part's main piece. The
        torso also loses loose bits below the hips (they belong to the legs' area and would
        hang in the air once the legs move)."""
        import cv2
        big = self.cfg.get("stray_big", 0.15)
        nlab, lab, st, cen = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8)
        if nlab <= 2:
            return m
        areas = st[1:, cv2.CC_STAT_AREA]; i0 = 1 + int(np.argmax(areas)); amax = areas.max()
        dist = cv2.distanceTransform((lab != i0).astype(np.uint8), cv2.DIST_L2, 5)
        keep = np.zeros(nlab, bool); keep[i0] = True
        for i in range(1, nlab):
            if i == i0:
                continue
            a_ = areas[i - 1]
            x, y, w, h = st[i, :4]
            d = float(dist[y:y + h, x:x + w][lab[y:y + h, x:x + w] == i].min())
            if name == "torso" and cen[i][1] > self.J["hip"][1] + 0.05 * (self.ground - self.J["hip"][1]) and a_ < big * amax:
                continue
            if a_ >= big * amax or (a_ >= mid * amax and d <= far) or (a_ >= tiny * amax and d <= near):
                keep[i] = True
        return keep[lab] & m

    def _cap(self, rgb, m, limb, P, scale=1.0):
        """Round joint cap: add a disc around joint P to the part (the distal bone),
        coloured from the limb, so bending never opens a notch or a gap."""
        import cv2
        if not self.caps or not limb.any():
            return rgb, m
        x, y = int(round(P[0])), int(round(P[1]))
        H, W = limb.shape
        if not (0 <= x < W and 0 <= y < H):
            return rgb, m
        dt = cv2.distanceTransform(limb.astype(np.uint8), cv2.DIST_L2, 5)
        w = 40
        win = dt[max(0, y - w):y + w, max(0, x - w):x + w]
        r = float(win.max()) if win.size else 0.0
        if r < 8:
            return rgb, m
        r = min(r * scale, 140)
        disc = np.zeros_like(limb)
        cv2.circle(disc.view(np.uint8), (x, y), int(r), 1, -1)
        disc = disc.astype(bool)
        add = disc & ~m
        if not add.any():
            return rgb, m
        need = add & ~limb                       # outside the limb: fill from the limb's colours
        rgb = rgb.copy()
        if need.any():
            y0, y1 = max(0, y - int(r) - 30), min(H, y + int(r) + 30)
            x0, x1 = max(0, x - int(r) - 30), min(W, x + int(r) + 30)
            sub = np.ascontiguousarray(rgb[y0:y1, x0:x1])
            hole = (~limb[y0:y1, x0:x1]).astype(np.uint8) * 255
            fill = cv2.inpaint(cv2.cvtColor(sub, cv2.COLOR_RGB2BGR), hole, 9, cv2.INPAINT_TELEA)
            fill = cv2.cvtColor(fill, cv2.COLOR_BGR2RGB)
            nn = need[y0:y1, x0:x1]
            sub[nn] = fill[nn]; rgb[y0:y1, x0:x1] = sub
        return rgb, m | add

    def _split_leg(self, n, rgb, m, z, rgba):
        J = self.J; side = n[-1]
        hip, knee, foot = J["hip_" + side], J["knee_" + side], J["foot_" + side]
        u1 = np.array(_sub(knee, hip)); u1 = u1 / np.linalg.norm(u1)
        u2 = np.array(_sub(foot, knee)); u2 = u2 / np.linalg.norm(u2)
        bis = u1 + u2; bis = bis / np.linalg.norm(bis)
        yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
        side_val = (xx - knee[0]) * bis[0] + (yy - knee[1]) * bis[1]
        thigh = m & (side_val < 18)       # small overlap at the knee
        shin = m & (side_val > -26)
        import cv2
        def big(mm, frac=0.12):
            # drop loose bits (skirt tatters, stray pixels) that would float free when the leg moves
            nlab, lab, st, _ = cv2.connectedComponentsWithStats(mm.astype(np.uint8), 8)
            if nlab <= 2:
                return mm
            areas = st[1:, cv2.CC_STAT_AREA]
            keep = np.zeros(nlab, bool); keep[1:] = areas >= areas.max() * frac
            return keep[lab]
        thigh, shin = big(thigh), big(shin)
        trgb, thigh = self._cap(rgb, thigh, m, hip, 0.95)
        srgb, shin = self._cap(rgb, shin, m, knee, 1.0)
        self._add_part("thigh_" + side, trgb, thigh, z, rgba)
        self._add_part("shin_" + side, srgb, shin, z + 0.5, rgba)

    def _add_part(self, name, rgb, m, z, rgba, opaque_fill=True):
        m = self._drop_strays(m, name)
        if self.cfg.get("skirt", 3):
            # a thin skirt of the neighbouring painted pixels: where two parts meet, their
            # soft edges overlap instead of leaving a faint see-through seam line
            import cv2
            k = int(self.cfg.get("skirt", 3))
            sk = (cv2.dilate(m.astype(np.uint8), np.ones((2 * k + 1, 2 * k + 1), np.uint8)) > 0) & (rgba[:, :, 3] > 24) & ~m
            if sk.any():
                rgb = rgb.copy(); rgb[sk] = rgba[:, :, :3][sk]
                m = m | sk
        ys, xs = np.where(m)
        if not len(xs):
            return
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        a = np.where(m, np.maximum(rgba[:, :, 3], 255 * (rgba[:, :, 3] > 0) if False else rgba[:, :, 3]), 0)
        if opaque_fill:
            a = np.where(m & (rgba[:, :, 3] < 24), 255, a)    # filled (inpainted / boot) areas are opaque
        img = np.dstack([rgb[y0:y1, x0:x1], a[y0:y1, x0:x1]]).astype(np.uint8)
        pim = Image.fromarray(img, "RGBA")
        sw, sh = max(1, int((x1 - x0) * self.ws)), max(1, int((y1 - y0) * self.ws))
        pim = pim.resize((sw, sh), Image.LANCZOS)
        self.parts[name] = dict(img=pim, off=(x0 * self.ws, y0 * self.ws), z=z, bone=self._bone_of.get(name, name))

    # ── posing ───────────────────────────────────────────────────────────
    def _swordmap(self, b, tab=None):
        tab = tab or self.cfg["sword_map"]
        if b <= tab[0][0]:
            return tab[0][1]
        for (x0, y0), (x1, y1) in zip(tab, tab[1:]):
            if b <= x1:
                return y0 + (y1 - y0) * (b - x0) / (x1 - x0)
        return tab[-1][1]

    def solve(self, p, stand):
        """Place every part for skeleton pose p. Returns {part: (M, As, At)} and the target joints."""
        J = self.J; S = self.S
        D = lambda du, dv: (du * S, -dv * S)
        pang = lambda a, b: math.degrees(math.atan2(p[b][1] - p[a][1], p[b][0] - p[a][0]))
        sang = lambda a, b: math.degrees(math.atan2(stand[b][1] - stand[a][1], stand[b][0] - stand[a][0]))
        T = {}
        # torso
        th = pang("hip", "neck") - sang("hip", "neck")
        hipt = _add(J["hip"], D(p["hip"][0] - stand["hip"][0], p["hip"][1] - stand["hip"][1]))
        Mt = _rot_map(th)
        tor = lambda s: _add(tuple(Mt @ np.array(_sub(s, J["hip"]))), hipt)
        X = {"torso": (Mt, J["hip"], hipt)}
        for k in ("neck", "head_top", "shoulder_f", "shoulder_b", "hip_f", "hip_b", "wing_root"):
            if k in J:
                T[k] = tor(J[k])
        if "wing_root" in J:
            # wings follow the torso and spread when airborne
            spread = max(-0.4, min(1.0, (p["hip"][1] - stand["hip"][1]) / 16.0))
            # follow-through: wings and capes trail behind the body's motion
            # (forward or falling: swept back; knocked backwards: swung forward)
            mx, my = getattr(self, "_motion", (0.0, 0.0))
            lag = max(-28.0, min(22.0, -mx * 14.0 - max(0.0, -my) * 12.0 + max(0.0, my) * 4.0)) * self.cfg.get("wing_lag", 1.0)
            aw = th - spread * self.cfg.get("wing_flap", 14) + lag
            hull = self._hulls()
            if p["hip"][1] < 22 and "wings" in hull and "torso" in hull:
                # on (or near) the floor: the wings / cape lie flat, never below the body
                low_y = lambda H, M, As, At: float(((H - np.array(As)) @ M.T + np.array(At))[:, 1].max())
                lim = low_y(hull["torso"], Mt, J["hip"], hipt) + 2 * S
                pick, best = 0, None
                for r in sorted(range(-72, 73, 3), key=abs):
                    yv = low_y(hull["wings"], _rot_map(aw + r), J["wing_root"], T["wing_root"])
                    if yv <= lim:
                        pick = r; break
                    if best is None or yv < best:
                        pick, best = r, yv
                aw += pick
            Mw = _rot_map(aw)
            X["wings"] = (Mw, J["wing_root"], T["wing_root"])
        T["hip"] = hipt
        # legs (IK, feet follow the pose's feet)
        if "hip_c" in J:
            T["hip_c"] = tor(J["hip_c"])
        for side, kk, ff in (("f", "kneer", "footr"), ("b", "kneel", "footl"), ("c", "kneel", "footl")):
            if "hip_" + side not in J or "knee_" + side not in J:
                continue
            H0, K0, F0 = J["hip_" + side], J["knee_" + side], J["foot_" + side]
            L1, L2 = _len(_sub(K0, H0)), _len(_sub(F0, K0))
            bend = _bend(H0, K0, F0)
            # plant_feet: the rest pose puts both feet on the ground line even when
            # the artwork has one foot raised (uneven terrain, camera angle)
            F0r = (F0[0], self.ground) if self.cfg.get("plant_feet") else F0
            Ft = _add(F0r, D(p[ff][0] - stand[ff][0], p[ff][1] - stand[ff][1]))
            if self.rigid:
                # rigid bones: the shin keeps its rest length (to the planted foot) in
                # every pose, so a kick never stretches or squashes the leg
                L2 = _len(_sub(F0r, K0))
                bend = _knee_forward(T["hip_" + side], Ft, L1, L2, bend)
                Kt, Ft, k = _ik(T["hip_" + side], Ft, L1, L2, bend, 1.0)
                X["thigh_" + side] = (_seg_map(H0, K0, T["hip_" + side], Kt, stretch=False), H0, T["hip_" + side])
                X["shin_" + side] = (_seg_map(K0, F0, Kt, Ft, stretch=F0r != F0), K0, Kt)
            else:
                Kt, Ft, k = _ik(T["hip_" + side], Ft, L1, L2, bend, self.cfg.get("leg_stretch", 1.05))
                X["thigh_" + side] = (_seg_map(H0, K0, T["hip_" + side], Kt), H0, T["hip_" + side])
                X["shin_" + side] = (_seg_map(K0, F0, Kt, Ft), K0, Kt)
            T["knee_" + side], T["foot_" + side] = Kt, Ft
        if self.robe:
            X["robe"] = (Mt, J["hip"], hipt)
            def fd(ff):
                dx, dy = p[ff][0] - stand[ff][0], p[ff][1] - stand[ff][1]
                mx, my = getattr(self, "_motion", (0.0, 0.0))
                dx -= mx * 9.0                      # the hem trails behind the motion
                dy += max(0.0, -my) * 6.0           # and lifts when falling
                return (max(-24, min(34, dx)) * 0.85, max(0, min(40, dy)) * 0.55)    # units: forward, lift
            self._rd = (fd("footr"), fd("footl"))
        vh = (p["handr"][0] - p["shr"][0] - (stand["handr"][0] - stand["shr"][0]),
              p["handr"][1] - p["shr"][1] - (stand["handr"][1] - stand["shr"][1]))
        if "guard" not in J:
            # empty front hand (a fist): the wrist follows the pose's hand
            T["wrist_f"] = _add(tor(J["wrist_f"]), D(*vh))
            return self._solve_rest(p, stand, X, T, tor, th, pang, D)
        # sword in the front hand
        b = pang("shr", "handr")
        phi0 = _ang(_sub(J["tip"], J["guard"]))
        dphi = self._swordmap(b) - self._swordmap(math.degrees(math.atan2(stand["handr"][1] - stand["shr"][1], stand["handr"][0] - stand["shr"][0])))
        vh = (p["handr"][0] - p["shr"][0] - (stand["handr"][0] - stand["shr"][0]),
              p["handr"][1] - p["shr"][1] - (stand["handr"][1] - stand["shr"][1]))
        gt = _add(tor(J["grip_f"]), D(*vh))
        Ms = _rot_map(dphi)
        sw = lambda s, g: _add(tuple(Ms @ np.array(_sub(s, J["grip_f"]))), g)
        # keep the front wrist within (stretched) reach of the shoulder
        Lf1 = _len(_sub(J["elbow_f"], J["shoulder_f"])); Lf2 = _len(_sub(J["wrist_f"], J["elbow_f"]))
        wf = sw(J["wrist_f"], gt); reach = (Lf1 + Lf2) * (0.99999 if self.rigid else self.cfg.get("arm_stretch", 1.12))
        dv = _sub(wf, T["shoulder_f"]); dl = _len(dv)
        if dl > reach:
            gt = _sub(gt, _mul(dv, (dl - reach) / dl))
        X["sword"] = (Ms, J["grip_f"], gt)
        dual = "grip_wb" in J
        for k in ("wrist_f", "wrist_b", "grip_b", "guard", "tip"):
            if k in J and not (dual and k == "wrist_b"):
                T[k] = sw(J[k], gt)
        T["grip_f"] = gt
        return self._solve_rest(p, stand, X, T, tor, th, pang, D)

    def _solve_rest(self, p, stand, X, T, tor, th, pang, D):
        J = self.J
        dual = "grip_wb" in J
        if dual:
            # second weapon / shield in the back hand
            b2 = pang("shl", "handl")
            phi2 = _ang(_sub(J["tip_b"], J["guard_b"]))
            mp = self.cfg.get("weapon_b_map")
            if mp:
                dphi2 = self._swordmap(b2, mp) - self._swordmap(math.degrees(math.atan2(stand["handl"][1] - stand["shl"][1], stand["handl"][0] - stand["shl"][0])), mp)
            else:
                dphi2 = th * self.cfg.get("weapon_b_follow", 1.0)   # e.g. a shield stays upright with the body
            vh2 = (p["handl"][0] - p["shl"][0] - (stand["handl"][0] - stand["shl"][0]),
                   p["handl"][1] - p["shl"][1] - (stand["handl"][1] - stand["shl"][1]))
            g2 = _add(tor(J["grip_wb"]), D(*_mul(vh2, self.cfg.get("weapon_b_move", 1.0))))
            M2 = _rot_map(dphi2)
            sw2 = lambda s_: _add(tuple(M2 @ np.array(_sub(s_, J["grip_wb"]))), g2)
            Lb1 = _len(_sub(J["elbow_b"], J["shoulder_b"])); Lb2 = _len(_sub(J["wrist_b"], J["elbow_b"]))
            wb = sw2(J["wrist_b"]); reach = (Lb1 + Lb2) * (0.99999 if self.rigid else self.cfg.get("arm_stretch", 1.12))
            dv = _sub(wb, T["shoulder_b"]); dl = _len(dv)
            if dl > reach:
                g2 = _sub(g2, _mul(dv, (dl - reach) / dl))
            X["weapon_b"] = (M2, J["grip_wb"], g2)
            for k in ("wrist_b", "guard_b", "tip_b"):
                T[k] = sw2(J[k])
        if "shoulder_b" in J and "wrist_b" not in T:
            # empty back hand
            vb = (p["handl"][0] - p["shl"][0] - (stand["handl"][0] - stand["shl"][0]),
                  p["handl"][1] - p["shl"][1] - (stand["handl"][1] - stand["shl"][1]))
            T["wrist_b"] = _add(tor(J["wrist_b"]), D(*vb))
        # arms (IK to the wrists on the hilt)
        for side in ("f", "b"):
            if "shoulder_" + side not in J:
                continue
            Sh0, E0, W0 = J["shoulder_" + side], J["elbow_" + side], J["wrist_" + side]
            L1, L2 = _len(_sub(E0, Sh0)), _len(_sub(W0, E0))
            bend = _bend(Sh0, E0, W0)
            ms = 1.0 if self.rigid else (self.cfg.get("arm_stretch", 1.3) if side == "f" else 1.3)
            Et, Wt, k = _ik(T["shoulder_" + side], T["wrist_" + side], L1, L2, bend, ms)
            X["upper_" + side] = (_seg_map(Sh0, E0, T["shoulder_" + side], Et, stretch=not self.rigid), Sh0, T["shoulder_" + side])
            X["fore_" + side] = (_seg_map(E0, W0, Et, Wt, stretch=not self.rigid), E0, Et)
            T["elbow_" + side] = Et
        return X, T

    def _robe_warp(self, part):
        """Swing the robe like cloth: the hem follows the feet's target (forward / lifted),
        the cloth near the hip stays put, and the front and back halves blend smoothly."""
        import cv2
        ws, S, J = self.ws, self.S, self.J
        (fx, fl), (bx, bl) = self._rd
        img = part["img"]; ox, oy = part["off"]
        w, h = img.size
        pad = int(max(abs(fx), abs(bx), 40) * S * ws * 0.9) + 24
        arr = np.zeros((h + pad, w + 2 * pad, 4), np.uint8)
        arr[:h, pad:pad + w] = np.array(img)
        H2, W2 = arr.shape[:2]
        uu, vv = np.meshgrid(np.arange(W2, dtype=np.float32), np.arange(H2, dtype=np.float32))
        hip_v = J["hip"][1] * ws - oy
        hem_v = (self.ground) * ws - oy
        t = np.clip((vv - hip_v) / max(1.0, hem_v - hip_v), 0, 1)
        xb, xf = J["foot_b"][0] * ws - ox + pad, J["foot_f"][0] * ws - ox + pad
        sx = np.clip((uu - xb) / max(1.0, xf - xb), 0, 1)
        sx = sx * sx * (3 - 2 * sx)
        dxu = ((1 - sx) * bx + sx * fx) * S * ws * (t ** 1.6)
        dyu = ((1 - sx) * bl + sx * fl) * S * ws * (t ** 2.0)          # lift, upward
        mapx = (uu - dxu).astype(np.float32); mapy = (vv + dyu).astype(np.float32)
        out = cv2.remap(arr, mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        return dict(img=Image.fromarray(out, "RGBA"), off=(ox - pad, oy), z=part["z"], bone=part["bone"])

    def _finish(self, img):
        """Final look: crisp detail (unsharp mask on the colour only) and a thin dark
        rim, so the fighter reads clearly against any stage."""
        from PIL import ImageFilter
        if not self.cfg.get("finish", True):
            return img
        import cv2
        an = np.array(img.getchannel("A"))
        nlab, lab, st, _ = cv2.connectedComponentsWithStats((an > 24).astype(np.uint8), 8)
        if nlab > 2:                          # specks: stray pixels far from the body
            areas = st[1:, cv2.CC_STAT_AREA]
            keep = np.zeros(nlab, bool); keep[0] = True; keep[1:] = areas >= max(40, areas.max() * 0.004)
            an = np.where(keep[lab] | (an <= 24), an, 0).astype(np.uint8)
            img = img.copy(); img.putalpha(Image.fromarray(an))
        a = img.getchannel("A")
        rgb = img.convert("RGB").filter(ImageFilter.UnsharpMask(radius=1.4, percent=70, threshold=2))
        out = rgb.convert("RGBA"); out.putalpha(a)
        # rim: the silhouette grown by ~1.5 px, dark and soft, drawn under the sprite
        pad = 3
        base = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
        am = Image.new("L", base.size, 0); am.paste(a.point(lambda v: 255 if v > 90 else 0), (pad, pad))
        rim = am.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.6)).point(lambda v: int(v * 0.85))
        dark = Image.new("RGBA", base.size, tuple(self.cfg.get("rim_color", (14, 12, 20))) + (0,)); dark.putalpha(rim)
        base.alpha_composite(dark)
        base.alpha_composite(out, (pad, pad))
        return base.crop((pad - 1, pad - 1, pad + img.width + 1, pad + img.height + 1))

    # ── seamless joints ─────────────────────────────────────────────────
    # Cut-out parts meet along straight cuts; when neighbours turn differently the cut opens
    # (a gap, a step, a "chopped" look). Near such a seam both parts now move with a blend of
    # the two bones (half and half on the seam itself, fading out over a few units), so the
    # picture bends there instead of breaking. Elbows, knees and wings blend along the whole
    # seam; shoulders and hips only near the joint (elsewhere the limb lies over the body).
    BLEND_FULL = (("upper_f", "fore_f", 4.5), ("upper_b", "fore_b", 4.5), ("thigh_f", "shin_f", 4.5),
                  ("thigh_b", "shin_b", 4.5), ("thigh_c", "shin_c", 4.5), ("torso", "wings", 9.0))
    BLEND_JOINT = (("torso", "upper_f", "shoulder_f"), ("torso", "upper_b", "shoulder_b"), ("torso", "thigh_f", "hip_f"),
                   ("torso", "thigh_b", "hip_b"), ("torso", "thigh_c", "hip_c"), ("torso", "leg_f", "hip_f"), ("torso", "leg_b", "hip_b"))

    def _blend_maps(self):
        if self._bl is not None:
            return self._bl
        import cv2
        ws, S = self.ws, self.S
        P = self.parts
        bx0 = min(p_["off"][0] for p_ in P.values()); by0 = min(p_["off"][1] for p_ in P.values())
        bx1 = max(p_["off"][0] + p_["img"].width for p_ in P.values()); by1 = max(p_["off"][1] + p_["img"].height for p_ in P.values())
        Wc, Hc = int(math.ceil(bx1 - bx0)) + 2, int(math.ceil(by1 - by0)) + 2
        masks = {}
        for n, p_ in P.items():
            a = np.array(p_["img"].getchannel("A")) > 8
            x, y = int(round(p_["off"][0] - bx0)), int(round(p_["off"][1] - by0))
            m = masks.setdefault(p_["bone"], np.zeros((Hc, Wc), bool))
            h, w = a.shape
            m[y:y + h, x:x + w] |= a[:Hc - y, :Wc - x]
        dist = {b: cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5) for b, m in masks.items()}
        sm = lambda v: v * v * (3 - 2 * v)
        bl = {}
        for n, p_ in P.items():
            b = p_["bone"]
            if n == "robe":
                continue
            x, y = int(round(p_["off"][0] - bx0)), int(round(p_["off"][1] - by0))
            w, h = p_["img"].size
            crop = lambda arr: np.pad(arr[y:y + h, x:x + w], ((0, max(0, h - arr[y:y + h].shape[0])), (0, max(0, w - arr[:, x:x + w].shape[1]))), constant_values=1e9)
            lst = []
            for a_, c_, r in self.BLEND_FULL:
                q = c_ if b == a_ else (a_ if b == c_ else None)
                if q is None or q not in dist or q == b:
                    continue
                d = crop(dist[q])
                lst.append((q, 0.5 * sm(np.clip(1 - d / (r * S * ws), 0, 1))))
            for a_, c_, j in self.BLEND_JOINT:
                q = c_ if b == a_ else (a_ if b == c_ else None)
                if q is None or q not in dist or q == b or j not in self.J:
                    continue
                d = crop(dist[q])
                yy, xx = np.mgrid[0:h, 0:w]
                jx, jy = self.J[j][0] * ws - p_["off"][0], self.J[j][1] * ws - p_["off"][1]
                rad = np.clip(1 - np.hypot(xx - jx, yy - jy) / (7.0 * S * ws), 0, 1)
                lst.append((q, 0.5 * sm(np.clip(1 - d / (4.0 * S * ws), 0, 1)) * sm(rad)))
            if not lst:
                continue
            tot = sum(w_ for _, w_ in lst)
            k = np.where(tot > 0.75, 0.75 / np.maximum(tot, 1e-6), 1.0)
            lst = [(q, (w_ * k).astype(np.float32)) for q, w_ in lst if (w_ > 1e-3).any()]
            if lst:
                bl[n] = lst
        self._bl = bl
        return bl

    def _warp_blend(self, name, part, X, co, cw, ch):
        """Draw a part whose pixels follow a per-pixel blend of bones (see _blend_maps):
        the inverse map is found by a few fixed-point steps from the part's own bone."""
        import cv2
        ws = self.ws
        lst = [(q, w_) for q, w_ in self._bl[name] if q in X]
        bone = part["bone"]
        M0, As0, At0 = X[bone]; M0i = np.linalg.inv(M0)
        As0, At0 = np.array(As0, np.float64), np.array(At0, np.float64)
        off = np.array(part["off"], np.float64)
        W, H = part["img"].size
        cs = [(off + np.array(v)) / ws for v in ((0, 0), (W, 0), (0, H), (W, H))]
        pts = []
        for b in [bone] + [q for q, _ in lst]:
            M, As, At = X[b]
            pts += [(M @ (c_ - np.array(As)) + np.array(At)) * ws - np.array(co) for c_ in cs]
        pts = np.array(pts)
        rx0, ry0 = max(0, int(pts[:, 0].min()) - 6), max(0, int(pts[:, 1].min()) - 6)
        rx1, ry1 = min(cw, int(pts[:, 0].max()) + 7), min(ch, int(pts[:, 1].max()) + 7)
        if rx1 <= rx0 or ry1 <= ry0:
            return None
        yy, xx = np.mgrid[ry0:ry1, rx0:rx1].astype(np.float32)
        tx, ty = (xx + np.float32(co[0])) / np.float32(ws), (yy + np.float32(co[1])) / np.float32(ws)
        M0i32 = M0i.astype(np.float32)
        a0x, a0y, b0x, b0y = (np.float32(v) for v in (At0[0], At0[1], As0[0], As0[1]))
        sx = M0i32[0, 0] * (tx - a0x) + M0i32[0, 1] * (ty - a0y) + b0x
        sy = M0i32[1, 0] * (tx - a0x) + M0i32[1, 1] * (ty - a0y) + b0y
        wsf, ofx, ofy = np.float32(ws), np.float32(off[0]), np.float32(off[1])
        px = sx * wsf - ofx; py = sy * wsf - ofy
        # only pixels near a seam need the blend (the rest follow the part's own bone)
        key = name + ":near"
        if key not in self._pm:
            import cv2 as _cv
            tot = sum(w_ for _, w_ in self._bl[name])
            self._pm[key] = _cv.dilate((tot > 1e-3).astype(np.uint8), np.ones((41, 41), np.uint8)).astype(np.float32)
        near = cv2.remap(self._pm[key], px, py, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0) > 0
        if near.any():
            tr = [(np.array(X[q][0], np.float32), np.array(X[q][1], np.float32), np.array(X[q][2], np.float32), w_) for q, w_ in lst]
            M0f = M0.astype(np.float32); As0f = As0.astype(np.float32); At0f = At0.astype(np.float32)
            N = int(near.sum()); Wd = 1024; Hd = (N + Wd - 1) // Wd; padn = Hd * Wd - N
            shp = lambda v: np.concatenate([v, np.full(padn, v[-1] if N else 0, np.float32)]).reshape(Hd, Wd)
            txn, tyn = shp(tx[near]), shp(ty[near])
            sxn, syn = shp(sx[near]), shp(sy[near])
            for _ in range(5):
                pxn = sxn * wsf - ofx; pyn = syn * wsf - ofy
                fx = M0f[0, 0] * (sxn - As0f[0]) + M0f[0, 1] * (syn - As0f[1]) + At0f[0]
                fy = M0f[1, 0] * (sxn - As0f[0]) + M0f[1, 1] * (syn - As0f[1]) + At0f[1]
                gx, gy = fx.copy(), fy.copy()
                for M, As, At, w_ in tr:
                    wv = cv2.remap(w_, pxn, pyn, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
                    qx = M[0, 0] * (sxn - As[0]) + M[0, 1] * (syn - As[1]) + At[0]
                    qy = M[1, 0] * (sxn - As[0]) + M[1, 1] * (syn - As[1]) + At[1]
                    gx += wv * (qx - fx); gy += wv * (qy - fy)
                ex, ey = txn - gx, tyn - gy
                sxn = sxn + M0i32[0, 0] * ex + M0i32[0, 1] * ey
                syn = syn + M0i32[1, 0] * ex + M0i32[1, 1] * ey
            px[near] = (sxn * wsf - ofx).ravel()[:N]; py[near] = (syn * wsf - ofy).ravel()[:N]
        if name not in self._pm:
            a = np.array(part["img"]).astype(np.float32)
            a[:, :, :3] *= a[:, :, 3:4] / 255.0
            self._pm[name] = a
        out = cv2.remap(self._pm[name], px, py, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        al = np.clip(out[:, :, 3], 0, 255)
        rgb = np.where(al[:, :, None] > 0.5, out[:, :, :3] * 255.0 / np.maximum(al[:, :, None], 1e-3), 0)
        arr = np.dstack([np.clip(rgb, 0, 255), al]).astype(np.uint8)
        return Image.fromarray(arr, "RGBA"), (rx0, ry0)

    def _rest_relative(self, X, stand):
        """Express every bone's placement relative to the standing pose, so standing is
        exactly the painting (the generic skeleton never quite matches a painted one)."""
        if self._rest is None or self._rest[0] is not stand:
            mot = getattr(self, "_motion", (0.0, 0.0)); self._motion = (0.0, 0.0)
            Xr, _ = self.solve(stand, stand)
            self._motion = mot
            self._rest = (stand, Xr)
        Xr = self._rest[1]
        out = {}
        for b, (Mp, Asp, Atp) in X.items():
            if b not in Xr:
                out[b] = (Mp, Asp, Atp); continue
            Mr, Asr, Atr = Xr[b]
            M = Mp @ np.linalg.inv(Mr)
            At = tuple(Mp @ (np.array(Asr) - np.array(Asp)) + np.array(Atp))
            out[b] = (M, tuple(Atr), At)
        return out

    def render(self, p, stand, hit_joints=None, motion=(0.0, 0.0)):
        self._motion = motion
        X, T = self.solve(p, stand)
        X = self._rest_relative(X, stand)
        bl = self._blend_maps()
        ws = self.ws
        # working canvas in source coordinates
        xs = [v[0] for v in T.values()] + [self.axis_x]; ys = [v[1] for v in T.values()] + [self.ground]
        pad = 700
        cx0, cy0 = min(xs) - pad, min(ys) - pad
        cw, ch = int((max(xs) - cx0 + pad) * ws), int((max(ys) - cy0 + pad) * ws)
        canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        co = (cx0 * ws, cy0 * ws)
        hide = set()
        if self.far_swap:
            rel = lambda q, k: (q[k][0] - q["hip"][0], q[k][1] - q["hip"][1])
            apart = any(math.dist(rel(p, k), rel(stand, k)) > 2.5 for k in ("kneer", "footr", "kneel", "footl")) \
                or abs(p["hip"][1] - stand["hip"][1]) > 3 or abs(math.degrees(math.atan2(p["neck"][0] - p["hip"][0], p["neck"][1] - p["hip"][1]))
                                                              - math.degrees(math.atan2(stand["neck"][0] - stand["hip"][0], stand["neck"][1] - stand["hip"][1]))) > 12
            hide = {"thigh_b", "shin_b"} if apart else {"thigh_c", "shin_c"}
        for name in sorted(self.parts, key=lambda n: self.parts[n]["z"]):
            part = self.parts[name]
            bone = part["bone"]
            if bone not in X or name in hide:
                continue
            M, As, At = X[bone]
            Mi = np.linalg.inv(M)
            # canvas c -> source t = (c + co)/ws ; s = Mi (t - At) + As ; part px = s*ws - off
            A = Mi
            t0 = np.array(co) / ws - np.array(At)
            b = Mi @ t0 + np.array(As)
            # p = A (c/ws) + b ... scaled: p = ws*(A c / ws + b) - off = A c + ws*b - off
            off = np.array(part["off"])
            if name == "robe" and self._rd is not None:
                part = self._robe_warp(part)
                off = np.array(part["off"])
            if name in bl and name != "robe":
                res = self._warp_blend(name, part, X, co, cw, ch)
                if res is not None:
                    canvas.alpha_composite(res[0], dest=res[1])
                continue
            cvec = ws * b - off
            data = (A[0, 0], A[0, 1], cvec[0], A[1, 0], A[1, 1], cvec[1])
            layer = part["img"].transform((cw, ch), Image.AFFINE, data, resample=Image.BICUBIC)
            canvas.alpha_composite(layer)
        bbox = canvas.getbbox() or (0, 0, 1, 1)
        img = canvas.crop(bbox)
        f = 1.0 / self.work
        img = img.resize((max(1, int(img.width * f)), max(1, int(img.height * f))), Image.LANCZOS)
        img = self._finish(img)
        # axis (char origin on the ground) in the final sprite
        ax = ((self.axis_x * ws - co[0] - bbox[0]) * f, (self.ground * ws - co[1] - bbox[1]) * f)
        if self.cfg.get("finish", True):
            ax = (ax[0] + 1, ax[1] + 1)          # _finish grew the sprite by 1 px on each side
        low = p["hip"][1] < 0.5 * stand["hip"][1]
        lift = 0.0
        if low and p["hip"][1] < 22:
            # lying / bouncing on the floor: the lowest part of the body touches the ground
            # (joints are the body's centre line, so the back would otherwise sink into the floor)
            arr_a = np.array(img.getchannel("A"))
            rows = np.nonzero((arr_a > 128).sum(axis=1) > 3)[0]
            if len(rows):
                lift = (rows.max() - 1) - ax[1]
                ax = (ax[0], ax[1] + lift)
        if self.cfg.get("clip_below_ground") and not low:
            # long capes: nothing is drawn below the floor line (e.g. when crouching)
            cut = int(ax[1] + 2 * self.out)
            if 0 < cut < img.height:
                a_ = img.getchannel("A"); a_.paste(0, (0, cut, img.width, img.height)); img.putalpha(a_)
        k = self.out / self.S
        to_px = lambda q: ((q[0] - self.axis_x) * k, (q[1] - self.ground) * k - lift)
        u = self.out   # px per unit
        body = [T[j] for j in ("head_top", "neck", "hip", "shoulder_f", "shoulder_b", "elbow_f", "elbow_b",
                               "wrist_f", "wrist_b", "knee_f", "knee_b", "foot_f", "foot_b") if j in T]
        bx = [to_px(q) for q in body]
        hurt = (min(q[0] for q in bx) - 4 * u, min(q[1] for q in bx) - 2 * u, max(q[0] for q in bx) + 4 * u, max(q[1] for q in bx))
        atk = None
        if hit_joints:
            pts = []
            hj = set(hit_joints)
            r = self.cfg.get("hit_reach", 0.6)
            front = hj & {"handr", "elbr"} or (hj & {"handl", "elbl"} and "guard_b" not in T)
            if front and "guard" not in T:
                pts += [T["elbow_f"], T["wrist_f"]]
            elif front:
                g, tip = T["guard"], T["tip"]
                pts += [T["wrist_f"], g, _add(g, _mul(_sub(tip, g), r))]
            if hj & {"handl", "elbl"} and "guard_b" in T:
                g, tip = T["guard_b"], T["tip_b"]
                pts += [T["wrist_b"], g, _add(g, _mul(_sub(tip, g), self.cfg.get("hit_reach_b", r)))]
            if hj & {"footr", "kneer"}:
                pts += [T["knee_f"], T["foot_f"]]
            if hj & {"footl", "kneel"}:
                pts += [T["knee_b"], T["foot_b"]]
            if hj & {"head", "shr"}:
                pts += [T["head_top"], T["shoulder_f"], T["neck"]]
            if pts:
                q = [to_px(v) for v in pts]
                atk = (min(v[0] for v in q) - 6 * u, min(v[1] for v in q) - 6 * u, max(v[0] for v in q) + 6 * u, max(v[1] for v in q) + 6 * u)
        return img, ax, hurt, atk
