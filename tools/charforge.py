#!/usr/bin/env python3
"""
QuantumAI Arena — charforge
Builds a complete, playable Ikemen GO / MUGEN 1.1 character from a JSON spec:

  chars/<id>/<id>.def  .sff (SFFv2, PNG32 sprites)  .air  .cmd  .cns  movelist.dat

Art: a procedural "placeholder" fighter drawn from a stick-figure skeleton with
per-character colours and silhouette. Every animation the engine's common
states expect is generated, with collision boxes that follow the limbs. The
intent is a fully functioning roster (hitboxes, frame data, specials, supers,
AI) whose frames an artist replaces one-for-one later — the AIR/CNS stay valid.

Usage:
  python3 tools/charforge.py specs/axis.json chars/
  python3 tools/charforge.py --all specs/ chars/

No third-party deps beyond Pillow.
"""
import glob, json, math, os, re, struct, sys, zlib, io, hashlib
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hdraw import HD

# ─────────────────────────────────────────────────────────────────────────
# 1. Skeleton + procedural renderer
# ─────────────────────────────────────────────────────────────────────────
CANVAS = (160, 160)         # px, axis at (80, 152) — feet
SS = 3                      # supersample factor
AXIS = (80, 152)

def lerp(a, b, t): return a + (b - a) * t
def lerp_pose(p, q, t): return {k: (lerp(p[k][0], q[k][0], t), lerp(p[k][1], q[k][1], t)) for k in p}

# Joint coordinates relative to the axis (x right, y UP, in canvas px). Facing right.
def pose(**kw):
    base = dict(
        head=(0, 112), neck=(0, 98), hip=(0, 58),
        shl=(-8, 94), elbl=(-14, 76), handl=(-8, 62),
        shr=(8, 94), elbr=(14, 76), handr=(10, 62),
        kneel=(-7, 30), footl=(-12, 0),
        kneer=(7, 30), footr=(12, 0),
    )
    base.update(kw); return base

STAND = pose()

# ── baked ragdoll ───────────────────────────────────────────────────────
# The engine has no physics, so the physics happens here, when the fighter is built:
# each joint is a particle pulled toward the animation's key poses by a spring (the core
# stiff, hands and feet loose), with momentum, damping, fixed bone lengths, gravity on
# the loose joints and an optional floor. A hit gives the body a kick; the limbs lag,
# whip, overshoot and settle. The result is sampled into ordinary animation frames.
RAG_BONES = [("neck", "head"), ("hip", "neck"), ("neck", "shl"), ("neck", "shr"), ("shl", "shr"),
             ("shl", "elbl"), ("elbl", "handl"), ("shr", "elbr"), ("elbr", "handr"),
             ("hip", "kneel"), ("kneel", "footl"), ("hip", "kneer"), ("kneer", "footr")]
RAG_STIFF = dict(hip=0.30, neck=0.26, head=0.20, shl=0.24, shr=0.24, elbl=0.12, elbr=0.12, handl=0.07, handr=0.07,
                 kneel=0.15, kneer=0.15, footl=0.11, footr=0.11)
RAG_FLOOR = dict(head=7, neck=6, hip=6, shl=6, shr=6, elbl=3, elbr=3, handl=2, handr=2, kneel=4, kneer=4, footl=1, footr=1)

def ragdoll(keys, kick=None, floor=False, damp=0.80, grav=0.0, limp=1.0, start=None):
    """keys: [(pose, ticks)] target timeline (each pose is reached at the end of its ticks).
    kick: {joint: (vx, vy)} initial velocity (units / tick). Returns one pose per tick."""
    names = list(keys[0][0].keys())
    tl = []
    prev = start or keys[0][0]
    for q, n in keys:
        for i in range(max(1, n)):
            tl.append(lerp_pose(prev, q, (i + 1) / max(1, n)))
        prev = q
    x = {k: list(v) for k, v in (start or keys[0][0]).items()}
    xp = {k: [v[0] - (kick or {}).get(k, (0, 0))[0], v[1] - (kick or {}).get(k, (0, 0))[1]] for k, v in x.items()}
    out = []
    for tgt in tl:
        L = {(a, b): math.dist(tgt[a], tgt[b]) for a, b in RAG_BONES if a in tgt and b in tgt}
        for k in names:
            vx, vy = (x[k][0] - xp[k][0]) * damp, (x[k][1] - xp[k][1]) * damp
            s = RAG_STIFF.get(k, 0.15) / limp if limp > 1 else RAG_STIFF.get(k, 0.15)
            g = grav * (1.0 - min(1.0, RAG_STIFF.get(k, 0.15) * 3))
            nx = x[k][0] + vx + s * (tgt[k][0] - x[k][0])
            ny = x[k][1] + vy + s * (tgt[k][1] - x[k][1]) - g
            xp[k] = x[k]; x[k] = [nx, ny]
        for _ in range(4):        # bones keep their length (the stiffer end moves less)
            for a, b in RAG_BONES:
                if (a, b) not in L:
                    continue
                dx, dy = x[b][0] - x[a][0], x[b][1] - x[a][1]
                d = math.hypot(dx, dy) or 1e-6
                e = (d - L[(a, b)]) / d
                wa, wb = RAG_STIFF.get(b, .15), RAG_STIFF.get(a, .15)
                fa, fb = wa / (wa + wb), wb / (wa + wb)
                x[a][0] += dx * e * fa; x[a][1] += dy * e * fa
                x[b][0] -= dx * e * fb; x[b][1] -= dy * e * fb
            if floor:
                for k in names:
                    lo = RAG_FLOOR.get(k, 2)
                    if x[k][1] < lo:
                        x[k][1] = lo
                        xp[k][1] = x[k][1] + (x[k][1] - xp[k][1]) * 0.35   # a little bounce, with friction
                        xp[k][0] = x[k][0] - (x[k][0] - xp[k][0]) * 0.6
        out.append({k: (round(v[0], 1), round(v[1], 1)) for k, v in x.items()})
    return out

def rag_frames(poses, spans):
    """Cut a per-tick pose list into animations: spans = [(ticks, frames, hold_last)].
    The ticks are shared evenly between the frames (each frame shows the pose at its first
    tick), so the engine's timing is kept exactly and no odd 1-tick frames appear."""
    res, i = [], 0
    for ticks, n, hold in spans:
        n = max(1, min(n, ticks))
        cuts = [round(ticks * k / n) for k in range(n + 1)]
        fr = [(poses[min(len(poses) - 1, i + cuts[k])], cuts[k + 1] - cuts[k]) for k in range(n)]
        if hold:
            fr[-1] = (fr[-1][0], -1)
        res.append(fr)
        i += ticks
    return res
CROUCH = pose(head=(8, 76), neck=(6, 62), hip=(-3, 40), shl=(-2, 58), elbl=(-10, 46), handl=(-2, 36),
              shr=(14, 58), elbr=(24, 46), handr=(20, 34), kneel=(-16, 20), footl=(-14, 0), kneer=(18, 20), footr=(16, 0))
WALK_A = pose(kneel=(-14, 32), footl=(-22, 0), kneer=(12, 34), footr=(18, 0), handl=(6, 62), handr=(-4, 60), elbl=(-6, 76), elbr=(4, 78))
WALK_B = pose(kneel=(12, 32), footl=(20, 0), kneer=(-12, 34), footr=(-18, 0), handl=(-10, 60), handr=(12, 64), elbl=(-14, 78), elbr=(16, 76))
JUMP_UP = pose(head=(0, 116), neck=(0, 102), hip=(0, 64), kneel=(-10, 40), footl=(-14, 22), kneer=(10, 42), footr=(12, 20),
               shl=(-8, 98), elbl=(-18, 112), handl=(-14, 126), shr=(8, 98), elbr=(18, 110), handr=(14, 124))
JUMP_DOWN = pose(head=(0, 110), neck=(0, 96), hip=(0, 58), kneel=(-10, 32), footl=(-16, 10), kneer=(10, 34), footr=(14, 8),
                 shl=(-10, 92), elbl=(-20, 80), handl=(-16, 66), shr=(10, 92), elbr=(20, 80), handr=(18, 66))
PUNCH = pose(shr=(10, 94), elbr=(30, 92), handr=(52, 92), shl=(-8, 94), elbl=(-16, 80), handl=(-6, 70), kneer=(12, 30), footr=(18, 0))
PUNCH_HARD = pose(head=(10, 110), neck=(10, 96), hip=(6, 58), shr=(18, 94), elbr=(40, 94), handr=(66, 96),
                  shl=(-2, 94), elbl=(-14, 80), handl=(-4, 70), kneer=(20, 30), footr=(28, 0), kneel=(-10, 30), footl=(-16, 0))
KICK = pose(hip=(-2, 58), kneer=(22, 46), footr=(50, 54), kneel=(-8, 30), footl=(-12, 0), shl=(-10, 94), elbl=(-18, 80), handl=(-8, 68), shr=(8, 94), elbr=(2, 80), handr=(-2, 66))
KICK_HIGH = pose(hip=(-4, 60), kneer=(18, 70), footr=(44, 96), kneel=(-8, 30), footl=(-12, 0), head=(-8, 110), neck=(-6, 96), shl=(-14, 92), elbl=(-24, 80), handl=(-18, 66), shr=(2, 92), elbr=(-4, 78), handr=(-10, 64))
CROUCH_PUNCH = dict(CROUCH, shr=(12, 56), elbr=(32, 56), handr=(52, 56))
CROUCH_KICK = dict(CROUCH, kneer=(28, 12), footr=(54, 4))
UPPER = pose(head=(6, 118), neck=(6, 104), hip=(2, 66), shr=(12, 100), elbr=(24, 118), handr=(26, 140), shl=(-6, 100), elbl=(-14, 86), handl=(-6, 74),
             kneel=(-10, 36), footl=(-14, 14), kneer=(12, 40), footr=(14, 16))
HIT_HIGH = pose(head=(-10, 110), neck=(-6, 96), hip=(2, 58), shl=(-14, 92), elbl=(-24, 100), handl=(-30, 112), shr=(2, 92), elbr=(-8, 100), handr=(-14, 112))
HIT_LOW = pose(head=(6, 104), neck=(4, 92), hip=(-4, 56), shl=(-4, 88), elbl=(-14, 74), handl=(-8, 58), shr=(12, 88), elbr=(18, 72), handr=(10, 56))
FALL = pose(head=(-30, 70), neck=(-18, 66), hip=(10, 56), shl=(-20, 68), elbl=(-30, 80), handl=(-36, 92), shr=(-14, 64), elbr=(-20, 76), handr=(-26, 88),
            kneel=(22, 44), footl=(30, 30), kneer=(26, 50), footr=(38, 40))
LIE = pose(head=(-44, 10), neck=(-32, 10), hip=(4, 8), shl=(-30, 14), elbl=(-40, 18), handl=(-50, 20), shr=(-28, 6), elbr=(-36, 4), handr=(-44, 2),
           kneel=(18, 8), footl=(34, 6), kneer=(20, 12), footr=(36, 12))
GUARD = pose(shl=(-6, 94), elbl=(2, 84), handl=(14, 100), shr=(10, 94), elbr=(18, 82), handr=(22, 100), head=(-2, 112), neck=(-2, 98))
GUARD_CROUCH = dict(CROUCH, handl=(10, 60), handr=(22, 56), elbr=(20, 46), elbl=(4, 48))
WIN = pose(shr=(8, 96), elbr=(14, 112), handr=(10, 132), shl=(-8, 96), elbl=(-16, 112), handl=(-12, 132), head=(0, 114), neck=(0, 100))
# Win / intro / power-up poses
WIN_FIST = pose(shr=(8, 96), elbr=(18, 112), handr=(16, 134), shl=(-8, 94), elbl=(-18, 80), handl=(-8, 66), head=(2, 114), neck=(1, 100))
WIN_POWER = pose(head=(0, 108), neck=(0, 94), hip=(0, 54), shl=(-10, 90), elbl=(-20, 74), handl=(-24, 58), shr=(10, 90), elbr=(20, 74), handr=(24, 58),
                 kneel=(-14, 28), footl=(-22, 0), kneer=(14, 28), footr=(22, 0))
WIN_POWER2 = pose(head=(0, 104), neck=(0, 91), hip=(0, 52), shl=(-10, 88), elbl=(-22, 74), handl=(-26, 60), shr=(10, 88), elbr=(22, 74), handr=(26, 60),
                  kneel=(-15, 27), footl=(-22, 0), kneer=(15, 27), footr=(22, 0))
WIN_CROSS = pose(shr=(8, 94), elbr=(18, 82), handr=(-2, 88), shl=(-8, 94), elbl=(6, 82), handl=(12, 90), head=(2, 112), neck=(1, 98))
STEP = pose(head=(12, 104), neck=(10, 92), hip=(2, 54), shl=(4, 88), elbl=(-8, 76), handl=(-18, 70), shr=(14, 88), elbr=(4, 76), handr=(-8, 68),
            kneel=(-10, 30), footl=(-26, 6), kneer=(16, 30), footr=(20, 0))
THROW_GRAB = pose(shr=(10, 94), elbr=(28, 90), handr=(44, 88), shl=(-6, 94), elbl=(16, 88), handl=(40, 82))

# ── poses added for the full moveset (crouching/air heavies, overhead, specials, finisher) ──
CROUCH_MPUNCH = dict(CROUCH, shr=(12, 58), elbr=(30, 62), handr=(50, 66), head=(8, 70), neck=(8, 58))
CROUCH_UPPER = dict(CROUCH, head=(8, 84), neck=(8, 72), hip=(2, 40), shr=(14, 70), elbr=(26, 92), handr=(28, 116),
                    shl=(-2, 70), elbl=(-10, 58), handl=(-2, 48))
CROUCH_MKICK = dict(CROUCH, kneer=(30, 10), footr=(62, 6), hip=(-4, 34))
SWEEP = dict(CROUCH, head=(-10, 62), neck=(-8, 52), hip=(-6, 26), shl=(-12, 50), elbl=(-20, 36), handl=(-18, 22),
             shr=(-2, 50), elbr=(-8, 36), handr=(-4, 22), kneel=(-22, 14), footl=(-18, 0), kneer=(24, 6), footr=(64, 4))
AIR_SMASH = pose(head=(6, 110), neck=(6, 96), hip=(0, 58), shr=(12, 92), elbr=(30, 84), handr=(44, 66), shl=(0, 92), elbl=(20, 86), handl=(36, 70),
                 kneel=(-10, 34), footl=(-16, 12), kneer=(10, 36), footr=(14, 10))
AIR_HKICK = pose(head=(-6, 110), neck=(-4, 96), hip=(0, 58), kneer=(24, 50), footr=(52, 52), kneel=(-10, 40), footl=(-18, 26),
                 shl=(-12, 92), elbl=(-22, 100), handl=(-26, 112), shr=(6, 92), elbr=(0, 102), handr=(-6, 114))
OVERHEAD_UP = pose(head=(-4, 112), neck=(-4, 98), shr=(6, 96), elbr=(4, 116), handr=(-6, 132), shl=(-10, 96), elbl=(-6, 116), handl=(-12, 130))
OVERHEAD_DOWN = pose(head=(8, 106), neck=(8, 92), hip=(4, 56), shr=(14, 90), elbr=(32, 84), handr=(44, 64), shl=(4, 90), elbl=(26, 82), handl=(40, 66),
                     kneer=(16, 30), footr=(24, 0))
SLIDE = pose(head=(-20, 40), neck=(-12, 34), hip=(2, 16), shl=(-14, 36), elbl=(-24, 24), handl=(-28, 8), shr=(-8, 32), elbr=(-14, 20), handr=(-18, 6),
             kneel=(10, 22), footl=(4, 4), kneer=(30, 10), footr=(56, 4))
CHARGE = pose(head=(18, 100), neck=(14, 88), hip=(4, 54), shr=(20, 86), elbr=(30, 78), handr=(26, 66), shl=(10, 86), elbl=(22, 74), handl=(18, 62),
              kneer=(22, 30), footr=(34, 0), kneel=(-14, 28), footl=(-28, 0))
BEAM_POSE = pose(head=(-2, 112), neck=(-2, 98), shr=(8, 94), elbr=(30, 96), handr=(52, 98), shl=(-6, 94), elbl=(20, 92), handl=(46, 92),
                 kneer=(14, 30), footr=(22, 0), kneel=(-12, 30), footl=(-22, 0))
DIVE = pose(head=(14, 64), neck=(10, 60), hip=(-10, 64), shr=(18, 56), elbr=(30, 44), handr=(40, 32), shl=(10, 56), elbl=(24, 40), handl=(34, 28),
            kneel=(-22, 76), footl=(-34, 84), kneer=(-20, 70), footr=(-32, 76))

def mirror(p): return {k: (-v[0], v[1]) for k, v in p.items()}

def char_canvas(style):
    """Canvas and feet axis for a character: fighters with wings or a sword need more room."""
    if style.get("wings") or style.get("weapon"):
        return (240, 210), (120, 200)
    return CANVAS, AXIS

def weapon_tip(p, style, frac=1.0):
    """Tip of the sword held in the front hand, in pose coordinates (None without a weapon)."""
    w = style.get("weapon")
    if not w:
        return None
    ex, ey = p["elbr"]; hx, hy = p["handr"]
    dx, dy = hx - ex, hy - ey; n = math.hypot(dx, dy) or 1.0
    if n < 2:
        dx, dy, n = 1.0, 0.0, 1.0
    L = (4 + w.get("length", 44)) * frac
    return (hx + dx / n * L, hy + dy / n * L)

def render_pose(p, style):
    """Draw a figure. style: dict(body, trim, skin, accent, build) — build: lean|heavy|tall.
    Optional gear: hair, beard, wings, halo, cape, robe, armor, weapon (see specs/*.json)."""
    canvas, axis = char_canvas(style)
    W, H = canvas[0] * SS, canvas[1] * SS
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ax, ay = axis[0] * SS, axis[1] * SS
    def P(j): x, y = p[j]; return (ax + x * SS, ay - y * SS)
    def Q(x, y): return (ax + x * SS, ay - y * SS)
    build = style.get("build", "lean")
    limb = int({"lean": 7, "heavy": 10, "tall": 7}[build] * SS)
    torso_w = {"lean": 22, "heavy": 32, "tall": 20}[build] * SS
    body, trim, skin, accent = (tuple(style[k]) for k in ("body", "trim", "skin", "accent"))
    col = lambda k, dflt: tuple(style.get(k, dflt))
    def seg(a, b, w, c):
        d.line([P(a), P(b)], fill=c, width=w)
        for j in (a, b):
            x, y = P(j); d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=c)
    def segxy(a, b, w, c, dd=None):
        dd = dd or d
        dd.line([Q(*a), Q(*b)], fill=c, width=w)
        for (x, y) in (Q(*a), Q(*b)):
            dd.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=c)
    def mix(a, b, t): return tuple(int(lerp(a[i], b[i], t)) for i in range(len(a)))
    def at(a, b, t): return (lerp(p[a][0], p[b][0], t), lerp(p[a][1], p[b][1], t))
    # torso frame: "up" along hip->neck, "back" perpendicular (characters face +x)
    tx, ty = p["neck"][0] - p["hip"][0], p["neck"][1] - p["hip"][1]
    tn = math.hypot(tx, ty) or 1.0
    up = (tx / tn, ty / tn); back = (-up[1], up[0])
    if back[0] > 0:
        back = (-back[0], -back[1])
    def local(o, bx, uy):     # point at (bx back, uy up) from o, in pose coords
        return (o[0] + back[0] * bx + up[0] * uy, o[1] + back[1] * bx + up[1] * uy)

    # ── behind the body: wings, cape ──
    wings = style.get("wings")
    if wings:
        wc = tuple(wings["color"]); shade = mix(wc, (90, 90, 100, 255), 0.35); line = mix(wc, (60, 60, 70, 255), 0.55)
        spread = max(0.0, min(1.0, (p["hip"][1] - 58) / 18.0))
        anchor = local(p["neck"], 2, -5)
        def wing(off, scale, fill, edge):
            o = local(anchor, off[0], off[1])
            L = lambda bx, uy: local(o, bx * scale, uy * scale)
            elbow, wrist = (14, 20 + 6 * spread), (30, 36 + 10 * spread)
            def feather(root, ang, length, width):
                a_ = math.radians(ang); dx, dy = math.cos(a_), -math.sin(a_)
                nxw, nyw = -dy, dx
                rx_, ry_ = root
                pts = [(rx_ + nxw * width, ry_ + nyw * width), (rx_ + dx * length * 0.75 + nxw * width * 0.8, ry_ + dy * length * 0.75 + nyw * width * 0.8),
                       (rx_ + dx * length, ry_ + dy * length), (rx_ + dx * length * 0.75 - nxw * width * 0.6, ry_ + dy * length * 0.75 - nyw * width * 0.6),
                       (rx_ - nxw * width * 0.6, ry_ - nyw * width * 0.6)]
                d.polygon([Q(*L(*q)) for q in pts], fill=fill, outline=edge)
            # primaries from the wrist (long, sweeping back and down), then secondaries
            for k in range(7):
                t = k / 6.0
                root = (lerp(wrist[0], elbow[0], t * 0.6), lerp(wrist[1], elbow[1], t * 0.6))
                feather(root, lerp(18 - 14 * spread, 78, t), lerp(42, 30, t), 4.2)
            for k in range(5):
                t = k / 4.0
                root = (lerp(elbow[0], 2, t), lerp(elbow[1], 0, t))
                feather(root, lerp(82, 96, t), lerp(30, 18, t), 4.0)
            # coverts: the wing's arm, with a scalloped lower edge
            arm = [(0, 0), (4, 8), elbow, (wrist[0] + 3, wrist[1] + 2), (wrist[0] - 2, wrist[1] - 9), (elbow[0] - 2, elbow[1] - 12), (2, -10)]
            d.polygon([Q(*L(*q)) for q in arm], fill=mix(fill, (255, 255, 255, 255), 0.35), outline=edge)
            for k in range(4):
                t = (k + 0.5) / 4
                cx, cy = L(lerp(4, wrist[0] - 2, t), lerp(-6, wrist[1] - 8, t))
                X, Y = Q(cx, cy); r = 3.2 * SS * scale
                d.chord([X - r, Y - r, X + r, Y + r], 0, 180, fill=mix(fill, (255, 255, 255, 255), 0.2), outline=edge)
        wing((-5, 4), 0.92, shade, line)       # far wing
        wing((0, 0), 1.0, wc, line)            # near wing
    cape = style.get("cape")
    if cape:
        cc = tuple(cape["color"])
        knee_h = max(10, (p["kneel"][1] + p["kneer"][1]) / 2 - 4)
        drop = max(26, p["neck"][1] - knee_h)
        top_l, top_r = local(p["shl"], 1, 0), local(p["shr"], 2, 0)
        jag = [(4, -drop * 0.98), (9, -drop * 0.86), (14, -drop * 1.02), (19, -drop * 0.84), (24, -drop * 0.95)]
        pts = [top_l, top_r] + [local(p["neck"], bx, uy) for bx, uy in jag]
        d.polygon([Q(*q) for q in pts], fill=cc)

    # ── back limbs ──
    robe = style.get("robe")
    legc = tuple(robe["color"]) if robe else body
    legw = int(limb * (1.7 if robe else 1.0))
    seg("hip", "kneel", legw, legc); seg("kneel", "footl", legw if robe else limb, legc if robe else trim)
    seg("shl", "elbl", limb, body); seg("elbl", "handl", int(limb * 0.9), skin)
    armor = style.get("armor")
    if armor and armor.get("bracer"):
        segxy(at("elbl", "handl", 0.3), at("elbl", "handl", 0.75), int(limb * 1.15), tuple(armor["bracer"]))
    # torso polygon
    nx, ny = P("neck"); hx, hy = P("hip")
    d.polygon([(nx - torso_w / 2, ny), (nx + torso_w / 2, ny), (hx + torso_w / 2.6, hy), (hx - torso_w / 2.6, hy)], fill=body)
    if robe:   # skirt between the legs and a drape over the chest
        kl, kr = at("kneel", "footl", 0.45), at("kneer", "footr", 0.45)
        hipx = p["hip"]
        # a raised leg (kicks) would stretch the skirt into a sail: hang it straight there
        if kl[1] > hipx[1] - 22 or abs(kl[0] - hipx[0]) > 26:
            kl = (hipx[0] - 9, hipx[1] - 34)
        if kr[1] > hipx[1] - 22 or abs(kr[0] - hipx[0]) > 26:
            kr = (hipx[0] + 9, hipx[1] - 34)
        d.polygon([Q(hipx[0] - 10, hipx[1] + 2), Q(hipx[0] + 10, hipx[1] + 2), Q(kr[0] + 7, kr[1]), Q((kl[0] + kr[0]) / 2, min(kl[1], kr[1]) - 2), Q(kl[0] - 7, kl[1])],
                  fill=tuple(robe["color"]), outline=mix(tuple(robe["color"]), (120, 110, 90, 255), 0.4))
        dr = tuple(robe.get("drape", body))
        d.polygon([P("shl"), Q(*at("shl", "shr", 0.5)), Q(p["hip"][0] + 6, p["hip"][1] + 4), Q(p["hip"][0] - 2, p["hip"][1] + 10)], fill=dr)
        d.line([Q(p["hip"][0] - torso_w / SS / 2.8, p["hip"][1] + 6), Q(p["hip"][0] + torso_w / SS / 2.8, p["hip"][1] + 8)], fill=tuple(robe.get("sash", accent)), width=3 * SS)
    elif armor:
        st = tuple(armor.get("straps", trim))
        d.line([Q(*at("shl", "hip", 0.0)), Q(p["hip"][0] + 6, p["hip"][1] + 6)], fill=st, width=3 * SS)
        d.line([Q(*at("shr", "hip", 0.0)), Q(p["hip"][0] - 6, p["hip"][1] + 6)], fill=st, width=3 * SS)
        d.line([Q(p["hip"][0] - torso_w / SS / 2.4, p["hip"][1] + 3), Q(p["hip"][0] + torso_w / SS / 2.4, p["hip"][1] + 3)], fill=st, width=4 * SS)
        if armor.get("emblem"):
            cx, cy = Q(*at("neck", "hip", 0.3)); r = 3 * SS
            d.regular_polygon((cx, cy, r), 5, fill=tuple(armor["emblem"]))
    else:
        d.line([(nx - torso_w / 2 + 2 * SS, ny + 10 * SS), (hx - torso_w / 3, hy)], fill=accent, width=2 * SS)
    # ── front limbs ──
    seg("hip", "kneer", legw, legc); seg("kneer", "footr", legw if robe else limb, legc if robe else trim)
    if armor and armor.get("greave"):
        for k, f in (("kneel", "footl"), ("kneer", "footr")):
            X, Y = P(k); r = limb * 0.75; d.ellipse([X - r, Y - r, X + r, Y + r], fill=tuple(armor["greave"]))
    seg("shr", "elbr", limb, body); seg("elbr", "handr", int(limb * 0.9), skin)
    if armor and armor.get("bracer"):
        segxy(at("elbr", "handr", 0.3), at("elbr", "handr", 0.75), int(limb * 1.15), tuple(armor["bracer"]))
    # feet
    for f in ("footl", "footr"):
        x, y = P(f); d.ellipse([x - 7 * SS, y - 3 * SS, x + 7 * SS, y + 3 * SS], fill=trim)
    if armor and armor.get("pauldron"):
        pc = tuple(armor["pauldron"]); pe = mix(pc, (20, 20, 24, 255), 0.5)
        for j, side in (("shl", -1), ("shr", 1)):
            x0, y0 = p[j]
            X, Y = Q(x0 + side * 4, y0 - 1); r = (limb / SS * 0.9 + 1.5) * SS
            d.pieslice([X - r * 1.2, Y - r, X + r * 1.2, Y + r * 1.25], 180, 360, fill=pc, outline=pe, width=SS)
            d.arc([X - r * 1.2, Y - r * 0.55, X + r * 1.2, Y + r * 0.95], 180, 360, fill=pe, width=SS)
            for k in (-1, 0, 1):
                d.ellipse([X + k * r * 0.7 - SS, Y - r * 0.35 - SS, X + k * r * 0.7 + SS, Y - r * 0.35 + SS], fill=pe)
    if armor and armor.get("collar"):
        X, Y = P("neck"); r = 5 * SS
        d.ellipse([X - r * 1.2, Y - r * 0.9, X + r * 1.2, Y + r * 0.7], fill=tuple(armor["collar"]))
    # ── sword in the front hand ──
    weapon = style.get("weapon")
    if weapon:
        hxp, hyp = p["handr"]; tip = weapon_tip(p, style)
        ux, uy = (tip[0] - hxp), (tip[1] - hyp); un = math.hypot(ux, uy) or 1.0; ux, uy = ux / un, uy / un
        nxv, nyv = -uy, ux
        L = weapon.get("length", 44); bw = weapon.get("width", 2.6)
        base = (hxp + ux * 4, hyp + uy * 4)
        blade = [(base[0] + nxv * bw, base[1] + nyv * bw), (base[0] + ux * L * 0.82 + nxv * bw * 0.9, base[1] + uy * L * 0.82 + nyv * bw * 0.9),
                 (base[0] + ux * L, base[1] + uy * L),
                 (base[0] + ux * L * 0.82 - nxv * bw * 0.9, base[1] + uy * L * 0.82 - nyv * bw * 0.9), (base[0] - nxv * bw, base[1] - nyv * bw)]
        if weapon.get("glow"):
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(layer)
            gd.line([Q(*base), Q(*tip)], fill=tuple(weapon["glow"]), width=int(9 * SS))
            img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(4 * SS)))
            d = ImageDraw.Draw(img)
        d.polygon([Q(*q) for q in blade], fill=tuple(weapon["blade"]))
        d.line([Q(*base), Q(*tip)], fill=tuple(weapon.get("edge", (255, 255, 255, 255))), width=max(1, SS))
        g1 = (hxp + ux * 3 + nxv * 6, hyp + uy * 3 + nyv * 6); g2 = (hxp + ux * 3 - nxv * 6, hyp + uy * 3 - nyv * 6)
        d.line([Q(*g1), Q(*g2)], fill=tuple(weapon.get("guard", (180, 150, 80, 255))), width=3 * SS)
        d.line([Q(hxp - ux * 7, hyp - uy * 7), Q(hxp + ux * 2, hyp + uy * 2)], fill=tuple(weapon.get("grip", (70, 40, 24, 255))), width=3 * SS)
        X, Y = P("handr"); r = limb * 0.5; d.ellipse([X - r, Y - r, X + r, Y + r], fill=skin)
    # ── head ──
    hx2, hy2 = P("head"); r = 12 * SS
    d.ellipse([hx2 - r, hy2 - r, hx2 + r, hy2 + r], fill=skin)
    hair = style.get("hair")
    if hair:
        hc = tuple(hair["color"])
        if hair.get("style") == "buzz":
            d.chord([hx2 - r, hy2 - r, hx2 + r, hy2 + r], 195, 345, fill=hc)
        else:   # short, messy
            d.chord([hx2 - r * 1.05, hy2 - r * 1.1, hx2 + r * 1.0, hy2 + r * 0.9], 175, 350, fill=hc)
            for k in range(5):
                a0 = math.radians(195 + k * 32)
                X0, Y0 = hx2 + math.cos(a0) * r * 0.9, hy2 + math.sin(a0) * r * 0.9
                X1, Y1 = hx2 + math.cos(a0 - 0.25) * r * 1.35, hy2 + math.sin(a0 - 0.25) * r * 1.35
                d.polygon([(X0 - 3 * SS, Y0), (X0 + 3 * SS, Y0), (X1, Y1)], fill=hc)
    else:
        d.chord([hx2 - r, hy2 - r, hx2 + r, hy2 + r], 200, 340, fill=accent)   # hair/visor
    beard = style.get("beard")
    if beard:
        d.chord([hx2 - r * 0.55, hy2 - r * 0.05, hx2 + r * 1.02, hy2 + r * 1.08], 10, 170, fill=tuple(beard["color"]))
        d.ellipse([hx2 + 3 * SS, hy2 + 4.5 * SS, hx2 + 9 * SS, hy2 + 6 * SS], fill=mix(skin, (120, 60, 50, 255), 0.4))   # mouth
    d.ellipse([hx2 + 3 * SS, hy2 - 3 * SS, hx2 + 7 * SS, hy2 + 1 * SS], fill=(10, 14, 22, 255))  # eye
    if style.get("brow"):
        d.line([(hx2 + 1 * SS, hy2 - 6 * SS), (hx2 + 9 * SS, hy2 - 4 * SS)], fill=tuple(style["brow"]), width=2 * SS)
    halo = style.get("halo")
    if halo:
        hc = tuple(halo["color"])
        hp = (p["head"][0] + up[0] * 17, p["head"][1] + up[1] * 17)
        X, Y = Q(*hp); rx, ry = 10 * SS, 3.2 * SS
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(layer)
        gd.ellipse([X - rx, Y - ry, X + rx, Y + ry], outline=hc[:3] + (200,), width=4 * SS)
        img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(2.5 * SS)))
        d = ImageDraw.Draw(img)
        d.ellipse([X - rx, Y - ry, X + rx, Y + ry], outline=hc, width=int(1.6 * SS))
    out = img.resize(canvas, Image.LANCZOS)
    return out

# ─────────────────────────────────────────────────────────────────────────
# 2. Animation table — (action, [(pose, ticks, flags)], boxes)
#    boxes computed from the pose: clsn2 around figure; clsn1 for attack frames
# ─────────────────────────────────────────────────────────────────────────
def figure_box(p, pad=6):
    xs = [v[0] for v in p.values()]; ys = [v[1] for v in p.values()]
    return (min(xs) - pad, -max(ys) - 14, max(xs) + pad, -min(ys))   # MUGEN y is down-positive, axis at feet (y=0 at feet, negative up)

def limb_box(p, joints, pad=8, style=None):
    xs = [p[j][0] for j in joints]; ys = [p[j][1] for j in joints]
    if style and style.get("weapon") and "handr" in joints:
        # the sword's reach counts, but only the inner part of the blade:
        # weapon fighters get a little more range, not a full extra limb
        tx, ty = weapon_tip(p, style, style["weapon"].get("hit_reach", 0.55))
        xs.append(tx); ys.append(ty)
    return (min(xs) - pad, -max(ys) - pad, max(xs) + pad, -min(ys) + pad)

def breathe(t): return pose(head=(0, 112 + 2 * math.sin(t)), neck=(0, 98 + 1.5 * math.sin(t)), shl=(-8, 94 + math.sin(t)), shr=(8, 94 + math.sin(t)))

def shot_x(x):
    """Where a shot starts, x units in front: at the hand or muzzle, or at the opponent if he stands closer than that."""
    return x if x <= 36 else f"ifelse(NumEnemy > 0 && P2Dist X > 0 && P2Dist X < {x}, P2Dist X, {x})"

def FX(kind, ticks, clsn1=None, clsn2=None, frame=0, tint=None):
    """A non-skeleton sprite frame (projectile, beam, banner…): (None, ticks, None, "", fxinfo). tint = (r, g, b) recolours it."""
    return (None, ticks, None, "", dict(kind=kind, clsn1=clsn1, clsn2=clsn2, frame=frame, tint=tint))

# Editions (map(arena_skin): 0 Plain, 1 QuantumAI Edition, 2 Divine Edition, 7 own NFT). Each edition has
# its own coloured effects: anim numbers base+0.. (3320 blue for QuantumAI, 3300 gold for Divine):
# +0 aura, +1 burst, +2 ring, +3 motes, +4/+5 projectiles, +6 beam, +7 zoner beam
EDITION_FX = {2: (3300, (255, 205, 70)), 1: (3320, (90, 190, 255))}
EDITION_QUOTE = {2: 4, 1: 5}     # victory4 and victory5 under [Quotes]: the engine counts from 1
EDITION_ENTRANCE = {2: 1905, 1: 1906}
EDITION_NAME = {2: "Divine Edition", 1: "QuantumAI Edition"}
def skinanim(base, off):
    """CNS expression: the edition-coloured version of an effect anim, else the normal one."""
    return f"ifelse(map(arena_skin) = 2, {3300 + off}, ifelse(map(arena_skin) = 1, {3320 + off}, {base}))"

def anims(arch, fstyle=None, multi2=False, s4=None, s5=None, lift=False, shot=False, bite=False, hex_=False, lunge=False, knee=False, shear=False):
    """Return list of (action_no, frames) where frames = [(pose, ticks, clsn1 joints|None, flags)]"""
    A = {}
    A[0] = [(breathe(i * math.pi / 3), 6, None, "") for i in range(6)]
    A[5] = [(lerp_pose(STAND, mirror(STAND), 0.5), 4, None, ""), (STAND, 3, None, "")]
    A[6] = [(lerp_pose(CROUCH, mirror(CROUCH), 0.5), 4, None, ""), (CROUCH, 3, None, "")]
    A[10] = [(lerp_pose(STAND, CROUCH, 0.5), 2, None, ""), (CROUCH, 2, None, "")]
    A[11] = [(CROUCH, -1, None, "")]
    A[12] = [(lerp_pose(CROUCH, STAND, 0.5), 2, None, ""), (STAND, 2, None, "")]
    walk = [WALK_A, lerp_pose(WALK_A, STAND, 0.5), STAND, lerp_pose(STAND, WALK_B, 0.5), WALK_B, lerp_pose(WALK_B, STAND, 0.5)]
    A[20] = [(w, 4, None, "") for w in walk]
    A[21] = [(w, 5, None, "") for w in reversed(walk)]
    A[40] = [(lerp_pose(STAND, CROUCH, 0.4), 2, None, ""), (lerp_pose(STAND, JUMP_UP, 0.5), 2, None, "")]
    A[41] = [(JUMP_UP, -1, None, "")]
    A[42] = [(JUMP_UP, -1, None, "")]
    A[43] = [(JUMP_UP, -1, None, "")]
    A[44] = [(JUMP_DOWN, -1, None, "")]
    A[45] = [(JUMP_DOWN, -1, None, "")]
    A[46] = [(JUMP_DOWN, -1, None, "")]
    A[47] = [(lerp_pose(STAND, CROUCH, 0.4), 3, None, ""), (STAND, 2, None, "")]
    run = [lerp_pose(w, pose(head=(10, 108), neck=(8, 94), hip=(4, 56)), 0.35) for w in walk]
    A[100] = [(w, 3, None, "") for w in run]
    A[105] = [(lerp_pose(JUMP_UP, STAND, 0.4), 4, None, ""), (lerp_pose(JUMP_DOWN, STAND, 0.4), 4, None, "")]
    A[120] = [(lerp_pose(STAND, GUARD, 0.5), 1, None, "")]
    A[130] = [(GUARD, -1, None, "")]
    A[131] = [(lerp_pose(GUARD, STAND, 0.5), 1, None, "")]
    A[140] = [(GUARD_CROUCH, -1, None, "")]
    A[150] = [(lerp_pose(GUARD, HIT_HIGH, 0.3), -1, None, "")]
    A[151] = [(GUARD, -1, None, "")]
    A[152] = [(lerp_pose(GUARD_CROUCH, HIT_LOW, 0.3), -1, None, "")]
    A[153] = [(GUARD_CROUCH, -1, None, "")]
    A[154] = [(lerp_pose(JUMP_DOWN, GUARD, 0.5), -1, None, "")]
    A[155] = [(lerp_pose(JUMP_DOWN, GUARD, 0.5), -1, None, "")]
    A[170] = [(lerp_pose(STAND, HIT_LOW, 0.6), -1, None, "")]
    A[175] = [(lerp_pose(STAND, HIT_LOW, 0.6), -1, None, "")]
    # three win poses (picked at random), two entrances, power-up charge, Quantum Step
    A[180] = [(lerp_pose(STAND, WIN, 0.5), 8, None, ""), (WIN, -1, None, "")]
    A[181] = [(lerp_pose(STAND, WIN_FIST, 0.5), 6, None, ""), (WIN_FIST, 10, None, ""), (lerp_pose(WIN_FIST, WIN_CROSS, 0.5), 6, None, ""), (WIN_CROSS, -1, None, "")]
    A[182] = [(lerp_pose(STAND, WIN_POWER, 0.5), 6, None, "")] + [(WIN_POWER if i % 2 == 0 else WIN_POWER2, 4, None, "") for i in range(10)] + [(WIN_POWER, -1, None, "")]
    A[190] = [(CROUCH, 16, None, ""), (lerp_pose(CROUCH, STAND, 0.5), 6, None, ""), (lerp_pose(STAND, WIN_FIST, 0.6), 30, None, ""), (lerp_pose(WIN_FIST, STAND, 0.5), 6, None, ""), (STAND, 10, None, "")]
    A[191] = [(WIN_POWER, 4, None, "")] + [(WIN_POWER2 if i % 2 == 0 else WIN_POWER, 4, None, "") for i in range(12)] + [(lerp_pose(WIN_POWER, STAND, 0.5), 6, None, ""), (STAND, 10, None, "")]
    A[195] = [(lerp_pose(STAND, WIN_POWER, 0.6), 3, None, "")] + [(WIN_POWER if i % 2 == 0 else WIN_POWER2, 3, None, "") for i in range(2)]
    A[196] = [(WIN_POWER2, 3, None, ""), (WIN_POWER, 3, None, "")]
    A[197] = [(lerp_pose(STAND, STEP, 0.6), 2, None, ""), (STEP, 8, None, ""), (lerp_pose(STEP, STAND, 0.5), 6, None, "")]
    A[3180] = [FX("scan", 3, frame=i) for i in range(12)]
    A[3181] = [FX("glyph", 3, frame=i) for i in range(13)]
    A[3182] = [FX("fireburst", 3, frame=i) for i in range(13)]
    A[3183] = [FX("smoke", 4, frame=i) for i in range(8)]
    A[3184] = [FX("explosion", 3, frame=i) for i in range(11)]
    A[3185] = [FX("rays", 4, frame=i) for i in range(8)]
    # entrance poses: falling / landing (hero), march and slam (vault), dash (blades), sword salute (lion)
    A[192] = [(JUMP_DOWN, -1, None, "")]
    A[193] = [(w, 5, None, "") for w in walk] * 2 + [(OVERHEAD_UP, 10, None, ""), (OVERHEAD_DOWN, 22, None, ""), (lerp_pose(OVERHEAD_DOWN, STAND, 0.5), 6, None, ""), (STAND, 10, None, "")]
    A[194] = [(STEP, -1, None, "")]
    A[186] = [(lerp_pose(STAND, WIN_FIST, 0.5), 8, None, ""), (WIN_FIST, 54, None, ""), (lerp_pose(WIN_FIST, STAND, 0.5), 8, None, ""), (STAND, 8, None, "")]
    A[187] = [(JUMP_UP, -1, None, "")]
    A[188] = [(STAND, 60, None, ""), (STAND, 10, None, "")]
    A[3188] = [FX("cutin", -1, frame=0)]
    A[3189] = [FX("cutin", -1, frame=1)]
    A[3196] = [FX("aura", 3, frame=i) for i in range(8)]
    A[3197] = [FX("warp", 2, frame=i) for i in range(12)]
    A[3198] = [FX("ring", 2, frame=i) for i in range(9)]
    A[3199] = [FX("motes", 3, frame=i) for i in range(8)]
    for _sk, (_b, _col) in EDITION_FX.items():   # edition-coloured aura, burst, ring, motes, projectiles
        A[_b] = [FX("aura", 3, frame=i, tint=_col) for i in range(8)]
        A[_b + 1] = [FX("burst", 2, frame=i, tint=_col) for i in range(8)]
        A[_b + 2] = [FX("ring", 2, frame=i, tint=_col) for i in range(9)]
        A[_b + 3] = [FX("motes", 3, frame=i, tint=_col) for i in range(8)]
        A[_b + 4] = [FX("orb", 4, clsn1=(-16, -16, 16, 16), clsn2=(-16, -16, 16, 16), tint=_col)]
        A[_b + 5] = [FX("orb2", 4, clsn1=(-14, -14, 14, 14), clsn2=(-14, -14, 14, 14), tint=_col)]
        if s4 and s4.get("kind") == "beam":
            A[_b + 6] = [FX("beam", 2, clsn1=(-10, -16, 260, 16), clsn2=(-10, -16, 260, 16), tint=_col), FX("beam2", 2, clsn1=(-10, -16, 260, 16), clsn2=(-10, -16, 260, 16), tint=_col)]
        if arch == "zoner":
            A[_b + 7] = [FX("beam", 3, clsn1=(-10, -22, 300, 22), clsn2=(-10, -22, 300, 22), tint=_col), FX("beam2", 3, clsn1=(-10, -22, 300, 22), clsn2=(-10, -22, 300, 22), tint=_col)]
    # ── normals ──
    def strike(no, wind, hitp, rec, joints, ticks=(3, 2, 6, 5), dmgflag=""):
        A[no] = [(lerp_pose(STAND, wind, 0.6), ticks[0], None, ""), (lerp_pose(wind, hitp, 0.5), ticks[1], None, ""),
                 (hitp, ticks[2], joints, ""), (rec, ticks[3], None, "")]
    strike(200, STAND, PUNCH, lerp_pose(PUNCH, STAND, 0.5), ("elbr", "handr"), (2, 1, 5, 4))
    strike(210, lerp_pose(STAND, PUNCH_HARD, 0.3), PUNCH, lerp_pose(PUNCH, STAND, 0.5), ("elbr", "handr"), (3, 2, 6, 7))
    strike(220, lerp_pose(STAND, PUNCH_HARD, 0.3), PUNCH_HARD, lerp_pose(PUNCH_HARD, STAND, 0.4), ("elbr", "handr"), (5, 2, 7, 11))
    strike(230, STAND, KICK, lerp_pose(KICK, STAND, 0.5), ("kneer", "footr"), (3, 1, 5, 5))
    strike(240, lerp_pose(STAND, KICK, 0.3), KICK, lerp_pose(KICK, STAND, 0.5), ("kneer", "footr"), (4, 2, 6, 8))
    strike(250, lerp_pose(STAND, KICK_HIGH, 0.3), KICK_HIGH, lerp_pose(KICK_HIGH, STAND, 0.4), ("kneer", "footr"), (6, 2, 7, 12))
    A[400] = [(CROUCH, 2, None, ""), (CROUCH_PUNCH, 5, ("elbr", "handr"), ""), (CROUCH, 5, None, "")]
    A[430] = [(CROUCH, 3, None, ""), (CROUCH_KICK, 6, ("kneer", "footr"), ""), (CROUCH, 7, None, "")]
    A[600] = [(JUMP_DOWN, 2, None, ""), (dict(JUMP_DOWN, shr=(10, 92), elbr=(28, 86), handr=(46, 82)), 7, ("elbr", "handr"), ""), (JUMP_DOWN, 4, None, "")]
    A[630] = [(JUMP_DOWN, 3, None, ""), (dict(JUMP_DOWN, kneer=(18, 30), footr=(40, 14)), 8, ("kneer", "footr"), ""), (JUMP_DOWN, 4, None, "")]
    # throw
    A[800] = [(THROW_GRAB, 3, ("elbr", "handr"), ""), (THROW_GRAB, 3, None, "")]
    A[810] = [(THROW_GRAB, 6, None, ""), (lerp_pose(THROW_GRAB, UPPER, 0.6), 6, None, ""), (lerp_pose(UPPER, STAND, 0.3), 12, None, "")]
    # ── specials (by archetype) ──
    if arch == "zoner" or shot:
        A[1000] = [(lerp_pose(STAND, PUNCH_HARD, 0.4), 6, None, ""), (PUNCH_HARD, 4, None, ""), (PUNCH_HARD, 10, None, ""), (lerp_pose(PUNCH_HARD, STAND, 0.5), 12, None, "")]
    else:
        # rising palm: the first active frame reaches forward at head height (hits standing), then the uppercut
        A[1000] = [(lerp_pose(STAND, CROUCH, 0.5), 3, None, ""), (lerp_pose(PUNCH_HARD, UPPER, 0.35), 3, ("elbr", "handr"), ""), (UPPER, 4, ("elbr", "handr"), ""),
                   (UPPER, 10, ("elbr", "handr"), ""), (JUMP_DOWN, 10, None, ""), (lerp_pose(STAND, CROUCH, 0.5), 8, None, "")]
    if multi2 and arch != "rushdown":    # kick flurry: low, mid, high
        A[1100] = [(lerp_pose(STAND, KICK, 0.5), 2, None, ""), (KICK, 3, ("kneer", "footr"), ""), (lerp_pose(KICK, KICK_HIGH, 0.5), 3, ("kneer", "footr"), ""),
                   (KICK_HIGH, 3, ("kneer", "footr"), ""), (lerp_pose(KICK_HIGH, STAND, 0.5), 9, None, "")]
    elif arch == "rushdown":
        A[1100] = [(lerp_pose(STAND, PUNCH, 0.5), 2, None, ""), (PUNCH, 3, ("elbr", "handr"), ""), (mirror_arms(PUNCH), 3, ("elbl", "handl"), ""), (PUNCH, 3, ("elbr", "handr"), ""), (lerp_pose(PUNCH, STAND, 0.5), 8, None, "")]
    elif arch == "grappler":
        A[1100] = [(lerp_pose(STAND, THROW_GRAB, 0.5), 6, None, ""), (THROW_GRAB, 4, ("elbr", "handr", "handl"), ""), (THROW_GRAB, 8, None, ""), (lerp_pose(THROW_GRAB, STAND, 0.5), 14, None, "")]
    else:
        A[1100] = [(lerp_pose(STAND, KICK_HIGH, 0.4), 5, None, ""), (KICK_HIGH, 8, ("kneer", "footr"), ""), (lerp_pose(KICK_HIGH, STAND, 0.5), 12, None, "")]
    # super
    A[3000] = [(lerp_pose(STAND, CROUCH, 0.5), 8, None, ""), (PUNCH, 3, ("elbr", "handr"), ""), (mirror_arms(PUNCH), 3, ("elbl", "handl"), ""), (PUNCH, 3, ("elbr", "handr"), ""),
               (KICK, 4, ("kneer", "footr"), ""), (UPPER, 10, ("elbr", "handr"), ""), (JUMP_DOWN, 12, None, ""), (lerp_pose(STAND, CROUCH, 0.5), 10, None, "")]
    # ── full basic set: crouching medium/heavy, sweep, air heavies, overhead ──
    A[410] = [(CROUCH, 3, None, ""), (CROUCH_MPUNCH, 5, ("elbr", "handr"), ""), (lerp_pose(CROUCH_MPUNCH, CROUCH, 0.5), 7, None, "")]
    A[420] = [(lerp_pose(CROUCH, CROUCH_UPPER, 0.4), 4, None, ""), (CROUCH_UPPER, 6, ("elbr", "handr"), ""), (lerp_pose(CROUCH_UPPER, CROUCH, 0.5), 13, None, "")]
    A[440] = [(CROUCH, 4, None, ""), (CROUCH_MKICK, 6, ("kneer", "footr"), ""), (CROUCH, 9, None, "")]
    A[450] = [(lerp_pose(CROUCH, SWEEP, 0.4), 5, None, ""), (SWEEP, 7, ("kneer", "footr"), ""), (lerp_pose(SWEEP, CROUCH, 0.5), 16, None, "")]
    A[610] = [(lerp_pose(JUMP_DOWN, OVERHEAD_UP, 0.6), 4, None, ""), (AIR_SMASH, 7, ("elbr", "handr", "handl"), ""), (JUMP_DOWN, 6, None, "")]
    A[640] = [(lerp_pose(JUMP_DOWN, AIR_HKICK, 0.4), 4, None, ""), (AIR_HKICK, 9, ("kneer", "footr"), ""), (JUMP_DOWN, 6, None, "")]
    A[260] = [(lerp_pose(STAND, OVERHEAD_UP, 0.5), 6, None, ""), (OVERHEAD_UP, 8, None, ""), (OVERHEAD_DOWN, 6, ("elbr", "handr", "handl"), ""), (lerp_pose(OVERHEAD_DOWN, STAND, 0.5), 12, None, "")]
    # signature combo finisher (MP > HK): spinning high kick into knockdown
    A[270] = [(lerp_pose(STAND, mirror(KICK), 0.5), 3, None, ""), (lerp_pose(KICK_HIGH, UPPER, 0.3), 3, None, ""), (KICK_HIGH, 7, ("kneer", "footr"), ""),
              (lerp_pose(KICK_HIGH, STAND, 0.5), 14, None, "")]
    # ── special 3 (by archetype) ──
    if arch == "balanced":    # projectile
        A[1200] = [(lerp_pose(STAND, BEAM_POSE, 0.4), 6, None, ""), (BEAM_POSE, 6, None, ""), (BEAM_POSE, 12, None, ""), (lerp_pose(BEAM_POSE, STAND, 0.5), 10, None, "")]
    elif arch == "grappler":  # shoulder charge
        A[1200] = [(lerp_pose(STAND, CHARGE, 0.5), 5, None, ""), (CHARGE, 4, ("shr", "elbr", "head"), ""), (CHARGE, 4, ("shr", "elbr", "head"), ""), (CHARGE, 4, ("shr", "elbr", "head"), ""),
                   (lerp_pose(CHARGE, STAND, 0.5), 16, None, "")]
    elif arch == "zoner":     # teleport
        A[1200] = [(GUARD, 3, None, ""), (lerp_pose(GUARD, CROUCH, 0.5), 3, None, ""), (CROUCH, 14, None, ""), (lerp_pose(CROUCH, STAND, 0.5), 4, None, ""), (STAND, 8, None, "")]
    else:                     # rushdown: low slide
        A[1200] = [(lerp_pose(STAND, SLIDE, 0.4), 4, None, ""), (SLIDE, 14, ("kneer", "footr"), ""), (lerp_pose(SLIDE, CROUCH, 0.5), 10, None, ""), (CROUCH, 6, None, "")]
    if lunge:                 # flying lunge, weapon first
        A[1200] = [(lerp_pose(STAND, CHARGE, 0.5), 4, None, ""), (CHARGE, 14, ("shr", "elbr", "handr"), ""), (lerp_pose(CHARGE, STAND, 0.4), 10, None, ""), (lerp_pose(CHARGE, STAND, 0.7), 6, None, "")]
    if bite:                  # seize, sink the fangs in, drink, throw away
        A[1200] = [(lerp_pose(STAND, THROW_GRAB, 0.5), 5, None, ""), (THROW_GRAB, 5, ("elbr", "handr", "handl"), ""), (THROW_GRAB, 7, None, ""), (lerp_pose(THROW_GRAB, STAND, 0.5), 13, None, "")]
        A[1210] = [(THROW_GRAB, 6, None, ""), (STEP, 5, None, ""), (STEP, 40, None, ""), (THROW_GRAB, 6, None, ""), (PUNCH, 14, None, "")]
    if knee:                  # one shot from one knee, along the floor
        A[1200] = [(CROUCH, 5, None, ""), (CROUCH, 6, None, ""), (CROUCH, 5, None, ""), (CROUCH, 13, None, ""), (CROUCH, 6, None, "")]
    if shear:                 # seize, cut the hair off, throw away
        A[1200] = [(lerp_pose(STAND, THROW_GRAB, 0.5), 5, None, ""), (THROW_GRAB, 5, ("elbr", "handr", "handl"), ""), (THROW_GRAB, 7, None, ""), (lerp_pose(THROW_GRAB, STAND, 0.5), 13, None, "")]
        A[1210] = [(THROW_GRAB, 7, None, ""), (STEP, 7, None, ""), (STEP, 7, None, ""), (STEP, 7, None, ""), (STEP, 7, None, ""), (THROW_GRAB, 9, None, ""), (PUNCH, 15, None, "")]
    if hex_:                  # magic from hexfx.py: a circle on the floor (its boxes hit while the talons are out), the talons
        A[3410] = [FX("hexcircle", 3, frame=i, clsn1=(-32, -88, 32, 0) if 7 <= i <= 10 else None) for i in range(16)]
        for fr_ in A[3410]: fr_[4]["raw"] = True
        A[3411] = [FX("talons", 3, frame=i) for i in range(13)]
    if s4:   # Special 4: a ranged blast (ki-wave orb or a beam of heat), fired with both hands / the eyes
        A[1300] = [(lerp_pose(STAND, CROUCH, 0.4), 4, None, ""), (lerp_pose(CROUCH, BEAM_POSE, 0.7), 5, None, ""), (BEAM_POSE, 6, None, ""),
                   (BEAM_POSE, 14, None, ""), (lerp_pose(BEAM_POSE, STAND, 0.5), 12, None, "")]
        if s4.get("kind") == "beam":
            A[1350] = [FX("beam", 2, clsn1=(-10, -16, 260, 16), clsn2=(-10, -16, 260, 16)), FX("beam2", 2, clsn1=(-10, -16, 260, 16), clsn2=(-10, -16, 260, 16))]
        if s4.get("kind") == "heal":    # healing: arms raised, light rises around the body
            A[1300] = [(lerp_pose(STAND, WIN, 0.5), 6, None, ""), (WIN, 8, None, ""), (WIN, 26, None, ""), (lerp_pose(WIN, STAND, 0.5), 10, None, "")]
        if s4.get("kind") == "rifle":   # rifle: hold aim longer for a 3-round burst
            A[1300] = [(lerp_pose(STAND, BEAM_POSE, 0.5), 4, None, ""), (BEAM_POSE, 3, None, ""), (BEAM_POSE, 6, None, ""),
                       (BEAM_POSE, 16, None, ""), (lerp_pose(BEAM_POSE, STAND, 0.5), 10, None, "")]
            A[1360] = [FX("tracer", 2, clsn1=(-14, -3, 14, 3), clsn2=(-14, -3, 14, 3))]
            A[1361] = [FX("muzzle", 2), FX("muzzle2", 2), FX("muzzle", 2)]
        if s4.get("kind") == "pistol":  # pistol: two aimed shots, the gun kicks up after each; the same pistol low from one knee and in the air
            A[1300] = [(lerp_pose(STAND, BEAM_POSE, 0.5), 4, None, ""), (BEAM_POSE, 5, None, ""), (BEAM_POSE, 4, None, ""), (BEAM_POSE, 8, None, ""), (BEAM_POSE, 4, None, ""), (BEAM_POSE, 11, None, ""), (lerp_pose(BEAM_POSE, STAND, 0.5), 8, None, "")]
            A[1360] = [FX("tracer", 2, clsn1=(-14, -3, 14, 3), clsn2=(-14, -3, 14, 3), frame=i) for i in range(8)]
            A[1361] = [FX("muzzle", 2), FX("muzzle2", 2), FX("muzzle", 2)]
            A[1370] = [(JUMP_DOWN, 5, None, ""), (JUMP_DOWN, 5, None, ""), (JUMP_DOWN, 12, None, ""), (JUMP_DOWN, -1, None, "")]
            A[1375] = [(JUMP_DOWN, 5, None, ""), (JUMP_DOWN, 5, None, ""), (JUMP_DOWN, 12, None, ""), (JUMP_DOWN, -1, None, "")]
        if hex_:                        # hex: gathers the magic, then casts with both hands
            A[1300] = [(lerp_pose(STAND, CROUCH, 0.4), 5, None, ""), (lerp_pose(CROUCH, BEAM_POSE, 0.7), 6, None, ""), (BEAM_POSE, 6, None, ""), (BEAM_POSE, 16, None, ""), (lerp_pose(BEAM_POSE, STAND, 0.5), 9, None, "")]
    if s5:   # Special 5: a hand grenade, lobbed (the grenade and its blast are helpers at scale 1: boxes in units)
        import hdfx
        A[1400] = [(lerp_pose(STAND, OVERHEAD_UP, 0.5), 9, None, ""), (OVERHEAD_UP, 4, None, ""), (PUNCH_HARD, 5, None, ""), (PUNCH_HARD, 9, None, ""), (lerp_pose(PUNCH_HARD, STAND, 0.5), 10, None, "")]
        A[1410] = [FX("grenade", 2, frame=i) for i in range(hdfx.GRENADE_FRAMES)]
        A[1411] = [FX("blast", 3, frame=i, clsn1=(-54, -56, 54, 44) if i in (1, 2, 3, 4) else None) for i in range(hdfx.BLAST_FRAMES)]
        for fr_ in A[1411]: fr_[4]["raw"] = True
    if lift:   # command throw: grabbed, held overhead, slammed down
        A[815] = [(THROW_GRAB, 6, None, ""), (OVERHEAD_UP, 14, None, ""), (OVERHEAD_DOWN, 18, None, "")]
    # projectile sprites (orb hits with a real Clsn1; 1250 = special 3 shot)
    A[1050] = [FX("orb", 4, clsn1=(-16, -16, 16, 16), clsn2=(-16, -16, 16, 16))]
    A[1250] = [FX("orb2", 4, clsn1=(-14, -14, 14, 14), clsn2=(-14, -14, 14, 14))]
    # ── finisher (3 bars) ──
    A[3100] = [(lerp_pose(STAND, CROUCH, 0.6), 10, None, ""), (lerp_pose(CROUCH, CHARGE, 0.6), 4, None, ""), (CHARGE, 6, ("shr", "elbr", "handr", "head"), ""),
               (CHARGE, 18, None, ""), (lerp_pose(CHARGE, STAND, 0.5), 14, None, "")]
    if arch == "grappler":
        A[3100] = [(lerp_pose(STAND, CROUCH, 0.6), 10, None, ""), (lerp_pose(CROUCH, THROW_GRAB, 0.6), 4, None, ""), (THROW_GRAB, 8, ("elbr", "handr", "handl"), ""),
                   (THROW_GRAB, 10, None, ""), (lerp_pose(THROW_GRAB, STAND, 0.5), 16, None, "")]
    if arch == "zoner":
        A[3100] = [(lerp_pose(STAND, CROUCH, 0.6), 12, None, ""), (lerp_pose(CROUCH, BEAM_POSE, 0.5), 6, None, ""), (BEAM_POSE, 60, None, ""), (lerp_pose(BEAM_POSE, STAND, 0.5), 16, None, "")]
        A[3105] = [FX("beam", 3, clsn1=(-10, -22, 300, 22), clsn2=(-10, -22, 300, 22)), FX("beam2", 3, clsn1=(-10, -22, 300, 22), clsn2=(-10, -22, 300, 22))]
    # cinematic flurry (rush and grab finishers): 8 strikes, launcher, dive
    flurry = [PUNCH, mirror_arms(PUNCH), KICK, PUNCH_HARD, mirror_arms(PUNCH), KICK_HIGH, PUNCH, OVERHEAD_DOWN]
    if arch == "grappler":
        flurry = [THROW_GRAB, OVERHEAD_UP, OVERHEAD_DOWN, THROW_GRAB, OVERHEAD_UP, OVERHEAD_DOWN, CHARGE, OVERHEAD_DOWN]
    A[3110] = [(f, 5, ("handr", "handl", "footr", "elbr"), "") for f in flurry] + [(lerp_pose(STAND, CROUCH, 0.5), 4, None, ""), (UPPER, 8, None, ""), (JUMP_UP, 10, None, ""), (DIVE, 12, None, ""),
                                                    (lerp_pose(STAND, CROUCH, 0.6), 30, None, "")]
    A[3190] = [FX("banner", -1)]
    A[3191] = [FX("stamp", -1)]
    A[3192] = [FX("burst", 2, frame=i) for i in range(8)]
    A[3193] = [FX("dust", 3, frame=i) for i in range(6)]
    A[3194] = [FX("spark", 2, frame=i) for i in range(6)]
    # unique finishers (finisher_style): effect sprites and wind-ups
    A[3200] = [FX("slashx", 2, frame=i) for i in range(7)]
    A[3210] = [FX("arc", 2, frame=i) for i in range(6)]
    A[3220] = [FX("bolt", 2, frame=i) for i in range(8)]
    A[3230] = [FX("quake", 2, frame=i) for i in range(14)]
    A[3270] = [FX("crater", 4 if i < 8 else 5, frame=i) for i in range(12)]
    A[3272] = [FX("debris", 3, frame=i) for i in range(10)]
    A[3274] = [FX("finish", 3 if i < 16 else 4, frame=i) for i in range(21)]
    A[3276] = [FX("rival", 3 if i < 40 else 4, frame=i) for i in range(48)]
    A[3240] = [FX("arrowdown", 4, clsn1=(-9, -34, 9, 34), clsn2=(-9, -34, 9, 34))]
    A[3250] = [FX("pillar", 3, clsn1=(-24, -250, 24, 0), clsn2=(-24, -250, 24, 0), frame=i) for i in range(4)]
    if fstyle in ("light_pillar", "arrow_rain"):
        A[3100] = [(lerp_pose(STAND, CROUCH, 0.6), 12, None, ""), (lerp_pose(CROUCH, UPPER, 0.5), 6, None, ""), (UPPER, 60, None, ""), (lerp_pose(UPPER, STAND, 0.5), 16, None, "")]
    # parry stance / success, rage banner, rage art banner, rage embers, parry flash
    PARRY = lerp_pose(GUARD, pose(head=(4, 112), neck=(4, 98), shr=(14, 96), elbr=(28, 104), handr=(36, 116), shl=(2, 94), elbl=(16, 98), handl=(26, 108)), 0.8)
    A[700] = [(PARRY, -1, None, "")]
    A[710] = [(lerp_pose(PARRY, STAND, 0.3), -1, None, "")]
    A[3290] = [FX("label", 3, frame=i) for i in range(12)]
    A[3291] = [FX("label2", -1)]
    A[3292] = [FX("ember", 3, frame=i) for i in range(6)]
    A[3295] = [FX("parry", 2, frame=i) for i in range(8)]
    # ── get-hit / fall / lie-down (required by the engine's common states) ──
    # Durations follow MUGEN's reference character (KFM): common1 waits for
    # AnimTime = 0 in 5030, 5035, 5040, 5050, 5100 and 5110, so those must be
    # finite. An infinite (-1) frame there leaves a fighter stuck (e.g. never
    # getting up after a knockdown). Only "hold" poses (5005, 5015, 5025, 5070,
    # 5080, 5160, 5200 tail) end in -1, as in the reference.
    def F(*pairs): return [(p, t, None, "") for p, t in pairs]
    HH, HL, LIEISH = HIT_HIGH, HIT_LOW, lerp_pose(FALL, LIE, 0.6)
    # high hit: the head and shoulders are knocked back, the arms whip, the body recovers
    kh = {"head": (-4.5, 1.0), "neck": (-3.2, 0.6), "shl": (-2.6, 1.2), "shr": (-2.6, 1.2), "elbl": (-1.5, 2.2), "elbr": (-1.5, 2.2),
          "handl": (-1.0, 3.0), "handr": (-1.0, 3.0), "hip": (-0.8, 0)}
    hh = ragdoll([(HH, 3), (HH, 6), (lerp_pose(HH, STAND, 0.5), 9), (STAND, 10)], kick=kh, start=lerp_pose(STAND, HH, 0.65))
    f0, f1, f2 = rag_frames(hh, [(8, 3, False), (10, 2, False), (10, 2, False)])
    A[5000], A[5001], A[5002] = F(*f0), F(*f1), F(*f2)
    A[5005] = F(*rag_frames(hh, [(8, 3, True)])[0])
    # low hit: folds at the waist, arms swing forward
    kl = {"head": (4.0, -3.4), "neck": (3.2, -2.8), "shl": (2.4, -2.4), "shr": (2.4, -2.4), "elbl": (3.0, -1.6), "elbr": (3.0, -1.6),
          "handl": (4.0, -1.2), "handr": (4.0, -1.2), "hip": (-1.8, -0.4)}
    hl = ragdoll([(HL, 3), (HL, 9), (lerp_pose(HL, STAND, 0.5), 12), (STAND, 17)], kick=kl, start=lerp_pose(STAND, HL, 0.7))
    f0, f1, f2 = rag_frames(hl, [(10, 3, False), (15, 2, False), (16, 2, False)])
    A[5010], A[5011], A[5012] = F(*f0), F(*f1), F(*f2)
    A[5015] = F(*rag_frames(hl, [(10, 3, True)])[0])
    A[5020] = F((dict(CROUCH, head=(-4, 66), neck=(-2, 56)), 5), (CROUCH, 5))
    A[5021] = F((CROUCH, 5), (CROUCH, 5))
    A[5022] = F((CROUCH, 5), (CROUCH, 5))
    A[5025] = F((dict(CROUCH, head=(-4, 66), neck=(-2, 56)), 1), (CROUCH, -1))
    # launched: thrown back off the feet, limbs trailing (5030 -> 5035 -> airborne 5050)
    kf = {"head": (-5.0, 2.0), "neck": (-3.6, 1.6), "shl": (-3.0, 2.0), "shr": (-3.0, 2.0), "handl": (-2.0, 4.5), "handr": (-2.0, 4.5),
          "elbl": (-2.2, 3.4), "elbr": (-2.2, 3.4), "kneel": (2.0, 2.4), "kneer": (2.4, 2.8), "footl": (3.0, 3.4), "footr": (3.4, 3.8)}
    fl = ragdoll([(lerp_pose(HH, FALL, 0.4), 4), (FALL, 8), (FALL, 14)], kick=kf, start=HH, damp=0.84)
    f30, f35 = rag_frames(fl, [(5, 2, False), (11, 3, False)])
    A[5030], A[5035] = F(*f30), F(*f35)
    # in the air: limp, the arms and legs flail in a loop (starts where the launch ended)
    end = fl[15]
    def flail(ph):
        s, c = math.sin(ph), math.cos(ph)
        return dict(FALL, handl=(FALL["handl"][0] - 4 * s, FALL["handl"][1] + 6 * c), handr=(FALL["handr"][0] + 3 * c, FALL["handr"][1] + 5 * s),
                    elbl=(FALL["elbl"][0] - 2 * s, FALL["elbl"][1] + 3 * c), elbr=(FALL["elbr"][0] + 2 * c, FALL["elbr"][1] + 3 * s),
                    footl=(FALL["footl"][0] + 4 * c, FALL["footl"][1] + 5 * s), footr=(FALL["footr"][0] - 3 * s, FALL["footr"][1] + 4 * c),
                    kneel=(FALL["kneel"][0] + 2 * c, FALL["kneel"][1] + 2 * s), head=(FALL["head"][0] - 1.5 * s, FALL["head"][1] + 1.5 * c))
    A[5050] = F((lerp_pose(end, flail(0), 0.5), 3), (flail(0), 3), (flail(1.6), 3), (flail(3.1), 3))
    A[5051] = F((flail(0), 3), (flail(3.1), 3))
    A[5040] = F(*[(lerp_pose(FALL, JUMP_DOWN, i / 7), t) for i, t in enumerate((3, 3, 3, 3, 4, 4, 4, 4))])
    A[5070] = F((lerp_pose(HL, FALL, 0.4), 5), (lerp_pose(HL, FALL, 0.7), 5), (FALL, -1))
    A[5080] = F((lerp_pose(HH, FALL, 0.5), 4), (FALL, 4), (FALL, -1))
    A[5090] = F((lerp_pose(HL, FALL, 0.6), 7))
    # hitting the floor: the body slams down, the limbs slap and bounce, then settle flat
    kd = {k: (0.8, -5.0) for k in FALL}
    kd.update(handl=(1.5, -7.5), handr=(1.5, -7.5), footl=(-0.5, -7.0), footr=(-0.5, -7.0), head=(0.5, -6.5))
    bd = ragdoll([(LIEISH, 3), (lerp_pose(LIEISH, LIE, 0.5), 6), (LIE, 6), (LIE, 6)], kick=kd, start=FALL, floor=True, damp=0.78)
    b0, b1 = rag_frames(bd, [(3, 1, False), (6, 2, False)])
    A[5100], A[5101] = F(*b0), F(*b1)
    settle = bd[-1]
    A[5110] = F((settle, 1))
    A[5150] = F((settle, 1))
    A[5170] = F(*b0)
    A[5160] = F((FALL, -1))
    # getting up: push off the floor, rise with a little overshoot, settle into the stance
    gu = ragdoll([(lerp_pose(settle, CROUCH, 0.35), 4), (CROUCH, 4), (lerp_pose(CROUCH, STAND, 0.6), 3), (STAND, 4)], start=settle, damp=0.74)
    A[5120] = F(*rag_frames(gu, [(14, 4, False)])[0])
    A[5200] = F((lerp_pose(FALL, CROUCH, 0.5), 3), (CROUCH, 4), (lerp_pose(CROUCH, STAND, 0.5), 4), (STAND, -1))
    A[5210] = F(*[(lerp_pose(FALL, JUMP_DOWN, i / 7), t) for i, t in enumerate((3, 3, 3, 3, 4, 4, 4, 4))])
    A[5300] = F(*[(lerp_pose(STAND, HL, 0.3 + 0.2 * (i % 2)), 8) for i in range(6)])   # dizzy (loops)
    A[5900] = [(STAND, 2, None, "")]
    return A

HEXFX = {3400: "claw", 3420: "fangs", 3421: "lifestream", 3430: "wings", 3431: "wingbeat"}     # effect animations of a fighter with "magic": "hex" (tools/hexfx.py)

def mirror_arms(p):
    q = dict(p)
    for a, b in (("shl", "shr"), ("elbl", "elbr"), ("handl", "handr")): q[a], q[b] = p[b], p[a]
    return q

# ─────────────────────────────────────────────────────────────────────────
# 3. Writers: SFFv2 (PNG32), AIR, CMD, CNS, DEF
# ─────────────────────────────────────────────────────────────────────────
# Body sprites (solid painted figures) are stored as 256-colour PNGs, the colours picked for each one (palette8.py):
# about a third of the size, and the painting keeps its hues. The engine decodes every
# PNG sprite to full colour when it loads (format 12), so nothing changes in the game.
# Soft sprites (glows, auras, smoke: lots of see-through pixels) get a palette made for light
# (palette8.soft), about 30% of the size. The select-screen portraits (groups 9000 to 19999)
# stay full colour. SPRITE_COLORS=0 turns this off.
SPRITE_COLORS = int(os.environ.get("SPRITE_COLORS", "256"))

def _sprite_png(g, img):
    buf = io.BytesIO(); img.save(buf, "PNG", optimize=True); png = buf.getvalue()
    if SPRITE_COLORS <= 0 or 9000 <= g < 20000 or img.mode != "RGBA" or img.width * img.height < 64:
        return png
    import numpy as np
    a = np.asarray(img.getchannel("A"))
    vis = int((a > 0).sum())
    import palette8
    if vis == 0: return png
    if int(((a > 0) & (a < 250)).sum()) > 0.2 * vis:
        p2 = palette8.soft(img, SPRITE_COLORS); return p2 if len(p2) < len(png) else png
    q = palette8.reduce(img, SPRITE_COLORS)
    b2 = io.BytesIO(); q.save(b2, "PNG", optimize=True); p2 = b2.getvalue()
    return p2 if len(p2) < len(png) else png

def write_sffv2(path, sprites, palette=None):
    """sprites: list of (group, number, PIL RGBA image, axis_x, axis_y). Format 12 = PNG32."""
    pal = palette or [(i, i, i, 255) for i in range(256)]
    datas = []
    for g, n, img, ax, ay in sprites:
        png = _sprite_png(g, img)
        datas.append((g, n, img.size, ax, ay, png))
    hdr_size = 512
    spr_hdr_off = hdr_size
    pal_hdr_off = spr_hdr_off + 28 * len(datas)
    ldata_off = pal_hdr_off + 16          # one palette node
    # palette data first in ldata
    pal_bytes = b"".join(struct.pack("<4B", *c) for c in pal)
    ldata = bytearray(pal_bytes)
    nodes = bytearray()
    for g, n, (w, h), ax, ay, png in datas:
        off = len(ldata)
        ldata += struct.pack("<I", len(png)) + png
        nodes += struct.pack("<HHHHhhHBBIIHH", g, n, w, h, ax, ay, 0, 12, 32, off, len(png) + 4, 0, 0)
    pal_node = struct.pack("<HHHHII", 1, 1, 256, 0, 0, len(pal_bytes))
    head = bytearray(b"ElecbyteSpr\x00")
    head += struct.pack("<4B", 1, 0, 0, 2)          # verlo3, verlo2, verlo1, verhi  → 2.0.0.1
    head += struct.pack("<I", 0)
    head += struct.pack("<4I", 0, 0, 0, 0)
    head += struct.pack("<IIII", spr_hdr_off, len(datas), pal_hdr_off, 1)
    head += struct.pack("<II", ldata_off, len(ldata))
    head += struct.pack("<II", 0, 0)                 # tdata offset/len
    head += bytes(hdr_size - len(head))
    with open(path, "wb") as f:
        f.write(head); f.write(nodes); f.write(pal_node); f.write(ldata)

def write_air(path, table, frame_index, name, style=None, boxes=None, fxscale=1.0):
    lines = [f"; {name} — animation data generated by charforge (QuantumAI Arena)", "; Poses are placeholders; boxes are real.", ""]
    for no in sorted(table):
        frames = table[no]
        lines.append(f"[Begin Action {no}]")
        for i, fr in enumerate(frames):
            p, ticks, c1, flags = fr[:4]
            fx = fr[4] if len(fr) > 4 else None
            g, n = frame_index[(no, i)]
            if fx is not None:   # effect sprite: explicit boxes (or none)
                for kind, box in (("Clsn1", fx["clsn1"]), ("Clsn2", fx["clsn2"])):
                    if box:
                        # projectile boxes are scaled by the character's [Size] scale, sprites are not
                        b = [round(v * (1 if fx.get("raw") else fxscale)) for v in box]
                        lines.append(f"{kind}: 1"); lines.append(f" {kind}[0] = {b[0]},{b[1]},{b[2]},{b[3]}")
                # effect sprites are drawn at fx["res"] px per unit; the frame scales them back
                sc = round(1 / fx.get("res", FX_SCALE), 6)
                lines.append(f"{g},{n},0,0, {ticks}, {flags or ''}, , {sc}, {sc}")
                continue
            if boxes is not None:     # painted rig: boxes measured on the rig, in sprite pixels
                hurt, atk = boxes[(no, i)]
                if c1 and atk:
                    x1, y1, x2, y2 = atk
                    lines.append("Clsn1: 1"); lines.append(f" Clsn1[0] = {x1:.0f},{y1:.0f},{x2:.0f},{y2:.0f}")
                x1, y1, x2, y2 = hurt
                lines.append("Clsn2: 1"); lines.append(f" Clsn2[0] = {x1:.0f},{y1:.0f},{x2:.0f},{y2:.0f}")
                lines.append(f"{g},{n},0,0, {ticks}" + (f", {flags}" if flags else ""))
                continue
            if c1:
                x1, y1, x2, y2 = limb_box(p, c1, style=style)
                lines.append("Clsn1: 1"); lines.append(f" Clsn1[0] = {x1:.0f},{y1:.0f},{x2:.0f},{y2:.0f}")
            x1, y1, x2, y2 = figure_box(p)
            lines.append("Clsn2: 1"); lines.append(f" Clsn2[0] = {x1:.0f},{y1:.0f},{x2:.0f},{y2:.0f}")
            lines.append(f"{g},{n},0,0, {ticks}" + (f", {flags}" if flags else ""))
        lines.append("")
    open(path, "w").write("\n".join(lines))

# Combo system — tiers for chains ("magic series": light > medium > heavy)
LIGHTS, MEDIUMS, HEAVIES = (200, 230, 400, 430), (210, 240, 410, 440), (220, 250, 420, 450)
def _in(states): return "(" + " || ".join(f"stateno = {x}" for x in states) + ")"
GROUND_NORMALS = "(stateno = [200,270] || stateno = [400,450])"
SPECIALS = "(stateno = 1000 || stateno = 1100 || stateno = 1200)"

def write_cmd(path, spec):
    arch = spec["archetype"]; m = spec["moves"]
    s1, s2, s3, sup, fin, combo = m["special1"], m["special2"], m["special3"], m["super"], m["finisher"], m["combo"]
    out = [f"; {spec['name']} command file — charforge", "",
           "[Remap]", "x = x", "y = y", "z = z", "a = a", "b = b", "c = c", "s = s", "",
           "[Defaults]", "command.time = 15", "command.buffer.time = 1", ""]
    def cmd(name, c, t=15): out.extend(["[Command]", f'name = "{name}"', f"command = {c}", f"time = {t}", ""])
    for k in "abc": cmd(fin["name"], f"~D, DF, F, D, DF, F, {k}", 30)
    for k in "xyz": cmd(sup["name"], f"~D, DF, F, D, DF, F, {k}", 30)
    for k in "xyz": cmd(s1["name"], f"~D, DF, F, {k}")
    for k in "abc": cmd(s2["name"], *((f"~D, DB, B, {k}",) if arch != "grappler" else (f"~F, DF, D, DB, B, {k}", 22)))      # a half circle takes longer to turn
    for k in "xyz": cmd(s3["name"], f"~D, DB, B, {k}")
    if m.get("special4"):
        for k in "abc": cmd(m["special4"]["name"], f"~D, DF, F, {k}")
        cmd("m_s4", "~D, DF, w", 15)
    if m.get("special5"):
        for k in "abc": cmd(m["special5"]["name"], f"~D, DB, B, {k}")
        cmd("m_s5", "~D, DB, w", 15)
    # EX specials: the same motion with two buttons (costs half a bar); modern controls: Special + Light Kick
    cmd("ex1", "~D, DF, F, x+y", 18); cmd("ex1", "~D, DF, F, y+z", 18)
    cmd("ex2", "~D, DB, B, a+b", 18) if arch != "grappler" else cmd("ex2", "~F, DF, D, DB, B, a+b", 24)
    cmd("ex3", "~D, DB, B, x+y", 18)
    cmd("ex4", "~D, DF, F, a+b", 18)
    cmd("m_ex", "w+a", 1)
    cmd("throw", "/$F, x+y", 1); cmd("throw", "/$B, x+y", 1); cmd("throw", "d", 1)   # d = Throw button
    cmd("recovery", "x+y", 1)
    for k in "xyzabc": cmd(k, k, 1)
    cmd("FF", "F, F", 14); cmd("BB", "B, B", 14)
    cmd("holdfwd", "/$F", 1); cmd("holdback", "/$B", 1); cmd("holdup", "/$U", 1); cmd("holddown", "/$D", 1)
    cmd("start", "s", 1)
    # Modern controls: one Special button (w) — alone / fwd / back / down, down-down for the finisher
    cmd("m_fin", "~D, D, w", 20); cmd("m_sup", "/$D, w", 1); cmd("m_s2", "/$F, w", 1); cmd("m_s3", "/$B, w", 1); cmd("m_s1", "w", 1)
    # Parry (two mediums), Rage Art (two heavies, while in Rage), tag Assist (two lights)
    cmd("parry", "y+b", 1); cmd("rageart", "z+c", 1); cmd("assist", "x+a", 1)
    cmd("itembtn", "d", 1)   # Brawl Room items: the Throw button picks up / throws
    # Power Charge (hold LK+MK) and Quantum Step (MK+HK, hold back to step back)
    cmd("charge", "a+b", 1); cmd("holda", "/a", 1); cmd("holdb", "/b", 1)
    cmd("qstep", "b+c", 1)
    out.append("[Statedef -1]"); out.append("")
    # Brawl Room items (stage brawlkit hands items over through map arena_hold; see tools/brawlforge.py)
    out.extend(["[State -1, item: pick up]", "type = MapSet", 'triggerall = command = "itembtn"', "triggerall = roundstate = 2",
                "trigger1 = map(arena_near) > 0 && map(arena_hold) = 0", 'map = "arena_pick"', "value = 6", "",
                "[State -1, item: throw]", "type = ChangeState", "value = ifelse(statetype = A, 7410, 7400)",
                'triggerall = command = "itembtn"', "triggerall = roundstate = 2", "trigger1 = map(arena_hold) > 0 && ctrl", "",
                "[State -1, AI item: throw]", "type = ChangeState", "value = ifelse(statetype = A, 7410, 7400)",
                "triggerall = AILevel > 0 && roundstate = 2 && map(arena_hold) > 0 && ctrl",
                "trigger1 = p2bodydist x > 10 && p2bodydist x < 170 && random < 25 * AILevel", ""])
    def change(st, cmdname, trig, extra=""):
        out.extend([f"[State -1, {st}]", "type = ChangeState", f"value = {st}", f'triggerall = command = "{cmdname}"', "triggerall = roundstate = 2"] + trig + ([extra] if extra else []) + [""])
    # AI: Ikemen's AILevel — random per-frame chance, scaled by level
    def ai(st, prob, trig, extra=None):
        out.extend([f"[State -1, AI {st}]", "type = ChangeState", f"value = {st}", "triggerall = AILevel > 0", f"triggerall = random < {prob} * AILevel", "triggerall = roundstate = 2"] + trig + ([extra] if extra else []) + [""])
    cancel_into_super = [f"trigger2 = {GROUND_NORMALS} && movecontact", f"trigger3 = {SPECIALS} && movehit"]
    # Finisher (3 bars) and Super (1 bar): from neutral, or cancelled from a normal or a special that hit
    change(3100, fin["name"], ["triggerall = power >= 3000", "trigger1 = statetype != A && ctrl"] + cancel_into_super)
    change(3000, sup["name"], ["triggerall = power >= 1000", "trigger1 = statetype != A && ctrl"] + cancel_into_super)
    # Rage Art: once per round while in Rage (life <= 25%), free, cancels like a super
    change(3050, "rageart", ["triggerall = var(20) = 1 && var(21) = 0", "trigger1 = statetype != A && ctrl"] + cancel_into_super)
    # Modern controls (same moves, one button)
    one_grenade = "triggerall = NumHelper(1410) = 0 && NumHelper(1411) = 0"
    if m.get("special5"):      # ahead of Down + Special (the Super): its motion ends with Down held too
        change(1400, "m_s5", [one_grenade, "trigger1 = statetype != A && ctrl", f"trigger2 = {GROUND_NORMALS} && movecontact"])
    change(3100, "m_fin", ["triggerall = power >= 3000", "trigger1 = statetype != A && ctrl"] + cancel_into_super)
    change(3000, "m_sup", ["triggerall = power >= 1000", "trigger1 = statetype != A && ctrl"] + cancel_into_super)
    hexed = ["triggerall = NumHelper(1310) = 0"] if (m.get("special4") or {}).get("kind") == "hex" else []      # one circle at a time
    if m.get("special4"):
        change(1300, "m_s4", hexed + ["trigger1 = statetype != A && ctrl", f"trigger2 = {GROUND_NORMALS} && movecontact"])
    for st, name in ((1100, "m_s2"), (1200, "m_s3"), (1000, "m_s1")):
        change(st, name, ["trigger1 = statetype != A && ctrl", f"trigger2 = {GROUND_NORMALS} && movecontact"])
    # Parry: on the ground, from neutral (throws beat it)
    change(700, "parry", ["trigger1 = statetype != A && ctrl"])
    # Quantum Step (back first: hold back), Power Charge
    change(198, "qstep", ['triggerall = command = "holdback"', "trigger1 = statetype = S && ctrl"])
    change(197, "qstep", ["trigger1 = statetype = S && ctrl"])
    change(195, "charge", ["trigger1 = statetype = S && ctrl"])
    ai(195, 1, ["trigger1 = statetype = S && ctrl && P2BodyDist X > 160 && Power < PowerMax && P2MoveType != A"])
    ai(197, 1, ["trigger1 = statetype = S && ctrl && P2BodyDist X > 110 && P2StateType = S && P2MoveType = A"])
    # Assist (Tag mode): the benched partner jumps in for one move
    out.extend(["[State -1, assist call]", "type = MapSet", 'map = "arena_assist"', "value = 1", "redirectid = partner, ID",
                'triggerall = command = "assist" || (AILevel > 0 && random < 3 * AILevel && p2bodydist x < 140)',
                "triggerall = roundstate = 2 && TeamMode = Tag && NumPartner >= 1 && movetype != H",
                'triggerall = map(arena_assist_cd) <= 0',
                "trigger1 = partner, alive && partner, stateno = 6565611", ""])
    out.extend(["[State -1, assist cooldown]", "type = MapSet", 'map = "arena_assist_cd"', "value = 360",
                "triggerall = roundstate = 2 && TeamMode = Tag && NumPartner >= 1",
                "trigger1 = map(arena_assist_cd) <= 0 && partner, map(arena_assist) = 1", ""])
    # Specials: from neutral or cancelled from any ground normal on contact
    if m.get("special4"):
        if m["special4"].get("kind") == "heal":   # healing costs half a power bar and can't be cancelled into
            change(1300, m["special4"]["name"], ["triggerall = power >= 500", "trigger1 = statetype != A && ctrl"])
        else:
            change(1300, m["special4"]["name"], hexed + ["trigger1 = statetype != A && ctrl", f"trigger2 = {GROUND_NORMALS} && movecontact"])
    if (m.get("special4") or {}).get("kind") == "pistol":      # in the air: light kick shoots straight ahead, the other two shoot down; one shot a jump
        once = "triggerall = NumProjID(1370) = 0 && var(33) = 0"
        for key, st in (("a", 1370), ("b", 1375), ("c", 1375)): change(st, m["special4"]["name"], [f'triggerall = command = "{key}"', once, "trigger1 = statetype = A && ctrl", f"trigger2 = {_in((600, 610, 630, 640))} && movecontact"])
        change(1375, "m_s4", [once, "trigger1 = statetype = A && ctrl", f"trigger2 = {_in((600, 610, 630, 640))} && movecontact"])
        ai(1370, 2, [once, "trigger1 = statetype = A && ctrl && p2bodydist x > 50 && p2statetype = A"]); ai(1375, 2, [once, "trigger1 = statetype = A && ctrl && p2bodydist x > 40 && p2bodydist x < 150 && p2statetype != A && Pos Y < -45"])
    for st, name in ((1200, s3["name"]), (1100, s2["name"]), (1000, s1["name"])):
        change(st, name, ["trigger1 = statetype != A && ctrl", f"trigger2 = {GROUND_NORMALS} && movecontact"])
    if m.get("special5"):      # after the half-circle throw, whose motion ends the same way
        change(1400, m["special5"]["name"], [one_grenade, "trigger1 = statetype != A && ctrl", f"trigger2 = {GROUND_NORMALS} && movecontact"])
        ai(1400, 2, [one_grenade, "trigger1 = statetype != A && ctrl && p2bodydist x > 60 && p2bodydist x < 230"])
    change(800, "throw", ["triggerall = statetype = S && ctrl", "triggerall = map(arena_hold) = 0 && map(arena_near) = 0",
                          "trigger1 = p2bodydist x < 12 && p2statetype != A && p2movetype != H"])
    # Signature combo: standing MP that connects, then HK
    change(270, "c", ["trigger1 = stateno = 210 && movecontact"])
    # Launcher jump-cancel: crouching HP that hits, then Up → jump and keep comboing in the air
    out.extend(["[State -1, launcher jump cancel]", "type = ChangeState", "value = 40", "ctrl = 1", 'triggerall = command = "holdup"', "triggerall = roundstate = 2",
                "trigger1 = stateno = 420 && movehit", ""])
    # Overhead: forward + MP (must be blocked standing)
    change(260, "y", ['triggerall = command = "holdfwd"', 'triggerall = command != "holddown"', "trigger1 = statetype = S && ctrl"])
    # Chains: light > medium > heavy, crouching or standing, on hit or block
    def chain_from(tier):
        if tier == 0: return _in(LIGHTS)
        if tier == 1: return _in(LIGHTS)
        return _in(LIGHTS + MEDIUMS)
    for st, key, tier in ((220, "z", 2), (250, "c", 2), (210, "y", 1), (240, "b", 1), (200, "x", 0), (230, "a", 0)):
        change(st, key, ['triggerall = command != "holddown"', "trigger1 = statetype = S && ctrl", f"trigger2 = {chain_from(tier)} && movecontact"]
               + (["trigger3 = stateno = 200 && time > 5"] if st == 200 else []))
    for st, key, tier in ((420, "z", 2), (450, "c", 2), (410, "y", 1), (440, "b", 1), (400, "x", 0), (430, "a", 0)):
        change(st, key, ['triggerall = command = "holddown"', "trigger1 = statetype = C && ctrl", f"trigger2 = {chain_from(tier)} && movecontact"]
               + (["trigger3 = stateno = 400 && time > 5"] if st == 400 else []))
    # Air: light punch/kick > the other light > heavies
    change(610, "z", ["trigger1 = statetype = A && ctrl", "trigger2 = (stateno = 600 || stateno = 630) && movecontact"])
    change(640, "c", ["trigger1 = statetype = A && ctrl", "trigger2 = (stateno = 600 || stateno = 630 || stateno = 610) && movecontact"])
    change(630, "a", ["trigger1 = statetype = A && ctrl", "trigger2 = stateno = 600 && movecontact"]); change(630, "b", ["trigger1 = statetype = A && ctrl", "trigger2 = stateno = 600 && movecontact"])
    change(600, "x", ["trigger1 = statetype = A && ctrl"]); change(600, "y", ["trigger1 = statetype = A && ctrl"])
    change(100, "FF", ["trigger1 = statetype = S && ctrl"]); change(105, "BB", ["trigger1 = statetype = S && ctrl"])
    # ── AI ──
    fin_range = 260 if arch == "zoner" else 70
    ai(3100, 4, ["triggerall = power >= 3000", f"trigger1 = statetype != A && ctrl && p2bodydist x < {fin_range} && p2statetype != A"])
    ai(3000, 2, ["triggerall = power >= 1000", "trigger1 = statetype != A && ctrl && p2bodydist x < 60"])
    ai(3050, 6, ["triggerall = var(20) = 1 && var(21) = 0", "trigger1 = statetype != A && ctrl && p2bodydist x < 60"])
    ai(700, 3, ["trigger1 = statetype != A && ctrl && p2movetype = A && p2bodydist x < 50"])
    shot = arch == "zoner" or s1.get("kind") == "projectile"
    ai(1000, 3, ["trigger1 = statetype != A && ctrl && p2bodydist x < " + ("200" if arch == "zoner" else "230 && p2bodydist x > 55" if shot else "40")])
    ai(1100, 3, ["trigger1 = statetype != A && ctrl && p2bodydist x < 90"])
    if m.get("special4"):
        if m["special4"].get("kind") == "heal":
            ai(1300, 3, ["triggerall = power >= 500 && life < lifemax * 6 / 10", "trigger1 = statetype != A && ctrl && p2bodydist x > 110"])
        else:
            ai(1300, 2, hexed + ["trigger1 = statetype != A && ctrl && p2bodydist x > 90 && NumProjID(1300) = 0"])
    if s3.get("kind") in ("bite", "shear"):
        ai(1200, 5, ["trigger1 = statetype != A && ctrl && p2bodydist x < 14 && p2statetype != A && p2statetype != L && p2movetype != H"])
        ai(1200, 4, ["trigger1 = statetype != A && ctrl && life < lifemax / 2 && p2bodydist x < 14 && p2statetype != A && p2statetype != L && p2movetype != H"])
    else: ai(1200, 1, ["trigger1 = statetype != A && ctrl && p2bodydist x " + ("> 100 && NumProjID(1200) = 0" if arch == "balanced" and s3.get("kind") != "lunge" else ("> 140" if arch == "zoner" else "< 110"))])
    ai(800, 4, ["trigger1 = statetype = S && ctrl && p2bodydist x < 12 && p2statetype != A"])
    # AI combos: keep going while the hits land
    ai(3000, 40, ["triggerall = power >= 1000", f"trigger1 = {SPECIALS} && movehit"])
    ai(1000 if not shot else 1100, 70, [f"trigger1 = {_in(HEAVIES)} && movehit"])
    ai(270, 70, ["trigger1 = stateno = 210 && movehit"])
    ai(220, 70, [f"trigger1 = {_in(MEDIUMS[:2])} && movehit"])
    ai(210, 70, [f"trigger1 = {_in(LIGHTS[:2])} && movehit"])
    ai(410, 60, [f"trigger1 = {_in(LIGHTS[2:])} && movehit"])
    ai(450, 60, [f"trigger1 = {_in(MEDIUMS[2:])} && movehit"])
    ai(640, 70, ["trigger1 = (stateno = 600 || stateno = 630) && movehit"])
    for st in (200, 210, 230, 240, 220, 250): ai(st, 6, ["trigger1 = statetype = S && ctrl && p2bodydist x < 40"])
    ai(260, 2, ["trigger1 = statetype = S && ctrl && p2bodydist x < 35 && p2statetype = C"])
    ai(400, 4, ["trigger1 = statetype = C && ctrl && p2bodydist x < 40"]); ai(430, 4, ["trigger1 = statetype = C && ctrl && p2bodydist x < 50"])
    ai(450, 3, ["trigger1 = statetype = C && ctrl && p2bodydist x < 55"])
    ai(420, 5, ["trigger1 = statetype != A && ctrl && p2statetype = A && p2bodydist x < 50"])   # anti-air
    ai(600, 5, ["trigger1 = statetype = A && ctrl && p2bodydist x < 40"]); ai(630, 5, ["trigger1 = statetype = A && ctrl && p2bodydist x < 50"])
    ai(100, 3, ["trigger1 = statetype = S && ctrl && p2bodydist x > 120"])
    out.extend(["[State -1, AI walk]", "type = ChangeState", "value = 20", "triggerall = AILevel > 0", "triggerall = roundstate = 2", "trigger1 = statetype = S && ctrl && p2bodydist x > 60 && random < 40 * AILevel", ""])
    out.extend(["[State -1, AI guard]", "type = ChangeState", "value = 120", "triggerall = AILevel > 0", "triggerall = roundstate = 2", "trigger1 = statetype != A && ctrl && p2movetype = A && p2bodydist x < 70 && random < 50 * AILevel", ""])
    open(path, "w").write("\n".join(out))

HITDEF = """[State {st}, hit]
type = HitDef
trigger1 = AnimElem = {elem}
attr = {attr}
damage = {dmg}, {gdmg}
animtype = {atype}
guardflag = {gflag}
hitflag = {hflag}
priority = {prio}, Hit
pausetime = {ps}, {ps}
sparkno = {spark}
sparkxy = -6, {sparky}
hitsound = S5, {hs}
guardsound = S6, 0
ground.type = {gtype}
ground.slidetime = {slide}
ground.hittime = {hittime}
ground.velocity = {gvel}
air.velocity = {avel}
air.hittime = {ahit}
{extra}
"""

def hitdef(st, elem, attr, dmg, atype="Light", gflag="MA", hflag="MAF", prio=3, ps=8, spark=0, sparky=-50, hs=0, gtype="High", slide=5, hittime=10, gvel="-4", avel="-1.5,-3", ahit=15, extra="", gdmg=0):
    return HITDEF.format(st=st, elem=elem, attr=attr, dmg=dmg, gdmg=gdmg, atype=atype, gflag=gflag, hflag=hflag, prio=prio, ps=ps, spark=spark, sparky=sparky, hs=hs, gtype=gtype, slide=slide, hittime=hittime, gvel=gvel, avel=avel, ahit=ahit, extra=extra)

def wide_wings(text):
    """Spread wings or a big cloak would hide an opponent standing close: unless he is attacking, such a fighter is
    drawn behind the other one, and his own auras one layer further back again."""
    import re
    text = re.sub(r"(?im)^(sprpriority = )-(\d+)$", lambda m: f"{m[1]}-{int(m[2]) + 1}", text)
    return text.replace("[Statedef -3]\n", """[Statedef -3]

[State -3, opponent in front of the wings]
type = SprPriority
triggerall = stateno < 180 && movetype != A
trigger1 = 1
value = -1
""", 1)

def write_cns(path, spec):
    S = spec; st = spec["stats"]; arch = spec["archetype"]; m = spec["moves"]
    multi2 = arch == "rushdown" or bool(m["special2"].get("multi"))   # 3-hit flurry version of Special 2
    o = []
    o.append(f"""; {S['name']} — constants and states (charforge, QuantumAI Arena)
[Data]
life = {st['life']}
attack = {st['attack']}
defence = {st['defence']}
fall.defence_up = 50
liedown.time = 60
airjuggle = 15
sparkno = 2
guard.sparkno = 40
KO.echo = 0
volume = 0
IntPersistIndex = 60
FloatPersistIndex = 40

[Size]
xscale = {st.get('scale', 1)}
yscale = {st.get('scale', 1)}
ground.back = {st['back']}
ground.front = {st['front']}
air.back = 12
air.front = 12
height = {st['height']}
attack.dist = 160
proj.attack.dist = 90
proj.doscale = 0
head.pos = -5, -{st['height'] + 6}
mid.pos = -5, -{st['height'] // 2}
shadowoffset = 0
draw.offset = 0,0

[Velocity]
walk.fwd = {st['walk']}
walk.back = -{st['walk'] * 0.85:.2f}
run.fwd = {st['run']}, 0
run.back = -{st['run'] * 0.9:.2f}, -3.8
jump.neu = 0, -{st['jump']}
jump.back = -2.55, -{st['jump']}
jump.fwd = 2.5, -{st['jump']}
runjump.back = -2.55, -{st['jump'] - 0.3:.2f}
runjump.fwd = 4, -{st['jump'] - 0.3:.2f}
airjump.neu = 0, -{st['jump'] - 0.3:.2f}
airjump.back = -2.55
airjump.fwd = 2.5
air.gethit.groundrecover = -.15, -3.5
air.gethit.airrecover.mul = .5, .2
air.gethit.airrecover.add = 0, -4.5
air.gethit.airrecover.back = -1
air.gethit.airrecover.fwd = 0
air.gethit.airrecover.up = -2
air.gethit.airrecover.down = 1.5

[Movement]
airjump.num = {st.get('airjumps', 1)}
airjump.height = 35
yaccel = .44
stand.friction = .85
crouch.friction = .82
stand.friction.threshold = 2
crouch.friction.threshold = .05
air.gethit.groundlevel = 25
air.gethit.groundrecover.ground.threshold = -20
air.gethit.groundrecover.groundlevel = 10
air.gethit.airrecover.threshold = -1
air.gethit.airrecover.yaccel = .35
air.gethit.trip.groundlevel = 15
down.bounce.offset = 0, 20
down.bounce.yaccel = .4
down.bounce.groundlevel = 12
down.friction.threshold = .05

[Quotes]
victory1 = "{S['quotes'][0]}"
victory2 = "{S['quotes'][1]}"
victory3 = "{S['quotes'][2]}"
victory4 = "{S['edition_quotes']['divine']}"
victory5 = "{S['edition_quotes']['quantum']}"

;----------------------------------------------------------------------------
; Normals — the four-frame rhythm: wind-up, hit frame (Clsn1 from the AIR), recovery
""")
    def normal(no, dmg, attr, atype, elem=3, stype="S", phys="S", ps=8, gvel="-4", avel="-1.5,-3", hittime=10, slide=5, prio=3, gtype="High", spark=0, extra="", gflag="MA", hflag="MAF", poweradd=10, juggle=1, velset="velset = 0,0"):
        o.append(f"""[Statedef {no}]
type = {stype}
movetype = A
physics = {phys}
juggle = {juggle}
{velset}
ctrl = 0
anim = {no}
poweradd = {poweradd}
sprpriority = 2

{hitdef(no, elem, attr, dmg, atype, gflag, hflag, prio, ps, spark, -st['height'] // 2, 0 if atype == 'Light' else (1 if atype == 'Medium' else 2), gtype, slide, hittime, gvel, avel, 15, extra)}
[State {no}, snd]
type = PlaySnd
trigger1 = Time = 1
value = S1, {0 if atype == 'Light' else 1}

[State {no}, end]
type = ChangeState
trigger1 = AnimTime = 0
value = {0 if stype == 'S' else (11 if stype == 'C' else 50)}
ctrl = 1

""")
    a = st["attack"] / 100
    normal(200, round(23 * a), "S, NA", "Light", ps=8, gvel="-4", hittime=10, poweradd=10)
    normal(210, round(38 * a), "S, NA", "Medium", ps=10, gvel="-5", hittime=13, poweradd=20, prio=3)
    normal(220, round(62 * a), "S, NA", "Hard", ps=12, gvel="-4", avel="-3,-5", hittime=17, slide=6, poweradd=30, prio=4, gtype="High")
    normal(230, round(25 * a), "S, NA", "Light", ps=8, gvel="-4", hittime=11, poweradd=10)
    normal(240, round(40 * a), "S, NA", "Medium", ps=10, gvel="-5.5", hittime=14, poweradd=20)
    normal(250, round(66 * a), "S, NA", "Hard", ps=12, gvel="-4", avel="-3,-6", hittime=17, slide=6, poweradd=30, prio=4, extra="fall = 1\nfall.recover = 1" if arch == "rushdown" else "")
    # crouching: LP, MP, HP (launcher / anti-air), LK (low), MK (low poke), HK (sweep)
    normal(400, round(20 * a), "C, NA", "Light", elem=2, stype="C", phys="C", gvel="-3.5", hittime=9)
    normal(410, round(34 * a), "C, NA", "Medium", elem=2, stype="C", phys="C", gvel="-4.5", hittime=13, poweradd=20)
    normal(420, round(58 * a), "C, NA", "Hard", elem=2, stype="C", phys="C", ps=11, gvel="-1,-7.5", avel="-1,-7.5", hittime=18, poweradd=30, prio=4,
           extra="fall = 1\nfall.recover = 0\nair.fall = 1", juggle=2)
    normal(430, round(18 * a), "C, NA", "Light", elem=2, stype="C", phys="C", gtype="Low", gflag="L", gvel="-3.5", hittime=10)
    normal(440, round(34 * a), "C, NA", "Medium", elem=2, stype="C", phys="C", gtype="Low", gflag="L", gvel="-4.5", hittime=13, poweradd=20)
    normal(450, round(56 * a), "C, NA", "Hard", elem=2, stype="C", phys="C", gtype="Trip", gflag="L", gvel="-2,-3", hittime=16, poweradd=30, prio=4,
           extra="fall = 1\nfall.recover = 0")
    # air: LP/MP, HP (smash), LK/MK, HK — all overheads (block standing)
    normal(600, round(26 * a), "A, NA", "Light", elem=2, stype="A", phys="A", gflag="HA", gvel="-3", avel="-.5,-3", velset="", hittime=10, juggle=2)
    normal(610, round(46 * a), "A, NA", "Hard", elem=2, stype="A", phys="A", gflag="HA", gvel="-5", avel="-2,5", hittime=15, velset="", poweradd=25, juggle=3,
           extra="fall = 1\nfall.recover = 0")
    normal(630, round(34 * a), "A, NA", "Medium", elem=2, stype="A", phys="A", gflag="HA", gvel="-4", avel="-.8,-3", velset="", hittime=12, juggle=2)
    normal(640, round(48 * a), "A, NA", "Hard", elem=2, stype="A", phys="A", gflag="HA", gvel="-6", avel="-4,-4", hittime=16, velset="", poweradd=25, juggle=3,
           extra="fall = 1\nfall.recover = 0")
    # command normal: overhead (forward + MP) — must be blocked standing
    normal(260, round(44 * a), "S, NA", "Medium", elem=3, gflag="HA", gvel="-4", hittime=15, ps=11, poweradd=20, prio=4)
    # signature combo ender (MP > HK): launches into a knockdown
    normal(270, round(64 * a), "S, NA", "Hard", elem=3, ps=12, gvel="-4,-6", avel="-4,-7", hittime=18, poweradd=35, prio=5, juggle=3,
           extra="fall = 1\nfall.recover = 0")
    # throw
    o.append(f"""; ── Throw (800 attempt → 810 execute) ────────────────────────────────────
[Statedef 800]
type = S
movetype = A
physics = S
juggle = 0
velset = 0,0
ctrl = 0
anim = 800
sprpriority = 2

[State 800, grab]
type = HitDef
trigger1 = Time = 0
attr = S, NT
hitflag = M-
priority = 1, Miss
sparkno = -1
p1stateno = 810
p2stateno = 820
guard.dist = 0
fall = 1

[State 800, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

[Statedef 810]
type = S
movetype = A
physics = N
anim = 810
poweradd = 60

[State 810, bind]
type = TargetBind
trigger1 = 1
pos = 22, 0

[State 810, toss]
type = TargetState
trigger1 = AnimElem = 3
value = 821

[State 810, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

[Statedef 820]
type = A
movetype = H
physics = N
velset = 0,0

[State 820, anim]
type = ChangeAnim
trigger1 = Time = 0
value = 5000

[Statedef 821]
type = A
movetype = H
physics = N
velset = 0,0

[State 821, hit]
type = ChangeAnim
trigger1 = Time = 0
value = 5030

[State 821, dmg]
type = LifeAdd
trigger1 = Time = 0
value = -{round(90 * a)}
kill = 1

[State 821, fly]
type = VelSet
trigger1 = Time = 0
x = -{'3.5' if arch == 'grappler' else '2.5'}
y = -{'7' if arch == 'grappler' else '5.5'}

[State 821, fall]
type = SelfState
trigger1 = Time = 1
value = 5050

""")
    # specials
    s1 = m["special1"]; s2 = m["special2"]; sup = m["super"]
    if arch == "zoner" or s1.get("kind") == "projectile":
        o.append(f"""; ── Special 1: {s1['name']} (projectile) ───────────────────────────────
[Statedef 1000]
type = S
movetype = A
physics = S
juggle = 2
velset = 0,0
ctrl = 0
anim = 1000
poweradd = 40
sprpriority = 2

[State 1000, proj]
type = Projectile
trigger1 = AnimElem = 3
projanim = 1050
projhitanim = 1050
projremanim = 1050
projpriority = 2
offset = {shot_x(s1.get('hand', [30, 0])[0])}, -{s1['hand'][1] if 'hand' in s1 else st['height'] // 2}
velocity = {s1.get('speed', 5)}, 0
projremovetime = 90
attr = S, SP
damage = {round(55 * a)}, 5
animtype = Medium
guardflag = MA
hitflag = MAF
priority = 4, Hit
pausetime = 0, 10
sparkno = S3194
sparkxy = 0, 0
hitsound = S5, 1
guardsound = S6, 0
ground.type = High
ground.hittime = 16
ground.velocity = -6
air.velocity = -3, -4
projshadow = 0

[State 1000, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

""")
    else:
        o.append(f"""; ── Special 1: {s1['name']} (rising attack) ────────────────────────────
[Statedef 1000]
type = S
movetype = A
physics = N
juggle = 4
velset = 0,0
ctrl = 0
anim = 1000
poweradd = 50
sprpriority = 2

[State 1000, step]
type = VelSet
trigger1 = AnimElem = 1
x = 6

[State 1000, rise]
type = VelSet
trigger1 = AnimElem = 2
x = 2.2
y = -{'6.5' if arch == 'rushdown' else '5.5'}

[State 1000, grav]
type = VelAdd
trigger1 = AnimElemTime(2) >= 0
y = .4

[State 1000, hit1]
type = HitDef
trigger1 = AnimElem = 2
attr = S, SA
damage = {round(70 * a)}, 8
animtype = Hard
guardflag = MA
hitflag = MAF
priority = 5, Hit
pausetime = 10, 10
sparkno = 1
sparkxy = -6, -{st['height'] - 10}
hitsound = S5, 2
guardsound = S6, 0
ground.type = High
ground.slidetime = 12
ground.hittime = 18
ground.velocity = -3, -8
air.velocity = -2, -9
fall = 1
fall.recover = 0

[State 1000, land]
type = ChangeState
trigger1 = AnimElem = 5, >= 0
trigger1 = Pos y >= 0 && Vel y > 0
value = 1005

""")
    if arch == "grappler":
        o.append(f"""; ── Special 2: {s2['name']} (command grab) ───────────────────────────────
[Statedef 1100]
type = S
movetype = A
physics = S
juggle = 0
velset = 0,0
ctrl = 0
anim = 1100
poweradd = 60
sprpriority = 2

[State 1100, step]
type = VelSet
trigger1 = AnimElem = 1
x = 3

[State 1100, grab]
type = HitDef
trigger1 = AnimElem = 2
attr = S, ST
hitflag = M-
priority = 6, Miss
sparkno = -1
p1stateno = 1110
p2stateno = 820
guard.dist = 0
fall = 1

[State 1100, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

[Statedef 1110]
type = S
movetype = A
physics = N
anim = {815 if s2.get("lift") else 810}
poweradd = 80

{"""[State 1110, bind]
type = TargetBind
trigger1 = AnimElemTime(2) < 0
pos = 22, 0

[State 1110, overhead]
type = TargetState
trigger1 = AnimElem = 2
value = 1122

[State 1110, held]
type = TargetBind
trigger1 = AnimElemTime(2) >= 0 && AnimElemTime(3) < 0
pos = 2, -LIFT_AT

[State 1110, ground shakes]
type = EnvShake
trigger1 = AnimElemTime(3) = 8
time = 16
ampl = 6

[State 1110, dust]
type = Explod
trigger1 = AnimElemTime(3) = 8
anim = 3193
postype = p1
pos = 52, 0
sprpriority = 4
ownpal = 1
""".replace("LIFT_AT", str(s2.get("lift_at", 66))) if s2.get("lift") else """[State 1110, bind]
type = TargetBind
trigger1 = 1
pos = 22, 0
"""}
[State 1110, toss]
type = TargetState
trigger1 = AnimElem = 3
value = 1121

[State 1110, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

{"""[Statedef 1122]
type = A
movetype = H
physics = N
velset = 0,0

[State 1122, anim]
type = ChangeAnim
trigger1 = Time = 0
value = 5160

""" if s2.get("lift") else ""}[Statedef 1121]
type = A
movetype = H
physics = N
velset = 0,0

[State 1121, anim]
type = ChangeAnim
trigger1 = Time = 0
value = 5030

[State 1121, dmg]
type = LifeAdd
trigger1 = Time = 0
value = -{round(150 * a)}
kill = 1

[State 1121, fly]
type = VelSet
trigger1 = Time = 0
x = -4
y = {7 if s2.get("lift") else -8}

[State 1121, fall]
type = SelfState
trigger1 = Time = 1
value = 5050

""")
    else:
        o.append(f"""; ── Special 2: {s2['name']} ────────────────────────────────────────────
[Statedef 1100]
type = S
movetype = A
physics = S
juggle = 3
velset = 0,0
ctrl = 0
anim = 1100
poweradd = 45
sprpriority = 2

[State 1100, dash]
type = VelSet
trigger1 = AnimElem = 1
x = {'5' if multi2 else '2.5'}

[State 1100, stop]
type = VelSet
trigger1 = AnimElem = {'4' if multi2 else '3'}
x = 0

{hitdef(1100, 2, "S, SA", round((48 if multi2 else 75) * a), "Medium" if multi2 else "Hard", "MA", "MAF", 5, 9, 1, -st['height'] // 2, 2, "High", 10, 15, "-5", "-3,-6", 18, "" if multi2 else "fall = 1")}
""")
        if multi2:
            o.append(f"""{hitdef(1100, 3, "S, SA", round(28 * a), "Light", "MA", "MAF", 5, 7, 1, -st['height'] // 2, 1, "High", 6, 12, "-3", "-2,-3", 15, "").replace('[State 1100, hit]', '[State 1100, hit2]')}
{hitdef(1100, 4, "S, SA", round(52 * a), "Hard", "MA", "MAF", 5, 10, 2, -st['height'] // 2, 2, "High", 12, 18, "-7", "-4,-7", 20, "fall = 1").replace('[State 1100, hit]', '[State 1100, hit3]')}
""")
        o.append("""[State 1100, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

""")
    # landing recovery shared by Special 1 and the Super (every archetype)
    o.append("""; ── Landing recovery (after rising attacks / super) ──
[Statedef 1005]
type = S
movetype = I
physics = S
anim = 47
ctrl = 0

[State 1005, pos]
type = PosSet
trigger1 = Time = 0
y = 0

[State 1005, stop the fall]
type = VelSet
trigger1 = Time = 0
y = 0

[State 1005, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

""")
    # ── Special 3 ─────────────────────────────────────────────────────────
    s3 = m["special3"]; fin = m["finisher"]; H = st["height"]
    s4 = m.get("special4")
    if s4 and s4.get("kind") == "rifle":
        # where the muzzle is in the shooting pose: [units forward, fraction of height]
        mx, my = s4.get("muzzle", [70, 0.8])
        shots = "".join(f"""[State 1300, shot {k + 1}]
type = Projectile
trigger1 = AnimElemTime(3) = {k * 5}
projid = 1300
projanim = 1360
projhitanim = 3192
projremanim = 3192
projpriority = 1
offset = {shot_x(mx)}, -{round(H * my)}
velocity = 16, 0
projremovetime = 60
attr = S, SP
damage = {round(26 * a)}, 3
animtype = Light
guardflag = MA
hitflag = MAF
priority = 4, Hit
pausetime = 0, 5
sparkno = S3194
sparkxy = 0, 0
hitsound = S5, 1
guardsound = S6, 0
ground.type = High
ground.hittime = 10
ground.velocity = -2
air.velocity = -2, -3
air.fall = {1 if k == 2 else 0}
projshadow = 0

[State 1300, flash {k + 1}]
type = Explod
trigger1 = AnimElemTime(3) = {k * 5}
anim = 1361
postype = p1
pos = {mx}, -{round(H * my)}
sprpriority = 6
ontop = 1
removetime = 6

[State 1300, kick {k + 1}]
type = PosAdd
trigger1 = AnimElemTime(3) = {k * 5}
x = -1

""" for k in range(3))
        o.append(f"""; ── Special 4: {s4['name']} (rifle: a 3-round burst) ─────────────────────
[Statedef 1300]
type = S
movetype = A
physics = S
juggle = 3
velset = 0,0
ctrl = 0
anim = 1300
poweradd = 45
sprpriority = 2

{shots}[State 1300, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

""")
        s4 = None
    if s4 and s4.get("kind") == "pistol":
        def fires(st, n, elem, muzzle, vel, dmg, angle=0, hit="", kick=-1.5):
            mx, my = muzzle; return f"""[State {st}, shot {n}]
type = Projectile
trigger1 = AnimElem = {elem}
projid = {st}
projanim = 1360
projhitanim = 3192
projremanim = 3192
projpriority = 1
projangle = {angle}
offset = {shot_x(mx)}, -{my}
velocity = {vel}
projremovetime = 60
attr = {"C" if st == 1200 else "A" if st > 1300 else "S"}, SP
damage = {round(dmg * a)}, 3
animtype = Medium
guardflag = {"L" if st == 1200 else "MA"}
hitflag = MAF
priority = 4, Hit
pausetime = 0, 9
sparkno = S3194
sparkxy = 0, 0
hitsound = S5, 1
guardsound = S6, 0
ground.type = {"Low" if st == 1200 else "High"}
ground.hittime = 15
ground.velocity = -4
air.velocity = -3, -3.5
air.fall = 1
projshadow = 0
{hit}
[State {st}, flash {n}]
type = Explod
trigger1 = AnimElem = {elem}
anim = 1361
postype = p1
pos = {mx}, -{my}
angle = {angle}
sprpriority = 6
ontop = 1
ownpal = 1
removetime = 6

[State {st}, report {n}]
type = PlaySnd
trigger1 = AnimElem = {elem}
value = S5, 1

[State {st}, kick {n}]
type = {"PosAdd" if st < 1370 else "VelAdd"}
trigger1 = AnimElem = {elem}
x = {kick}

"""
        mz = s4["muzzles"]; o.append(f"""; ── Special 4: {s4['name']} (pistol: two aimed shots) ─────────────────────
[Statedef 1300]
type = S
movetype = A
physics = S
juggle = 3
velset = 0,0
ctrl = 0
anim = 1300
poweradd = 45
sprpriority = 2

{fires(1300, 1, 3, mz[0], "15, 0", 36)}{fires(1300, 2, 5, mz[1], "15, 0", 42)}[State 1300, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

""")
        for sa, mzz, vel, ang, say in ((1370, mz[2], "14, 0", 0, "straight ahead"), (1375, mz[3], "10.5, 5.4", -27, "down at an angle")):
            o.append(f"""; ── Special 4 in the air: {say} ─────────────────────
[Statedef {sa}]
type = A
movetype = A
physics = A
juggle = 3
ctrl = 0
anim = {sa}
poweradd = 30
sprpriority = 2

[State {sa}, once a jump]
type = VarSet
trigger1 = Time = 0
var(33) = 1

[State {sa}, hangs]
type = VelSet
trigger1 = Time = 0
x = Vel X * .55
y = -1.7

{fires(sa, 1, 2, mzz, vel, 44, ang, kick=-1.1)}[State {sa}, end]
type = ChangeState
trigger1 = AnimElem = 4
value = 50
ctrl = 1

""")
        s4 = None
    if s4 and s4.get("kind") == "fan":        # three arrows off one string: high, straight and low
        ox, oy = s4.get("hand", [34, round(H * 0.6)])
        shots = "".join(f"""[State 1300, arrow {k + 1}]
type = Projectile
trigger1 = AnimElem = 3
projid = 1300
projanim = 1250
projhitanim = 3192
projremanim = 3192
projpriority = 1
projangle = {ang}
offset = {shot_x(ox)}, -{oy}
velocity = {vx}, {vy}
projremovetime = 90
attr = S, SP
damage = {round(34 * a)}, 3
animtype = Medium
guardflag = MA
hitflag = MAF
priority = 4, Hit
pausetime = 0, 8
sparkno = S3194
sparkxy = 0, 0
hitsound = S5, 1
guardsound = S6, 0
ground.type = High
ground.hittime = 15
ground.velocity = -4
air.velocity = -2.5, -4
air.fall = 1
projshadow = 0

""" for k, (vx, vy, ang) in enumerate(((7.4, -1.9, 14.4), (7.7, 0, 0), (7.5, 1.25, -9.5))))
        o.append(f"""; ── Special 4: {s4['name']} (three arrows in a fan) ─────────────────────
[Statedef 1300]
type = S
movetype = A
physics = S
juggle = 3
velset = 0,0
ctrl = 0
anim = 1300
poweradd = 45
sprpriority = 2

{shots}[State 1300, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

""")
        s4 = None
    s5 = m.get("special5")
    if s5:
        hx, hy = s5.get("hand", [50, round(H * 0.8)])      # where the grenade leaves the hand: units forward and up
        o.append(f"""; ── Special 5: {s5['name']} (lobbed; bounces once, then goes off; the button picks the distance) ─────────────────────
[Statedef 1400]
type = S
movetype = A
physics = S
juggle = 4
velset = 0,0
ctrl = 0
anim = 1400
poweradd = 45
sprpriority = 2

[State 1400, distance]
type = VarSet
trigger1 = Time = 0
var(26) = ifelse(AILevel > 0, ifelse(P2BodyDist X < 95, 0, ifelse(P2BodyDist X < 160, 1, 2)), ifelse(command = "c", 2, ifelse(command = "a", 0, 1)))

[State 1400, throw]
type = Helper
trigger1 = AnimElem = 3
helpertype = normal
name = "{s5['name']}"
id = 1410
stateno = 1410
postype = p1
pos = {hx}, -{hy}
ownpal = 1
size.xscale = 1
size.yscale = 1
ownclsnscale = 1

[State 1400, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

[Statedef 1410]
type = A
movetype = I
physics = N
velset = 0,0
ctrl = 0
anim = 1410
sprpriority = 3

[State 1410, toss]
type = VelSet
trigger1 = Time = 0
x = ifelse(root, var(26) = 0, 1.3, ifelse(root, var(26) = 1, 2.6, 4.2))
y = -3.4

[State 1410, gravity]
type = VelAdd
trigger1 = 1
y = .3

[State 1410, touches the ground]
type = VarSet
trigger1 = var(0) = 0 && Vel Y > 0 && Pos Y >= -6
v = 0
value = 1

[State 1410, clink]
type = PlaySnd
trigger1 = var(0) = 1
value = S6, 0
volumescale = 45

[State 1410, bounce place]
type = PosSet
trigger1 = var(0) = 1
y = -6

[State 1410, bounce]
type = VelSet
trigger1 = var(0) = 1
x = Vel X * .5
y = -2.3

[State 1410, bounced]
type = VarSet
trigger1 = var(0) = 1
v = 0
value = 2

[State 1410, goes off]
type = ChangeState
trigger1 = var(0) = 2 && Vel Y > 0 && Pos Y >= -6
trigger2 = Time > 3 && NumEnemy > 0 && P2StateType != L && Abs(P2Dist X) < 18 && P2Dist Y > -6 && P2Dist Y < 130
trigger3 = Time > 120
value = 1411

[Statedef 1411]
type = A
movetype = A
physics = N
juggle = 4
velset = 0,0
ctrl = 0
anim = 1411
sprpriority = 5

[State 1411, off the ground]
type = PosSet
trigger1 = Time = 0
y = ifelse(Pos Y > -40, -40, Pos Y)

[State 1411, blast]
type = HitDef
trigger1 = Time = 0
attr = S, SP
damage = {round(76 * a)}, 8
animtype = Hard
guardflag = MA
hitflag = MAF
priority = 5, Hit
pausetime = 0, 9
sparkno = -1
guard.sparkno = -1
hitsound = S5, 2
guardsound = S6, 0
ground.type = High
ground.slidetime = 14
ground.hittime = 18
ground.velocity = -4, -6.5
air.velocity = -3.5, -6
fall = 1
fall.recover = 1

[State 1411, bang]
type = PlaySnd
trigger1 = Time = 0
value = S5, 2

[State 1411, shake]
type = EnvShake
trigger1 = Time = 0
time = 14
ampl = 5

[State 1411, dust]
type = Explod
trigger1 = Time = 0
anim = 3193
postype = p1
pos = 0, 40
sprpriority = 4
ownpal = 1

[State 1411, end]
type = DestroySelf
trigger1 = AnimTime = 0

""")
    if s4 and s4.get("kind") == "hex":
        o.append(f"""; ── Special 4: {s4['name']} (a circle burns open where the opponent stands; talons of shadow burst out of it) ─────────────────────
[Statedef 1300]
type = S
movetype = A
physics = S
juggle = 3
velset = 0,0
ctrl = 0
anim = 1300
poweradd = 45
sprpriority = 2

[State 1300, circle]
type = Helper
trigger1 = AnimElem = 2
helpertype = normal
name = "{s4['name']}"
id = 1310
stateno = 1310
postype = p1
pos = ifelse(NumEnemy > 0 && Abs(P2Dist X) < 230, P2Dist X, 90), 0
ownpal = 1
size.xscale = 1
size.yscale = 1
ownclsnscale = 1

[State 1300, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

[Statedef 1310]
type = S
movetype = A
physics = N
juggle = 3
velset = 0,0
ctrl = 0
anim = 3410
sprpriority = -2

[State 1310, on the floor]
type = PosSet
trigger1 = Time = 0
y = 0

[State 1310, hum]
type = PlaySnd
trigger1 = Time = 0
value = S20, 0
volumescale = 40

[State 1310, talons]
type = Explod
trigger1 = Time = 19
anim = 3411
postype = p1
pos = 0, 2
sprpriority = 5
ownpal = 1
removetime = -2

[State 1310, burst]
type = PlaySnd
trigger1 = Time = 20
value = S5, 2

[State 1310, tremor]
type = EnvShake
trigger1 = Time = 20
time = 12
ampl = 4

[State 1310, hit]
type = HitDef
trigger1 = Time = 20
attr = S, SP
damage = {round(72 * a)}, 7
animtype = Hard
guardflag = MA
hitflag = MAF
priority = 4, Hit
pausetime = 0, 10
sparkno = S3194
sparkxy = 0, -{round(H * .55)}
hitsound = S5, 2
guardsound = S6, 0
ground.type = High
ground.slidetime = 12
ground.hittime = 20
ground.velocity = -1.2, -7.5
air.velocity = -1, -7
fall = 1
fall.recover = 0

[State 1310, gone]
type = DestroySelf
trigger1 = AnimTime = 0

""")
        s4 = None
    if s4 and s4.get("kind") == "heal":
        heal = int(s4.get("amount", 130))
        o.append(f"""; ── Special 4: {s4['name']} (healing light: +{heal} life, costs half a bar) ─────────────────────
[Statedef 1300]
type = S
movetype = I
physics = S
velset = 0,0
ctrl = 0
anim = 1300
sprpriority = 2

[State 1300, cost]
type = PowerAdd
trigger1 = Time = 0
value = -500

[State 1300, ring]
type = Explod
trigger1 = Time = 0
anim = 3198
postype = p1
pos = 0, 0
sprpriority = 1

[State 1300, aura]
type = Explod
trigger1 = AnimElem = 2
anim = 3196
postype = p1
pos = 0, 0
bindtime = -1
removetime = 30
sprpriority = 3
ontop = 1

[State 1300, motes]
type = Explod
trigger1 = AnimElem = 2
trigger2 = AnimElem = 3
anim = 3199
postype = p1
pos = 0, -{round(H * 0.5)}
sprpriority = 4
ontop = 1

[State 1300, glow]
type = PalFX
trigger1 = AnimElem = 2
time = 30
add = 20, 60, 30
sinadd = 20, 40, 20, 12

[State 1300, heal]
type = LifeAdd
trigger1 = AnimElemTime(3) = 0
trigger2 = AnimElemTime(3) = 10
trigger3 = AnimElemTime(3) = 20
value = {round(heal / 3)}
kill = 0

[State 1300, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

""")
        s4 = None
    if s4:
        beam = s4.get("kind") == "beam"
        own_orb = {"orb", "orb2"} <= set(spec.get("paint", {})) and spec["moves"]["special1"].get("kind") != "projectile"      # two painted projectiles: orb2 is Special 3, orb is this one
        ox, oy = s4.get("hand", [34, round(H * 0.6)])     # where the blast leaves the hands
        bx, by = s4.get("mouth", [26, round(H * 0.8)])     # where the beam starts: units forward and up
        o.append(f"""; ── Special 4: {s4['name']} ({'a beam from ' + s4.get('from', 'the eyes') if beam else 'a fast ki-style blast'}) ─────────────────────
[Statedef 1300]
type = S
movetype = A
physics = S
juggle = 2
velset = 0,0
ctrl = 0
anim = 1300
poweradd = 40
sprpriority = 2

[State 1300, proj]
type = Projectile
trigger1 = AnimElem = 3
projid = 1300
projanim = {1350 if beam else 1050 if own_orb else 1250}
projhitanim = 3192
projremanim = 3192
projpriority = 1
offset = {bx if beam else shot_x(ox)}, -{by if beam else oy}
velocity = {0 if beam else 5.2}, 0
projremovetime = {16 if beam else 120}
projhits = {3 if beam else 1}
projmisstime = {5 if beam else 0}
attr = S, SP
damage = {round((24 if beam else 62) * a)}, 4
animtype = Medium
guardflag = MA
hitflag = MAF
priority = 4, Hit
pausetime = 0, {6 if beam else 12}
sparkno = S3194
sparkxy = 0, 0
hitsound = S5, 1
guardsound = S6, 0
ground.type = High
ground.hittime = {12 if beam else 18}
ground.velocity = {-2 if beam else -6}
air.velocity = -2, -4
air.fall = {0 if beam else 1}
projshadow = 0

{"" if not beam else f"""[State 1300, eye flare]
type = Explod
trigger1 = AnimElem = 3
anim = 3192
postype = p1
pos = {bx - 8}, -{by}
sprpriority = 6
ontop = 1

[State 1300, eye flash]
type = PalFX
trigger1 = AnimElem = 3
time = 8
add = {"0, 0, 0" if "mouth" in s4 else "30, 30, 30"}
mul = 256, 256, 256

"""}[State 1300, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

""")
    if s3.get("kind") == "knee":
        o.append(f"""; ── Special 3: {s3['name']} (one shot from one knee: has to be blocked low) ─────────────────────────
[Statedef 1200]
type = C
movetype = A
physics = C
juggle = 3
velset = 0,0
ctrl = 0
anim = 1200
poweradd = 40
sprpriority = 2

{fires(1200, 1, 3, s3["muzzle"], "13, 0", 46, kick=-2)}[State 1200, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 11
ctrl = 1

""")
    elif arch == "balanced" and s3.get("kind") not in ("lunge", "shear"):
        o.append(f"""; ── Special 3: {s3['name']} (slow projectile) ─────────────────────────
[Statedef 1200]
type = S
movetype = A
physics = S
juggle = 2
velset = 0,0
ctrl = 0
anim = 1200
poweradd = 40
sprpriority = 2

[State 1200, proj]
type = Projectile
trigger1 = AnimElem = 3
projid = 1200
projanim = 1250
projhitanim = 3192
projremanim = 3192
projpriority = 1
offset = {shot_x(s3.get('hand', [34, 0])[0])}, -{s3['hand'][1] if 'hand' in s3 else round(H * 0.6)}
velocity = 3.4, 0
projremovetime = 140
attr = S, SP
damage = {round(45 * a)}, 4
animtype = Medium
guardflag = MA
hitflag = MAF
priority = 4, Hit
pausetime = 0, 12
sparkno = S3194
sparkxy = 0, 0
hitsound = S5, 1
guardsound = S6, 0
ground.type = High
ground.hittime = 18
ground.velocity = -5
air.velocity = -3, -5
air.fall = 1
projshadow = 0

[State 1200, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

""")
    elif arch == "grappler":
        o.append(f"""; ── Special 3: {s3['name']} (shoulder charge, walks through projectiles) ──
[Statedef 1200]
type = S
movetype = A
physics = N
juggle = 3
velset = 0,0
ctrl = 0
anim = 1200
poweradd = 50
sprpriority = 2

[State 1200, proj immune]
type = NotHitBy
trigger1 = AnimElemTime(5) < 0
value = , AP
time = 1

[State 1200, go]
type = VelSet
trigger1 = AnimElem = 2
x = 6.5

[State 1200, stop]
type = VelSet
trigger1 = AnimElem = 5
x = 0

{hitdef(1200, 2, "S, SA", round(72 * a), "Hard", "MA", "MAF", 5, 11, 2, -H // 2, 2, "High", 14, 20, "-6,-4", "-5,-5", 22, "fall = 1\nfall.recover = 0")}
[State 1200, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

""")
    elif arch == "zoner":
        o.append(f"""; ── Special 3: {s3['name']} (teleport behind the opponent) ─────────────
[Statedef 1200]
type = S
movetype = I
physics = S
velset = 0,0
ctrl = 0
anim = 1200
poweradd = 20
sprpriority = 2

[State 1200, invuln]
type = NotHitBy
trigger1 = AnimElemTime(4) < 0
value = SCA
time = 1

[State 1200, ring out]
type = Explod
trigger1 = AnimElem = 2
anim = 3192
pos = 0, -{H // 2}
postype = p1
sprpriority = 4
ownpal = 1
removeongethit = 0

[State 1200, vanish]
type = AssertSpecial
trigger1 = AnimElemTime(3) >= 0 && AnimElemTime(4) < 0
flag = invisible

[State 1200, move]
type = PosAdd
trigger1 = AnimElem = 3, 6
x = P2Dist X + 34

[State 1200, turn]
type = Turn
trigger1 = AnimElem = 4

[State 1200, ring in]
type = Explod
trigger1 = AnimElem = 4
anim = 3192
pos = 0, -{H // 2}
postype = p1
sprpriority = 4
ownpal = 1

[State 1200, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

""")
    elif s3.get("kind") == "shear":      # Delilah: seizes the opponent, cuts off seven locks, and the strength goes out of them: power from their gauge into hers
        snips = "".join(f"""[State 1210, cut {k + 1}]
type = TargetLifeAdd
trigger1 = AnimElem = {2 + k}
value = -{round(17 * a)}
kill = 0
absolute = 1

[State 1210, strength {k + 1}]
type = TargetPowerAdd
trigger1 = AnimElem = {2 + k}
value = -ifelse(var(24) = 1, 210, 150)

[State 1210, hers {k + 1}]
type = PowerAdd
trigger1 = AnimElem = {2 + k}
value = ifelse(var(24) = 1, 130, 90)

[State 1210, snip {k + 1}]
type = PlaySnd
trigger1 = AnimElem = {2 + k}
value = S5, 0

""" for k in range(4))
        o.append(f"""; ── Special 3: {s3['name']} (seizes the opponent, cuts, and takes their power) ─────────
[Statedef 1200]
type = S
movetype = A
physics = S
juggle = 0
velset = 0,0
ctrl = 0
anim = 1200
poweradd = 30
sprpriority = 2

[State 1200, lunge]
type = VelSet
trigger1 = AnimElem = 1
x = 4.8

[State 1200, grab]
type = HitDef
trigger1 = AnimElem = 2
attr = S, ST
hitflag = M
priority = 5, Miss
sparkno = -1
p1stateno = 1210
p2stateno = 1220
guard.dist = 0
fall = 1

[State 1200, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

[Statedef 1210]
type = S
movetype = A
physics = N
velset = 0,0
anim = 1210
poweradd = 20
sprpriority = 1

[State 1210, holds]
type = TargetBind
trigger1 = AnimElemTime(6) < 0
pos = 36, 0

[State 1210, bodies may overlap]
type = PlayerPush
trigger1 = 1
value = 0

[State 1210, seven locks]
type = Explod
trigger1 = AnimElem = 2
anim = 3441
postype = p1
pos = 36, -100
sprpriority = 7
ontop = 1
ownpal = 1
removetime = -2

{snips}[State 1210, throws them off]
type = TargetState
trigger1 = AnimElem = 7
value = 1221

[State 1210, throw sound]
type = PlaySnd
trigger1 = AnimElem = 7
value = S5, 1

[State 1210, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

[Statedef 1220]
type = A
movetype = H
physics = N
velset = 0,0

[State 1220, goes limp]
type = ChangeAnim
trigger1 = Time = 0
value = ifelse(SelfAnimExist(5300), 5300, 5000)

[State 1220, bodies may overlap]
type = PlayerPush
trigger1 = 1
value = 0

[State 1220, weaker]
type = PalFX
trigger1 = Time = 8
time = 34
mul = 200, 200, 214
color = 150

[State 1220, let go]
type = SelfState
trigger1 = Time > 90
value = 5050

[Statedef 1221]
type = A
movetype = H
physics = N
velset = 0,0

[State 1221, hit]
type = ChangeAnim
trigger1 = Time = 0
value = 5030

[State 1221, dmg]
type = LifeAdd
trigger1 = Time = 0
value = -{round(40 * a)}
kill = 1

[State 1221, fly]
type = VelSet
trigger1 = Time = 0
x = -3.8
y = -5.5

[State 1221, fall]
type = SelfState
trigger1 = Time = 1
value = 5050

""")
    elif s3.get("kind") == "bite":
        drink = "".join(f"""[State 1210, drains {k + 1}]
type = TargetLifeAdd
trigger1 = AnimElemTime(3) = {4 + k * 9}
value = -ifelse(var(24) = 1, {round(26 * a)}, {round(19 * a)})
kill = 0
absolute = 1

[State 1210, drinks {k + 1}]
type = LifeAdd
trigger1 = AnimElemTime(3) = {7 + k * 9}
value = ifelse(var(24) = 1, {round(24 * a)}, {round(14 * a)})
kill = 0
absolute = 1

""" for k in range(4))
        o.append(f"""; ── Special 3: {s3['name']} (seizes the opponent, bites, and drinks their life) ─────────
[Statedef 1200]
type = S
movetype = A
physics = S
juggle = 0
velset = 0,0
ctrl = 0
anim = 1200
poweradd = 40
sprpriority = 2

[State 1200, lunge]
type = VelSet
trigger1 = AnimElem = 1
x = 4.5

[State 1200, grab]
type = HitDef
trigger1 = AnimElem = 2
attr = S, ST
hitflag = M
priority = 5, Miss
sparkno = -1
p1stateno = 1210
p2stateno = 1220
guard.dist = 0
fall = 1

[State 1200, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

[Statedef 1210]
type = S
movetype = A
physics = N
velset = 0,0
anim = 1210
poweradd = 40
sprpriority = 1

[State 1210, holds]
type = TargetBind
trigger1 = AnimElemTime(4) < 0
pos = 35, 0

[State 1210, bodies may overlap]
type = PlayerPush
trigger1 = 1
value = 0

[State 1210, fangs]
type = Explod
trigger1 = AnimElemTime(2) = 2
anim = 3420
postype = p1
pos = 38, -{round(H * .855)}
sprpriority = 7
ontop = 1
ownpal = 1
scale = .62, .62
removetime = -2

[State 1210, snap]
type = PlaySnd
trigger1 = AnimElem = 3
value = S5, 2

[State 1210, jolt]
type = EnvShake
trigger1 = AnimElem = 3
time = 8
ampl = 3

[State 1210, life streams to her]
type = Explod
trigger1 = AnimElemTime(3) = 3 || AnimElemTime(3) = 21
anim = 3421
postype = p1
pos = 5, -{round(H * .74)}
sprpriority = 6
ownpal = 1
scale = .66, .66
removetime = -2

{drink}[State 1210, she glows]
type = PalFX
trigger1 = AnimElem = 3
time = 40
add = 30, 0, 8
sinadd = 26, 0, 8, 10

[State 1210, throws them off]
type = TargetState
trigger1 = AnimElem = 5
value = 1221

[State 1210, throw sound]
type = PlaySnd
trigger1 = AnimElem = 5
value = S5, 1

[State 1210, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

[Statedef 1220]
type = A
movetype = H
physics = N
velset = 0,0

[State 1220, goes limp]
type = ChangeAnim
trigger1 = Time = 0
value = ifelse(SelfAnimExist(5300), 5300, 5000)

[State 1220, bodies may overlap]
type = PlayerPush
trigger1 = 1
value = 0

[State 1220, drained]
type = PalFX
trigger1 = Time = 8
time = 44
add = 40, 0, 0
mul = 190, 150, 170
sinadd = 40, 0, 0, 9

[State 1220, let go]
type = SelfState
trigger1 = Time > 90
value = 5050

[Statedef 1221]
type = A
movetype = H
physics = N
velset = 0,0

[State 1221, hit]
type = ChangeAnim
trigger1 = Time = 0
value = 5030

[State 1221, dmg]
type = LifeAdd
trigger1 = Time = 0
value = -{round(38 * a)}
kill = 1

[State 1221, fly]
type = VelSet
trigger1 = Time = 0
x = -3.6
y = -5.5

[State 1221, fall]
type = SelfState
trigger1 = Time = 1
value = 5050

""")
    elif s3.get("kind") == "lunge":
        o.append(f"""; ── Special 3: {s3['name']} (flying lunge, goes through projectiles) ─────────
[Statedef 1200]
type = S
movetype = A
physics = N
juggle = 3
velset = 0,0
ctrl = 0
anim = 1200
poweradd = 40
sprpriority = 2

[State 1200, under]
type = NotHitBy
trigger1 = AnimElemTime(3) < 0
value = , AP
time = 1

[State 1200, go]
type = VelSet
trigger1 = AnimElem = 2
x = 6.5

[State 1200, slow]
type = VelMul
trigger1 = AnimElemTime(2) > 0
x = .92

[State 1200, stop]
type = VelSet
trigger1 = AnimElem = 3
x = 0

{hitdef(1200, 2, "S, SA", round(58 * a), "Medium", "MA", "MAF", 5, 9, 1, -st['height'] * 6 // 10, 1, "High", 10, 16, "-2,-3", "-2,-4", 20, "fall = 1\nfall.recover = 0")}
[State 1200, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

""")
    else:
        o.append(f"""; ── Special 3: {s3['name']} (low slide, goes under projectiles) ─────────
[Statedef 1200]
type = C
movetype = A
physics = N
juggle = 3
velset = 0,0
ctrl = 0
anim = 1200
poweradd = 40
sprpriority = 2

[State 1200, under]
type = NotHitBy
trigger1 = AnimElemTime(3) < 0
value = , AP
time = 1

[State 1200, go]
type = VelSet
trigger1 = AnimElem = 2
x = 6.5

[State 1200, slow]
type = VelMul
trigger1 = AnimElemTime(2) > 0
x = .92

[State 1200, stop]
type = VelSet
trigger1 = AnimElem = 3
x = 0

{hitdef(1200, 2, "C, SA", round(58 * a), "Medium", "L", "MAF", 5, 9, 1, -12, 1, "Trip", 10, 16, "-2,-3", "-2,-4", 20, "fall = 1\nfall.recover = 0")}
[State 1200, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 11
ctrl = 1

""")

    # ── Finisher (3 bars) ────────────────────────────────────────────────
    intro = f"""; ── Finisher: {fin['name']} (3000 power) ────────────────────────────────
[Statedef 3100]
type = S
movetype = A
physics = N
juggle = 0
velset = 0,0
ctrl = 0
anim = 3100
poweradd = -3000
sprpriority = 3

[State 3100, flag]
type = VarSet
trigger1 = Time = 0
var(10) = 0

[State 3100, pause]
type = SuperPause
trigger1 = Time = 0
time = 60
anim = -1
sound = S20, 0
movetime = 12
pos = 20, -{H - 10}
darken = 1
p2defmul = 1
poweradd = 0
unhittable = 1

[State 3100, banner]
type = Explod
trigger1 = Time = 0
anim = 3189
postype = left
pos = 160, 96
bindtime = -1
removetime = 62
supermovetime = 62
pausemovetime = 62
sprpriority = 10
ontop = 1
ownpal = 1

[State 3100, glow]
type = PalFX
trigger1 = Time = 0
time = 9
add = 96, 96, 96

[State 3100, ring]
type = Explod
trigger1 = Time = 0
anim = 3192
pos = 0, -{H // 2}
postype = p1
supermovetime = 60
sprpriority = 4
ownpal = 1

"""
    ko = f"""[State {{st}}, finish stamp]
type = Explod
trigger1 = var(10) = 0 && {{trig}} && EnemyNear, Life <= 0
anim = 3191
postype = left
pos = 160, 92
bindtime = -1
removetime = 150
sprpriority = 10
ontop = 1
ownpal = 1

[State {{st}}, finish flash]
type = AllPalFX
trigger1 = var(10) = 0 && {{trig}} && EnemyNear, Life <= 0
time = 3
add = 150, 150, 150
mul = 256, 256, 256

[State {{st}}, finish shake]
type = EnvShake
trigger1 = var(10) = 0 && {{trig}} && EnemyNear, Life <= 0
time = 30
ampl = 6

[State {{st}}, finish flag]
type = VarSet
trigger1 = var(10) = 0 && {{trig}} && EnemyNear, Life <= 0
var(10) = 1

"""
    fstyle = spec.get("finisher_style")
    if arch == "zoner" and fstyle == "arrow_rain":
        o.append(intro + f"""[State 3100, volley]
type = Projectile
trigger1 = AnimElemTime(3) >= 0 && AnimElemTime(3) < 50 && AnimElemTime(3) % 5 = 0
projid = 3100
projanim = 3240
projhitanim = 3194
projremanim = 3194
projpriority = 9
projremovetime = 60
offset = P2Dist X + (random % 31) - 15, -230
velocity = 0, 11
attr = S, SP
damage = {round(26 * a)}, 4
animtype = Medium
guardflag = MA
hitflag = MAF
priority = 7, Hit
pausetime = 0, 3
sparkno = S3194
sparkxy = 0, 0
hitsound = S5, 1
guardsound = S6, 0
ground.type = High
ground.hittime = 16
ground.velocity = 0
air.velocity = -.5, -1
air.juggle = 0
projshadow = 0

[State 3100, heavy arrow]
type = Projectile
trigger1 = AnimElemTime(3) = 52
projid = 3101
projanim = 3240
projhitanim = 3192
projremanim = 3192
projscale = 2, 2
projpriority = 9
projremovetime = 40
offset = P2Dist X, -260
velocity = 0, 14
attr = S, HP
damage = {round(90 * a)}, 10
animtype = Hard
guardflag = MA
hitflag = MAF
priority = 7, Hit
pausetime = 0, 10
sparkno = S3194
hitsound = S5, 2
guardsound = S6, 0
ground.type = High
ground.hittime = 20
ground.velocity = -3
air.velocity = -2, -3
fall = 1
projshadow = 0

[State 3100, rain flash]
type = AllPalFX
trigger1 = AnimElem = 3
time = 6
add = 90, 60, 160

""" + ko.format(st=3100, trig="AnimElemTime(3) > 0") + """[State 3100, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

""")
    elif arch == "zoner" and fstyle == "light_pillar":
        o.append(intro + f"""[State 3100, pillar]
type = Projectile
trigger1 = AnimElem = 3
projid = 3100
projanim = 3250
projhitanim = 3250
projremanim = 3192
projpriority = 9
projhits = 10
projmisstime = 5
projremovetime = 56
offset = P2Dist X, 0
velocity = 0, 0
attr = S, HP
damage = {round(34 * a)}, 6
animtype = Medium
guardflag = MA
hitflag = MAF
priority = 7, Hit
pausetime = 0, 4
sparkno = S3194
sparkxy = 0, -60
hitsound = S5, 2
guardsound = S6, 0
ground.type = High
ground.hittime = 14
ground.velocity = 0
air.velocity = 0, -2
air.juggle = 0
projshadow = 0

[State 3100, heaven flash]
type = AllPalFX
trigger1 = AnimElem = 3
time = 5
add = 120, 108, 72

[State 3100, rumble]
type = EnvShake
trigger1 = AnimElem = 3
time = 56
ampl = 2
freq = 100

""" + ko.format(st=3100, trig="AnimElemTime(3) > 0") + """[State 3100, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

""")
    elif arch == "zoner":
        o.append(intro + f"""[State 3100, beam]
type = Projectile
trigger1 = AnimElem = 3
projid = 3100
projanim = 3105
projhitanim = 3105
projremanim = 3192
projpriority = 9
projhits = 10
projmisstime = 4
projremovetime = 58
offset = {fin.get('mouth', [50, 0])[0]}, -{fin['mouth'][1] if 'mouth' in fin else round(H * 0.6)}
velocity = 0, 0
attr = S, HP
damage = {round(34 * a)}, 6
animtype = Medium
guardflag = MA
hitflag = MAF
priority = 7, Hit
pausetime = 0, 4
sparkno = S3194
sparkxy = 20, 0
hitsound = S5, 2
guardsound = S6, 0
ground.type = High
ground.hittime = 14
ground.velocity = -1.2
air.velocity = -1.5, -2
air.juggle = 0
projshadow = 0

[State 3100, shake]
type = EnvShake
trigger1 = AnimElem = 3
time = 60
ampl = 3
freq = 120

""" + ko.format(st=3100, trig="AnimElemTime(3) > 0") + """[State 3100, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

""")
    else:
        grab = arch == "grappler"
        catch = (f"""[State 3100, catch]
type = HitDef
trigger1 = AnimElem = 3
attr = S, HT
hitflag = M-
priority = 7, Miss
sparkno = -1
guard.dist = 0
p1stateno = 3110
p2stateno = 3150
fall = 1
fall.recover = 0
""" if grab else f"""[State 3100, catch]
type = HitDef
trigger1 = AnimElem = 3
attr = S, HA
damage = {round(30 * a)}, 10
animtype = Hard
guardflag = MA
hitflag = MAF
priority = 7, Hit
pausetime = 10, 10
sparkno = 2
sparkxy = -6, -{H // 2}
hitsound = S5, 2
guardsound = S6, 0
ground.type = High
ground.hittime = 20
ground.velocity = -2
p1stateno = 3110
p2stateno = 3150
fall = 1
fall.recover = 0
""")
        o.append(intro + f"""[State 3100, dash]
type = VelSet
trigger1 = AnimElem = 2
x = {'5' if grab else '7'}

[State 3100, stop]
type = VelSet
trigger1 = AnimElem = 4
x = 0

{catch}
[State 3100, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

; cinematic: 8 strikes, launcher, dive (target bound in front)
[Statedef 3110]
type = S
movetype = A
physics = N
velset = 0,0
ctrl = 0
anim = 3110
sprpriority = 3

[State 3110, invuln]
type = NotHitBy
trigger1 = 1
value = SCA
time = 1

[State 3110, bind]
type = TargetBind
trigger1 = AnimElemTime(9) < 0
pos = 28, 0

""")
        hits = []
        for i in range(1, 9):
            hits.append(f"""[State 3110, strike {i}]
type = HitDef
trigger1 = AnimElem = {i}
attr = S, HA
damage = {round((20 if not grab else 24) * a)}, 0
animtype = {'Medium' if i % 2 else 'Hard'}
guardflag =
hitflag = MAF
priority = 7, Hit
pausetime = 3, 3
sparkno = {1 + i % 2}
sparkxy = -4, -{H // 2 + (i % 4) * 8}
hitsound = S5, {i % 3}
p2stateno = 3150
ground.type = High
ground.hittime = 30
ground.velocity = 0

[State 3110, jolt {i}]
type = EnvShake
trigger1 = AnimElem = {i}
time = 4
ampl = 2

""")
        o.append("".join(hits))
        kneel = """[State 3120, holds the last pose]
type = ChangeAnim
trigger1 = Time = 0
value = 3110
elem = 13

""" if spec.get("finisher_end") else ""      # his own drawing of the end of the finisher: kneeling, blade in the ground
        o.append(f"""[State 3110, launch]
type = TargetState
trigger1 = AnimElem = 10
value = 3160

[State 3110, launch dmg]
type = TargetLifeAdd
trigger1 = AnimElem = 10
value = -{round(40 * a)}
kill = 0

[State 3110, rise]
type = VelSet
trigger1 = AnimElem = 10
x = 1.2
y = -10.5

[State 3110, grav]
type = VelAdd
trigger1 = AnimElemTime(10) > 0
y = .5

[State 3110, dive]
type = VelSet
trigger1 = AnimElem = 12
x = 3
y = 7

[State 3110, final]
type = TargetLifeAdd
trigger1 = AnimElem = 12
value = -{round(150 * a)}
kill = 1

[State 3110, spike]
type = TargetVelSet
trigger1 = AnimElem = 12
x = -2
y = 9

[State 3110, final sfx]
type = PlaySnd
trigger1 = AnimElem = 12
value = S5, 2

[State 3110, final burst]
type = Explod
trigger1 = AnimElem = 12
anim = 3192
pos = 30, -30
postype = p1
sprpriority = 5
ownpal = 1

[State 3110, final shake]
type = EnvShake
trigger1 = AnimElem = 12
time = 16
ampl = 5

""" + ko.format(st=3110, trig="AnimElemTime(12) > 2") + f"""[State 3110, land]
type = ChangeState
trigger1 = AnimElemTime(11) > 0 && Pos Y >= 0 && Vel Y > 0
value = 3120

[State 3110, safety]
type = ChangeState
trigger1 = AnimTime = 0
value = 3120

{finisher_extras(spec, H)}[Statedef 3120]
type = S
movetype = I
physics = S
anim = 47
ctrl = 0
velset = 0,0

{kneel}[State 3120, pos]
type = PosSet
trigger1 = Time = 0
y = 0

""" + ko.format(st=3120, trig="1") + """[State 3120, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

; victim: held in front of the attacker during the flurry
[Statedef 3150]
type = S
movetype = H
physics = N
velset = 0,0
ctrl = 0

[State 3150, a]
type = ChangeAnim
trigger1 = Time = 0
trigger2 = Time % 10 = 0
value = 5000

[State 3150, b]
type = ChangeAnim
trigger1 = Time % 10 = 5
value = 5010

[State 3150, safety]
type = SelfState
trigger1 = Time > 120
value = 5050

; victim: launched, then falls through the engine's own fall state
[Statedef 3160]
type = A
movetype = H
physics = N
velset = 0,0
ctrl = 0

[State 3160, anim]
type = ChangeAnim
trigger1 = Time = 0
value = 5030

[State 3160, fly]
type = VelSet
trigger1 = Time = 0
x = -1
y = -10.5

[State 3160, fall]
type = SelfState
trigger1 = Time = 1
value = 5050

""")

    o.append(f"""; ── Super: {sup['name']} (1000 power) ─────────────────────────────────────
[Statedef 3000]
type = S
movetype = A
physics = N
juggle = 10
velset = 0,0
ctrl = 0
anim = 3000
poweradd = -1000
sprpriority = 2

[State 3000, pause]
type = SuperPause
trigger1 = Time = 0
time = 40
anim = -1
sound = S20, 0
movetime = 8
pos = 20, -{st['height'] - 10}
darken = 1
p2defmul = 1
poweradd = 0
unhittable = 1

[State 3000, cut-in]
type = Explod
trigger1 = Time = 0
anim = 3188
postype = left
pos = 160, 96
bindtime = -1
removetime = 40
supermovetime = 40
pausemovetime = 40
sprpriority = 10
ontop = 1
ownpal = 1

[State 3000, flash]
type = PalFX
trigger1 = Time = 0
time = 9
add = 96, 96, 96

[State 3000, step]
type = VelSet
trigger1 = AnimElem = 2
x = 4

[State 3000, stop]
type = VelSet
trigger1 = AnimElem = 5
x = 0
""")
    for i, (elem, dmg, atype, gv, av, fall) in enumerate(((2, 30, "Medium", "-1", "-1,-2", ""), (3, 30, "Medium", "-1", "-1,-2", ""), (4, 35, "Medium", "-1.5", "-1,-3", ""), (5, 50, "Hard", "-2", "-2,-4", ""), (6, 95, "Hard", "-5,-9", "-4,-10", "fall = 1\nfall.recover = 0"))):
        o.append(hitdef(3000, elem, "S, HA", round(dmg * a), atype, "MA", "MAF", 7, 8, 2, -st['height'] // 2, 2, "High", 8, 14, gv, av, 20, fall).replace("[State 3000, hit]", f"[State 3000, hit{i}]"))
    o.append("""[State 3000, rise]
type = VelSet
trigger1 = AnimElem = 6
x = 1
y = -6

[State 3000, grav]
type = VelAdd
trigger1 = AnimElemTime(6) >= 0 && Pos y < 0
y = .4

[State 3000, land]
type = ChangeState
trigger1 = AnimElemTime(6) > 0 && Pos y >= 0 && Vel y > 0
value = 1005

[State 3000, end]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

; ── States -2/-3 live in common1.cns (Ikemen). Nothing to override. ──
""")
    text = "\n".join(o)
    text = add_effects(text, spec)
    text = add_systems(text, spec)
    text = no_push(text)
    import re as _re
    for n, off in ((1050, 4), (1250, 5), (1350, 6), (3105, 7), (3192, 1)):   # edition skins: recoloured projectiles and hit bursts
        text = _re.sub(rf"(?m)^(proj(?:hit|rem)?anim) = {n}$", lambda m: f"{m.group(1)} = {skinanim(n, off)}", text)
    if spec.get("magic") == "hex": text = magic_effects(text, spec)
    if spec.get("paint", {}).get("mark") == "mark":     # the mark of Cain flares over the opponent on the last blow of the Super
        text = _insert_after_header(text, 3000, f"[State 3000, the mark]\ntype = Explod\ntrigger1 = AnimElem = 6\nanim = 3440\npostype = p2\npos = 0, -{round(spec['stats']['height'] * .72)}\nsprpriority = 5\nownpal = 1\nscale = 1.15, 1.15\nremovetime = -2\n")
    if spec.get("edition"):
        text = re.sub(r"^anim = (3188|3189)$", lambda m: f"anim = ifelse(map(arena_skin) = [1, 2], {int(m[1]) + LOOK_CUTIN}, {m[1]})", text, flags=re.M) + edition_look(spec)
    if spec.get("wide"): text = wide_wings(text)
    open(path, "w").write(text)

# ── Effects layer: dust, accent sparks, afterimages, camera zoom ─────────
def _insert_after_header(text, statedef, block):
    """Insert controllers right after a [Statedef N] header block (before its first [State ...])."""
    i = text.find(f"[Statedef {statedef}]")
    if i < 0: return text
    j = text.find("\n[State ", i)
    return text[:j + 1] + block + "\n" + text[j + 1:]

def add_effects(text, spec):
    import re
    arch = spec["archetype"]; acc = spec["style"]["accent"]
    # 1. heavy hits and specials use the fighter's own accent spark
    def spark(m):
        blk = m.group(0)
        if re.search(r"animtype = Hard", blk) and "sparkno = -1" not in blk:
            blk = re.sub(r"sparkno = \S+", "sparkno = S3194", blk)
        return blk
    text = re.sub(r"type = HitDef\n(?:[^\[]*?)(?=\n\[|\Z)", spark, text, flags=re.S)
    # 2. afterimages on fast moves (accent tinted)
    ai = lambda st, t: f"""[State {st}, afterimage]
type = AfterImage
trigger1 = Time = 0
time = {t}
length = 8
timegap = 2
framegap = 2
paladd = {acc[0] // 3}, {acc[1] // 3}, {acc[2] // 3}
palmul = .55, .55, .7
trans = add
"""
    for st, t in ((1100, 22), (3000, 70), (3110, 140)) + (((1200, 24),) if arch in ("grappler", "rushdown") or spec["moves"]["special3"].get("kind") == "lunge" else ()):
        text = _insert_after_header(text, st, ai(st, t))
    # 3. camera zoom on super and finisher
    zoom = lambda st, t, sc: f"""[State {st}, zoom]
type = Zoom
trigger1 = Time = 0
pos = ScreenPos X - 160, -40
scale = {sc}
time = {t}
lag = .2
endlag = .15
"""
    text = _insert_after_header(text, 3000, zoom(3000, 42, 1.3))
    text = _insert_after_header(text, 3100, zoom(3100, 62, 1.4))
    text = text.replace("[State 3110, final shake]", """[State 3110, final zoom]
type = Zoom
trigger1 = AnimElem = 12
pos = ScreenPos X - 160, -30
scale = 1.25
time = 24
lag = .3
endlag = .1

[State 3110, final shake]""")
    # 5. EX specials (half a bar): enhanced damage, flash, mini pause and zoom; AI uses them with a full bar
    for st, n in ((1000, 1), (1200, 3), (1100, 2), (1300, 4)):
        if f"[Statedef {st}]" not in text: continue
        block = f"""[State {st}, EX check]
type = VarSet
trigger1 = Time = 0
var(24) = (power >= 500) && (command = "ex{n}" || command = "m_ex" || (AILevel > 0 && power >= 1500 && random < 260))

[State {st}, EX pay]
type = PowerAdd
trigger1 = Time = 0 && var(24) = 1
value = -500

[State {st}, EX pause]
type = SuperPause
trigger1 = Time = 0 && var(24) = 1
time = 9
anim = -1
sound = S20, 0
movetime = 0
darken = 0
p2defmul = 1
poweradd = 0
unhittable = 0

[State {st}, EX flash]
type = PalFX
trigger1 = Time = 0 && var(24) = 1
time = 18
add = {acc[0] // 2}, {acc[1] // 2}, {acc[2] // 2}
sinadd = {acc[0] // 3}, {acc[1] // 3}, {acc[2] // 3}, 6
trans = none

[State {st}, EX burst]
type = Explod
trigger1 = Time = 0 && var(24) = 1
anim = 3192
postype = p1
pos = 0, -{spec['stats']['height'] // 2}
sprpriority = 6
ownpal = 1
scale = 1.4, 1.4

[State {st}, EX ring]
type = Explod
trigger1 = Time = 0 && var(24) = 1
anim = 3198
postype = p1
pos = 0, 0
sprpriority = -2
ownpal = 1
scale = 1.3, 1

[State {st}, EX zoom]
type = Zoom
trigger1 = Time = 0 && var(24) = 1
pos = ScreenPos X - 160, -30
scale = 1.14
time = 14
lag = .3
endlag = .2
"""
        text = _insert_after_header(text, st, block)
    # 6. heavier hit-stop on heavy hits (weight)
    def heavy(m):
        blk = m.group(0)
        if "animtype = Hard" in blk and "sparkno = -1" not in blk:
            blk = re.sub(r"pausetime = (\d+), (\d+)", lambda q: f"pausetime = {int(q.group(1)) + (3 if int(q.group(1)) else 0)}, {int(q.group(2)) + 2}", blk, count=1)
        return blk
    text = re.sub(r"type = HitDef\n(?:[^\[]*?)(?=\n\[|\Z)", heavy, text, flags=re.S)
    # 4. dust: dashes, landings, knockdowns (runs every frame, outside custom states)
    text += """
; ── Effects (charforge): dust on dash, backdash, landing and knockdown ──
[Statedef -3]
""" + ("""
[State -3, pistol ready again]
type = VarSet
trigger1 = StateType != A
var(33) = 0
""" if (spec["moves"].get("special4") or {}).get("kind") == "pistol" else "") + """
[State -3, charge aura off]
type = RemoveExplod
trigger1 = stateno != 195 && NumExplod(1950)
id = 1950

[State -3, charge aura off 2]
type = RemoveExplod
trigger1 = stateno != 195 && NumExplod(1951)
id = 1951

[State -3, dash dust]
type = Explod
trigger1 = stateno = 100 && time % 8 = 1
trigger2 = stateno = 105 && time = 1
anim = 3193
pos = -6, 0
postype = p1
sprpriority = -1
ownpal = 1
removetime = -2

[State -3, landing dust]
type = Explod
trigger1 = stateno = 52 && time = 1
trigger2 = stateno = 1005 && time = 1
anim = 3193
pos = 0, 0
postype = p1
sprpriority = -1
ownpal = 1
removetime = -2

[State -3, knockdown dust]
type = Explod
trigger1 = stateno = 5100 && time = 1
anim = 3193
pos = 0, 0
postype = p1
scale = 1.6, 1.3
sprpriority = -1
ownpal = 1
removetime = -2
"""
    return text

# Arena-wide systems (all generated fighters): Parry, Rage + Rage Art, Tag assist, Vault skins.
ASSIST_STATE = {"balanced": 1200, "grappler": 1200, "zoner": 1000, "rushdown": 1100}
# The body glow breathes over about a second. It is worked out from GameTime because PalFX sinadd
# restarts its cycle each time the controller runs (every 4 ticks), which only gives a flicker.
_PULSE = "(0.5 + 0.5 * sin(GameTime * 0.1257))"
def _glow_add(base, amp):
    return "add = " + ", ".join(f"{b} + {a} * {_PULSE}" for b, a in zip(base, amp))
# The QuantumAI and Divine Editions never recolour the fighter: the painting stays as drawn and the power-up burns
# around it (edition_aura). Only a player's own NFT also lends the body its colours.
SKINS = {
    # 7: a player's own NFT (aura in the NFT's colour, below): colours worked out by the game from the
    # NFT's picture (data/arena/vault.lua)
    7: ("NFT", "color = map(arena_sat)\nmul = map(arena_mr), map(arena_mg), map(arena_mb)\n"
               + _glow_add(("map(arena_ar)", "map(arena_ag)", "map(arena_ab)"), ("map(arena_sr)", "map(arena_sg)", "map(arena_sb)"))),
}

def aura_scale(H):
    """the power-up flames (drawn for a fighter 102 units tall in the specs) sized to this fighter"""
    return f"{max(0.85, min(1.7, H / 102.0)):.2f}"

def edition_aura(H):
    """QuantumAI (blue) and Divine (gold) Editions: powered up the whole match, like a fighter in
    a super form. A looping sheath of flame behind the body (QF300 blue, QF310 gold: tools/fxforge.py),
    motes rising off it, a burst and a ring each time the aura lights (round start, and again after getting up).
    The fighter itself keeps its own colours.
    A player's own NFT (7) powers up too: the blue effects are turned grey and multiplied by the
    NFT's glow colour (map arena_xr/xg/xb, worked out in data/arena/vault.lua), so no extra art.
    Explod id 3390 (7300 is the Brawl Room's held item)."""
    on = "(map(arena_skin) = 1 || map(arena_skin) = 2 || map(arena_skin) = 7)"
    nft = ("palfx.time = ifelse(map(arena_skin) = 7, -1, 0)\npalfx.color = 0\n"
           "palfx.mul = map(arena_xr), map(arena_xg), map(arena_xb)")
    live = f"{on} && RoundState >= 1 && RoundState <= 3 && Alive && StateType != L"
    sc = max(0.8, min(1.3, H / 125.0))
    return f"""[State -3, edition burst]
type = Explod
trigger1 = {live} && NumExplod(3390) = 0
anim = ifelse(map(arena_skin) = 2, 3301, 3321)
{nft}
postype = p1
pos = 0, -{round(H * 0.55)}
bindtime = 1
removetime = -2
sprpriority = 4
ownpal = 1
trans = add
scale = {sc:.2f}, {sc:.2f}
ignorehitpause = 1

[State -3, edition ring]
type = Explod
trigger1 = {live} && NumExplod(3390) = 0
anim = ifelse(map(arena_skin) = 2, 3302, 3322)
{nft}
postype = p1
pos = 0, 0
bindtime = 1
removetime = -2
sprpriority = -2
ownpal = 1
trans = add
ignorehitpause = 1

[State -3, edition aura]
type = Explod
trigger1 = {live} && NumExplod(3390) = 0
anim = QF(ifelse(map(arena_skin) = 2, 310, 300))
{nft}
id = 3390
postype = p1
pos = 0, 0
bindtime = -1
removetime = -1
removeongethit = 0
sprpriority = -1
ownpal = 1
scale = {aura_scale(H)}, {aura_scale(H)}
ignorehitpause = 1

[State -3, edition aura off]
type = RemoveExplod
trigger1 = NumExplod(3390) > 0
trigger1 = !{on} || !Alive || StateType = L || RoundState >= 4
id = 3390
ignorehitpause = 1

[State -3, edition motes]
type = Explod
trigger1 = {live} && GameTime % 20 = 0
anim = ifelse(map(arena_skin) = 2, 3303, 3323)
{nft}
postype = p1
pos = 0, -{round(H * 0.15)}
bindtime = 1
removetime = -2
sprpriority = -1
ownpal = 1
trans = add
ignorehitpause = 1

"""

def no_push(text):
    """While a fighter holds an opponent their bodies may overlap. Without this the engine pushes the two apart every
    frame and puts the held one back, so the thrower slides backwards through the whole throw."""
    for st in (810, 1110, 3110):
        text = _insert_after_header(text, st, f"[State {st}, bodies may overlap]\ntype = PlayerPush\ntrigger1 = 1\nvalue = 0\n")
    return text

def magic_effects(text, spec):
    """Claw slashes on the moves in spec "slashes" [[state, element, x, y, scale, turned over], ...], wings of shadow, and the life the Super steals."""
    by = {}
    for st, el, x, y, sc, over in spec.get("slashes", ()):
        by.setdefault(st, []).append(f"""[State {st}, claws {el}]
type = Explod
trigger1 = AnimElem = {el}
anim = 3400
postype = p1
pos = {x}, {-y}
sprpriority = 5
ownpal = 1
scale = {sc}, {sc}
vfacing = {-1 if over else 1}
removetime = -2
""")
    H = spec["stats"]["height"]
    by.setdefault(3000, []).append(f"""[State 3000, wings]
type = Explod
trigger1 = Time = 0
anim = 3430
postype = p1
pos = -4, -{round(H * .74)}
bindtime = -1
removetime = -2
supermovetime = 60
pausemovetime = 60
sprpriority = 1
ownpal = 1

[State 3000, steals life]
type = LifeAdd
trigger1 = AnimElemTime(6) = 2 && NumTarget > 0
value = {round(spec["moves"]["super"].get("steal", 45))}
kill = 0
absolute = 1

[State 3000, stolen life]
type = Explod
trigger1 = AnimElemTime(6) = 1 && NumTarget > 0
anim = 3421
postype = p1
pos = 4, -{round(H * .68)}
bindtime = -1
sprpriority = 6
ownpal = 1
removetime = -2
""")
    for st, blocks in by.items(): text = _insert_after_header(text, st, "\n".join(blocks))
    return text + f"""
[State -3, wingbeat on the second jump]
type = Explod
trigger1 = stateno = 45 && Time = 1
anim = 3431
postype = p1
pos = -4, -{round(H * .74)}
bindtime = -1
removetime = -2
sprpriority = 1
ownpal = 1
scale = .8, .8
"""

def finisher_extras(spec, H):
    """Per-fighter finisher choreography added to the shared rush cinematic (state 3110)."""
    style = spec.get("finisher_style")
    out = []
    def ex(name, trig, anim, pos, postype="p2", extra=""):
        out.append(f"""[State 3110, {name}]
type = Explod
trigger1 = {trig}
anim = {anim}
postype = {postype}
pos = {pos}
sprpriority = 6
ownpal = 1
{extra}
""")
    def raw(block): out.append(block + "\n")
    if style == "phase":            # AXIS — Root Access: an X-cut on every strike, then the system inverts
        for i in range(1, 9):
            ex(f"x-cut {i}", f"AnimElem = {i}", 3200, f"0, -{H // 2 + (i % 3) * 10}", extra=f"facing = {1 if i % 2 else -1}\nscale = {1 + (i % 3) * .15:.2f}, {1 + (i % 3) * .15:.2f}")
        ex("root cut", "AnimElem = 12", 3200, f"0, -{H // 2}", extra="scale = 3, 3")
        raw("[State 3110, root access]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 8\ninvertall = 1")
    elif style == "plunge":         # Yosef — Last Stand of Ephraim: burning arcs, then the plunge erupts
        for i in range(1, 9):
            ex(f"arc {i}", f"AnimElem = {i}", 3210, f"0, -{H // 2}", extra=f"facing = {1 if i % 2 else -1}\nvfacing = {1 if i % 3 else -1}")
        ex("eruption", "AnimElem = 12", 3192, "0, -20", extra="scale = 2.6, 2.6")
        for k, x in enumerate((-30, 0, 30)):
            ex(f"embers {k}", "AnimElem = 12", 3292, f"{x}, -10", extra="scale = 1.6, 1.6")
        raw("[State 3110, fire flash]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 12\nadd = 140, 50, 0")
    elif style == "lightning":      # Volt — Liquidation: three bolts from the sky, then the spear dive
        for i in range(1, 9):
            ex(f"spark {i}", f"AnimElem = {i}", 3194, f"0, -{H // 2}", extra="scale = .8, .8")
        for k, t in enumerate((0, 6, 12)):
            ex(f"bolt {k}", f"AnimElemTime(10) = {t}", 3220, "0, 0")
            raw(f"[State 3110, bolt flash {k}]\ntype = AllPalFX\ntrigger1 = AnimElemTime(10) = {t}\ntime = 3\nadd = {'50, 110, 170' if spec["style"]["accent"][2] > spec["style"]["accent"][1] else '200, 200, 120'}")      # blue bolts flash blue, the rest warm
            raw(f"[State 3110, bolt sound {k}]\ntype = PlaySnd\ntrigger1 = AnimElemTime(10) = {t}\nvalue = S5, 2")
        ex("judgement bolt", "AnimElem = 12", 3220, "0, 0", extra="scale = 1.6, 1.4")
    elif style == "walls":          # Israel — Walls of Jericho: each slam shakes the walls, then they come down
        for i in (3, 6, 8):
            ex(f"quake {i}", f"AnimElem = {i}", 3230, "40, 0", postype="p1")
            ex(f"star {i}", f"AnimElem = {i}", 3192, f"0, -{H // 2}", extra="scale = 1.3, 1.3")
            raw(f"[State 3110, slam shake {i}]\ntype = EnvShake\ntrigger1 = AnimElem = {i}\ntime = 12\nampl = 5")
        for k, x in enumerate((-60, 0, 60)):
            ex(f"falling wall {k}", "AnimElem = 12", 3193, f"{x}, 0", postype="p2", extra="scale = 3, 3")
        ex("great quake", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 2.4, 1.8")
        raw("[State 3110, wall flash]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 10\nadd = 120, 160, 255")
        raw("[State 3110, wall shake]\ntype = EnvShake\ntrigger1 = AnimElem = 12\ntime = 40\nampl = 10")
    elif style == "hellfire":       # Satan — Abyssal Descent: slams split the ground and hellfire erupts
        for i in (2, 4, 6, 8):
            ex(f"hellfire {i}", f"AnimElem = {i}", 3182, "0, 0", extra="scale = .8, .8")
            raw(f"[State 3110, slam shake {i}]\ntype = EnvShake\ntrigger1 = AnimElem = {i}\ntime = 10\nampl = 5")
        ex("abyss", "AnimElem = 12", 3182, "0, 0", extra="scale = 1.8, 1.6")
        for k, x in enumerate((-40, 0, 40)):
            ex(f"embers {k}", "AnimElem = 12", 3292, f"{x}, -20", extra="scale = 1.8, 1.8")
        raw("[State 3110, hell flash]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 16\nadd = 180, 40, 0\nmul = 256, 160, 120")
        raw("[State 3110, abyss shake]\ntype = EnvShake\ntrigger1 = AnimElem = 12\ntime = 36\nampl = 9")
    elif style == "stunt":          # Super Stuntz — Final Take: pyrotechnics on every hit, then the big one
        for i in (2, 4, 6, 8):
            ex(f"pyro {i}", f"AnimElem = {i}", 3184, f"{(i % 3) * 16 - 16}, 0", extra="scale = .55, .55")
            raw(f"[State 3110, pyro sound {i}]\ntype = PlaySnd\ntrigger1 = AnimElem = {i}\nvalue = S5, 2")
        ex("the big one", "AnimElem = 12", 3184, "0, 0", extra="scale = 1.8, 1.8")
        raw("[State 3110, blast flash]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 12\nadd = 220, 140, 40")
        raw("[State 3110, blast shake]\ntype = EnvShake\ntrigger1 = AnimElem = 12\ntime = 30\nampl = 8")
    elif style == "blades":         # Shoshana — Last Light: charged knife cuts from every side, then a final cross
        for i in range(1, 9):
            ex(f"cut {i}", f"AnimElem = {i}", 3194, f"{(i % 2) * 20 - 10}, -{H // 2 + (i % 4) * 8}", extra="scale = 1.3, .5")
        ex("cross", "AnimElem = 12", 3200, f"0, -{H // 2}", extra="scale = 3.4, 3.4")
        ex("cross spark", "AnimElem = 12", 3194, f"0, -{H // 2}", extra="scale = 2.4, 2.4")
        raw("[State 3110, last light]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 5\nadd = 130, 142, 150")
    elif style == "soul":           # Lilith — Soul Harvest: her wings open, eight gashes, then the talons rise and she drinks
        out.append(f"[State 3110, wings]\ntype = Explod\ntrigger1 = Time = 0\nanim = 3430\npostype = p1\npos = -4, -{round(H * .74)}\nbindtime = -1\nremovetime = -2\nsprpriority = 2\nownpal = 1\n\n")
        for i in range(1, 9): ex(f"claws {i}", f"AnimElem = {i}", 3400, f"0, -{H // 2 + (i % 3) * 9}", extra=f"facing = {1 if i % 2 else -1}\nvfacing = {1 if i % 3 else -1}\nscale = {.85 + (i % 3) * .15:.2f}, {.85 + (i % 3) * .15:.2f}")
        for i in (3, 6): ex(f"stream {i}", f"AnimElem = {i}", 3421, f"2, -{round(H * .66)}", postype="p1")
        for i in range(1, 9): raw(f"[State 3110, drinks {i}]\ntype = LifeAdd\ntrigger1 = AnimElem = {i} && NumTarget > 0\nvalue = 9\nkill = 0\nabsolute = 1\n")
        out.append(f"[State 3110, circle]\ntype = Explod\ntrigger1 = AnimElem = 9\nanim = 3410\npostype = p2\npos = 0, 0\nsprpriority = -2\nownpal = 1\nscale = 1.5, 1.4\nremovetime = -2\n\n")
        ex("talons", "AnimElem = 12", 3411, "0, 2 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.45, 1.35"); ex("great claws", "AnimElem = 12", 3400, f"0, -{H // 2}", extra="scale = 2.1, 2.1")
        ex("the harvest", "AnimElemTime(12) = 4", 3421, f"0, -{H // 2}", postype="p1", extra="scale = 1.5, 1.5")
        raw("[State 3110, harvest]\ntype = LifeAdd\ntrigger1 = AnimElem = 12 && NumTarget > 0\nvalue = 60\nkill = 0\nabsolute = 1")
        raw("[State 3110, dark flash]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 6\nadd = 46, 0, 10\nmul = 230, 180, 200")
        raw("[State 3110, harvest shake]\ntype = EnvShake\ntrigger1 = AnimElem = 12\ntime = 30\nampl = 8")
    elif style == "mark":           # Cain — Sevenfold: seven cuts, and after each the mark burns brighter; then it is branded into the ground
        for i in range(1, 8): ex(f"cut {i}", f"AnimElem = {i}", 3200, f"0, -{H // 2 + (i % 3) * 9}", extra=f"facing = {1 if i % 2 else -1}\nscale = {.9 + i * .08:.2f}, {.9 + i * .08:.2f}")
        for i in (2, 5): ex(f"mark {i}", f"AnimElem = {i}", 3440, f"0, -{round(H * .95)}", extra=f"scale = {.42 + i * .05:.2f}, {.42 + i * .05:.2f}")
        for i in (3, 7): raw(f"[State 3110, cut shake {i}]\ntype = EnvShake\ntrigger1 = AnimElem = {i}\ntime = 10\nampl = 4")
        ex("the mark", "AnimElem = 9", 3440, f"0, -{round(H * .7)}", extra="scale = 1.5, 1.5")
        ex("the brand", "AnimElem = 12", 3440, "0, -4 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 2.1, .62"); ex("the ground opens", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 2.4, 1.7")
        for k, x in enumerate((-34, 0, 34)): ex(f"embers {k}", "AnimElem = 12", 3292, f"{x}, -14", extra="scale = 1.7, 1.7")
        raw("[State 3110, red flash]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 9\nadd = 90, 6, 0\nmul = 256, 200, 190")
        raw("[State 3110, ground shake]\ntype = EnvShake\ntrigger1 = AnimElem = 12\ntime = 34\nampl = 9")
    elif style == "flood":          # Noah — The Deluge: every hammer blow shakes the deck, then the flood itself rolls over the opponent
        for i in (3, 6, 8):
            ex(f"quake {i}", f"AnimElem = {i}", 3230, "40, 0", postype="p1")
            raw(f"[State 3110, blow {i}]\ntype = EnvShake\ntrigger1 = AnimElem = {i}\ntime = 12\nampl = 6")
        ex("the flood", "AnimElem = 10", 3440, "24, 0 - Pos Y", postype="p1", extra="scale = 1.35, 1.35\nremovetime = -2")
        ex("ground", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 1.7, 1.3")
        raw("[State 3110, deep water]\ntype = AllPalFX\ntrigger1 = AnimElem = 10\ntime = 34\nadd = -10, 12, 26\nmul = 200, 232, 256")
        raw("[State 3110, flood shake]\ntype = EnvShake\ntrigger1 = AnimElem = 10\ntime = 44\nampl = 7")
    elif style == "sun":            # Ramses — Son of Ra: golden cuts, a launch, and the sun comes down
        for i in range(1, 9): ex(f"arc {i}", f"AnimElem = {i}", 3210, f"0, -{H // 2 + (i % 3) * 8}", extra=f"facing = {1 if i % 2 else -1}\nvfacing = {1 if i % 3 else -1}")
        ex("the sun rises", "AnimElem = 9", 3440, f"0, -{round(H * .75)}", extra="scale = 1.15, 1.15\nremovetime = -2"); ex("ground", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 1.8, 1.35")
        for k, x in enumerate((-34, 0, 34)): ex(f"embers {k}", "AnimElem = 12", 3292, f"{x}, -14", extra="scale = 1.6, 1.6")
        raw("[State 3110, noon]\ntype = AllPalFX\ntrigger1 = AnimElem = 9\ntime = 26\nadd = 60, 36, 0\nmul = 256, 240, 206")
        raw("[State 3110, sun shake]\ntype = EnvShake\ntrigger1 = AnimElem = 12\ntime = 30\nampl = 8")
    elif style == "legion":         # Titus — Triumph of Rome: eight cuts, then the javelins of the legion rain down
        for i in range(1, 9): ex(f"cut {i}", f"AnimElem = {i}", 3200, f"0, -{H // 2 + (i % 3) * 9}", extra=f"facing = {1 if i % 2 else -1}\nscale = {.85 + (i % 3) * .12:.2f}, {.85 + (i % 3) * .12:.2f}")
        ex("the volley", "AnimElem = 10", 3440, "10, 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.15, 1.15\nremovetime = -2"); ex("ground", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 1.7, 1.3")
        raw("[State 3110, volley shake]\ntype = EnvShake\ntrigger1 = AnimElemTime(10) = 4\ntime = 34\nampl = 5")
        raw("[State 3110, volley sound]\ntype = PlaySnd\ntrigger1 = AnimElemTime(10) >= 3 && AnimElemTime(10) <= 21 && (AnimElemTime(10) % 6) = 3\nvalue = S5, 1")
    elif style == "babel":          # Nimrod — The Tower Falls: spear cuts, arrows from above, then the tower comes down
        for i in range(1, 9): ex(f"cut {i}", f"AnimElem = {i}", 3200, f"0, -{H // 2 + (i % 3) * 9}", extra=f"facing = {1 if i % 2 else -1}\nscale = {.8 + (i % 3) * .12:.2f}, {.8 + (i % 3) * .12:.2f}")
        ex("the tower falls", "AnimElem = 10", 3440, "6, 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.2, 1.2\nremovetime = -2"); ex("ground", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 1.9, 1.4")
        raw("[State 3110, tower shake]\ntype = EnvShake\ntrigger1 = AnimElemTime(10) = 3\ntime = 46\nampl = 7")
        raw("[State 3110, brick sound]\ntype = PlaySnd\ntrigger1 = AnimElemTime(10) >= 3 && AnimElemTime(10) <= 27 && (AnimElemTime(10) % 6) = 3\nvalue = S5, 2")
    elif style == "elah":           # Goliath — Valley of Elah: each blow of the spear shakes the valley, then the hillside comes down
        for i in (3, 6, 8):
            ex(f"quake {i}", f"AnimElem = {i}", 3230, "40, 0", postype="p1", extra="scale = 1.25, 1.1")
            raw(f"[State 3110, blow {i}]\ntype = EnvShake\ntrigger1 = AnimElem = {i}\ntime = 14\nampl = 7")
        ex("the hillside", "AnimElem = 10", 3440, "6, 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.25, 1.25\nremovetime = -2"); ex("great quake", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 2.2, 1.6")
        raw("[State 3110, rock shake]\ntype = EnvShake\ntrigger1 = AnimElemTime(10) = 3\ntime = 48\nampl = 9")
        raw("[State 3110, rock sound]\ntype = PlaySnd\ntrigger1 = AnimElemTime(10) >= 3 && AnimElemTime(10) <= 27 && (AnimElemTime(10) % 6) = 3\nvalue = S5, 2")
    elif style == "star":           # David — Shield of David: golden cuts, a launch, and the star is drawn round the opponent and bursts
        for i in range(1, 9): ex(f"arc {i}", f"AnimElem = {i}", 3210, f"0, -{H // 2 + (i % 3) * 8}", extra=f"facing = {1 if i % 2 else -1}\nvfacing = {1 if i % 3 else -1}")
        ex("the star", "AnimElem = 8", 3440, f"0, -{round(H * .75)}", extra="scale = 1.2, 1.2\nremovetime = -2"); ex("ground", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 1.8, 1.35")
        for k, x in enumerate((-34, 0, 34)): ex(f"embers {k}", "AnimElem = 12", 3292, f"{x}, -14", extra="scale = 1.5, 1.5")
        raw("[State 3110, gold]\ntype = AllPalFX\ntrigger1 = AnimElem = 11\ntime = 10\nadd = 60, 44, 6\nmul = 256, 246, 214")
        raw("[State 3110, star shake]\ntype = EnvShake\ntrigger1 = AnimElem = 12\ntime = 28\nampl = 7")
    elif style == "sea":            # Moses — The Sea Closes: lightning on his blows, then the water that stood on either side falls in
        for i in (3, 6): ex(f"bolt {i}", f"AnimElem = {i}", 3220, "0, 0"); raw(f"[State 3110, bolt sound {i}]\ntype = PlaySnd\ntrigger1 = AnimElem = {i}\nvalue = S5, 2")
        for i in (1, 2, 4, 5, 7, 8): ex(f"spark {i}", f"AnimElem = {i}", 3194, f"0, -{H // 2}", extra="scale = .8, .8")
        ex("the sea", "AnimElem = 9", 3440, "0, 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.35, 1.35\nremovetime = -2"); ex("ground", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 1.7, 1.3")
        raw("[State 3110, deep water]\ntype = AllPalFX\ntrigger1 = AnimElem = 9\ntime = 40\nadd = -10, 12, 26\nmul = 200, 232, 256")
        raw("[State 3110, sea shake]\ntype = EnvShake\ntrigger1 = AnimElemTime(9) = 14\ntime = 40\nampl = 8")
    elif style == "gall":           # Samael — One Drop of Gall: eight charges are read, then the sword of the angel of death comes down
        for i in range(1, 9): ex(f"cut {i}", f"AnimElem = {i}", 3200, f"0, -{H // 2 + (i % 3) * 9}", extra=f"facing = {1 if i % 2 else -1}\nscale = {.85 + (i % 3) * .12:.2f}, {.85 + (i % 3) * .12:.2f}")
        ex("the sword", "AnimElemTime(10) = 6", 3440, "ifelse(NumTarget > 0, (Target, Vel X) * 12, 0), 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.25, 1.25\nremovetime = -2"); ex("ground", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 1.8, 1.35")
        raw("[State 3110, the light goes out]\ntype = AllPalFX\ntrigger1 = AnimElem = 10\ntime = 18\nadd = 10, -14, -14\nmul = 176, 128, 132"); raw("[State 3110, red flash]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 8\nadd = 110, 8, 14\nmul = 256, 196, 196")
        raw("[State 3110, sword shake]\ntype = EnvShake\ntrigger1 = AnimElem = 12\ntime = 36\nampl = 9")
    elif style == "abyss":          # Armilus — End of Days: the dark star opens behind the opponent, pulls in the ground, closes and bursts with the launch
        for i in (3, 5, 7): ex(f"quake {i}", f"AnimElem = {i}", 3230, "40, 0", postype="p1", extra="scale = 1, .9")
        ex("the dark star", "AnimElem = 2", 3440, "-24, 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.6, 1.6\nremovetime = -2\nignorehitpause = 0"); out[-1] = out[-1].replace("sprpriority = 6", "sprpriority = -1")
        ex("great quake", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 2.1, 1.5")
        raw("[State 3110, the light goes]\ntype = AllPalFX\ntrigger1 = AnimElem = 2\ntime = 42\nadd = 0, -8, -2\nmul = 222, 190, 214"); raw("[State 3110, the pull]\ntype = EnvShake\ntrigger1 = AnimElem = 2 || AnimElem = 6\ntime = 24\nampl = 5")
        raw("[State 3110, the burst]\ntype = AllPalFX\ntrigger1 = AnimElemTime(2) = 42\ntime = 10\nadd = 130, 60, 84\nmul = 256, 220, 230"); raw("[State 3110, burst shake]\ntype = EnvShake\ntrigger1 = AnimElemTime(2) = 42\ntime = 44\nampl = 10")
        raw("[State 3110, burst sound]\ntype = PlaySnd\ntrigger1 = AnimElemTime(2) = 42\nvalue = S5, 2")
    elif style == "stele":          # Queen Makeda — Stones of Aksum: golden blows, a launch, then the great stele comes up through the floor under the opponent
        for i in range(1, 9): ex(f"arc {i}", f"AnimElem = {i}", 3210, f"0, -{H // 2 + (i % 3) * 8}", extra=f"facing = {1 if i % 2 else -1}\nvfacing = {1 if i % 3 else -1}")
        ex("the stones", "AnimElemTime(10) = 10", 3440, "ifelse(NumTarget > 0, (Target, Vel X) * 8, 0), 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.1, 1.1\nremovetime = -2"); out[-1] = out[-1].replace("sprpriority = 6", "sprpriority = -1"); ex("ground", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 2, 1.4")
        for k, x in enumerate((-40, 0, 40)): ex(f"embers {k}", "AnimElem = 12", 3292, f"{x}, -14", extra="scale = 1.6, 1.6")
        raw("[State 3110, morning]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 12\nadd = 74, 52, 10\nmul = 256, 244, 214")
        raw("[State 3110, stone shake]\ntype = EnvShake\ntrigger1 = AnimElemTime(10) = 10\ntime = 42\nampl = 8"); raw("[State 3110, stone sound]\ntype = PlaySnd\ntrigger1 = AnimElemTime(10) = 11 || AnimElemTime(10) = 23\nvalue = S5, 2")
    elif style == "pillars":        # Samson — Between the Pillars: three blows that shake the house, then both pillars come down on the opponent with the last one
        for i in (3, 8):
            ex(f"quake {i}", f"AnimElem = {i}", 3230, "40, 0", postype="p1", extra="scale = 1.1, 1")
            raw(f"[State 3110, blow {i}]\ntype = EnvShake\ntrigger1 = AnimElem = {i}\ntime = 12\nampl = 6")
        ex("the pillars", "AnimElem = 6", 3440, "0, 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.14, 1.14\nremovetime = -2\nignorehitpause = 0"); ex("great quake", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 2.2, 1.6")
        raw("[State 3110, the house leans]\ntype = EnvShake\ntrigger1 = AnimElem = 6\ntime = 36\nampl = 4"); raw("[State 3110, the house falls]\ntype = EnvShake\ntrigger1 = AnimElem = 12\ntime = 48\nampl = 11")
        raw("[State 3110, falling light]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 9\nadd = 90, 66, 40\nmul = 256, 240, 220"); raw("[State 3110, stone sound]\ntype = PlaySnd\ntrigger1 = AnimElem = 6 || AnimElem = 10 || AnimElem = 12\nvalue = S5, 2")
    elif style == "bethel":         # King Jeroboam — The Calf of Bethel: golden blows, a launch, and the calf rises on its altar in a wall of fire
        for i in range(1, 9): ex(f"arc {i}", f"AnimElem = {i}", 3210, f"0, -{H // 2 + (i % 3) * 8}", extra=f"facing = {1 if i % 2 else -1}\nvfacing = {1 if i % 3 else -1}")
        ex("the calf", "AnimElem = 8", 3440, "8, 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.16, 1.16\nremovetime = -2\nignorehitpause = 0"); out[-1] = out[-1].replace("sprpriority = 6", "sprpriority = -1")
        ex("ground", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 2, 1.45")
        for k, x in enumerate((-44, 0, 44)): ex(f"embers {k}", "AnimElem = 12", 3292, f"{x}, -14", extra="scale = 1.7, 1.7")
        raw("[State 3110, the blaze]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 16\nadd = 84, 50, 0\nmul = 256, 238, 200"); raw("[State 3110, altar shake]\ntype = EnvShake\ntrigger1 = AnimElem = 8 || AnimElem = 12\ntime = 34\nampl = 7")
        raw("[State 3110, altar sound]\ntype = PlaySnd\ntrigger1 = AnimElem = 8 || AnimElem = 12\nvalue = S5, 2")
    elif style == "pyramid":        # The King of Cush — Pyramid of the Sun: golden blows, a launch, the pyramid comes up through the sand, the sun stands on its point and the arrows come down
        for i in range(1, 9): ex(f"arc {i}", f"AnimElem = {i}", 3210, f"0, -{H // 2 + (i % 3) * 8}", extra=f"facing = {1 if i % 2 else -1}\nvfacing = {1 if i % 3 else -1}")
        ex("the pyramid", "AnimElem = 7", 3440, "10, 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.12, 1.12\nremovetime = -2\nignorehitpause = 0"); out[-1] = out[-1].replace("sprpriority = 6", "sprpriority = -1")
        ex("ground", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 2, 1.45")
        for k, x in enumerate((-44, 0, 44)): ex(f"embers {k}", "AnimElem = 12", 3292, f"{x}, -14", extra="scale = 1.6, 1.6")
        raw("[State 3110, noon]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 18\nadd = 80, 56, 10\nmul = 256, 242, 212"); raw("[State 3110, sand shake]\ntype = EnvShake\ntrigger1 = AnimElem = 7 || AnimElem = 12\ntime = 34\nampl = 7")
        raw("[State 3110, stone sound]\ntype = PlaySnd\ntrigger1 = AnimElem = 7\nvalue = S5, 2"); raw("[State 3110, arrow sound]\ntype = PlaySnd\ntrigger1 = AnimElemTime(12) >= 4 && AnimElemTime(12) <= 28 && (AnimElemTime(12) % 6) = 4\nvalue = S5, 1")
    elif style == "firstcrown":     # King Shaul — The First Crown: spear blows, a launch, light runs down like oil and the first crown of Israel comes down through it
        for i in range(1, 9): ex(f"arc {i}", f"AnimElem = {i}", 3210, f"0, -{H // 2 + (i % 3) * 8}", extra=f"facing = {1 if i % 2 else -1}\nvfacing = {1 if i % 3 else -1}")
        ex("the crown", "AnimElem = 7", 3440, "0, 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.1, 1.1\nremovetime = -2\nignorehitpause = 0"); ex("ground", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 1.9, 1.4")
        raw("[State 3110, oil light]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 16\nadd = 84, 66, 24\nmul = 256, 244, 216"); raw("[State 3110, the crown lands]\ntype = EnvShake\ntrigger1 = AnimElem = 12\ntime = 36\nampl = 8")
        raw("[State 3110, crown sound]\ntype = PlaySnd\ntrigger1 = AnimElem = 7 || AnimElem = 12\nvalue = S5, 2")
    elif style == "eightspears":    # Yehuda Maccabee — Eight Iron Spears: hammer blows, a launch, eight iron spears come down in a row with a lamp on each, and when the last is lit they all burn up
        for i in (3, 6): ex(f"quake {i}", f"AnimElem = {i}", 3230, "40, 0", postype="p1", extra="scale = 1.05, .95"); raw(f"[State 3110, blow {i}]\ntype = EnvShake\ntrigger1 = AnimElem = {i}\ntime = 10\nampl = 5")
        ex("the eight spears", "AnimElem = 7", 3440, "0, 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.1, 1.1\nremovetime = -2\nignorehitpause = 0"); ex("ground", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 1.9, 1.4")
        raw("[State 3110, the lamps]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 22\nadd = 78, 50, 10\nmul = 256, 242, 212"); raw("[State 3110, they stand]\ntype = EnvShake\ntrigger1 = AnimElem = 12\ntime = 30\nampl = 7")
        raw("[State 3110, spear sound]\ntype = PlaySnd\ntrigger1 = AnimElemTime(7) >= 4 && AnimElemTime(7) <= 28 && (AnimElemTime(7) % 6) = 4\nvalue = S5, 1"); raw("[State 3110, lamp sound]\ntype = PlaySnd\ntrigger1 = AnimElem = 12\nvalue = S5, 2")
    elif style == "anchor":         # King Antiochus IV — The Anchor of Seleucus: blows of staff and sword, a launch, a storm, and the gold anchor comes down on its chain
        for i in range(1, 9): ex(f"arc {i}", f"AnimElem = {i}", 3210, f"0, -{H // 2 + (i % 3) * 8}", extra=f"facing = {1 if i % 2 else -1}\nvfacing = {1 if i % 3 else -1}")
        ex("the anchor", "AnimElem = 7", 3440, "0, 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.12, 1.12\nremovetime = -2\nignorehitpause = 0"); ex("great quake", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 2.1, 1.5")
        raw("[State 3110, the storm]\ntype = AllPalFX\ntrigger1 = AnimElem = 7\ntime = 22\nadd = -8, -12, 18\nmul = 196, 188, 256"); raw("[State 3110, the strike]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 7\nadd = 120, 110, 160"); raw("[State 3110, the anchor lands]\ntype = EnvShake\ntrigger1 = AnimElem = 12\ntime = 44\nampl = 11")
        raw("[State 3110, chain sound]\ntype = PlaySnd\ntrigger1 = AnimElem = 7 || AnimElem = 12\nvalue = S5, 2"); raw("[State 3110, thunder sound]\ntype = PlaySnd\ntrigger1 = AnimElemTime(12) = 5\nvalue = S5, 1")
    elif style == "sixsteps":       # King Solomon — Six Steps to the Throne: blows of staff and sword, a launch, the throne comes up out of the floor with its lions, and the light falls
        for i in range(1, 9): ex(f"arc {i}", f"AnimElem = {i}", 3210, f"0, -{H // 2 + (i % 3) * 8}", extra=f"facing = {1 if i % 2 else -1}\nvfacing = {1 if i % 3 else -1}")
        ex("the throne", "AnimElem = 7", 3440, "16, 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.14, 1.14\nremovetime = -2\nignorehitpause = 0"); out[-1] = out[-1].replace("sprpriority = 6", "sprpriority = -1"); ex("ground", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 1.9, 1.4")
        raw("[State 3110, it comes up]\ntype = EnvShake\ntrigger1 = AnimElem = 7\ntime = 30\nampl = 6"); raw("[State 3110, the sentence]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 16\nadd = 82, 70, 34\nmul = 256, 246, 222"); raw("[State 3110, it stands]\ntype = EnvShake\ntrigger1 = AnimElem = 12\ntime = 34\nampl = 9")
        raw("[State 3110, stone sound]\ntype = PlaySnd\ntrigger1 = AnimElem = 7\nvalue = S5, 2"); raw("[State 3110, throne sound]\ntype = PlaySnd\ntrigger1 = AnimElem = 12\nvalue = S5, 1")
    elif style == "saltpillar":     # Lot — Do Not Look Back: blows of the staff, a launch, fire and sulfur come down, and a pillar of salt stands where the opponent was
        for i in range(1, 9): ex(f"arc {i}", f"AnimElem = {i}", 3210, f"0, -{H // 2 + (i % 3) * 8}", extra=f"facing = {1 if i % 2 else -1}\nvfacing = {1 if i % 3 else -1}")
        ex("fire and salt", "AnimElem = 7", 3440, "6, 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.14, 1.14\nremovetime = -2\nignorehitpause = 0"); out[-1] = out[-1].replace("sprpriority = 6", "sprpriority = -1"); ex("ground", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 1.9, 1.4")
        raw("[State 3110, sulfur light]\ntype = AllPalFX\ntrigger1 = AnimElem = 7\ntime = 30\nadd = 34, 8, -14\nmul = 250, 206, 176"); raw("[State 3110, the rain]\ntype = EnvShake\ntrigger1 = AnimElem = 7\ntime = 30\nampl = 5"); raw("[State 3110, salt]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 9\nadd = 52, 52, 62"); raw("[State 3110, it stands]\ntype = EnvShake\ntrigger1 = AnimElem = 12\ntime = 36\nampl = 9")
        raw("[State 3110, fire sound]\ntype = PlaySnd\ntrigger1 = AnimElem = 7\nvalue = S5, 2"); raw("[State 3110, salt sound]\ntype = PlaySnd\ntrigger1 = AnimElem = 12\nvalue = S5, 1")
    elif style == "silver":         # Delilah — Eleven Hundred Pieces of Silver: cuts, a launch, and the silver of the five lords comes down like hail
        for i in range(1, 9): ex(f"cut {i}", f"AnimElem = {i}", 3200, f"0, -{H // 2 + (i % 3) * 9}", extra=f"facing = {1 if i % 2 else -1}\nscale = {.80 + (i % 3) * .12:.2f}, {.80 + (i % 3) * .12:.2f}")
        ex("the silver", "AnimElem = 7", 3440, "4, 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.14, 1.14\nremovetime = -2\nignorehitpause = 0"); ex("ground", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 1.8, 1.35")
        raw("[State 3110, silver light]\ntype = AllPalFX\ntrigger1 = AnimElem = 7\ntime = 34\nadd = -6, 0, 14\nmul = 226, 232, 250"); raw("[State 3110, it lands]\ntype = EnvShake\ntrigger1 = AnimElem = 12\ntime = 40\nampl = 8"); raw("[State 3110, paid]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 8\nadd = 70, 74, 86")
        raw("[State 3110, coin sound]\ntype = PlaySnd\ntrigger1 = AnimElemTime(7) >= 8 && AnimElemTime(7) <= 52 && (AnimElemTime(7) % 7) = 1\nvalue = S5, 0"); raw("[State 3110, heap sound]\ntype = PlaySnd\ntrigger1 = AnimElem = 12\nvalue = S5, 2")
    elif style == "volley":         # Rossella — The Last Dance: blades and point-blank shots, a launch, and then she empties the pistol
        for i in (1, 3, 4, 6, 7): ex(f"cut {i}", f"AnimElem = {i}", 3200, f"0, -{H // 2 + (i % 3) * 9}", extra=f"facing = {1 if i % 2 else -1}\nscale = {.80 + (i % 3) * .12:.2f}, {.80 + (i % 3) * .12:.2f}")
        for i, (mx, my) in ((2, spec["moves"]["special4"]["muzzles"][1]), (5, spec["moves"]["special4"]["muzzles"][0]), (8, spec["moves"]["finisher"]["muzzle"])): ex(f"flash {i}", f"AnimElem = {i}", 1361, f"{mx}, -{my}", postype="p1", extra="removetime = 6\nontop = 1"); ex(f"burst {i}", f"AnimElem = {i}", 3194, f"0, -{H // 2 + 14}", extra="scale = 1.3, 1.3"); raw(f"[State 3110, shot sound {i}]\ntype = PlaySnd\ntrigger1 = AnimElem = {i}\nvalue = S5, 1")
        ex("the volley", "AnimElem = 9", 3440, "0, 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0) * .8", extra="scale = 1.1, 1.1\nremovetime = -2\nignorehitpause = 0"); ex("ground", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 1.8, 1.35")
        raw("[State 3110, powder light]\ntype = AllPalFX\ntrigger1 = AnimElem = 9\ntime = 26\nadd = -8, -2, 18\nmul = 216, 222, 256"); raw("[State 3110, the last two]\ntype = AllPalFX\ntrigger1 = AnimElemTime(9) = 30\ntime = 7\nadd = 120, 112, 96"); raw("[State 3110, the blast]\ntype = EnvShake\ntrigger1 = AnimElemTime(9) = 30\ntime = 40\nampl = 10")
        raw("[State 3110, volley sound]\ntype = PlaySnd\ntrigger1 = AnimElemTime(9) >= 0 && AnimElemTime(9) <= 26 && (AnimElemTime(9) % 4) = 0\nvalue = S5, 1"); raw("[State 3110, blast sound]\ntype = PlaySnd\ntrigger1 = AnimElemTime(9) = 30\nvalue = S5, 2")
    elif style == "onewing":        # Ashmedai — One Wing in the Sky: blows, a launch, the two wings open and close on whoever is between them
        for i in range(1, 9): ex(f"arc {i}", f"AnimElem = {i}", 3210, f"0, -{H // 2 + (i % 3) * 8}", extra=f"facing = {1 if i % 2 else -1}\nvfacing = {1 if i % 3 else -1}")
        ex("the wings", "AnimElem = 7", 3440, "0, 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.1, 1.1\nremovetime = -2\nignorehitpause = 0"); ex("great quake", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 2.1, 1.5")
        raw("[State 3110, the dark between]\ntype = AllPalFX\ntrigger1 = AnimElem = 7\ntime = 24\nadd = 10, -14, -14\nmul = 236, 176, 176"); raw("[State 3110, they close]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 7\nadd = 140, 90, 50"); raw("[State 3110, wing shake]\ntype = EnvShake\ntrigger1 = AnimElem = 12\ntime = 42\nampl = 11")
        raw("[State 3110, wing sound]\ntype = PlaySnd\ntrigger1 = AnimElem = 7\nvalue = S5, 2"); raw("[State 3110, blow sound]\ntype = PlaySnd\ntrigger1 = AnimElem = 12\nvalue = S5, 1")
    elif style == "ambush":         # King Agag — The Ambush at Refidim: sword blows, a launch, the sand comes up with eyes in it, and the spears come down out of the back of it
        for i in range(1, 9): ex(f"arc {i}", f"AnimElem = {i}", 3210, f"0, -{H // 2 + (i % 3) * 8}", extra=f"facing = {1 if i % 2 else -1}\nvfacing = {1 if i % 3 else -1}")
        ex("the ambush", "AnimElem = 7", 3440, "4, 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.16, 1.16\nremovetime = -2\nignorehitpause = 0"); out[-1] = out[-1].replace("sprpriority = 6", "sprpriority = -1"); ex("ground", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 1.9, 1.4")
        raw("[State 3110, sand light]\ntype = AllPalFX\ntrigger1 = AnimElem = 7\ntime = 34\nadd = 20, 6, -14\nmul = 236, 214, 180"); raw("[State 3110, they land]\ntype = EnvShake\ntrigger1 = AnimElem = 12\ntime = 36\nampl = 8")
        raw("[State 3110, spear sound]\ntype = PlaySnd\ntrigger1 = AnimElemTime(7) >= 16 && AnimElemTime(7) <= 36 && (AnimElemTime(7) % 5) = 1\nvalue = S5, 1"); raw("[State 3110, sand sound]\ntype = PlaySnd\ntrigger1 = AnimElem = 7\nvalue = S5, 2")
    elif style == "fivelords":      # King Achish — The Five Lords: blows of the staff, then five shields close round the opponent with the launch and the spears go up
        for i in (3, 6): ex(f"quake {i}", f"AnimElem = {i}", 3230, "40, 0", postype="p1", extra="scale = 1.05, .95"); raw(f"[State 3110, blow {i}]\ntype = EnvShake\ntrigger1 = AnimElem = {i}\ntime = 10\nampl = 5")
        ex("the five lords", "AnimElem = 7", 3440, "0, 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.1, 1.1\nremovetime = -2\nignorehitpause = 0"); ex("great quake", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 2.1, 1.5")
        raw("[State 3110, the shields close]\ntype = EnvShake\ntrigger1 = AnimElem = 12\ntime = 44\nampl = 10"); raw("[State 3110, bronze flash]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 10\nadd = 100, 76, 40\nmul = 256, 238, 210")
        raw("[State 3110, shield sound]\ntype = PlaySnd\ntrigger1 = AnimElem = 7 || AnimElem = 12\nvalue = S5, 2"); raw("[State 3110, spear sound]\ntype = PlaySnd\ntrigger1 = AnimElemTime(12) = 5\nvalue = S5, 1")
    elif style == "bound":          # Shemyaza — Bound Beneath the Hills: chains come out of the ground with the second blow, draw tight, and burst with the launch
        for i in (3, 6, 8):
            ex(f"quake {i}", f"AnimElem = {i}", 3230, "40, 0", postype="p1", extra="scale = 1.1, 1")
            raw(f"[State 3110, blow {i}]\ntype = EnvShake\ntrigger1 = AnimElem = {i}\ntime = 12\nampl = 6")
        ex("the chains", "AnimElem = 2", 3440, "0, 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.05, 1.05\nremovetime = -2"); ex("great quake", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 2.1, 1.5")
        raw("[State 3110, the deep]\ntype = AllPalFX\ntrigger1 = AnimElem = 2\ntime = 36\nadd = -6, -10, 14\nmul = 200, 192, 256"); raw("[State 3110, chain sound]\ntype = PlaySnd\ntrigger1 = AnimElem = 2 || AnimElem = 5 || AnimElem = 10\nvalue = S5, 2")
        raw("[State 3110, last shake]\ntype = EnvShake\ntrigger1 = AnimElem = 10\ntime = 40\nampl = 8")
    elif style == "forge":          # Azazel — Dudael: burning cuts, a launch, and the opponent comes down on every blade he ever forged
        for i in range(1, 9): ex(f"arc {i}", f"AnimElem = {i}", 3210, f"0, -{H // 2 + (i % 3) * 8}", extra=f"facing = {1 if i % 2 else -1}\nvfacing = {1 if i % 3 else -1}")
        ex("the blades", "AnimElemTime(10) = 12", 3440, "ifelse(NumTarget > 0, (Target, Vel X) * 8, 0), 0 - ifelse(NumTarget > 0, (Target, Pos Y), 0)", extra="scale = 1.15, 1.15\nremovetime = -2"); ex("ground", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 2, 1.4")
        for k, x in enumerate((-40, 0, 40)): ex(f"embers {k}", "AnimElem = 12", 3292, f"{x}, -14", extra="scale = 1.6, 1.6")
        raw("[State 3110, forge flash]\ntype = AllPalFX\ntrigger1 = AnimElem = 12\ntime = 10\nadd = 100, 40, 0\nmul = 256, 220, 190")
        raw("[State 3110, blade shake]\ntype = EnvShake\ntrigger1 = AnimElemTime(10) = 12\ntime = 40\nampl = 8"); raw("[State 3110, blade sound]\ntype = PlaySnd\ntrigger1 = AnimElemTime(10) = 13 || AnimElemTime(10) = 18 || AnimElemTime(10) = 23\nvalue = S5, 1")
    elif style == "quake":          # Bulwark — Total Lockout: every hammer slam quakes the ground
        for i in (3, 6, 8):
            ex(f"quake {i}", f"AnimElem = {i}", 3230, "40, 0", postype="p1")
            raw(f"[State 3110, slam shake {i}]\ntype = EnvShake\ntrigger1 = AnimElem = {i}\ntime = 12\nampl = 6")
        ex("great quake", "AnimElem = 12", 3230, "30, 0 - Pos Y", postype="p1", extra="scale = 2.2, 1.6")
        raw("[State 3110, quake shake]\ntype = EnvShake\ntrigger1 = AnimElem = 12\ntime = 30\nampl = 9")
    return "".join(out)

ITEM_THROW = {  # kind: (projanim, velocity, accel, damage, ground knockback, air knockback, remove time, hit anim)
    1: (7311, "4.6, -2.6", "0, .2", 120, "-5.5, -4", "-5, -5", 120, 7320),
    2: (7312, "4.2, -4.2", "0, .24", 170, "-6.5, -7", "-6, -7", 80, 7320),
    3: (7313, "8, 0", "0, 0", 90, "-4, -3", "-4, -4", 90, 7320),
}

def brawl_states(H):
    """Brawl Room items: holding (explod), throwing (7400 ground / 7410 air)."""
    def throws(st):
        out = []
        for kind, (anim, vel, acc, dmg, gv, av, rt, hit) in ITEM_THROW.items():
            for d, cond, v in (("fwd", '!(command = "holdup") && !(command = "holddown" && statetype = A)', vel),
                               ("up", 'command = "holdup"', "1.2, -7.5"),
                               ("spike", 'command = "holddown" && statetype = A', "1, 6")):
                out.append(f"""[State {st}, throw {kind} {d}]
type = Projectile
trigger1 = Time = 3 && var(31) = {kind} && {cond}
projid = 7400
projanim = {anim}
projhitanim = {hit}
projremanim = {hit if kind == 2 else -1}
projscale = {round(1 / RIG_OUT, 6)}, {round(1 / RIG_OUT, 6)}
projpriority = 3
offset = 18, -{round(H * 0.6)}
velocity = {v}
accel = {acc if d != "spike" else "0, .1"}
projremovetime = {rt}
projedgebound = 200
projstagebound = 300
projheightbound = -600, 400
attr = S, SP
damage = {dmg}, 0
animtype = Heavy
guardflag = MA
hitflag = MAF
priority = 5, Hit
pausetime = 0, 10
sparkno = -1
guard.sparkno = -1
hitsound = S5,{1 if kind == 2 else 2}
guardsound = S6,0
ground.type = High
ground.slidetime = 14
ground.hittime = 16
ground.velocity = {gv}
air.velocity = {av}
air.fall = 1
fall = 1
fall.recover = 1

""")
        return "".join(out)
    common = lambda st: f"""[State {st}, remember]
type = VarSet
trigger1 = Time = 0
v = 31
value = map(arena_hold)

{throws(st)}[State {st}, empty hands]
type = MapSet
trigger1 = Time = 3
map = "arena_hold"
value = 0

[State {st}, item leaves hand]
type = RemoveExplod
trigger1 = Time = 3
id = 7300

"""
    return f"""; ── Brawl Room items (tools/brawlforge.py): hold, throw ──
[Statedef 7400]
type = S
movetype = A
physics = S
anim = 210
ctrl = 0
velset = 0, 0
poweradd = 20

{common(7400)}[State 7400, end]
type = ChangeState
trigger1 = AnimTime = 0 || Time >= 22
value = 0
ctrl = 1

[Statedef 7410]
type = A
movetype = A
physics = A
anim = 610
ctrl = 0
poweradd = 20

{common(7410)}[State 7410, end]
type = ChangeState
trigger1 = AnimTime = 0 || Time >= 22
value = 50
ctrl = 1

"""

def brawl_minus3(H):
    return f"""
[State -3, brawl: Arena fighter]
type = MapSet
trigger1 = map(arena_arena) = 0
map = "arena_arena"
value = 1

[State -3, brawl: near-item fades]
type = MapAdd
trigger1 = map(arena_near) > 0
map = "arena_near"
value = -1

[State -3, brawl: pick-up press fades]
type = MapAdd
trigger1 = map(arena_pick) > 0
map = "arena_pick"
value = -1

[State -3, brawl: dropped when hit]
type = MapSet
trigger1 = map(arena_hold) > 0 && movetype = H
map = "arena_hold"
value = 0

[State -3, brawl: item in hand]
type = Explod
trigger1 = map(arena_hold) > 0 && NumExplod(7300) = 0 && !(stateno = [7400, 7410])
anim = 7300 + map(arena_hold)
id = 7300
postype = p1
pos = 16, -{round(H * 0.62)}
scale = {round(1 / RIG_OUT, 6)}, {round(1 / RIG_OUT, 6)}
bindtime = -1
removetime = -1
ownpal = 1
sprpriority = 4
ignorehitpause = 1

[State -3, brawl: hands empty]
type = RemoveExplod
trigger1 = map(arena_hold) = 0 && NumExplod(7300) > 0
id = 7300
"""

def _sc(name, typ, trig, **kw):
    """one state controller, for state 190"""
    return f"[State 190, {name}]\ntype = {typ}\ntrigger1 = {trig}\n" + "".join(f"{k.replace('_', '.') if k == 'x_' else k} = {v}\n" for k, v in kw.items()) + "\n"

ENTRANCES = {   # theme: (description, animation)
    "holy": "a pillar of heavenly light strikes down",
    "digital": "a scan beam builds him out of light",
    "glyph": "steps out of a turning key-glyph circle",
    "hero": "flies down from the sky into a hero landing",
    "vault": "marches in and slams the ground",
    "blades": "dashes in and cuts the air",
    "hellfire": "erupts from a column of hellfire",
    "shadow": "rises out of a pool of black smoke",
    "stunt": "leaps out of a pyrotechnic explosion",
    "lightning": "a lightning bolt strikes and he crackles to life",
    "lion": "raises his sword to a golden lion's roar",
    "aura": "powers up in a rising aura with shaking ground and flying rubble",
    "witch": "rises out of a burning circle and spreads wings of shadow",
}

ALT_THEMES = {   # fighter id: three entrances (the first is the signature one); one is picked at random each round
    "axis": ["digital", "glyph", "lightning"], "bulwark": ["vault", "hero", "lightning"],
    "cipher": ["glyph", "digital", "shadow"], "israel": ["hero", "lion", "aura"],
    "lior": ["holy", "hero", "aura"], "nephilim": ["vault", "aura", "shadow"], "angel": ["shadow", "hellfire", "aura"], "theodore": ["hero", "lightning", "aura"], "shoshana": ["blades", "lightning", "shadow"], "rossella": ["blades", "stunt", "aura"], "delilah": ["shadow", "blades", "glyph"],
    "satan": ["hellfire", "shadow", "vault"], "sitra": ["shadow", "hellfire", "glyph"],
    "stuntz": ["aura", "stunt", "lightning"], "volt": ["lightning", "stunt", "blades"],
    "yosef": ["lion", "blades", "vault"],
    "michael": ["hero", "holy", "aura"], "gabriel": ["holy", "lightning", "aura"], "raphael": ["holy", "glyph", "aura"],
    "uriel": ["aura", "hero", "holy"], "metatron": ["glyph", "holy", "digital"],
    "lilith": ["witch", "shadow", "hellfire"], "cain": ["shadow", "hero", "aura"],
    "noah": ["vault", "lightning", "aura"], "ramses": ["aura", "blades", "holy"], "titus": ["blades", "vault", "hero"],
    "nimrod": ["vault", "blades", "lion"], "moses": ["holy", "lightning", "aura"], "david": ["lion", "holy", "blades"], "goliath": ["vault", "aura", "blades"],
    "samson": ["lion", "vault", "aura"], "jeroboam": ["vault", "hellfire", "lion"], "cush": ["aura", "vault", "holy"], "achish": ["blades", "vault", "lion"], "shaul": ["vault", "aura", "blades"], "maccabee": ["blades", "holy", "aura"], "antiochus": ["vault", "blades", "hellfire"], "solomon": ["holy", "vault", "aura"], "ashmedai": ["hellfire", "vault", "blades"], "lot": ["hellfire", "vault", "aura"], "agag": ["blades", "hellfire", "lion"],
}

RIVALS = {   # fighter id -> in-game names of the fighters it has a rival intro against
    "lior": ["The Satan"], "satan": ["Lior ben Iftah", "Shoshana"],
    "yosef": ["The Sitra Achra"], "sitra": ["Yosef ben Ephraim"],
    "axis": ["Cipher"], "cipher": ["AXIS"],
    "israel": ["Super Stuntz"], "stuntz": ["Israel"],
    "volt": ["Bulwark"], "bulwark": ["Volt", "Nephilim"],
    "shoshana": ["The Satan"], "nephilim": ["Bulwark", "General Theodore"], "angel": ["Lior ben Iftah"], "theodore": ["Nephilim"],
    "michael": ["The Satan"], "gabriel": ["Nephilim"], "raphael": ["Angel of Death"], "uriel": ["The Sitra Achra"], "metatron": ["The Satan"],
}
RIVALS["lilith"] = ["Archangel Raphael"]
RIVALS["raphael"] += ["Lilith"]
RIVALS["cain"] = ["Yosef ben Ephraim"]
RIVALS["yosef"] += ["Cain"]
RIVALS["noah"] = ["Nephilim"]
RIVALS["ramses"] = ["Israel"]
RIVALS["titus"] = ["Yosef ben Ephraim", "Pharaoh Ramses"]
RIVALS["ramses"] += ["General Titus"]
RIVALS["yosef"] += ["General Titus"]
RIVALS["israel"] += ["Pharaoh Ramses"]
RIVALS["nimrod"] = ["Noah"]
RIVALS["noah"] += ["King Nimrod"]
RIVALS["moses"] = ["Pharaoh Ramses"]
RIVALS["ramses"] += ["Moses"]
RIVALS["david"] = ["Goliath The Philistine"]
RIVALS["goliath"] = ["King David"]
RIVALS["satan"] += ["Archangel Michael", "Metatron"]
RIVALS["nephilim"] += ["Archangel Gabriel", "Noah"]
RIVALS["angel"] += ["Archangel Raphael"]
RIVALS["sitra"] += ["Archangel Uriel"]
RIVALS["samael"] = ["Moses", "Archangel Michael", "Lilith"]
RIVALS["shemyaza"] = ["Archangel Michael", "Nephilim"]
RIVALS["azazel"] = ["Archangel Raphael"]
RIVALS["kokabiel"] = ["Archangel Uriel"]
RIVALS["moses"] += ["Samael The Fallen Angel"]
RIVALS["michael"] += ["Shemyaza The Fallen Angel", "Samael The Fallen Angel"]
RIVALS["lilith"] += ["Samael The Fallen Angel"]
RIVALS["nephilim"] += ["Shemyaza The Fallen Angel"]
RIVALS["raphael"] += ["Azazel The Fallen Angel"]
RIVALS["uriel"] += ["Kokabiel"]
RIVALS["armilus"] = ["Yosef ben Ephraim", "King David"]
RIVALS["makeda"] = ["General Titus", "Pharaoh Ramses"]
RIVALS["titus"] += ["Queen Makeda"]
RIVALS["ramses"] += ["Queen Makeda"]
RIVALS["yosef"] += ["Armilus"]
RIVALS["david"] += ["Armilus"]
for _a, _b in (("samson", "achish"), ("samson", "goliath"), ("jeroboam", "yosef"), ("jeroboam", "david"), ("cush", "nimrod"), ("cush", "moses"), ("achish", "david"), ("shaul", "achish"), ("shaul", "goliath"), ("shaul", "david"), ("shaul", "sitra"), ("makeda", "lilith"), ("moses", "angel"), ("samael", "david"), ("maccabee", "antiochus"), ("maccabee", "titus"), ("antiochus", "david"), ("solomon", "ashmedai"), ("solomon", "makeda"), ("solomon", "jeroboam"), ("ashmedai", "lilith"), ("agag", "shaul"), ("agag", "moses"), ("agag", "israel"), ("lot", "nimrod"), ("lot", "angel"), ("gabriel", "samael"), ("delilah", "samson"), ("delilah", "achish"), ("rossella", "shoshana"), ("rossella", "stuntz")):
    _N = {"samson": "Samson", "achish": "King Achish", "goliath": "Goliath The Philistine", "jeroboam": "King Jeroboam", "yosef": "Yosef ben Ephraim", "david": "King David", "cush": "King of Cush", "nimrod": "King Nimrod", "moses": "Moses", "shaul": "King Shaul", "maccabee": "Yehuda Maccabee", "antiochus": "King Antiochus IV Epiphanes", "titus": "General Titus", "solomon": "King Solomon", "ashmedai": "Ashmedai", "agag": "King Agag", "israel": "Israel", "sitra": "The Sitra Achra", "makeda": "Queen Makeda", "lilith": "Lilith", "angel": "Angel of Death", "samael": "Samael The Fallen Angel", "lot": "Lot", "gabriel": "Archangel Gabriel", "delilah": "Delilah", "rossella": "Rossella", "shoshana": "Shoshana", "stuntz": "Super Stuntz"}
    for _x, _y in ((_a, _b), (_b, _a)):
        if _N[_y] not in RIVALS.setdefault(_x, []): RIVALS[_x].append(_N[_y])

def entrance_state(spec, H, ex):
    """State 190 picks one of three entrance states (1901-1903) at random; imported/unknown fighters get their single theme."""
    themes = spec.get("themes") or ALT_THEMES.get(spec.get("id"), [spec.get("theme", "holy")])
    themes = (list(themes) * 3)[:3] if len(themes) < 3 else list(themes)[:3]
    out = """; ── Entrance: random of three ──
[Statedef 190]
type = S
movetype = I
physics = S
ctrl = 0
anim = 190
velset = 0, 0

[State 190, intro]
type = AssertSpecial
trigger1 = 1
flag = Intro

"""
    for sk, (b, col) in EDITION_FX.items():   # edition owners get their own entrance
        out += f"[State 190, edition {sk}]\ntype = ChangeState\ntrigger1 = map(arena_skin) = {sk} && Random % 2 = 0\nvalue = {EDITION_ENTRANCE[sk]}\n\n"
    rv = [n for n in RIVALS.get(spec.get("id"), [])]
    for n in rv:
        out += f'[State 190, rival {n}]\ntype = ChangeState\ntrigger1 = P2Name = "{n}" && Random % 2 = 0\nvalue = 1904\n\n'
    for i, th in enumerate(themes):
        out += f"[State 190, pick {i}]\ntype = ChangeState\ntrigger1 = {'Random % 3 = ' + str(i) if i < 2 else '1'}\nvalue = {1901 + i}\n\n"
    for i, th in enumerate(themes):
        out += _entrance_body(spec, H, ex, th, 1901 + i)
    for sk, (b, col) in EDITION_FX.items():   # 1905 Divine (gold), 1906 QuantumAI (blue): powering up on the spot
        body = _entrance_body(spec, H, ex, "aura", EDITION_ENTRANCE[sk], tint=col)
        for old, off in (("anim = 3196", 0), ("anim = 3192", 1), ("anim = 3198", 2), ("anim = 3272", 3)):
            body = body.replace(old, f"anim = {b + off}")
        out += body.replace("(aura)", "(Divine Edition: gold power-up)" if sk == 2 else "(QuantumAI Edition: blue power-up)")
    if rv:
        out += """; ── Rival stare-down (only when facing a rival) ──
[Statedef 1904]
type = S
movetype = I
physics = S
ctrl = 0
anim = 0
velset = 0, 0

[State 1904, intro]
type = AssertSpecial
trigger1 = 1
flag = Intro

[State 1904, banner]
type = Explod
trigger1 = Time = 4 && TeamSide = 1
anim = 3276
postype = p1
pos = 0, -170
removetime = 49
sprpriority = 9
ontop = 1

[State 1904, stare zoom]
type = Zoom
trigger1 = Time = 6
scale = 1.12
time = 34

[State 1904, tension]
type = PalFX
trigger1 = Time = 20
time = 18
add = 40, 40, 60
mul = 256, 256, 256

[State 1904, rumble]
type = EnvShake
trigger1 = Time = 24
time = 14
ampl = 2
freq = 60

[State 1904, done]
type = ChangeState
trigger1 = Time >= 52
value = 0

"""
    return out

def _entrance_body(spec, H, ex, th, st, tint=None):
    acc = list(tint) if tint else spec["style"]["accent"]
    head = lambda anim, physics="S": f"""; ── Entrance ({th}): {ENTRANCES.get(th, '')} ──
[Statedef {st}]
type = S
movetype = I
physics = {physics}
ctrl = 0
anim = {anim}
velset = 0, 0

[State {st}, intro]
type = AssertSpecial
trigger1 = 1
flag = Intro

"""
    done = _sc("done", "ChangeState", "AnimTime = 0 && (Anim = 190 || Anim = 186 || Anim = 188 || Anim = 193)", value=0)
    hide = lambda t: _sc("hidden", "AssertSpecial", f"Time < {t}", flag="Invisible")
    flash = lambda t, add, time=16: _sc("flash", "PalFX", f"Time = {t}", time=time, add=add, mul="256, 256, 256")
    shake = lambda t, time, ampl, freq=60: _sc(f"shake {t}", "EnvShake", f"Time = {t}", time=time, ampl=ampl, freq=freq)
    snd = lambda t, v: _sc(f"sound {t}", "PlaySnd", f"Time = {t}", value=v)
    fadein = lambda t0, t1: _sc("fade in", "Trans", f"Time < {t1}", trans="addalpha",
                                alpha=f"floor(256 * (Time - {t0}) / {t1 - t0}) * (Time >= {t0}), 256 - floor(256 * (Time - {t0}) / {t1 - t0}) * (Time >= {t0})")
    aura_glow = f"{acc[0] // 5}, {acc[1] // 5}, {acc[2] // 5}"
    if th == "aura":
        end = lambda t: _sc("done", "ChangeState", f"Time >= {t}", value=0)
        return (head(191) + ex(st, "rubble", "Time = 4 || Time = 24 || Time = 44", 3272, prio=4, extra="removetime = 40")
                + ex(st, "crack", "Time = 6 || Time = 30 || Time = 54", 3230, pos="0, 0", prio=-1, extra="scale = 1.2, 1")
                + ("" if tint else      # the editions already burn (edition_aura) and keep the painting's colours
                   ex(st, "aura back", "Time = 10", 3196, prio=-1, extra="trans = add\nbindtime = 100\nremovetime = 100")
                   + ex(st, "aura front", "Time = 10", 3196, prio=4, extra="trans = addalpha\nalpha = 90, 256\nbindtime = 100\nremovetime = 100"))
                + ex(st, "ring", "Time = 10 || Time = 34 || Time = 58", 3198, prio=-1, extra="trans = add\nscale = 1.2, 1.2")
                + ("" if tint else _sc("glow", "PalFX", "Time = 10", time=90, add=aura_glow, sinadd=f"{acc[0] // 5}, {acc[1] // 5}, {acc[2] // 5}, 10"))
                + shake(0, 20, 1, 60) + shake(20, 28, 2, 60) + shake(48, 40, 4, 70)
                + _sc("pose", "ChangeAnim", "Time = 60", value=190, elem=3)
                + flash(62, "230, 230, 230", 14) + ex(st, "burst", "Time = 62", 3192, pos=f"0, -{round(H * 0.6)}", prio=4, extra="trans = add\nscale = 1.5, 1.5")
                + ex(st, "ring big", "Time = 62", 3198, prio=-1, extra="trans = add\nscale = 2, 2")
                + shake(62, 20, 8) + snd(0, "S20, 0") + snd(62, "S5, 2") + end(96))
    if th == "digital":
        return (head(188) + fadein(4, 40) + ex(st, "scan", "Time = 0", 3180, prio=4, extra="trans = add")
                + ex(st, "pixels", "Time = 20", 3199, pos="0, -10", prio=4, extra="trans = add")
                + _sc("data glow", "PalFX", "Time = 0", time=46, add=aura_glow, sinadd=f"{acc[0] // 4}, {acc[1] // 4}, {acc[2] // 4}, 8")
                + ex(st, "ring", "Time = 40", 3198, prio=-1, extra="trans = add") + snd(0, "S5, 0") + snd(40, "S5, 1") + done)
    if th == "glyph":
        return (head(188) + hide(12) + fadein(12, 34) + ex(st, "glyph", "Time = 0", 3181, prio=-1, extra="trans = add")
                + flash(12, "120, 110, 255") + ex(st, "sparks", "Time = 14", 3199, pos="0, -10", prio=4, extra="trans = add")
                + snd(0, "S5, 0") + snd(12, "S5, 2") + done)
    if th == "hero":
        return (head(192, "N") + _sc("high", "PosAdd", "Time = 0", y=-260) + _sc("fall", "VelSet", "Anim = 192", y=13)
                + _sc("cape", "AfterImage", "Time = 0", time=15, length=4, timegap=2, framegap=2, paladd=aura_glow, palmul=".5, .5, .7", trans="add")
                + _sc("land pos", "PosSet", "Anim = 192 && Pos Y >= 0", y=0)
                + _sc("land vel", "VelSet", "Anim = 192 && Pos Y >= 0", x=0, y=0)
                + ex(st, "crater", "Anim = 192 && Pos Y >= 0", 3270, pos="0, 0", prio=-3, extra="removetime = 52")
                + ex(st, "rubble", "Anim = 192 && Pos Y >= 0", 3272, pos="0, 0", prio=4, extra="removetime = 40")
                + ex(st, "quake", "Anim = 192 && Pos Y >= 0", 3230, pos="0, 0", prio=-1, extra="scale = 1.6, 1.3")
                + ex(st, "ring", "Anim = 192 && Pos Y >= 0", 3198, prio=-1, extra="trans = add\nscale = 1.4, 1.4")
                + ex(st, "dust", "Anim = 192 && Pos Y >= 0", 3193, prio=4, extra="scale = 2.2, 1.6")
                + _sc("land shake", "EnvShake", "Anim = 192 && Pos Y >= 0", time=26, ampl=10)
                + _sc("land sound", "PlaySnd", "Anim = 192 && Pos Y >= 0", value="S5, 2")
                + _sc("land", "ChangeAnim", "Anim = 192 && Pos Y >= 0", value=190) + done)
    if th == "vault":
        return (head(193, "N") + _sc("back", "PosAdd", "Time = 0", x=-50) + _sc("march", "VelSet", "AnimElemNo(0) <= 12", x=0.85)
                + _sc("halt", "VelSet", "AnimElemNo(0) > 12", x=0)
                + ex(st, "slam", "AnimElem = 14", 3230, pos="28, 0", prio=-1, extra="scale = 1.3, 1.2")
                + ex(st, "dust", "AnimElem = 14", 3193, pos="28, 0", prio=4, extra="scale = 2, 1.5")
                + ex(st, "sparks", "AnimElem = 14", 3194, pos=f"30, -{H // 4}", prio=4, extra="scale = 1.5, 1.5")
                + _sc("slam shake", "EnvShake", "AnimElem = 14", time=24, ampl=8)
                + _sc("slam sound", "PlaySnd", "AnimElem = 14", value="S5, 2")
                + _sc("step shake", "EnvShake", "AnimElemNo(0) <= 12 && AnimElemTime(AnimElemNo(0)) = 0 && AnimElemNo(0) % 3 = 1", time=4, ampl=2) + done)
    if th == "blades":
        return (head(194, "N") + _sc("back", "PosAdd", "Time = 0", x=-110) + hide(2) + _sc("dash", "VelSet", "Time < 12", x=9.2)
                + _sc("trail", "AfterImage", "Time = 0", time=18, length=7, timegap=1, framegap=1, paladd=aura_glow, palmul=".5, .5, .7", trans="add")
                + _sc("stop", "VelSet", "Time = 12", x=0) + _sc("land", "ChangeAnim", "Time = 12", value=190, elem=2)
                + ex(st, "cross", "Time = 12", 3200, pos=f"24, -{H // 2}", prio=4, extra="scale = 1.5, 1.5")
                + ex(st, "spark", "Time = 13", 3194, pos=f"24, -{H // 2}", prio=4, extra="scale = 1.4, 1.4")
                + snd(0, "S5, 0") + snd(12, "S5, 1") + done)
    if th == "hellfire":
        return (head(190) + hide(14) + ex(st, "hellfire", "Time = 0", 3182, prio=4, extra="trans = add")
                + ex(st, "embers", "Time = 14 || Time = 26 || Time = 40", 3292, pos=f"0, -{H // 3}", prio=4, extra="scale = 1.6, 1.6")
                + _sc("molten", "PalFX", "Time = 14", time=30, add="140, 50, 0", mul="256, 256, 256")
                + shake(0, 34, 3, 90) + snd(0, "S20, 0") + snd(14, "S5, 2") + done)
    if th == "shadow":     # spec "rises": animation 190 itself shows him coming up out of the pool, so no fade
        return ((head(190) if spec.get("rises") else head(188) + fadein(8, 50)) + ex(st, "smoke", "Time = 0", 3183, prio=-1, extra="removetime = 64")
                + ex(st, "smoke front", "Time = 0", 3183, prio=4, extra="removetime = 40\ntrans = addalpha\nalpha = 140, 256")
                + _sc("dark", "PalFX", "Time = 0", time=54, mul="70, 50, 70", add="0, 0, 0")
                + ex(st, "black fire", "Time = 24 || Time = 44", 3292, pos=f"0, -{H // 2}", prio=4, extra="scale = 1.5, 1.5")
                + snd(0, "S20, 0") + done)
    if th == "witch":
        return (head(190) + hide(16) + fadein(16, 44) + ex(st, "circle", "Time = 0", 3410, pos="0, 0", prio=-2, extra="scale = 1.35, 1.25")
                + ex(st, "smoke", "Time = 6", 3183, prio=-1, extra="removetime = 60\nscale = .9, .7")
                + ex(st, "wings", "Time = 26", 3430, pos=f"-4, -{round(H * 0.74)}", prio=-1, extra="removetime = -2")
                + ex(st, "embers", "Time = 20 || Time = 34 || Time = 48", 3292, pos=f"0, -{H // 3}", prio=4, extra="scale = 1.5, 1.5")
                + _sc("dark", "PalFX", "Time = 16", time=30, mul="90, 40, 60", add="50, 0, 10") + shake(0, 30, 2, 80) + shake(26, 10, 4) + snd(0, "S20, 0") + snd(26, "S5, 0") + done)
    if th == "stunt":
        return (head(187, "N") + _sc("back", "PosAdd", "Time = 0", x=-100) + ex(st, "blast", "Time = 0", 3184, pos="0, 0", prio=-1)
                + _sc("leap", "VelSet", "Time = 0", x=4.2, y=-7) + _sc("gravity", "VelAdd", "Time > 0 && Anim = 187", y=0.55)
                + shake(0, 20, 6) + snd(0, "S5, 2")
                + _sc("land pos", "PosSet", "Anim = 187 && Time > 4 && Pos Y >= 0", y=0)
                + _sc("land vel", "VelSet", "Anim = 187 && Time > 4 && Pos Y >= 0", x=0, y=0)
                + ex(st, "dust", "Anim = 187 && Time > 4 && Pos Y >= 0", 3193, prio=4, extra="scale = 1.8, 1.4")
                + _sc("land", "ChangeAnim", "Anim = 187 && Time > 4 && Pos Y >= 0", value=190) + done)
    if th == "lightning":
        return (head(190) + hide(9) + ex(st, "bolt", "Time = 0", 3220, prio=4)
                + flash(8, "200, 200, 90", 12) + shake(8, 14, 5)
                + ex(st, "crackle", "Time = 9 || Time = 22 || Time = 36 || Time = 50", 3194, pos=f"0, -{H // 2}", prio=4)
                + ex(st, "crackle 2", "Time = 15 || Time = 30 || Time = 44", 3194, pos=f"-10, -{H // 3}", prio=4, extra="scale = .7, .7")
                + snd(0, "S5, 2") + snd(9, "S5, 1") + done)
    if th == "lion":
        return (head(186) + ex(st, "rays", "Time = 8", 3185, pos=f"6, -{round(H * 0.62)}", prio=-2, extra="trans = add\nremovetime = 62\nbindtime = -1")
                + ex(st, "roar", "Time = 8 || Time = 28", 3198, prio=-1, extra="trans = add\nscale = 1.3, 1.3")
                + ex(st, "gold", "Time % 14 = 10 && Time < 60", 3199, pos="0, -10", prio=4, extra="trans = add")
                + _sc("golden", "PalFX", "Time = 8", time=60, add="40, 28, 0", sinadd="30, 22, 0, 16")
                + shake(8, 30, 3, 90) + snd(8, "S20, 0") + done)
    # holy (default): a pillar of light
    return (head(190) + hide(13) + ex(st, "beam", "Time = 0", 3197, prio=4, extra="trans = add")
            + ex(st, "ring", "Time = 12", 3198, prio=-1, extra="trans = add") + ex(st, "light", "Time = 14 || Time = 30", 3199, pos="0, -10", prio=4, extra="trans = add")
            + flash(13, "200, 190, 140", 18) + shake(12, 14, 4) + snd(12, "S5, 2") + done)

def edition_win(ex, H):
    """Win-pose extras for the editions (2 Divine: gold, 1 QuantumAI: blue) and the line on the win screen:
    one of the fighter's own three, or (four times in ten) the one that goes with the edition worn."""
    out = _sc("own quote", "VictoryQuote", "Time = 0", value="1 + Random % 3")
    for sk, (b, col) in EDITION_FX.items():
        c = f"map(arena_skin) = {sk}"
        out += ex(180, f"edition {sk} motes", f"{c} && (Anim = 180 || Anim = 181 || Anim = 182) && Time % 14 = 4", b + 3, pos="0, -10", prio=5, extra="trans = add")
        out += ex(180, f"edition {sk} burst", f"{c} && Time = 12", b + 1, pos=f"0, -{round(H * 0.6)}", prio=5, extra="trans = add\nscale = 1.4, 1.4")
        out += ex(180, f"edition {sk} ring", f"{c} && (Time = 10 || Time = 40)", b + 2, prio=-1, extra="trans = add")
        out += ex(180, f"edition {sk} aura", f"{c} && Time = 14", f"QF{ {1: 300, 2: 310}[sk] }", prio=-1, extra=f"bindtime = -1\nremovetime = -1\nscale = {aura_scale(H)}, {aura_scale(H)}")
        out += _sc(f"edition {sk} quote", "VictoryQuote", f"{c} && Time = 0 && Random < 400", value=EDITION_QUOTE[sk])
    return out

def showcase_states(spec, H):
    """Entrances, win poses, Power Charge and Quantum Step (all fighters)."""
    acc = spec["style"]["accent"]
    ga = f"{acc[0] // 6}, {acc[1] // 6}, {acc[2] // 6}"
    def ex(st, name, trig, anim, pos="0, 0", prio=3, extra=""):
        return f"""[State {st}, {name}]
type = Explod
trigger1 = {trig}
anim = {anim}
postype = p1
pos = {pos}
sprpriority = {prio}
ownpal = 1
{"" if "removetime" in extra else "removetime = -2"}
{extra}
"""
    # spec "win": "power" -> always the power-up (aura) win; "power_pose" -> powers up, then settles into
    # one of the three win poses with the aura still burning; default: one of the three at random
    win_pick = {"power": "182", "power_pose": "182", "arms": "180", "fist": "181"}.get(spec.get("win", ""), "180 + Random % 3")
    o = entrance_state(spec, H, ex) + f"""; ── Win poses (three, picked at random) ──
[Statedef 180]
type = S
movetype = I
physics = S
ctrl = 0
anim = 180
velset = 0, 0

[State 180, pick]
type = ChangeAnim
trigger1 = Time = 0
value = {win_pick}

{"""[State 180, pose]
type = ChangeAnim
trigger1 = Time = 46 && Random % 3 != 2
value = 180 + Random % 2

""" if spec.get("win") == "power_pose" else ""}{ex(180, "sparks", "(Anim = 180 || Anim = 181) && Time % 20 = 8", 3199, pos="0, -10", prio=4, extra="trans = add")}
{ex(180, "burst", "Anim = 181 && Time = 16", 3192, pos=f"0, -{round(H * 0.6)}", prio=4, extra="trans = add")}
{ex(180, "aura back", "Anim = 182 && Time = 6", 3196, prio=-1, extra="trans = add\nbindtime = -1\nremovetime = -1")}
{ex(180, "aura front", "Anim = 182 && Time = 6", 3196, prio=4, extra="trans = addalpha\nalpha = 90, 256\nbindtime = -1\nremovetime = -1")}
{ex(180, "ring", "Anim = 182 && Time % 30 = 6", 3198, prio=-1, extra="trans = add")}
[State 180, glow]
type = PalFX
trigger1 = Anim = 182 && Time = 6
time = -1
add = {ga}
sinadd = {acc[0] // 7}, {acc[1] // 7}, {acc[2] // 7}, 14

[State 180, shout]
type = PlaySnd
trigger1 = Time = 6
value = S20, 0

{edition_win(ex, H)}
; ── Power Charge (hold LK+MK): fills the Quantum gauge, open to attack ──
[Statedef 195]
type = S
movetype = I
physics = S
ctrl = 0
anim = 195
velset = 0, 0

[State 195, loop]
type = ChangeAnim
trigger1 = Anim = 195 && AnimTime = 0
value = 196

[State 195, aura back]
type = Explod
trigger1 = Time = 0
anim = 3196
id = 1950
postype = p1
pos = 0, 0
bindtime = -1
removetime = -1
sprpriority = -1
ownpal = 1
trans = add

[State 195, aura front]
type = Explod
trigger1 = Time = 0
anim = 3196
id = 1951
postype = p1
pos = 0, 0
bindtime = -1
removetime = -1
sprpriority = 4
ownpal = 1
trans = addalpha
alpha = 90, 256

{ex(195, "ring", "Time % 24 = 0", 3198, prio=-1, extra="trans = add")}
{ex(195, "sparks", "Time % 12 = 4", 3199, pos="0, -10", prio=4, extra="trans = add")}
[State 195, glow]
type = PalFX
trigger1 = Time % 20 = 0
time = 20
add = {ga}
sinadd = {acc[0] // 7}, {acc[1] // 7}, {acc[2] // 7}, 10

[State 195, rumble]
type = EnvShake
trigger1 = Time % 30 = 0
time = 30
ampl = 1
freq = 140

[State 195, sound]
type = PlaySnd
trigger1 = Time = 0
value = S20, 0

[State 195, power]
type = PowerAdd
trigger1 = Time >= 6 && Power < PowerMax
value = 8

[State 195, release]
type = ChangeState
trigger1 = Time >= 14 && AILevel = 0 && !(command = "holda" && command = "holdb")
trigger2 = Time >= 14 && AILevel > 0 && (P2BodyDist X < 90 || Power >= PowerMax || Random < 12)
trigger3 = RoundState != 2
value = 0
ctrl = 1

"""
    sfx = {"hellfire": 3292, "shadow": 3183, "lightning": 3194, "holy": 3199, "lion": 3199, "stunt": 3193, "vault": 3193}.get(spec.get("theme"), 3192)
    sx = "removetime = 18" if sfx == 3183 else "trans = add"
    for st, dx, name in ((197, 9, "forward"), (198, -9, "back")):
        o += f"""; ── Quantum Step ({name}): a short blink, untouchable while it lasts ──
[Statedef {st}]
type = S
movetype = I
physics = N
ctrl = 0
anim = 197
velset = 0, 0

[State {st}, gone]
type = AssertSpecial
trigger1 = Time >= 2 && Time <= 9
flag = Invisible

[State {st}, safe]
type = NotHitBy
trigger1 = Time <= 10
value = SCA
time = 1

[State {st}, trail]
type = AfterImage
trigger1 = Time = 0
time = 12
length = 6
timegap = 1
framegap = 1
paladd = {ga}
palmul = .5, .5, .7
trans = add

{ex(st, "out", "Time = 1", sfx, pos=f"0, -{round(H * (0.05 if sfx == 3183 else 0.5))}", prio=4, extra=sx)}
{ex(st, "in", "Time = 10", sfx, pos=f"0, -{round(H * (0.05 if sfx == 3183 else 0.5))}", prio=4, extra=sx)}
[State {st}, move]
type = PosAdd
trigger1 = Time >= 2 && Time <= 9
x = {dx}

[State {st}, sound]
type = PlaySnd
trigger1 = Time = 1
value = S5, 0

[State {st}, done]
type = ChangeState
trigger1 = AnimTime = 0
value = 0
ctrl = 1

"""
    return o

def add_systems(text, spec):
    st = spec["stats"]; H = round(st.get("height", 100) * 0.95)
    arch = spec["archetype"]
    states = brawl_states(H) + showcase_states(spec, H) + f"""; ── Parry (MP+MK): deflect a hit in the first 14 frames, freeze the attacker ──
[Statedef 700]
type = S
movetype = I
physics = S
anim = 700
ctrl = 0
velset = 0,0

[State 700, window]
type = HitOverride
trigger1 = Time = 0
attr = SCA, AA, AP
stateno = 710
slot = 0
time = 14

[State 700, cue]
type = PalFX
trigger1 = Time = 0
time = 14
add = 30, 60, 110

[State 700, whiff]
type = ChangeState
trigger1 = Time >= 26
value = 0
ctrl = 1

[Statedef 710]
type = S
movetype = I
physics = S
anim = 710
ctrl = 0
velset = 0,0

[State 710, flash]
type = Explod
trigger1 = Time = 0
anim = 3295
postype = p1
pos = 18, -{round(H * 0.55)}
sprpriority = 6
ownpal = 1
pausemovetime = 20
supermovetime = 20

[State 710, sound]
type = PlaySnd
trigger1 = Time = 0
value = S6, 0

[State 710, white]
type = PalFX
trigger1 = Time = 0
time = 8
add = 160, 180, 255

[State 710, freeze]
type = Pause
trigger1 = Time = 0
time = 14
movetime = 14

[State 710, meter]
type = PowerAdd
trigger1 = Time = 0
value = 150

[State 710, safe]
type = NotHitBy
trigger1 = Time = 0
value = SCA
time = 16

[State 710, stat]
type = MapAdd
trigger1 = Time = 0
map = "arena_parries"
value = 1

[State 710, end]
type = ChangeState
trigger1 = Time >= 4
value = 0
ctrl = 1

; ── Rage Art (HP+HK, once per round in Rage): a free, stronger super ──
[Statedef 3050]
type = S
movetype = A
physics = S
anim = 0
ctrl = 0
velset = 0,0

[State 3050, used]
type = VarSet
trigger1 = Time = 0
var(21) = 1

[State 3050, boost]
type = VarSet
trigger1 = Time = 0
var(22) = 1

[State 3050, free]
type = PowerAdd
trigger1 = Time = 0
value = 1000

[State 3050, banner]
type = Explod
trigger1 = Time = 0
anim = 3291
postype = left
pos = 160, 166
bindtime = -1
removetime = 70
supermovetime = 70
pausemovetime = 70
sprpriority = 10
ontop = 1
ownpal = 1

[State 3050, red]
type = PalFX
trigger1 = Time = 0
time = 30
add = 200, 20, 0

[State 3050, go]
type = ChangeState
trigger1 = Time >= 1
value = 3000

; ── Tag assist: called in by the partner, jump in, one move, leave ──
[Statedef 7000]
type = A
movetype = I
physics = N
anim = 41
ctrl = 0
velset = 0,0
sprpriority = 1

[State 7000, consumed]
type = MapSet
trigger1 = Time = 0
map = "arena_assist"
value = 0

[State 7000, bounds]
type = ScreenBound
trigger1 = 1
value = 0
movecamera = 1, 1

[State 7000, face]
type = Turn
trigger1 = Time = 0 && Facing != partner, Facing

[State 7000, place]
type = PosSet
trigger1 = Time = 0
x = partner, Pos X - 60 * (partner, Facing)
y = 0

[State 7000, hop]
type = VelSet
trigger1 = Time = 0
x = 3.2
y = -7

[State 7000, gravity]
type = VelAdd
trigger1 = Time > 0
y = .45

[State 7000, safe]
type = NotHitBy
trigger1 = 1
value = SCA
time = 1

[State 7000, land]
type = ChangeState
trigger1 = Time > 2 && Vel Y > 0 && Pos Y >= 0
value = 7010

[Statedef 7010]
type = S
movetype = I
physics = S
anim = 47
ctrl = 0
velset = 0,0
facep2 = 1

[State 7010, ground]
type = PosSet
trigger1 = Time = 0
y = 0

[State 7010, move]
type = ChangeState
trigger1 = Time >= 3
value = {1100 if spec['moves']['special3'].get('kind') == 'lunge' else ASSIST_STATE[arch]}

"""
    skins = "".join(f"""[State -3, skin {n} {name}]
type = PalFX
trigger1 = map(arena_skin) = {n} && var(20) = 0 && movetype != H && GameTime % 4 = 0
trigger1 = !(stateno = [3000, 3199])
time = 5
{params}

""" for n, (name, params) in SKINS.items())
    tail = f"""
; ── Rage: once life drops to 25%, more damage, a red aura, and one Rage Art ──
[State -3, rage reset]
type = VarSet
trigger1 = RoundState <= 1
var(20) = 0

[State -3, rage art reset]
type = VarSet
trigger1 = RoundState <= 1
var(21) = 0

[State -3, rage banner]
type = Explod
trigger1 = RoundState = 2 && var(20) = 0 && Alive && Life <= LifeMax / 4
anim = 3290
postype = p1
facing = Facing
pos = 0, -{H + 26}
bindtime = -1
removetime = 90
sprpriority = 9
ownpal = 1

[State -3, rage on]
type = VarSet
trigger1 = RoundState = 2 && var(20) = 0 && Alive && Life <= LifeMax / 4
var(20) = 1

[State -3, boost off]
type = VarSet
trigger1 = var(22) = 1 && !(stateno = [3000, 3050])
var(22) = 0

[State -3, rage damage]
type = AttackMulSet
trigger1 = var(20) = 1
value = ifelse(var(22) = 1, 1.35, 1.12)

[State -3, EX damage]
type = AttackMulSet
trigger1 = var(24) = 1 && var(20) = 0
value = 1.35

[State -3, EX off]
type = VarSet
trigger1 = var(24) = 1 && !(stateno = [1000, 1399]) && !(stateno = [3000, 3199])
var(24) = 0

[State -3, FINISH HIM prompt]
type = Explod
trigger1 = RoundState = 2 && Alive && var(25) = 0 && power >= 3000 && EnemyNear, Alive && EnemyNear, Life > 0 && EnemyNear, Life <= EnemyNear, LifeMax / 5
anim = 3274
postype = p2
pos = 0, -150
bindtime = 60
removetime = 62
sprpriority = 9
ontop = 1

[State -3, FINISH HIM once]
type = VarSet
trigger1 = RoundState = 2 && Alive && var(25) = 0 && power >= 3000 && EnemyNear, Alive && EnemyNear, Life > 0 && EnemyNear, Life <= EnemyNear, LifeMax / 5
var(25) = 1

[State -3, FINISH HIM reset]
type = VarSet
trigger1 = RoundState < 2
var(25) = 0

[State -3, normal damage]
type = AttackMulSet
trigger1 = var(20) = 0 && var(24) = 0 && RoundState <= 2
value = 1

[State -3, rage aura]
type = PalFX
trigger1 = var(20) = 1 && RoundState = 2 && GameTime % 50 = 0 && movetype != H
time = 50
add = 34, 0, 0
sinadd = 30, 4, 0, 25

[State -3, rage embers]
type = Explod
trigger1 = var(20) = 1 && RoundState = 2 && GameTime % 18 = 0
anim = 3292
postype = p1
pos = 0, -{round(H * 0.5)}
sprpriority = -1
ownpal = 1
removetime = -2

; ── Tag assist: the benched partner answers the call ──
[State -3, assist in]
type = TagIn
trigger1 = map(arena_assist) = 1 && stateno = 6565611 && Alive && RoundState = 2
stateno = 7000

[State -3, assist stale]
type = MapSet
trigger1 = map(arena_assist) = 1 && stateno != 6565611 && !(stateno = [7000, 7010])
map = "arena_assist"
value = 0

[State -3, assist cooldown]
type = MapAdd
trigger1 = map(arena_assist_cd) > 0
map = "arena_assist_cd"
value = -1

; ── Vault: finisher KOs are counted by the game (credits) ──
[State -3, finisher ko]
type = MapSet
trigger1 = var(10) = 1 && map(arena_finko) = 0
map = "arena_finko"
value = 1

; ── Editions (equipped in the Vault, set by the game before each match) ──
""" + skins + edition_aura(H) + brawl_minus3(H)
    marker = "; ── Effects (charforge)"
    i = text.find(marker)
    if i < 0:
        i = text.find("[Statedef -3]")
    return text[:i] + states + text[i:] + tail

def write_def(path, spec):
    cid = spec["id"]
    open(path, "w").write(f"""; {spec['name']} — QuantumAI Arena (charforge)
[Info]
name = "{spec['name']}"
displayname = "{spec['displayname']}"
versiondate = 11,17,2026
mugenversion = 1.1
author = "{spec.get('author', 'QuantumAI')}"
pal.defaults = 1
localcoord = 320,240
{"portraitscale = .25" + chr(10) if spec.get("art") else ""}
[Files]
cmd = {cid}.cmd
cns = {cid}.cns
st = {cid}.cns
stcommon = common1.cns
sprite = {cid}.sff
anim = {cid}.air
sound =
movelist = movelist.dat
pal1 =

[Palette Keymap]
x = 1
y = 1
z = 1
a = 1
b = 1
c = 1

[Arcade]
ending.storyboard = ending.def
""")

SPECIAL3_DESC = {"balanced": "slow projectile", "grappler": "charge, walks through projectiles",
                 "zoner": "teleport behind the opponent", "rushdown": "low slide, goes under projectiles"}
FINISHER_STYLE_DESC = {"phase": "rush: a storm of X-cuts, then root access", "plunge": "rush: burning cuts, a launch and a plunging blade",
                       "lightning": "rush: three lightning strikes, then a spear dive", "quake": "unblockable grab: hammer slams that quake the ground",
                       "arrow_rain": "a rain of electric arrows on the opponent", "light_pillar": "a pillar of light called down on the opponent",
                       "walls": "unblockable grab: slams that shake the walls, then the walls come down",
                       "hellfire": "unblockable grab: slams that split the ground and loose hellfire",
                       "soul": "rush: eight gashes, then shadow talons; every hit steals life", "stunt": "rush: pyrotechnics on every hit, then the big explosion", "blades": "rush: charged knife cuts, then a final cross", "mark": "rush: seven cuts, a launch, then the mark is branded into the ground",
                       "flood": "unblockable grab: hammer blows, then the flood rolls over the opponent", "sun": "rush: golden cuts, a launch, then the sun comes down", "legion": "rush: eight cuts, then the javelins of the legion rain down",
                       "babel": "rush: spear cuts, then the tower comes down on the opponent", "elah": "unblockable grab: spear blows that shake the ground, then the hillside comes down", "star": "rush: golden cuts, a launch, then a star of light bursts", "sea": "rush: staff, serpent and lightning, then the sea closes over the opponent",
                       "pillars": "unblockable grab: blows that shake the house, then both pillars come down on the opponent", "bethel": "rush: golden blows, a launch, then the golden calf rises on its altar in a wall of fire",
                       "pyramid": "rush: golden blows, a launch, then a pyramid comes up through the sand and arrows rain round it", "firstcrown": "rush: spear blows, a launch, then light runs down like oil and the first crown of Israel comes down through it", "eightspears": "rush: hammer blows, a launch, then eight iron spears come down in a row, a lamp is lit on each, and they all burn up", "anchor": "rush: blows of staff and sword, a launch, then the gold anchor of his house comes down out of a storm", "sixsteps": "rush: blows of staff and sword, a launch, then the throne comes up out of the floor with its lions and the light falls", "saltpillar": "rush: blows of the staff, a launch, then fire and sulfur rain down and a pillar of salt stands where the opponent was", "onewing": "rush: blows, a launch, then one wing is set on the earth and one in the sky, and they close", "ambush": "rush: sword blows, a launch, then the sand comes up with eyes in it and spears come down out of the back of it", "fivelords": "rush: staff blows, then five shields close round the opponent and the spears go up",
                       "silver": "rush: cuts of the knife, a launch, then eleven hundred pieces of silver come down like hail", "volley": "rush: blades and point-blank shots, a launch, then she empties the pistol",
                       "stele": "rush: golden blows, a launch, then the great stele of Aksum comes up through the floor", "abyss": "rush: a dark star opens behind the opponent, pulls in the ground, closes and bursts", "gall": "rush: eight cuts, then the sword of the angel of death comes down", "bound": "unblockable grab: chains out of the ground draw tight round the opponent and burst", "forge": "rush: burning cuts, a launch, then blades burst out of the ground"}
FINISHER_DESC = {"balanced": "rush, 10-hit cinematic", "grappler": "unblockable grab, 10-hit cinematic",
                 "zoner": "10-hit full-screen beam", "rushdown": "rush, 10-hit cinematic"}

def write_movelist(path, spec):
    """Ikemen command-list format: <#rrggbb>header</>, name<TAB…>command (tabs right-align),
    glyph tokens _F _D _QDF _HCB _+ ^LP ^P ^K …"""
    m = spec["moves"]; arch = spec["archetype"]
    H = lambda t: f"<#f0f000>:{t}:</>"
    G = lambda t: f"<#bebebe>{t}</>"
    T = "\t\t\t\t\t\t"
    s2cmd = "_HCB^K" if arch == "grappler" else "_QDB^K"
    lines = [
        H("Basics"),
        f"Dash / Backdash{T}_F_F / _B_B",
        *([f"Double jump{T}_U  _AIR_U"] if spec["stats"].get("airjumps", 1) else []),
        f"Guard {G('(high / low)')}{T}_B / _DB",
        f"Throw {G('(close)')}{T}^D / _F_+^LP_+^MP",
        "",
        H("Normals"),
        f"Standing{T}^LP ^MP ^HP ^LK ^MK ^HK",
        f"Crouching{T}_D_+^P / ^K",
        f"Launcher {G('(anti-air)')}{T}_D_+^HP",
        f"Sweep {G('(knockdown)')}{T}_D_+^HK",
        f"Overhead{T}_F_+^MP",
        f"Air attacks{T}_AIR^P / ^K",
        "",
        H("Combos"),
        f"Chain {G('light > medium > heavy')}{T}^LP ^MP ^HP",
        f"Cancel {G('normal > special > super')}{T}^MP _QDF^P",
        f"{m['combo']['name']} {G('(signature)')}{T}^MP ^HK",
        f"Air combo{T}_D^HP _U  _AIR^LP ^HK",
        f"Example{T}^LP ^MP ^HP _QDF^P",
        "",
        H("Special Moves"),
        f"{m['special1']['name']}{' ' + G('(fireball)') if m['special1'].get('kind') == 'projectile' else ''}{T}_QDF^P",
        f"{m['special2']['name']}{' ' + G('(' + m['special2']['desc'] + ')') if m['special2'].get('desc') else ''}{T}{s2cmd}",
        f"{m['special3']['name']} {G('(' + (m['special3'].get('desc') or SPECIAL3_DESC[arch]) + ')')}{T}_QDB^P",
        *([f"{m['special4']['name']} {G('(' + (m['special4']['desc'] if m['special4'].get('desc') else 'beam' if m['special4'].get('kind') == 'beam' else 'rifle burst' if m['special4'].get('kind') == 'rifle' else 'two aimed shots' if m['special4'].get('kind') == 'pistol' else 'heals, costs half a bar' if m['special4'].get('kind') == 'heal' else 'erupts under the opponent' if m['special4'].get('kind') == 'hex' else 'fast blast') + ')')}{T}_QDF^K"] if m.get("special4") else []),
        *([f"{m['special4']['name']} {G('(in the air: LK ahead, MK / HK down)')}{T}_AIR_QDF^K"] if (m.get("special4") or {}).get("kind") == "pistol" else []),
        *([f"{m['special5']['name']} {G('(' + 'LK near, MK mid, HK far' + ')')}{T}_QDB^K"] if m.get("special5") else []),
        "",
        H("Super Move"),
        f"{m['super']['name']} {G('(1 bar)')}{T}_QDF_QDF^P",
        "",
        H("Finisher"),
        f"{m['finisher']['name']} {G('(3 bars)')}{T}_QDF_QDF^K",
        G(spec.get("finisher_desc") or FINISHER_STYLE_DESC.get(spec.get("finisher_style"), FINISHER_DESC[arch])),
        "",
        H("Modern Controls"),
        f"Special button {G('(keyboard P · pad LT)')}{T}^W",
        f"{m['special1']['name']}{T}^W",
        f"{m['special2']['name']}{T}_F_+^W",
        f"{m['special3']['name']}{T}_B_+^W",
        f"{m['super']['name']}{T}_D_+^W",
        f"{m['finisher']['name']}{T}_D_D_+^W",
        "",
        H("Parry and Rage"),
        f"Parry {G('(just before a hit)')}{T}^MP_+^MK",
        G("A parry freezes the attacker and gives you power."),
        f"Rage Art {G('(Rage only, once per round)')}{T}^HP_+^HK",
        G("Rage starts when your life drops to a quarter: you hit harder."),
        "",
        H("Power and Movement"),
        f"Power Charge {G('(hold: fills the gauge)')}{T}^LK_+^MK",
        f"Quantum Step {G('(hold Back to step back)')}{T}^MK_+^HK",
        G("You can be hit while charging. The step blinks through attacks."),
        "",
        H("Tag Team"),
        f"Call assist{T}^LP_+^LK",
        f"Tag partner in{T}^D_+^W",
        "",
        H("Brawl Room Items"),
        f"Pick up {G('(next to an item)')}{T}^D",
        f"Throw {G('(hold Up: lob, Down in the air: spike)')}{T}^D",
        G("Data Crate, Quantum Bomb, Plasma Orb; Med Packs heal on touch."),
    ]
    open(path, "w").write("\n".join(lines) + "\n")

FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "font", "Open_Sans")
def _font(size, bold=True):
    from PIL import ImageFont
    name = "OpenSans-ExtraBold.ttf" if bold else "OpenSans-SemiBold.ttf"
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)

def _cutin(which, acc, spec):
    """Super / finisher cut-in (pixels at FX_SCALE; returned axis in units)."""
    from PIL import Image as I, ImageDraw as D, ImageFilter as F, ImageChops
    import numpy as np
    S_ = FX_SCALE
    W, Hh = int(320 * S_), int(78 * S_)
    band = I.new("RGBA", (W, Hh), (0, 0, 0, 0))
    # slanted dark band with a vertical gradient
    grad = I.new("RGBA", (W, Hh))
    gd = D.Draw(grad)
    for y in range(Hh):
        t = y / (Hh - 1); v = 1 - abs(t - 0.5) * 1.2
        gd.line([(0, y), (W, y)], fill=(int(6 + 18 * v), int(10 + 20 * v), int(22 + 40 * v), 232))
    sl = int(26 * S_)
    mask = I.new("L", (W, Hh), 0); D.Draw(mask).polygon([(sl, 0), (W, 0), (W - sl, Hh), (0, Hh)], fill=255)
    band.paste(grad, (0, 0), mask)
    d = D.Draw(band)
    import random as _r
    rr = _r.Random(3 + which)
    for k in range(40):   # speed lines
        y = rr.uniform(0.08, 0.92) * Hh; x0 = rr.uniform(0, W * 0.9); L = rr.uniform(0.1, 0.35) * W
        d.line([(x0, y), (x0 + L, y)], fill=acc[:3] + (rr.randint(40, 110),), width=max(1, int(rr.uniform(0.5, 1.6) * S_)))
    # portrait: head and shoulders, faded at the edges
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    try:
        por = I.open(os.path.join(root, spec["art"]["portrait"])).convert("RGBA")
        a = np.array(por.getchannel("A")); rows = np.where(a.max(axis=1) > 40)[0]
        top = int(rows.min()) if len(rows) else 0
        at = spec["art"].get("head")        # [x, y, width] of the head in the portrait, for fighters whose weapon stands higher or wider than they do
        if at: top = max(0, at[1] - 8)
        head = por.crop((0, top, por.width, min(por.height, top + int(por.height * 0.42))))
        sc = Hh * 1.12 / head.height
        head = head.resize((int(head.width * sc), int(head.height * sc)), I.LANCZOS)
        ah = np.array(head.getchannel("A")).astype(float)
        cols = ah[: int(head.height * 0.45)].sum(axis=0)
        cxh = int((cols * np.arange(len(cols))).sum() / max(1, cols.sum()))
        if at: cxh = int((at[0] + at[2] / 2) * sc)
        px = int(W * 0.30) - cxh
        lay = I.new("RGBA", (W, Hh), (0, 0, 0, 0)); lay.paste(head, (px, int(-Hh * 0.04)), head)
        fade = I.new("L", (W, Hh), 0); fd = D.Draw(fade)
        x0, x1 = int(W * 0.30) - int(Hh * 0.95), int(W * 0.30) + int(Hh * 0.95)
        for x in range(max(0, x0), min(W, x1)):
            t = 1 - abs((x - W * 0.30) / (Hh * 0.95)); fd.line([(x, 0), (x, Hh)], fill=int(255 * min(1.0, t * 2.2)))
        lay.putalpha(ImageChops.multiply(lay.getchannel("A"), ImageChops.multiply(fade, mask)))
        rim = lay.getchannel("A").filter(F.MaxFilter(5)).filter(F.GaussianBlur(4))
        glow = I.new("RGBA", (W, Hh), acc[:3] + (0,)); glow.putalpha(rim.point(lambda v: int(v * 0.7)))
        band.alpha_composite(glow); band.alpha_composite(lay)
    except Exception:
        pass
    d = D.Draw(band)
    d.polygon([(sl, 0), (W, 0), (W, int(2.2 * S_)), (sl - int(0.8 * S_), int(2.2 * S_))], fill=acc)
    d.polygon([(0, Hh - int(2.6 * S_)), (W - sl + int(0.8 * S_), Hh - int(2.6 * S_)), (W - sl, Hh), (0, Hh)], fill=acc)
    tag = "FINISHER" if which else "SUPER"
    name = spec["moves"]["finisher" if which else "super"]["name"].upper()
    tx = int(W * 0.69); fs = int(26 * S_)
    while fs > int(12 * S_) and d.textlength(name, font=_font(fs)) > W * 0.50:
        fs -= int(S_)
    rows = [(name, 0.62)]
    if d.textlength(name, font=_font(int(14 * S_))) > W * 0.50:        # a long name: two lines, so it is neither tiny nor cut off
        w_ = name.split(); cut = min(range(1, len(w_)), key=lambda k: max(d.textlength(" ".join(w_[:k]), font=_font(40)), d.textlength(" ".join(w_[k:]), font=_font(40))))
        rows = [(" ".join(w_[:cut]), 0.49), (" ".join(w_[cut:]), 0.70)]; fs = int(18 * S_)
        while fs > int(12 * S_) and max(d.textlength(t, font=_font(fs)) for t, _ in rows) > W * 0.50: fs -= int(S_)
    d.text((tx, int(Hh * (0.30 if len(rows) == 1 else 0.25))), tag, font=_font(int(11 * S_)), fill=acc, anchor="mm")
    for t, at_ in rows:
        for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
            d.text((tx + dx, int(Hh * at_) + dy), t, font=_font(fs), fill=(0, 0, 0, 200), anchor="mm")
        d.text((tx, int(Hh * at_)), t, font=_font(fs), fill=(244, 250, 255, 255), anchor="mm")
    d.text((tx, int(Hh * 0.88)), spec["name"].upper(), font=_font(int(8 * S_), False), fill=(200, 214, 235, 220), anchor="mm")
    return band, 160, 39

def _render_fx_units(fx, style, spec):
    """Effect sprites. Returns (image, axis_x, axis_y)."""
    if fx.get("tint"):   # edition-coloured copy of an effect: generic look in the tint colour
        style = dict(style, accent=list(fx["tint"]) + [255], fx=None); spec = dict(spec, theme="")
    acc = tuple(style["accent"]); kind = fx["kind"]
    look = style.get("fx")
    if kind in ("orb", "orb2") and look == "slash":
        # a crescent sword wave, opening toward the direction of travel
        w, h = 44, 64
        img = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        d.ellipse([-30 * SS, 2 * SS, 40 * SS, (h - 2) * SS], fill=acc[:3] + (150,))
        d.ellipse([-30 * SS, 8 * SS, 28 * SS, (h - 8) * SS], fill=(0, 0, 0, 0))
        d.ellipse([-24 * SS, 6 * SS, 38 * SS, (h - 6) * SS], outline=(255, 244, 220, 255), width=3 * SS)
        d.ellipse([-30 * SS, 10 * SS, 26 * SS, (h - 10) * SS], fill=(0, 0, 0, 0))
        img = img.filter(ImageFilter.GaussianBlur(0.6 * SS)).resize(_FXR(w, h), Image.LANCZOS)
        return img, w // 2, h // 2
    if kind in ("orb", "orb2") and look == "holy":
        r = 22 if kind == "orb" else 18; size = 2 * r + 20; c = size // 2
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        d.ellipse([c - r, c - r, c + r, c + r], fill=acc[:3] + (90,))
        d.ellipse([c - r + 6, c - r + 6, c + r - 6, c + r - 6], fill=acc)
        for k in range(4):   # four-pointed star of light
            ang = k * math.pi / 2
            d.polygon([(c + math.cos(ang) * (r + 8), c + math.sin(ang) * (r + 8)), (c + math.cos(ang + 0.5) * 6, c + math.sin(ang + 0.5) * 6),
                       (c + math.cos(ang - 0.5) * 6, c + math.sin(ang - 0.5) * 6)], fill=(255, 252, 235, 235))
        d.ellipse([c - 7, c - 7, c + 7, c + 7], fill=(255, 255, 250, 255))
        return img.filter(ImageFilter.GaussianBlur(0.5)), c, c
    if kind in ("orb", "orb2"):
        r = 22 if kind == "orb" else 18
        img = Image.new("RGBA", (2 * r + 4, 2 * r + 4), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        c = r + 2
        d.ellipse([c - r, c - r, c + r, c + r], fill=acc[:3] + (110,))
        d.ellipse([c - r + 5, c - r + 5, c + r - 5, c + r - 5], fill=acc)
        if kind == "orb2":   # data packet: square core
            d.rectangle([c - 6, c - 6, c + 6, c + 6], fill=(240, 250, 255, 255))
        else:
            d.ellipse([c - 8, c - 8, c + 8, c + 8], fill=(240, 250, 255, 255))
        return img, c, c
    if kind == "tracer":      # rifle round: hot streak with a glow
        w, h = 44, 14
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        d.rounded_rectangle([0, 3, w - 1, h - 4], radius=4, fill=(255, 170, 60, 110))
        d.rounded_rectangle([10, 5, w - 2, h - 6], radius=2, fill=(255, 225, 140, 230))
        d.rounded_rectangle([24, 6, w - 3, h - 7], radius=1, fill=(255, 255, 240, 255))
        return img.filter(ImageFilter.GaussianBlur(0.6)), w // 2, h // 2
    if kind in ("muzzle", "muzzle2"):   # muzzle flash
        w, h = 46, 36; c = (10, h // 2)
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        L = 40 if kind == "muzzle" else 30
        d.polygon([(c[0], c[1] - 9), (c[0] + L, c[1]), (c[0], c[1] + 9)], fill=(255, 170, 60, 200))
        d.polygon([(c[0], c[1] - 5), (c[0] + L * 0.7, c[1]), (c[0], c[1] + 5)], fill=(255, 240, 170, 255))
        for ang in (-50, 50):
            ex = c[0] + 16 * math.cos(math.radians(ang)); ey = c[1] + 16 * math.sin(math.radians(ang))
            d.line([c, (ex, ey)], fill=(255, 200, 90, 220), width=3)
        d.ellipse([c[0] - 7, c[1] - 7, c[0] + 7, c[1] + 7], fill=(255, 255, 230, 255))
        return img.filter(ImageFilter.GaussianBlur(0.8)), c[0], c[1]
    if kind in ("beam", "beam2"):
        w, h = 310, 48
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        wob = 3 if kind == "beam2" else 0
        bc = spec["moves"].get("special4", {}).get("color")   # optional beam colour (eye lasers)
        if bc and not fx.get("tint"): acc = tuple(bc) + (255,)
        d.rounded_rectangle([0, 2 + wob, w - 1, h - 3 - wob], radius=20, fill=acc[:3] + (120,))
        d.rounded_rectangle([0, 10 + wob, w - 1, h - 11 - wob], radius=12, fill=acc)
        d.rounded_rectangle([0, 18, w - 1, h - 19], radius=6, fill=(240, 250, 255, 255))
        if look == "holy":   # rays instead of lattice ticks
            for x in range(14 + wob * 5, w, 22):
                d.line([(x, 4), (x, h - 4)], fill=(255, 250, 230, 120), width=3)
        else:
            for x in range(10 + wob * 7, w, 26):   # lattice ticks
                d.line([(x, 8), (x + 8, h - 8)], fill=(255, 255, 255, 140), width=2)
        return img, 10, h // 2
    if kind == "banner":     # finisher cut-in: dark band, accent stripe, move name
        w, h = 320, 46
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        d.rectangle([0, 0, w, h], fill=(4, 8, 16, 215))
        d.rectangle([0, 0, w, 3], fill=acc); d.rectangle([0, h - 4, w, h], fill=acc)
        d.text((w // 2, 13), "FINISHER", font=_font(10), fill=acc, anchor="mm")
        d.text((w // 2, 29), spec["moves"]["finisher"]["name"].upper(), font=_font(17), fill=(240, 248, 255, 255), anchor="mm")
        return img, w // 2, h // 2
    if kind == "stamp":      # shown when the finisher scores the KO
        w, h = 320, 56
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        f = _font(26)
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, 2)):
            d.text((w // 2 + dx, h // 2 + dy), "QUANTUM FINISH", font=f, fill=acc[:3] + (200,), anchor="mm")
        d.text((w // 2, h // 2), "QUANTUM FINISH", font=f, fill=(250, 252, 255, 255), anchor="mm")
        return img, w // 2, h // 2
    theme = spec.get("theme", "")
    if kind == "aura" and theme == "shadow":
        return _render_fx_units(dict(fx, kind="smoke"), style, spec)
    if kind == "aura" and theme in ("digital", "glyph"):     # data aura: pixels streaming up
        n = fx["frame"]; w, h = 96, 150; cx, base = w / 2, h - 4
        H_ = spec["stats"].get("height", 100) * 1.02
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = HD.ldraw(img)
        import random as _r
        rr = _r.Random(33)
        for k in range(70):
            ph = (rr.random() + n / 8.0) % 1.0
            side = -1 if k % 2 else 1
            x = cx + side * rr.uniform(14, 34); y = base - ph * H_ * 1.05
            sz = rr.choice((1.6, 2.4, 3.2)); a = int(220 * math.sin(ph * math.pi))
            d.rectangle([x, y, x + sz, y + sz], fill=(acc if k % 3 else (255, 255, 255, 255))[:3] + (a,))
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0)); g = HD.ldraw(glow)
        g.ellipse([cx - 30, base - H_ * 0.98, cx + 30, base + 4], fill=acc[:3] + (60,))
        glow = glow.filter(ImageFilter.GaussianBlur(7)); glow.alpha_composite(img)
        return glow, cx, base
    if kind == "aura" and theme == "lightning":    # electric aura: crackling arcs around a glow
        n = fx["frame"]; w, h = 96, 150; cx, base = w / 2, h - 4
        H_ = spec["stats"].get("height", 100) * 1.02
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = HD.ldraw(img)
        import random as _r
        rr = _r.Random(500 + n)
        for k in range(5):
            side = rr.choice((-1, 1)); y = base - rr.uniform(0.1, 0.95) * H_
            pts = [(cx + side * rr.uniform(14, 30), y)]
            for j in range(5):
                pts.append((pts[-1][0] + side * rr.uniform(-6, 6), pts[-1][1] - rr.uniform(4, 9)))
            d.line(pts, fill=acc[:3] + (220,), width=2.2); d.line(pts, fill=(255, 255, 255, 255), width=0.8)
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0)); g = HD.ldraw(glow)
        g.ellipse([cx - 32, base - H_ * 1.0, cx + 32, base + 4], fill=acc[:3] + (75 + 20 * (n % 2),))
        glow = glow.filter(ImageFilter.GaussianBlur(7)); glow.alpha_composite(img.filter(ImageFilter.GaussianBlur(0.3)))
        return glow, cx, base
    if kind == "aura":       # power-up aura: accent flame tongues rising around the body (loops)
        n = fx["frame"]; w, h = 96, 150; cx, base = w / 2, h - 4
        H_ = spec["stats"].get("height", 100) * 1.02
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = HD.ldraw(img)
        import random as _r
        rr = _r.Random(31)
        hi = tuple(min(255, int(c * 0.45 + 255 * 0.55)) for c in acc[:3])
        for k in range(26):
            ph = (rr.random() + n / 8.0) % 1.0
            side = -1 if k % 2 else 1
            yb = base - rr.uniform(0, H_ * 0.92)
            t = (base - yb) / H_
            ex = (22 + 10 * math.sin(t * math.pi)) * (0.75 + 0.5 * rr.random())
            x = cx + side * ex * (0.6 + 0.4 * rr.random())
            y = yb - ph * 26
            L = 22 + 22 * rr.random(); wd = 3.6 + 2.6 * rr.random()
            a = int(150 * math.sin(ph * math.pi))
            if a < 8:
                continue
            lean = side * 4 * ph
            def tongue(sc):
                # smooth teardrop flame: round base, tip curling with the lean
                pts = []
                for j in range(17):
                    th = j / 16 * 2 * math.pi
                    u = math.sin(th) * wd * sc; v = math.cos(th)
                    if v < 0:      # upper half stretches into the tip
                        tt = -v
                        pts.append((x + u * (1 - tt * 0.85) + lean * tt * tt, y - L * sc * tt))
                    else:
                        pts.append((x + u, y + v * wd * 0.9 * sc))
                return pts
            d.polygon(tongue(1.0), fill=acc[:3] + (a,))
            d.polygon(tongue(0.5), fill=hi + (min(255, a + 50),))
        # soft body glow
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0)); g = HD.ldraw(glow)
        g.ellipse([cx - 30, base - H_ * 0.98, cx + 30, base + 4], fill=acc[:3] + (70 + 12 * (n % 2),))
        glow = glow.filter(ImageFilter.GaussianBlur(7))
        glow.alpha_composite(img.filter(ImageFilter.GaussianBlur(1.3)))
        glow.alpha_composite(img.filter(ImageFilter.GaussianBlur(0.4)).point(lambda v: v) if False else img.filter(ImageFilter.GaussianBlur(0.5)))
        return glow, cx, base
    if kind == "warp":       # entrance: a beam of accent light strikes down, then fades into sparks
        n = fx["frame"]; w, h = 120, 260; cx = w / 2
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = HD.ldraw(img)
        reach = min(1.0, (n + 1) / 4.0) * h          # beam grows down over 4 frames
        fade = 1.0 if n < 7 else max(0.0, 1 - (n - 6) / 5.0)
        wid = 22 * (1.0 if n < 6 else max(0.2, 1 - (n - 5) / 6.0))
        d.rectangle([cx - wid * 1.6, 0, cx + wid * 1.6, reach], fill=acc[:3] + (int(70 * fade),))
        d.rectangle([cx - wid, 0, cx + wid, reach], fill=acc[:3] + (int(150 * fade),))
        d.rectangle([cx - wid * 0.4, 0, cx + wid * 0.4, reach], fill=(255, 255, 255, int(235 * fade)))
        if n >= 3:   # impact splash on the ground
            r = 18 + (n - 3) * 7
            d.ellipse([cx - r * 1.6, h - r * 0.35 - 4, cx + r * 1.6, h + r * 0.35 - 4], fill=acc[:3] + (int(150 * fade),))
            d.ellipse([cx - r * 0.9, h - r * 0.2 - 4, cx + r * 0.9, h + r * 0.2 - 4], fill=(255, 255, 255, int(200 * fade)))
        import random as _r
        rr = _r.Random(5 + n)
        for k in range(16 if n >= 4 else 0):
            x = cx + rr.uniform(-46, 46); y = h - 8 - rr.uniform(0, 90) * (n - 3) / 8
            r = rr.uniform(1.2, 2.6)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(220 * fade)))
        return img.filter(ImageFilter.GaussianBlur(1.0)), cx, h - 4
    if kind == "ring":       # flat shock ring on the floor (entrance landing, power-up start)
        n = fx["frame"]; w, h = 200, 40; cx, cy = w / 2, h / 2
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = HD.ldraw(img)
        r = 14 + n * 10; a = max(0, 240 - n * 26)
        d.ellipse([cx - r, cy - r * 0.18, cx + r, cy + r * 0.18], outline=acc[:3] + (a,), width=4)
        d.ellipse([cx - r * 0.96, cy - r * 0.16, cx + r * 0.96, cy + r * 0.16], outline=(255, 255, 255, a), width=1.5)
        return img.filter(ImageFilter.GaussianBlur(0.5)), cx, cy
    if kind == "motes":      # accent sparks drifting up (charge, win pose)
        n = fx["frame"]; w, h = 90, 140
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = HD.ldraw(img)
        import random as _r
        rr = _r.Random(17)
        for k in range(18):
            ph = (rr.random() + n / 8.0) % 1.0
            x = rr.uniform(8, w - 8) + math.sin(ph * 6 + k) * 3; y = h - 6 - ph * (h - 20)
            a = int(230 * math.sin(ph * math.pi)); r = rr.uniform(1.0, 2.2)
            d.ellipse([x - r * 2.2, y - r * 2.2, x + r * 2.2, y + r * 2.2], fill=acc[:3] + (a // 3,))
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, a))
        return img, w / 2, h - 4
    H_ = spec["stats"].get("height", 100) * 1.02
    if kind == "scan":       # digital entrance: a scan beam sweeps up the body, pixel blocks assemble
        n = fx["frame"]; w, h = 90, 150; cx, base = w / 2, h - 4
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = HD.ldraw(img)
        t = n / 11.0; y = base - t * H_ * 1.05
        fade = 1.0 if n < 10 else 0.5
        d.rectangle([cx - 34, y - 1.2, cx + 34, y + 1.2], fill=(255, 255, 255, int(230 * fade)))
        d.rectangle([cx - 38, y - 5, cx + 38, y + 5], fill=acc[:3] + (int(90 * fade),))
        for k in range(0, int(base - y), 6):          # faint scanlines over the built part
            d.line([(cx - 30, base - k), (cx + 30, base - k)], fill=acc[:3] + (40,), width=0.6)
        import random as _r
        rr = _r.Random(40 + n)
        for k in range(26):
            px = cx + rr.uniform(-34, 34); py = y + rr.uniform(-26, 8); sz = rr.choice((1.6, 2.4, 3.2))
            d.rectangle([px, py, px + sz, py + sz], fill=(acc if rr.random() < 0.6 else (255, 255, 255, 255))[:3] + (rr.randint(90, 230),))
        return img.filter(ImageFilter.GaussianBlur(0.25)), cx, base
    if kind == "glyph":      # cipher entrance: a turning key-glyph circle on the floor and a column of glyph light
        n = fx["frame"]; w, h = 150, 150; cx, cy = w / 2, h - 16
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = HD.ldraw(img)
        grow = min(1.0, (n + 1) / 5.0); fade = 1.0 if n < 8 else max(0.0, 1 - (n - 7) / 5.0)
        R = 62 * grow
        for rr_, wd in ((R, 2.2), (R * 0.78, 1.2)):
            d.ellipse([cx - rr_, cy - rr_ * 0.22, cx + rr_, cy + rr_ * 0.22], outline=acc[:3] + (int(230 * fade),), width=wd)
        for k in range(12):
            a_ = k * math.pi / 6 + n * 0.18
            x, y = cx + math.cos(a_) * R * 0.89, cy + math.sin(a_) * R * 0.89 * 0.22
            d.rectangle([x - 2.2, y - 1, x + 2.2, y + 1], fill=(255, 255, 255, int(220 * fade)))
        col = int(110 * fade * (1 if n < 9 else 0.6))
        d.rectangle([cx - 20 * grow, 0, cx + 20 * grow, cy], fill=acc[:3] + (col // 2,))
        d.rectangle([cx - 7 * grow, 0, cx + 7 * grow, cy], fill=(255, 255, 255, col))
        return img.filter(ImageFilter.GaussianBlur(0.6)), cx, cy
    if kind == "fireburst":  # hellfire entrance: a column of fire erupts from the floor
        n = fx["frame"]; w, h = 130, 190; cx, base = w / 2, h - 6
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = HD.ldraw(img)
        import random as _r
        rr = _r.Random(70)
        rise = min(1.0, (n + 1) / 4.0); fade = 1.0 if n < 7 else max(0.0, 1 - (n - 6) / 6.0)
        top = base - rise * (h - 12)
        for k in range(46):
            ph = (rr.random() + n / 6.0) % 1.0
            x = cx + rr.uniform(-1, 1) * (30 - 14 * ph) * (0.6 + 0.4 * rise)
            y = base - ph * (base - top)
            r = (12 - 8 * ph) * rr.uniform(0.7, 1.2)
            col = (255, int(200 - 150 * ph), int(60 - 50 * ph))
            d.ellipse([x - r, y - r * 1.5, x + r, y + r], fill=col + (int(200 * fade * (1 - ph * 0.6)),))
        d.ellipse([cx - 52 * rise, base - 8, cx + 52 * rise, base + 6], fill=(255, 140, 40, int(170 * fade)))
        d.rectangle([cx - 8 * rise, top + 10, cx + 8 * rise, base], fill=(255, 245, 200, int(200 * fade)))
        return img.filter(ImageFilter.GaussianBlur(1.6)), cx, base
    if kind == "smoke":      # shadow entrance / aura: black smoke curling up from a dark pool (loops)
        n = fx["frame"]; w, h = 130, 160; cx, base = w / 2, h - 6
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = HD.ldraw(img)
        import random as _r
        rr = _r.Random(91)
        d.ellipse([cx - 56, base - 9, cx + 56, base + 7], fill=(6, 2, 8, 220))
        for k in range(34):
            ph = (rr.random() + n / 8.0) % 1.0
            x = cx + rr.uniform(-40, 40) * (1 - ph * 0.4) + math.sin(ph * 5 + k) * 6
            y = base - ph * (h - 30)
            r = 9 + 10 * ph
            d.ellipse([x - r, y - r, x + r, y + r], fill=(14, 6, 18, int(170 * math.sin(ph * math.pi))))
            if k % 5 == 0:
                d.ellipse([x - 1.6, y - 1.6, x + 1.6, y + 1.6], fill=acc[:3] + (int(230 * math.sin(ph * math.pi)),))
        return img.filter(ImageFilter.GaussianBlur(2.2)), cx, base
    if kind == "explosion":  # stunt entrance: a movie-set fireball with smoke
        n = fx["frame"]; w, h = 170, 160; cx, base = w / 2, h - 6
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = HD.ldraw(img)
        import random as _r
        rr = _r.Random(123)
        R = 20 + n * 9; fade = 1.0 if n < 5 else max(0.0, 1 - (n - 4) / 6.0)
        puffs = []
        for k in range(34):
            a_ = rr.uniform(math.pi * 0.95, 2.05 * math.pi); dist = rr.uniform(0.15, 1.0) * R
            puffs.append((dist, cx + math.cos(a_) * dist, base - 12 + math.sin(a_) * dist * 0.95, rr.uniform(11, 21) * (0.6 + n * 0.07)))
        for dist, x, y, r in sorted(puffs, reverse=True):          # outer smoke first, hot core on top
            t = dist / max(1, R)
            heat = max(0.0, 1 - n / 8.0) * (1 - t * 0.7)
            if heat > 0.55:
                col = (255, 236, 150)
            elif heat > 0.35:
                col = (255, 150, 40)
            elif heat > 0.18:
                col = (200, 70, 20)
            else:
                col = (52, 44, 46)
            d.ellipse([x - r, y - r, x + r, y + r], fill=col + (int(230 * fade),))
        if n < 4:
            rc = 34 - n * 6
            d.ellipse([cx - rc, base - 14 - rc * 1.2, cx + rc, base - 14 + rc * 0.6], fill=(255, 252, 230, 245))
        return img.filter(ImageFilter.GaussianBlur(1.4)), cx, base
    if kind == "rays":       # lion entrance / win: golden rays and a roar ring behind the fighter
        n = fx["frame"]; w, h = 190, 190; cx, cy = w / 2, h / 2
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = HD.ldraw(img)
        fade = min(1.0, (n + 1) / 3.0)
        for k in range(16):
            a_ = k * math.pi / 8 + n * 0.04
            L = 88 if k % 2 else 64
            d.polygon([(cx, cy), (cx + math.cos(a_ - 0.07) * L, cy + math.sin(a_ - 0.07) * L), (cx + math.cos(a_ + 0.07) * L, cy + math.sin(a_ + 0.07) * L)],
                      fill=acc[:3] + (int(80 * fade),))
        r = 20 + (n % 8) * 9
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 240, 200, int(200 * (1 - (n % 8) / 8.0))), width=2.5)
        d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(255, 245, 210, int(120 * fade)))
        return img.filter(ImageFilter.GaussianBlur(1.6)), cx, cy
    if kind == "cutin":      # super / finisher cut-in: the fighter's portrait over a speed-line band
        return _cutin(fx["frame"], acc, spec)
    if kind == "dust":       # dash / landing / knockdown puff
        n = fx["frame"]; w, h = 64, 30
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        a = max(0, 190 - n * 34); r = 4 + n * 2.2
        for k, ox in enumerate((-12, 0, 12)):
            oy = -2 - n * (1 + (k % 2))
            d.ellipse([w / 2 + ox * (1 + n * 0.25) - r, h - 6 + oy - r * 0.7, w / 2 + ox * (1 + n * 0.25) + r, h - 6 + oy + r * 0.7], fill=(200, 210, 225, a))
        return img.filter(ImageFilter.GaussianBlur(1.6)), w // 2, h - 2   # soft: drawn sharp at 1080p
    if kind == "spark":      # accent-coloured hit spark for heavy hits and specials
        n = fx["frame"]; size = 72
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(img); c = size // 2
        a = max(0, 255 - n * 45); r = 8 + n * 6
        for k in range(10):
            ang = k * math.pi / 5 + n * 0.2; L = r * (1.4 if k % 2 else 0.9)
            d.line([(c + math.cos(ang) * r * 0.3, c + math.sin(ang) * r * 0.3), (c + math.cos(ang) * L, c + math.sin(ang) * L)], fill=acc[:3] + (a,), width=2)
        if n < 3:
            d.ellipse([c - 7 + n * 2, c - 7 + n * 2, c + 7 - n * 2, c + 7 - n * 2], fill=(255, 255, 255, a))
        return img, c, c
    if kind == "burst":      # expanding lattice ring
        n = fx["frame"]; size = 160
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        r = 10 + n * 9; a = max(0, 255 - n * 30); c = size // 2
        d.ellipse([c - r, c - r, c + r, c + r], outline=acc[:3] + (a,), width=4)
        for k in range(8):
            ang = k * math.pi / 4 + n * 0.1
            d.line([(c + math.cos(ang) * r * 0.5, c + math.sin(ang) * r * 0.5), (c + math.cos(ang) * r * 1.1, c + math.sin(ang) * r * 1.1)], fill=(255, 255, 255, a), width=2)
        return img, c, c
    if kind == "slashx":     # crossed blade cuts
        n = fx["frame"]; size = 110; c = size // 2
        img = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        a = max(0, 255 - n * 36); L = (18 + n * 7) * SS; C = c * SS
        for sgn in (1, -1):
            d.line([(C - L, C - L * sgn), (C + L, C + L * sgn)], fill=acc[:3] + (a,), width=7 * SS)
            d.line([(C - L, C - L * sgn), (C + L, C + L * sgn)], fill=(255, 255, 255, a), width=2 * SS)
        img = img.filter(ImageFilter.GaussianBlur(SS * .8)).resize(_FXR(size, size), Image.LANCZOS)
        return img, c, c
    if kind == "arc":        # burning crescent cut
        n = fx["frame"]; w, h = 120, 120; c = 60
        img = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        a = max(0, 255 - n * 42); r = (30 + n * 6) * SS; C = c * SS
        d.arc([C - r, C - r, C + r, C + r], 200 + n * 6, 340 + n * 6, fill=(255, 120 + n * 10, 30, a), width=9 * SS)
        d.arc([C - r, C - r, C + r, C + r], 215 + n * 6, 330 + n * 6, fill=(255, 240, 200, a), width=3 * SS)
        img = img.filter(ImageFilter.GaussianBlur(SS)).resize(_FXR(w, h), Image.LANCZOS)
        return img, c, c
    if kind == "crater":     # landing crater: a dark pit with radial cracks and a broken rim (grows, holds, fades)
        import random as _r
        n = fx["frame"]; w, h = 340, 90
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        g = min(n, 6) / 6.0; a = 255 if n < 8 else max(0, int(255 * (1 - (n - 7) / 5.0)))
        cx, cy = w // 2, h - 22; rx = 16 + g * 128; ry = 3 + g * 13
        d.ellipse([cx - rx * 1.08, cy - ry * 1.25, cx + rx * 1.08, cy + ry * 1.25], fill=(88, 80, 74, int(a * .85)))     # raised rim
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(26, 22, 20, int(a * .95)))
        d.ellipse([cx - rx * .62, cy - ry * .6, cx + rx * .62, cy + ry * .6], fill=(12, 10, 10, int(a * .9)))
        rr = _r.Random(11)
        for k in range(16):
            ang = k * (math.pi * 2 / 16) + rr.uniform(-.12, .12); L = rx * rr.uniform(1.1, 1.55) * g
            x1, y1 = cx + math.cos(ang) * rx * .5, cy + math.sin(ang) * ry * .5
            x2, y2 = cx + math.cos(ang) * L, cy + math.sin(ang) * L * (ry / max(rx, 1)) * 1.1
            xm, ym = (x1 + x2) / 2 + rr.uniform(-5, 5), (y1 + y2) / 2 + rr.uniform(-2, 2)
            d.line([(x1, y1), (xm, ym), (x2, y2)], fill=(10, 8, 8, int(a * .9)), width=2)
        for k in range(14):
            ang = rr.uniform(0, math.pi * 2); r_ = rx * rr.uniform(.9, 1.15)
            px, py = cx + math.cos(ang) * r_, cy + math.sin(ang) * r_ * (ry / max(rx, 1)) - 2
            sz = rr.uniform(2, 5) * (.4 + g); d.rectangle([px - sz, py - sz, px + sz, py + sz * .8], fill=(110, 100, 92, a))
        return img.filter(ImageFilter.GaussianBlur(.5)), cx, cy
    if kind == "debris":     # pebbles and slabs lifting off the ground around a charging fighter
        import random as _r
        n = fx["frame"]; w, h = 170, 170
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        rr = _r.Random(23); a = max(0, 255 - n * 20)
        for k in range(18):
            x0 = rr.uniform(-72, 72); sp = rr.uniform(5, 13); sz = rr.uniform(2, 6); sway = rr.uniform(-1.2, 1.2)
            x = w / 2 + x0 + sway * n; y = h - 8 - sp * n * (1 - n / 24.0)
            col = (96, 88, 80, a) if k % 3 else tuple(acc[:3]) + (a,)
            d.polygon([(x - sz, y), (x, y - sz), (x + sz, y + sz * .4), (x - sz * .3, y + sz)], fill=col)
        return img.filter(ImageFilter.GaussianBlur(.4)), w // 2, h - 8
    if kind == "finish":     # "FINISH HIM!" prompt: pops in, pulses, fades
        from PIL import ImageFont
        import PIL.ImageDraw as RD
        Image_, Filter_ = _PImage, _PFilter
        n = fx["frame"]; w, h = 1300, 300
        a = min(1.0, n / 3.0) if n < 16 else max(0.0, 1.0 - (n - 15) / 5.0)
        sc = (1.35 - 0.35 * min(1.0, n / 4.0)) + 0.05 * math.sin(n * 1.2)
        font = ImageFont.truetype("/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf", int(150 * sc))
        txt = "FINISH HIM!"
        base = Image_.new("RGBA", (w, h), (0, 0, 0, 0)); d = RD.Draw(base)
        bb = d.textbbox((0, 0), txt, font=font); tw, th = bb[2] - bb[0], bb[3] - bb[1]
        x0, y0 = (w - tw) // 2 - bb[0], (h - th) // 2 - bb[1]
        glow = Image_.new("RGBA", (w, h), (0, 0, 0, 0)); gd = RD.Draw(glow)
        gd.text((x0, y0), txt, font=font, fill=(255, 40, 20, 255), stroke_width=14, stroke_fill=(255, 40, 20, 255))
        glow = glow.filter(Filter_.GaussianBlur(14))
        base.alpha_composite(glow)
        d.text((x0, y0), txt, font=font, fill=(20, 4, 4, 255), stroke_width=12, stroke_fill=(20, 4, 4, 255))
        grad = Image_.new("RGBA", (w, h), (0, 0, 0, 0)); gp = grad.load()
        for yy in range(h):
            t = min(1.0, max(0.0, (yy - y0) / max(th, 1)))
            col = (255, int(236 - 170 * t), int(120 - 100 * t), 255)
            for xx in range(w): gp[xx, yy] = col
        mask = Image_.new("L", (w, h), 0); RD.Draw(mask).text((x0, y0), txt, font=font, fill=255)
        base.paste(grad, (0, 0), mask)
        r, g, b, al = base.split(); al = al.point(lambda v: int(v * a)); base = Image_.merge("RGBA", (r, g, b, al))
        return base, (w / 2) / FX_SCALE, (h / 2) / FX_SCALE
    if kind == "rival":      # "RIVAL MATCH" banner: slides in, holds, fades
        from PIL import ImageFont
        import PIL.ImageDraw as RD
        Image_, Filter_ = _PImage, _PFilter
        n = fx["frame"]; w, h = 1300, 260
        a = min(1.0, n / 6.0) if n < 40 else max(0.0, 1.0 - (n - 39) / 8.0)
        slide = int(max(0.0, 1.0 - n / 10.0) ** 2 * 260)
        font = ImageFont.truetype("/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf", 110)
        txt = "RIVAL MATCH"
        base = Image_.new("RGBA", (w, h), (0, 0, 0, 0)); d = RD.Draw(base)
        bb = d.textbbox((0, 0), txt, font=font); tw, th = bb[2] - bb[0], bb[3] - bb[1]
        x0, y0 = (w - tw) // 2 - bb[0] - slide, (h - th) // 2 - bb[1]
        col = tuple(style["accent"][:3])
        glow = Image_.new("RGBA", (w, h), (0, 0, 0, 0)); gd = RD.Draw(glow)
        gd.text((x0, y0), txt, font=font, fill=col + (255,), stroke_width=12, stroke_fill=col + (255,))
        base.alpha_composite(glow.filter(Filter_.GaussianBlur(12)))
        d.text((x0, y0), txt, font=font, fill=(14, 14, 24, 255), stroke_width=10, stroke_fill=(14, 14, 24, 255))
        d.text((x0, y0), txt, font=font, fill=(250, 246, 236, 255))
        r, g, b, al = base.split(); al = al.point(lambda v: int(v * a)); base = Image_.merge("RGBA", (r, g, b, al))
        return base, (w / 2) / FX_SCALE, (h / 2) / FX_SCALE
    if kind == "arrowdown":  # electric arrow falling point-first
        w, h = 22, 72
        img = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(img); cx = w * SS // 2
        d.line([(cx, 0), (cx, (h - 14) * SS)], fill=acc[:3] + (150,), width=7 * SS)
        g = img.filter(ImageFilter.GaussianBlur(3 * SS)); d = ImageDraw.Draw(g)
        d.line([(cx, 2 * SS), (cx, (h - 14) * SS)], fill=(230, 245, 255, 255), width=2 * SS)
        d.polygon([(cx - 7 * SS, (h - 16) * SS), (cx + 7 * SS, (h - 16) * SS), (cx, h * SS)], fill=(255, 255, 255, 255))
        for k in range(3):   # fletching
            d.line([(cx - 6 * SS, (4 + k * 4) * SS), (cx, (10 + k * 4) * SS), (cx + 6 * SS, (4 + k * 4) * SS)], fill=acc[:3] + (255,), width=SS)
        return g.resize(_FXR(w, h), Image.LANCZOS), w // 2, h // 2
    if kind == "pillar" and spec.get("theme") == "shadow":   # Sitra: a pillar of black fire
        n = fx["frame"]; w, h = 90, 260
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = HD.ldraw(img); cx = w // 2
        wob = (n % 2) * 3
        d.rectangle([cx - 32 - wob, 0, cx + 32 + wob, h], fill=(255, 90, 20, 70))
        d.rectangle([cx - 22, 0, cx + 22, h], fill=(20, 4, 10, 230))
        d.rectangle([cx - 8, 0, cx + 8, h], fill=(60, 10, 20, 255))
        for k in range(0, h, 22):
            y = (k + n * 11) % h
            d.ellipse([cx - 36, y - 7, cx - 20, y + 7], fill=(255, 110, 30, 190)); d.ellipse([cx + 20, y - 7, cx + 36, y + 7], fill=(255, 110, 30, 190))
            d.ellipse([cx - 14, y - 5, cx + 14, y + 5], fill=(5, 0, 5, 200))
        d.ellipse([cx - 46, h - 16, cx + 46, h + 6], fill=(255, 120, 40, 200))
        return img.filter(ImageFilter.GaussianBlur(2)), cx, h
    if kind == "pillar":     # column of light from the sky, edged with flame
        n = fx["frame"]; w, h = 90, 260
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img); cx = w // 2
        wob = (n % 2) * 3
        d.rectangle([cx - 30 - wob, 0, cx + 30 + wob, h], fill=(255, 200, 110, 90))
        d.rectangle([cx - 19, 0, cx + 19, h], fill=(255, 236, 180, 170))
        d.rectangle([cx - 8, 0, cx + 8, h], fill=(255, 255, 245, 255))
        for k in range(0, h, 26):
            y = (k + n * 9) % h
            d.ellipse([cx - 34, y - 6, cx - 22, y + 6], fill=(255, 150, 40, 160)); d.ellipse([cx + 22, y - 6, cx + 34, y + 6], fill=(255, 150, 40, 160))
        d.ellipse([cx - 44, h - 16, cx + 44, h + 6], fill=(255, 240, 200, 200))
        return img.filter(ImageFilter.GaussianBlur(2)), cx, h
    if kind in ("label", "label2"):     # RAGE (pulsing) / RAGE ART banner
        n = fx["frame"]
        if kind == "label":
            w, h = 120, 34; txt = "RAGE"; size = 22
        else:
            w, h = 320, 50; txt = "RAGE ART"; size = 30
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img); f = _font(size)
        glow = 160 + int(80 * abs(math.sin(n * math.pi / 6)))
        if kind == "label2":
            d.rectangle([0, 6, w, h - 6], fill=(40, 0, 0, 190)); d.rectangle([0, 6, w, 9], fill=(255, 60, 30, 255)); d.rectangle([0, h - 9, w, h - 6], fill=(255, 60, 30, 255))
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            d.text((w // 2 + dx, h // 2 + dy), txt, font=f, fill=(255, 40, 10, glow), anchor="mm")
        d.text((w // 2, h // 2), txt, font=f, fill=(255, 236, 220, 255), anchor="mm")
        return img, w // 2, h // 2
    if kind == "ember":
        n = fx["frame"]; w, h = 70, 90
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        import random as _r
        rr = _r.Random(11)
        for k in range(9):
            x = rr.uniform(6, w - 6); y = h - 8 - n * rr.uniform(8, 13) - rr.uniform(0, 20)
            a = max(0, 230 - n * 38); r = rr.uniform(1.5, 3.2)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, rr.randint(70, 150), 20, a))
        return img.filter(ImageFilter.GaussianBlur(0.6)), w // 2, h // 2
    if kind == "parry":
        n = fx["frame"]; size = 96; c = size // 2
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        r = 10 + n * 5; a = max(0, 255 - n * 30)
        d.ellipse([c - r, c - r, c + r, c + r], outline=(120, 220, 255, a), width=3)
        d.polygon([(c, c - r * 0.9), (c + r * 0.35, c), (c, c + r * 0.9), (c - r * 0.35, c)], outline=(255, 255, 255, a), width=2)
        if n < 4:
            d.ellipse([c - 6, c - 6, c + 6, c + 6], fill=(255, 255, 255, a))
        if n >= 1:
            d.text((c, c + r * 0.55 + 10), "PARRY", font=_font(12), fill=(220, 245, 255, a), anchor="mm")
        return img, c, c
    raise ValueError(kind)

# ─────────────────────────────────────────────────────────────────────────
# 4. Build one character
# ─────────────────────────────────────────────────────────────────────────
RIG_OUT = 4.5   # px per game unit for painted (rigged) characters: 1080p (240 units x 4.5)

FX_SCALE = 4.5   # effect sprites: px per game unit (1080p); the AIR frames show them at 1/FX_SCALE
# Effects are most of a fighter's texture memory. Glows, fire, light and smoke are soft, so they
# are drawn at half resolution (FX_LOW px per unit) and shown twice as big; effects with text or
# a portrait in them stay at full resolution so the lettering stays sharp.
FX_LOW = 2.25
FX_SHARP = {"banner", "stamp", "cutin", "finish", "rival", "label", "label2", "parry"}

def _FXR(w, h):
    return (max(1, int(round(w * FX_SCALE))), max(1, int(round(h * FX_SCALE))))

import PIL.Image as _PImage, PIL.ImageFilter as _PFilter   # the real modules (render_fx swaps the globals)

class _FXImage:
    """PIL.Image with new() sized in game units (x FX_SCALE)."""
    def __getattr__(self, n):
        return getattr(_PImage, n)
    def new(self, mode, size, color=0):
        return _PImage.new(mode, _FXR(*size), color)

class _FXDraw:
    @staticmethod
    def Draw(img):
        return HD.draw(img)

class _FXFilter:
    def __getattr__(self, n):
        return getattr(_PFilter, n)
    @staticmethod
    def GaussianBlur(r):
        return _PFilter.GaussianBlur(r * FX_SCALE)

def render_fx(fx, style, spec):
    """Effect sprites at fx["res"] px per unit (FX_SCALE for sharp ones, FX_LOW for soft ones).
    Returns (image, axis_x, axis_y) in pixels; write_air shows the frame at 1/fx["res"]."""
    global FX_SCALE
    if fx["kind"] in ("grenade", "blast"):
        import hdfx
        img, ax, ay, fx["res"] = hdfx.render(fx["kind"], fx["frame"]); return img, ax, ay
    if spec.get("magic") == "hex":
        import hexfx
        if fx["kind"] in ("orb", "orb2"):
            img, ax, ay, fx["res"] = hexfx.render("witchfire", fx["frame"], fx.get("tint"), 1.0 if fx["kind"] == "orb" else .8); return img, ax, ay
        if fx["kind"] in hexfx.FRAMES: img, ax, ay, fx["res"] = hexfx.render(fx["kind"], fx["frame"]); return img, ax, ay
    painted = spec.get("paint", {}).get(fx["kind"]) or (spec.get("paint", {}).get("orb") if fx["kind"] == "orb2" else {"quake": "quake", "bolt": "strike"}.get(fx["kind"]))
    if painted:
        import holyfx
        img, ax, ay, fx["res"] = holyfx.render(painted, fx["frame"], fx.get("tint")); return img, ax, ay
    if fx["kind"] in ("orb", "orb2") and spec.get("orb"):
        o = spec["orb"]; fx["res"] = 4.5; im = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", o["image"])).convert("RGBA"); n = round(o["units"][fx["kind"] == "orb2"] * 4.5)
        im = im.resize((n, n), Image.LANCZOS).rotate(-o["turn"] / 8 * fx["frame"], resample=Image.BICUBIC)
        if fx.get("tint") and fx["tint"][2] > fx["tint"][0]:      # the blue edition's own light
            r_, g_, b_, a_ = im.split(); im = Image.merge("RGBA", (b_, g_, r_, a_))
        return im, n // 2, n // 2
    shared = {"orb2": "orb", "beam2": "beam"}.get(fx["kind"], fx["kind"]); theme = "" if fx.get("tint") else spec.get("theme", "")
    import impactfx
    if shared == "aura" and theme == "shadow": shared = "smoke"
    if shared in impactfx.KINDS and not (shared == "aura" and theme in ("lightning", "digital", "glyph")):      # the effects every fighter shares, in his own colour (or the edition's)
        own = spec.get("impact", {}); look = own.get(shared, {"slash": "lion", "holy": "dawn"}.get(style.get("fx"), "") if shared == "orb" else "coal" if shared == "pillar" and theme == "shadow" else ""); acc = fx.get("tint") or (spec["moves"].get("special4", {}).get("color") if shared == "beam" else None) or own.get("color") or style["accent"]
        img, ax, ay, fx["res"] = impactfx.render("orb2" if fx["kind"] == "orb2" else shared, fx["frame"], acc, look); return img, ax, ay
    import hdraw as _hdm
    res = 4.5 if fx["kind"] in FX_SHARP else FX_LOW
    fx["res"] = res
    g = globals()
    saved = g["Image"], g["ImageDraw"], g["ImageFilter"]
    saved_s = FX_SCALE, _hdm.S, _hdm.HD.S
    FX_SCALE = _hdm.S = _hdm.HD.S = res
    g["Image"], g["ImageDraw"], g["ImageFilter"] = _FXImage(), _FXDraw(), _FXFilter()
    try:
        img, ax, ay = _render_fx_units(fx, style, spec)
        out = img, int(round(ax * res)), int(round(ay * res))
    finally:
        g["Image"], g["ImageDraw"], g["ImageFilter"] = saved
        FX_SCALE, _hdm.S, _hdm.HD.S = saved_s
    return out

# Body motion per animation (forward, up), used for follow-through: wings, capes and robes
# trail behind it. The engine moves the fighter, not the pose, so this is said here.
ANIM_MOTION = {100: (1.0, 0.0), 105: (-1.0, 0.3), 40: (0.0, 0.6), 41: (0.2, 1.0), 42: (0.6, 1.0), 43: (-0.4, 1.0),
               44: (0.0, -1.0), 45: (0.0, -1.0), 47: (0.0, -0.6), 5030: (-1.2, 0.6), 5035: (-1.2, 0.4), 5050: (-0.6, -1.0),
               5051: (-0.6, -1.0), 5040: (-0.4, -0.8), 5210: (-0.4, -0.8), 5000: (-0.5, 0.0), 5005: (-0.5, 0.0),
               5010: (-0.5, 0.0), 5015: (-0.5, 0.0), 5100: (0.0, -0.5), 5170: (0.0, -0.5), 5070: (-0.5, 0.0), 5080: (-0.5, 0.0)}

def frame_motion(no, frames, i):
    """motion for frame i of animation no: the animation's own motion plus how fast the
    body (hip and neck) moves between this frame and the previous one"""
    mx, my = ANIM_MOTION.get(no, (0.0, 0.0))
    if i > 0 and isinstance(frames[i][0], dict) and isinstance(frames[i - 1][0], dict):
        a, b = frames[i - 1][0], frames[i][0]
        dt = max(1, frames[i - 1][1] if frames[i - 1][1] > 0 else 1)
        if "hip" in a and "hip" in b and "neck" in a and "neck" in b:
            vx = ((b["hip"][0] - a["hip"][0]) + (b["neck"][0] - a["neck"][0])) / (2 * dt)
            vy = ((b["hip"][1] - a["hip"][1]) + (b["neck"][1] - a["neck"][1])) / (2 * dt)
            # only real lunges and drops count (breathing and small shifts don't)
            if abs(vx) >= 0.9: mx += vx / 3.0
            if abs(vy) >= 0.9: my += vy / 3.0
    q = lambda v: round(max(-1.5, min(1.5, v)) * 2) / 2          # coarse steps: fewer unique sprites
    return (q(mx), q(my))

LOOK = 20000        # sprite groups of a fighter's edition look = the plain group + this
LOOK_CUTIN = 30     # its Super and finisher cut-ins: actions 3218 and 3219

def edition_look(spec):
    """State -3 part that puts the edition look on with the QuantumAI (1) and Divine (2) Editions, and its sprite table.
    Moves, timing and hit boxes are the plain fighter's: only the pictures change."""
    if not spec.get("_remap"): return ""
    rows = "".join(f"{g},{n} = {g + LOOK},{n}\n" for g, n in spec["_remap"])
    return f"""
[State -3, edition look]
type = RemapSprite
trigger1 = map(arena_skin) = [1, 2]
trigger1 = RoundState < 2 || GameTime % 30 = 0
preset = "edition"
ignorehitpause = 1

[State -3, plain look]
type = RemapSprite
trigger1 = map(arena_skin) = 0 || map(arena_skin) = 7
trigger1 = RoundState < 2
reset = 1
ignorehitpause = 1

; ── the sprites of the edition look ──
[RemapPreset edition]
{rows}9000,0 = 9010,0
9000,1 = 9010,1
"""

def check_quotes(spec):
    """Every win line belongs to one fighter only: stop the build if another spec already has one of these."""
    def lines(s):
        own = list(s.get("quotes", [])) + list(s.get("edition_quotes", {}).values())
        return {re.sub(r"[^a-z0-9]+", " ", q.lower()).strip(): q for q in own}
    mine = lines(spec)
    if len(mine) != 5: raise SystemExit(f"{spec['id']}: needs 3 different quotes and edition_quotes divine and quantum")
    for p in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "specs", "*.json"))):
        other = json.load(open(p, encoding="utf-8"))
        if other.get("id") == spec["id"]: continue
        for k in mine.keys() & lines(other).keys():
            raise SystemExit(f"{spec['id']}: win line already used by {other.get('id')}: {mine[k]}")

def build(spec, out_root, write_png_dump=False):
    global RIG_OUT
    check_quotes(spec)
    # very large paintings (big wings + robe) are drawn at a slightly lower resolution so
    # the sprite file stays well under GitHub's 100 MB per-file limit
    RIG_OUT = spec.get("rig_out", 4.5)
    cid = spec["id"]; arch = spec["archetype"]; style = spec["style"]
    d = os.path.join(out_root, cid); os.makedirs(d, exist_ok=True)
    table = anims(arch, spec.get("finisher_style"), bool(spec["moves"]["special2"].get("multi")), spec["moves"].get("special4"),
                  spec["moves"].get("special5"), bool(spec["moves"]["special2"].get("lift")), spec["moves"]["special1"].get("kind") == "projectile",
                  spec["moves"]["special3"].get("kind") == "bite", spec.get("magic") == "hex", spec["moves"]["special3"].get("kind") == "lunge", spec["moves"]["special3"].get("kind") == "knee", spec["moves"]["special3"].get("kind") == "shear")
    if spec.get("magic") == "hex":
        import hexfx
        for no, k_ in HEXFX.items(): table[no] = [FX(k_, hexfx.TIMES[k_], frame=i) for i in range(hexfx.FRAMES[k_])]
    if spec.get("orb") or spec.get("magic") == "hex":     # his own drawn projectile instead of the plain orb, turning ("turn" = degrees after which it looks the same)
        for no in (1050, 1250, 3304, 3305, 3324, 3325):
            if no in table:
                f0 = table[no][0][4]; table[no] = [FX(f0["kind"], 3, clsn1=f0["clsn1"], clsn2=f0["clsn2"], frame=i, tint=f0["tint"]) for i in range(8)]
    if spec.get("paint"):       # his own magic from holyfx.py in place of the plain orb and beam
        import holyfx
        if "mark" in spec["paint"]: k_ = spec["paint"]["mark"]; table[3440] = [FX("mark", holyfx.TICKS[k_], frame=i) for i in range(holyfx.FRAMES[k_])]      # the big effect of his own finisher
        if "locks" in spec["paint"]: table[3441] = [FX("locks", holyfx.TICKS["locks"], frame=i) for i in range(holyfx.FRAMES["locks"])]
        for no, fr in table.items():
            f0 = fr[0][4] if len(fr[0]) > 4 and isinstance(fr[0][4], dict) else {}; kind = f0.get("kind", "")
            if kind in ("orb", "orb2") and "orb" in spec["paint"]: bx = spec["paint"].get("orb2_box" if kind == "orb2" else "orb_box"); table[no] = [FX(kind, 3, clsn1=bx or f0["clsn1"], clsn2=bx or f0["clsn2"], frame=i, tint=f0["tint"]) for i in range(holyfx.N)]
            if kind == "arrowdown" and kind in spec["paint"]: table[no] = [FX(kind, 3, clsn1=(-9, -92, 9, -52), clsn2=(-9, -92, 9, -52), frame=i, tint=f0["tint"]) for i in range(holyfx.N)]      # it hits once its point is deep in the body, not when it first touches the head
            if kind == "beam" and "beam" in spec["paint"]:
                wide = no in (3105, 3307, 3327); box = (holyfx.BIG if wide else holyfx.BOX).get(spec["paint"]["beam"], f0["clsn1"]); mx = (spec["moves"]["finisher"] if wide else spec["moves"].get("special4", {})).get("mouth", [20, 0])[0]
                box = (min(box[0], 10 - mx), *box[1:])      # it leaves the trumpet or the blade, but someone standing right in front of him is hit too
                table[no] = [FX(kind, 2, clsn1=box, clsn2=box, frame=i + 100 * wide, tint=f0["tint"]) for i in range(holyfx.N)]
    for no, fr in table.items():      # thrown energy and beams that nobody painted specially still move: eight frames instead of one or two
        f0 = fr[0][4] if len(fr[0]) > 4 and isinstance(fr[0][4], dict) else {}
        if len(fr) <= 2 and f0.get("kind") in ("orb", "orb2", "beam"): table[no] = [FX(f0["kind"], 2 if f0["kind"] == "beam" else 3, clsn1=f0["clsn1"], clsn2=f0["clsn2"], frame=i, tint=f0["tint"]) for i in range(8)]
    sprites, frame_index = [], {}
    rig, boxes, seen = None, None, {}
    if spec.get("rig"):
        # painted cut-out rig (tools/rigforge.py): HD sprites at RIG_OUT px per unit,
        # shown at 1/RIG_OUT through [Size] xscale/yscale
        import rigforge
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
        rig_path = os.path.join(root, spec["rig"])
        _rig = []
        def get_rig():
            if not _rig:
                _rig.append(rigforge.Rig(rig_path, out=RIG_OUT))
            return _rig[0]
        # optional render cache (RIG_CACHE=dir): skips re-posing unchanged frames
        cache_dir = os.environ.get("RIG_CACHE")
        import hashlib
        _rc = json.load(open(rig_path))
        # follow-through only changes the picture for rigs with wings / a cape / a robe
        rig_motion = "wing_root" in _rc.get("joints", {}) or bool(_rc.get("robe"))
        rig_sig = hashlib.sha1(open(rig_path, "rb").read() + open(rigforge.__file__, "rb").read() + str(RIG_OUT).encode()).hexdigest()
        def render_cached(p, hj, mot=(0.0, 0.0)):
            key = hashlib.sha1((rig_sig + repr(sorted((k, round(v[0], 3), round(v[1], 3)) for k, v in p.items())) + repr(hj) + repr(mot)).encode()).hexdigest()
            if cache_dir:
                fp = os.path.join(cache_dir, cid, key)
                if os.path.exists(fp + ".json"):
                    m = json.load(open(fp + ".json"))
                    return Image.open(fp + ".png").copy(), tuple(m["ax"]), tuple(m["hurt"]), (tuple(m["atk"]) if m["atk"] else None)
            img, ax, hurt, atk = get_rig().render(p, STAND, hj, motion=mot)
            if cache_dir:
                os.makedirs(os.path.join(cache_dir, cid), exist_ok=True)
                img.save(fp + ".png")
                json.dump({"ax": ax, "hurt": hurt, "atk": atk}, open(fp + ".json", "w"), default=float)
            return img, ax, hurt, atk
        rig = True
        boxes = {}
    # drawn key frames: spec "drawn": {"220-2": {"image": ..., "ppu": px per unit, "ground": y, "axis_x": x}}
    # A key may list several frames ("210-1,210-2") or a whole action ("5000" = every frame);
    # "tilt" leans the picture back (+) or forward (-) by that many degrees about the feet
    # (hit recoil, guard); with "pivot": N it turns about a point N units up instead (tumbling).
    # "reach": [x0, y0, x1, y1] (units from the feet, y up is negative) is the blade / fist / boot in
    # the picture: attack frames hit there instead of where the posed limb was.
    # spec "loops": {"20": [{image..., "ticks": 5}, ...]} replaces a whole animation, frame for frame.
    drawn, reach = {}, {}
    _dimg = {}
    def drawn_image(dd):
        ck = (dd["image"], float(dd["ppu"]), float(dd["ground"]), float(dd["axis_x"]), float(dd.get("tilt", 0)), float(dd.get("pivot", 0)))
        if ck not in _dimg:
            root_ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
            im_ = Image.open(os.path.join(root_, dd["image"])).convert("RGBA")
            k_ = RIG_OUT / float(dd["ppu"])
            im_ = im_.resize((max(1, round(im_.width * k_)), max(1, round(im_.height * k_))), Image.LANCZOS)
            axd = (dd["axis_x"] * k_, dd["ground"] * k_)
            t_ = float(dd.get("tilt", 0))
            if t_:
                # rotate about the feet on a canvas big enough for the turned picture
                pad = int(max(im_.size) * 0.3)
                big_ = Image.new("RGBA", (im_.width + 2 * pad, im_.height + 2 * pad), (0, 0, 0, 0))
                big_.paste(im_, (pad, pad))
                cx_, cy_ = axd[0] + pad, axd[1] + pad
                py_ = cy_ - float(dd.get("pivot", 0)) * RIG_OUT
                big_ = big_.rotate(t_, resample=Image.BICUBIC, center=(cx_, py_))
                bb_ = big_.getbbox() or (0, 0, big_.width, big_.height)
                im_ = big_.crop(bb_)
                axd = (cx_ - bb_[0], cy_ - bb_[1])
            _dimg[ck] = (im_, axd, ("drawn",) + ck)
        return _dimg[ck]
    for no_, frs in (spec.get("loops") or {}).items():
        base_ = table[int(no_)]
        table[int(no_)] = [(base_[min(i_, len(base_) - 1)][0], fr_["ticks"], None, "") for i_, fr_ in enumerate(frs)]
        for i_, fr_ in enumerate(frs):
            drawn[f"{no_}-{i_}"] = drawn_image(fr_)
    for dk, dd in (spec.get("drawn") or {}).items():
        pic = drawn_image(dd)
        for part in dk.split(","):
            part = part.strip()
            if not part:
                continue
            if "-" in part and not part.endswith("-*"):
                drawn[part] = pic
                if dd.get("reach"):
                    reach[part] = dd["reach"]
            else:
                no_ = int(part.split("-")[0])
                for i_ in range(len(table.get(no_, []))):
                    drawn.setdefault("%d-%d" % (no_, i_), pic)
    # spec "edition": a second look (same frames, other pictures) worn with the QuantumAI and Divine Editions.
    # Its sprites sit LOOK groups higher in the same file; RemapSprite swaps them in (see edition_look).
    look, drawn2, remap = spec.get("edition"), {}, []
    for no_, frs in ((look or {}).get("loops") or {}).items():
        for i_, fr_ in enumerate(frs): drawn2[f"{no_}-{i_}"] = drawn_image(fr_)
    for dk, dd in ((look or {}).get("drawn") or {}).items():
        for part in dk.split(","):
            if "-" in part: drawn2[part] = drawn_image(dd)
            else:
                for i_ in range(len(table.get(int(part), []))): drawn2.setdefault(f"{part}-{i_}", drawn_image(dd))
    if look:
        for a_ in (3188, 3189): assert a_ + LOOK_CUTIN not in table; table[a_ + LOOK_CUTIN] = [FX("cutin", -1, frame=a_ - 3188)]
    # 9000,0 portrait small; 9000,1 large portrait
    for no in sorted(table):
        for i, fr in enumerate(table[no]):
            p = fr[0]
            if len(fr) > 4:   # effect sprite
                img, ax, ay = render_fx(fr[4], style, dict(spec, art=look["art"]) if look and no in (3188 + LOOK_CUTIN, 3189 + LOOK_CUTIN) else spec)
                fkey = ("fx", fr[4]["res"], img.size, ax, ay, hashlib.sha1(img.tobytes()).hexdigest())
                if fkey in seen:          # identical effect frame (holds, empty fade ends): reuse it
                    frame_index[(no, i)] = seen[fkey]
                    continue
                seen[fkey] = (no, i)
                sprites.append((no, i, img, ax, ay))
            elif rig:
                mot = frame_motion(no, table[no], i) if rig_motion else (0.0, 0.0)
                key = tuple(sorted((k, round(v[0], 2), round(v[1], 2)) for k, v in p.items())) + (mot,)
                img, ax, hurt, atk = render_cached(p, fr[2], mot)
                boxes[(no, i)] = (hurt, atk)
                dk = "%d-%d" % (no, i)
                if dk in drawn:
                    # a hand-drawn key frame from the fighter's own art replaces the posed
                    # sprite (hit and hurt boxes stay those of the pose, so the move plays the same)
                    img, ax, key = drawn[dk]
                    if atk and dk in reach:
                        boxes[(no, i)] = (hurt, tuple(v * RIG_OUT for v in reach[dk]))
                elif spec.get("rig_boxes"): raise SystemExit(f"{cid}: no picture for {dk}")      # the rig is another fighter's, borrowed for its hit boxes only
                if key in seen:           # identical pose: reuse the sprite
                    frame_index[(no, i)] = seen[key]
                    continue
                seen[key] = (no, i)
                sprites.append((no, i, img, int(round(ax[0])), int(round(ax[1]))))
                if look:
                    if dk in drawn2:
                        im2, ax2, _ = drawn2[dk]; sprites.append((no + LOOK, i, im2, int(round(ax2[0])), int(round(ax2[1])))); remap.append((no, i))
                    else: print("  edition: no picture for", dk)
            else:
                img = render_pose(p, style)
                sprites.append((no, i, img, char_canvas(style)[1][0], char_canvas(style)[1][1]))
            frame_index[(no, i)] = (no, i)
    # portraits
    art = spec.get("art")
    if art:
        # painted portraits (art/<id>/): 4x resolution, shown at 1/4 via portraitscale
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
        face = Image.open(os.path.join(root, art["face"])).convert("RGBA").resize((100, 100), Image.LANCZOS)
        big = Image.open(os.path.join(root, art["portrait"])).convert("RGBA").resize((480, 560), Image.LANCZOS)
    else:
        (cw, ch), (cax, cay) = char_canvas(style)
        ox, oy = cax - 80, cay - 152
        face = render_pose(STAND, style).crop((40 + ox, 20 + oy, 120 + ox, 100 + oy)).resize((25, 25), Image.LANCZOS)
        big = render_pose(WIN, style).crop((ox, oy - 8, 160 + ox, 152 + oy)).resize((120, 140), Image.LANCZOS) if (cw, ch) != CANVAS else render_pose(WIN, style).resize((120, 140), Image.LANCZOS)
    sprites.append((9000, 0, face, 0, 0)); sprites.append((9000, 1, big, 0, 0))
    if look:        # 9010,0 and 9010,1: the portraits of the edition look (select screen: data/arena/vault.lua, life bar: remapped)
        for n_, k_, wh in ((0, "face", (100, 100)), (1, "portrait", (480, 560))): sprites.append((9010, n_, Image.open(os.path.join(root, look["art"][k_])).convert("RGBA").resize(wh, Image.LANCZOS), 0, 0))
        spec = dict(spec, _remap=remap)
    import brawlforge   # Brawl Room items held / thrown (shown at 1/3 through explod/projectile scale)
    sprites += brawlforge.item_sprites(RIG_OUT)
    write_sffv2(os.path.join(d, cid + ".sff"), sprites)
    write_air(os.path.join(d, cid + ".air"), table, frame_index, spec["name"], style, boxes, RIG_OUT if rig else 1.0)
    with open(os.path.join(d, cid + ".air"), "a") as f:
        f.write("\n; ── Brawl Room items (tools/brawlforge.py) ──\n" + brawlforge.item_air(scale=RIG_OUT))
    if rig:
        # painted fighters are drawn at RIG_OUT px per unit and shown at 1/RIG_OUT; "size" makes
        # one bigger or smaller on screen (sprites, hit boxes and body width together)
        sz = float(spec["stats"].get("size", 1.0))
        st_ = dict(spec["stats"], scale=round(sz / RIG_OUT, 6))
        if sz != 1.0:
            st_["back"] = round(st_["back"] * sz); st_["front"] = round(st_["front"] * sz)
            st_["height"] = round(st_["height"] * sz)
        spec = dict(spec, stats=st_)
    write_cmd(os.path.join(d, cid + ".cmd"), spec)
    write_cns(os.path.join(d, cid + ".cns"), spec)
    write_def(os.path.join(d, cid + ".def"), spec)
    write_movelist(os.path.join(d, "movelist.dat"), spec)
    open(os.path.join(d, "README.md"), "w").write(f"# {spec['displayname']}\n\n{spec['bio']}\n\nArchetype: **{arch}**. Generated by `tools/charforge.py` from `specs/{cid}.json`. The sprites are procedural placeholders; replace them frame-for-frame (same group,number and axis) and the AIR/CNS keep working.\n")
    if write_png_dump:
        pd = os.path.join(d, "_frames"); os.makedirs(pd, exist_ok=True)
        for g, n, img, ax, ay in sprites: img.save(os.path.join(pd, f"{g}-{n}.png"))
    return len(sprites), len(table)

if __name__ == "__main__":
    args = sys.argv[1:]
    dump = "--dump" in args; args = [a for a in args if a != "--dump"]
    if args and args[0] == "--all":
        src, out = args[1], args[2]
        for f in sorted(os.listdir(src)):
            if f.endswith(".json"):
                spec = json.load(open(os.path.join(src, f))); n, a = build(spec, out, dump); print(f"{spec['id']}: {n} sprites, {a} animations")
    else:
        spec = json.load(open(args[0])); n, a = build(spec, args[1], dump); print(f"{spec['id']}: {n} sprites, {a} animations")
