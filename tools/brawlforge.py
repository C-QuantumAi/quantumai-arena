#!/usr/bin/env python3
"""
QuantumAI Arena — brawlforge
The Brawl Room's stages and items.

  python3 tools/brawlforge.py stages/ [data/arena]

Builds the twelve Brawl Room stages listed in tools/brawlstages.py, each in
stages/<folder>/: the stage (layered background, widescreen 427x240, art at 4.5
px per unit) and its attached stage character kit/, which at run time
  · builds the platforms — projectiles with the engine's platform parameters
    (engine patch 0006): static, drifting / bobbing, orbiting, vanishing clouds
    and linked balance lifts;
  · runs the stage hazard (repulsor node, launch pod, cyclone, rising magma,
    wind gusts, laser strafes, security drones), switchable from the Brawl Room
    (map arena_hazards on the stage character);
  · drops items onto the stage every few seconds: Data Crate, Quantum Bomb,
    Plasma Orb (thrown) and Med Pack (heals damage % on pick-up).

It also writes the stage-select pieces to data/arena/: brawl_stages.lua (names,
rules, blurbs) and brawlstages.sff (a preview picture of every stage).

A fighter picks an item up with the Throw button (Arena fighters; the item hands
itself over through the fighter's map "arena_hold") and throws it with Throw
again — the throw itself is in each fighter (tools/charforge.py brawl_states()).
The item art is shared: item_image() draws it for both.

Stage coordinates: x = 0 is the middle, y = 0 is the pit floor (290 units below
the camera's rest line); surfaces are negative (most main floors are y = -96).
"""
import math, os, random, re, sys
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
from charforge import write_sffv2
from hdraw import HD

ZOFF = 290
ISLAND_Y, PAD_Y, TOP_Y = -96, -166, -236
ISLAND_W, PAD_X, PAD_W, TOP_W = 165, 130, 58, 62      # half-widths
KIT_SCALE = 4.5                                        # brawlkit sprites: 4.5 px per unit (1080p)

# ── items ────────────────────────────────────────────────────────────────
ITEMS = {  # kind: (name, half-width, height) in game units
    1: ("Data Crate", 11, 17),
    2: ("Quantum Bomb", 8, 16),
    3: ("Plasma Orb", 7, 14),
    4: ("Med Pack", 8, 11),
}

def _glow(img, radius, strength=1.0):
    a = img.getchannel("A").filter(ImageFilter.GaussianBlur(radius))
    return a.point(lambda v: int(min(255, v * strength)))

def item_image(kind, s=3, frame=0):
    """the item at s px per unit; axis = bottom centre. Returns (img, ax, ay)."""
    name, hw, h = ITEMS[kind]
    si = max(1, int(round(s)))     # line widths (s may be fractional, e.g. 4.5)
    pad = int(round(6 * s))
    W, H = int(round((2 * hw) * s)) + 2 * pad, int(round(h * s)) + 2 * pad
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = pad, pad, W - pad, H - pad
    if kind == 1:   # Data Crate: dark metal, cyan seams, a QAI hex
        d.rounded_rectangle([x0, y0, x1, y1], radius=2 * s, fill=(46, 52, 66, 255), outline=(120, 132, 150, 255), width=si)
        d.rectangle([x0 + 2 * s, y0 + 2 * s, x1 - 2 * s, y1 - 2 * s], outline=(28, 32, 42, 255), width=si)
        for yy in (y0 + (y1 - y0) * .33, y0 + (y1 - y0) * .66):
            d.line([(x0 + s, yy), (x1 - s, yy)], fill=(0, 210, 255, 255), width=max(1, si // 2 + 1))
        cx, cy, r = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) * .2
        d.polygon([(cx + r * math.cos(a), cy + r * math.sin(a)) for a in [i * math.pi / 3 + math.pi / 6 for i in range(6)]],
                  outline=(255, 200, 80, 255), fill=(24, 28, 36, 255))
        d.line([(x0 + 2 * s, y0 + 2 * s), (x1 - 2 * s, y1 - 2 * s)], fill=(70, 78, 96, 255), width=si)
    elif kind == 2:  # Quantum Bomb: black sphere, orange core cracks, fuse spark
        cx, cy, r = W / 2, y1 - (hw * s), hw * s
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(26, 24, 30, 255), outline=(90, 86, 100, 255), width=si)
        d.ellipse([cx - r * .55, cy - r * .7, cx - r * .1, cy - r * .3], fill=(120, 116, 130, 120))
        for a in (0.3, 2.2, 4.1):
            d.line([(cx, cy), (cx + r * .8 * math.cos(a), cy + r * .8 * math.sin(a))], fill=(255, 130, 40, 255), width=si)
        d.rectangle([cx - s * 2, cy - r - 3 * s, cx + s * 2, cy - r + s], fill=(80, 76, 90, 255))
        sp = (255, 230, 120, 255) if frame % 2 == 0 else (255, 140, 60, 255)
        d.ellipse([cx + s, cy - r - 6 * s, cx + 5 * s, cy - r - 2 * s], fill=sp)
    elif kind == 3:  # Plasma Orb: cyan-magenta energy ball in a ring
        cx, cy, r = W / 2, y1 - h * s / 2, hw * s
        for i in range(8, 0, -1):
            t = i / 8
            col = (int(120 + 135 * (1 - t)), int(80 + 140 * t), 255, int(255 * (1 - t * .55)))
            d.ellipse([cx - r * t, cy - r * t, cx + r * t, cy + r * t], fill=col)
        ang = frame * 0.7
        d.arc([cx - r * 1.25, cy - r * .5, cx + r * 1.25, cy + r * .5], start=math.degrees(ang), end=math.degrees(ang) + 250,
              fill=(255, 120, 230, 255), width=si)
    elif kind == 4:  # Med Pack: white case, green cross, handle
        d.rounded_rectangle([x0, y0 + 2 * s, x1, y1], radius=2 * s, fill=(236, 240, 244, 255), outline=(150, 160, 170, 255), width=si)
        d.rectangle([(x0 + x1) / 2 - 4 * s, y0, (x0 + x1) / 2 + 4 * s, y0 + 3 * s], outline=(150, 160, 170, 255), width=si)
        cx, cy, k = (x0 + x1) / 2, (y0 + 2 * s + y1) / 2, 3 * s
        d.rectangle([cx - k, cy - k / 3, cx + k, cy + k / 3], fill=(40, 200, 110, 255))
        d.rectangle([cx - k / 3, cy - k, cx + k / 3, cy + k], fill=(40, 200, 110, 255))
    # soft glow so items read against any background
    glow_col = {1: (0, 200, 255), 2: (255, 120, 40), 3: (190, 120, 255), 4: (80, 255, 160)}[kind]
    g = Image.new("RGBA", img.size, glow_col + (0,)); g.putalpha(_glow(img, 3 * s, .55))
    out = Image.new("RGBA", img.size, (0, 0, 0, 0)); out.alpha_composite(g); out.alpha_composite(img)
    return out, W // 2, H - pad

def explosion_frames(s=3, n=7):
    out = []
    for f in range(n):
        t = (f + 1) / n
        R = int((10 + 34 * t) * s)
        side = int(2 * R + 8 * s)
        img = Image.new("RGBA", (side, side), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        c = img.width // 2
        a = int(255 * (1 - t * .75))
        rnd = random.Random(f)
        for i in range(10, 0, -1):
            k = i / 10 * (0.6 + 0.4 * t)
            col = (255, int(230 - 150 * k), int(120 - 110 * k), int(a * (1.1 - k)))
            d.ellipse([c - R * k, c - R * k, c + R * k, c + R * k], fill=col)
        for _ in range(9):
            ang, r = rnd.uniform(0, 6.28), R * rnd.uniform(.5, 1)
            d.ellipse([c + r * math.cos(ang) - 3 * s, c + r * math.sin(ang) - 3 * s,
                       c + r * math.cos(ang) + 3 * s, c + r * math.sin(ang) + 3 * s], fill=(255, 250, 200, a))
        d.ellipse([c - R, c - R, c + R, c + R], outline=(120, 220, 255, a // 2), width=max(1, int(round(2 * s))))
        out.append((img.filter(ImageFilter.GaussianBlur(s * .6)), c, c))
    return out

def item_air(base=7300, scale=3):
    """Fighter AIR: 7301-7303 held, 7311-7313 thrown (spinning), 7320 explosion, 7330 sparks."""
    a = []
    for k in (1, 2, 3):
        a.append(f"[Begin Action {base + k}]\n{base + k},0, 0,0, -1\n")
        a.append(f"[Begin Action {base + 10 + k}]\nClsn2Default: 1\n Clsn2[0] = -{round(ITEMS[k][1] * scale)},-{round(ITEMS[k][2] * scale)},{round(ITEMS[k][1] * scale)},0\n"
                 f"Clsn1Default: 1\n Clsn1[0] = -{round(ITEMS[k][1] * scale)},-{round(ITEMS[k][2] * scale)},{round(ITEMS[k][1] * scale)},0\n"
                 + "".join(f"{base + 10 + k},{n}, 0,0, 3\n" for n in range(4)))
    a.append(f"[Begin Action {base + 20}]\n" + "".join(f"{base + 20},{n}, 0,0, 3\n" for n in range(7)))
    return "\n".join(a)

def item_sprites(s=3, base=7300):
    out = []
    for k in (1, 2, 3):
        img, ax, ay = item_image(k, s)
        out.append((base + k, 0, img, ax, ay))
        for n in range(4):   # thrown: spinning (bomb sparkles, orb ring turns)
            im, ax2, ay2 = item_image(k, s, frame=n)
            if k == 1:
                im = im.rotate(-90 * n, resample=Image.BICUBIC, expand=False)
            out.append((base + 10 + k, n, im, ax2, int(ay2 - (ITEMS[k][2] * s) // 2) if k == 1 else ay2))
    for n, (img, ax, ay) in enumerate(explosion_frames(s)):
        out.append((base + 20, n, img, ax, ay))
    return out

# ITEMCNS
def item_cns(xr):
    """item drops (spawn controllers for Statedef -2) and the item helpers' states"""
    items = []
    # dropping an item: kind by weighted roll
    spawn = f"""[State 0, item timer]
type = VarAdd
trigger1 = RoundState = 2
v = 1
value = 1

[State 0, item frequency]
; map(arena_items): 0 off, 1 rare, 2 normal (default), 3 lots — set by the Brawl Room menu
type = VarSet
trigger1 = Time = 0 || RoundState < 2
v = 2
value = ifelse(map(arena_items) = 0 && map(arena_items_set) = 1, 0, cond(map(arena_items) = 1, 900, cond(map(arena_items) = 3, 300, 540)))

[State 0, roll]
type = VarSet
trigger1 = var(2) > 0 && var(1) >= var(2) && NumHelper(5000) < 3
v = 3
value = Random % 100

[State 0, drop crate]
type = Helper
trigger1 = var(2) > 0 && var(1) >= var(2) && NumHelper(5000) < 3 && var(3) < 32
helpertype = normal
name = "Data Crate"
id = 5000
stateno = 5010
postype = p1
pos = (Random % {2 * xr + 1}) - {xr}, -300
ownpal = 1
supermovetime = 0
pausemovetime = 0

[State 0, drop bomb]
type = Helper
trigger1 = var(2) > 0 && var(1) >= var(2) && NumHelper(5000) < 3 && var(3) >= 32 && var(3) < 58
helpertype = normal
name = "Quantum Bomb"
id = 5000
stateno = 5020
postype = p1
pos = (Random % {2 * xr + 1}) - {xr}, -300
ownpal = 1

[State 0, drop orb]
type = Helper
trigger1 = var(2) > 0 && var(1) >= var(2) && NumHelper(5000) < 3 && var(3) >= 58 && var(3) < 84
helpertype = normal
name = "Plasma Orb"
id = 5000
stateno = 5030
postype = p1
pos = (Random % {2 * xr + 1}) - {xr}, -300
ownpal = 1

[State 0, drop med pack]
type = Helper
trigger1 = var(2) > 0 && var(1) >= var(2) && NumHelper(5000) < 3 && var(3) >= 84
helpertype = normal
name = "Med Pack"
id = 5000
stateno = 5040
postype = p1
pos = (Random % {2 * xr + 1}) - {xr}, -300
ownpal = 1

[State 0, reset timer]
type = VarSet
trigger1 = var(2) > 0 && var(1) >= var(2)
v = 1
value = 0

"""
    root = ""
    # one item helper per kind: fall, land on a platform, wait, hand itself to a fighter
    for kind, st in ((1, 5010), (2, 5020), (3, 5030), (4, 5040)):
        name = ITEMS[kind][0]
        give = []
        for n in (1, 2, 3, 4):
            near = (f"PlayerNoExist({n}) && var(9) = 0 && Time > 20 && "
                    f"abs(player({n}), ScreenPos X - ScreenPos X) < 26 && abs(player({n}), ScreenPos Y - 4 - ScreenPos Y) < 34 && "
                    f"player({n}), Alive && player({n}), MoveType != H && player({n}), map(arena_arena) = 1")
            want = (f"(player({n}), map(arena_pick) > 0 || (player({n}), AILevel > 0 && Random < 120)) && "
                    f"player({n}), map(arena_hold) = 0")
            give.append(f"""[State {st}, P{n} near]
type = MapSet
trigger1 = {near}
map = "arena_near"
value = 4
redirectid = player({n}), ID

[State {st}, P{n} takes it]
type = VarSet
trigger1 = {near} && {want}
v = 9
value = {n}

[State {st}, P{n} gets it]
type = MapSet
trigger1 = var(9) = {n}
map = "{'arena_heal' if kind == 4 else 'arena_hold'}"
value = {30 if kind == 4 else kind}
redirectid = player({n}), ID

[State {st}, P{n} pick done]
type = MapSet
trigger1 = var(9) = {n}
map = "arena_pick"
value = 0
redirectid = player({n}), ID

""")
        items.append(f"""; ── {name} ──
[Statedef {st}]
type = A
physics = N
movetype = I
anim = {200 + kind}
ctrl = 0
velset = 0, 0
sprpriority = 0

[State {st}, fall]
type = VelAdd
trigger1 = Pos Y < 0 || Vel Y < 0 || var(8) = 0
y = .22

[State {st}, land]
type = VelSet
trigger1 = Pos Y >= 0 && Vel Y > 0 && ScreenPos Y < 250
y = 0

[State {st}, on ground]
type = PosSet
trigger1 = Pos Y >= 0 && Vel Y = 0 && ScreenPos Y < 250
y = 0

[State {st}, landed]
type = VarSet
trigger1 = Pos Y >= 0 && Vel Y = 0 && ScreenPos Y < 250
v = 8
value = 1

[State {st}, free]
type = ScreenBound
trigger1 = 1
value = 0
movecamera = 0, 0

[State {st}, nohit]
type = NotHitBy
trigger1 = 1
value = SCA
time = 2

[State {st}, blink]
type = AssertSpecial
trigger1 = Time > 1080 && Time % 8 < 4
flag = invisible

{''.join(give)}[State {st}, sparkle]
type = Explod
trigger1 = var(9) > 0
anim = 230
postype = p1
pos = 0, -8
bindtime = 1
removetime = -2
ownpal = 1
sprpriority = 5
ignorehitpause = 1

[State {st}, picked up]
type = DestroySelf
trigger1 = var(9) > 0

[State {st}, lost in the clouds]
type = DestroySelf
trigger1 = ScreenPos Y > 300 || Time > 1200

""")
    return spawn, "\n".join(items)


# CONST
KIT_CONST = """[Data]
life = 1000
power = 0
attack = 100
defence = 100
fall.defence_up = 50
liedown.time = 60
airjuggle = 15
sparkno = -1
guard.sparkno = -1
KO.echo = 0
volume = 0
IntPersistIndex = 60
FloatPersistIndex = 40

[Size]
xscale = {sc}
yscale = {sc}
ground.back = 1
ground.front = 1
air.back = 1
air.front = 1
height = 1
attack.dist = 0
proj.attack.dist = 0
proj.doscale = 1
head.pos = 0, 0
mid.pos = 0, 0
shadowoffset = 0
draw.offset = 0, 0

[Velocity]
walk.fwd = 0
walk.back = 0
run.fwd = 0, 0
run.back = 0, 0
jump.neu = 0, 0
jump.back = 0, 0
jump.fwd = 0, 0

[Movement]
airjump.num = 0
airjump.height = 0
yaccel = 0
stand.friction = 1
crouch.friction = 1
""".format(sc=round(1 / KIT_SCALE, 6))


# ─────────────────────────────────────────────────────────────────────────
# the stages
# ─────────────────────────────────────────────────────────────────────────
import brawlstages as BS

KIT_DEF = """; {name} — stage character: platforms, hazard and items (tools/brawlforge.py)
[Info]
name = "brawlkit"
displayname = "{name}"
author = "QuantumAI"
mugenversion = 1.1
ikemenversion = 1.0

[Files]
cmd = kit.cmd
cns = kit.cns
st = kit.cns
sprite = kit.sff
anim = kit.air
sound =
"""

def stage_def(st, layers, clear):
    cam = st["cam"]
    full = round(427 / (427 + 2 * cam), 3)      # zoom that shows the stage from bound to bound
    main = next(p for p in st["platforms"] if p["main"])
    sy = main["y"] - 34
    sx = st["starts"]
    bgs = []
    for i, (img, delta, extra) in enumerate(layers):
        bgs.append(f"""[BG layer {i}]
type = normal
spriteno = {i}, 0
start = 0, 0
delta = {delta[0]}, {delta[1]}
tile = 1, 0
mask = 1
scalestart = {round(1 / HD.S, 6)}, {round(1 / HD.S, 6)}
{extra}
""")
    return f"""; {st['name']} — QuantumAI Arena Brawl Room stage (tools/brawlforge.py, tools/brawlstages.py)
; {st['blurb']}
; Platforms, hazard and items come from the attached stage character kit/ (engine patch 0006).
[Info]
name = "{st['name']}"
displayname = "{st['name']}"
versiondate = 11,21,2026
mugenversion = 1.1
author = "QuantumAI"
attachedchar = kit/kit.def

[Camera]
startx = 0
starty = 0
boundleft = {-cam}
boundright = {cam}
boundhigh = -170
boundlow = 0
tension = 240
floortension = 0
verticalfollow = .25
ytensionenable = 1
tensionhigh = 30
tensionlow = 40
overdrawhigh = 0
overdrawlow = 0
cuthigh = 0
cutlow = 0
; Smash-style camera: the whole stage is in view (zoom {full}) until the fighters close in;
; a wide tension margin (240) keeps it out while they are spread, then it eases in (to 0.78
; at most) when they are close and back out as they spread or jump
zoomout = {full}
zoomin = 0.78
startzoom = {full}
zoomindelay = 30
zoominspeed = 0.6
zoomoutspeed = 1.2
zoomanchor = bottom

[PlayerInfo]
p1startx = {sx[0]}
p1starty = {sy}
p1facing = 1
p2startx = {sx[1]}
p2starty = {sy}
p2facing = -1
p3startx = {sx[2]}
p3starty = {sy}
p3facing = 1
p4startx = {sx[3]}
p4starty = {sy}
p4facing = -1
leftbound = {-(cam + 90)}
rightbound = {cam + 90}

[Bound]
screenleft = 15
screenright = 15

[StageInfo]
zoffset = {BS.ZOFF}
autoturn = 1
resetBG = 1
localcoord = 427, 240
xscale = 1
yscale = 1

[Shadow]
intensity = 0

[Music]
bgmusic =
bgmvolume = 100

[BGdef]
spr = {st['folder']}.sff
debugbg = 0
bgclearcolor = {clear[0]}, {clear[1]}, {clear[2]}

""" + "\n".join(bgs)

# ── stage character CNS ──
HZ = "(map(arena_hazards_set) != 1 || map(arena_hazards) != 0)"
HZR = "(root, map(arena_hazards_set) != 1 || root, map(arena_hazards) != 0)"
T = "var(10)"   # the stage clock (ticks since the stage character started)

def _f(v):
    return f"{v:.6f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)

def on_plat(pid):
    return "(" + " || ".join(f"(PlayerNoExist({n}) && player({n}), map(arena_plat) = {pid})" for n in (1, 2, 3, 4)) + ")"

def platform_cns(i, p):
    pid, anim = 900 + i, 100 + 10 * i
    x, y, hw, depth = p["x"], p["y"], p["hw"], p["depth"]
    m = p["motion"] or ("static",)
    vel = "0, 0"
    out = []
    if m[0] == "osc":
        _, ax, ay, per, ph = m
        w = 2 * math.pi / per
        x, y = x + ax * math.sin(ph), y + ay * math.sin(ph)
        vx = f"{_f(ax * w)} * cos({_f(w)} * {T} + {_f(ph)})" if ax else "0"
        vy = f"{_f(ay * w)} * cos({_f(w)} * {T} + {_f(ph)})" if ay else "0"
        vel = f"{vx}, {vy}"
    elif m[0] == "orbit":
        _, r, per, ph, cx, cy = m[:6]
        rx = m[6] if len(m) > 6 else r     # elliptical: rx across, r up and down
        w = 2 * math.pi / per
        x, y = cx + rx * math.cos(ph), cy + r * math.sin(ph)
        vel = f"{_f(-rx * w)} * sin({_f(w)} * {T} + {_f(ph)}), {_f(r * w)} * cos({_f(w)} * {T} + {_f(ph)})"
    out.append(f"""[State 0, platform {pid}]
type = Projectile
trigger1 = NumProjID({pid}) = 0
projid = {pid}
projanim = {anim}
projremovetime = -1
projhits = 999999
projmisstime = 0
projpriority = 0
projedgebound = 9999
projstagebound = 9999
projheightbound = -9999, 9999
projlayerno = 0
postype = p1
offset = {_f(round(x, 3))}, {_f(round(y, 3))}
velocity = {vel}
affectteam = B
platform = 1
platformwidth = {-hw}, {hw}
platformheight = 0, {depth}
platformfence = 0
projsprpriority = -3

[State 0, platform {pid} built]
type = VarSet
trigger1 = var({20 + i}) = 0
v = {20 + i}
value = 1
""")
    if m[0] in ("osc", "orbit"):
        out.append(f"""[State 0, platform {pid} moves]
type = ModifyProjectile
trigger1 = var({20 + i}) = 1
id = {pid}
velocity = {vel}
""")
    if m[0] == "vanish":
        on = on_plat(pid)
        w, g = f"var({30 + i})", f"var({40 + i})"
        out.append(f"""[State 0, cloud {pid} weighed]
type = VarAdd
trigger1 = {HZ} && {g} = 0 && ({w} >= 20 || {on})
v = {30 + i}
value = 1

[State 0, cloud {pid} rests]
type = VarSet
trigger1 = {g} = 0 && {w} > 0 && {w} < 20 && !{on}
v = {30 + i}
value = 0

[State 0, cloud {pid} thins]
type = ModifyProjectile
trigger1 = {w} = 20
id = {pid}
projanim = {anim + 1}

[State 0, cloud {pid} gone]
type = ModifyProjectile
trigger1 = {w} >= 75
id = {pid}
platform = 0
projanim = {anim + 2}

[State 0, cloud {pid} gone timer]
type = VarSet
trigger1 = {w} >= 75
v = {40 + i}
value = 1

[State 0, cloud {pid} gone reset]
type = VarSet
trigger1 = {w} >= 75
v = {30 + i}
value = 0

[State 0, cloud {pid} away]
type = VarAdd
trigger1 = {g} > 0
v = {40 + i}
value = 1

[State 0, cloud {pid} back]
type = ModifyProjectile
trigger1 = {g} >= 300
id = {pid}
platform = 1
projanim = {anim}

[State 0, cloud {pid} back reset]
type = VarSet
trigger1 = {g} >= 300
v = {40 + i}
value = 0
""")
    return "\n".join(out)

def lift_cns(a, b):
    """two linked lifts (platform indices a, b): weight on one sinks it and raises the other"""
    pa, pb = 900 + a, 900 + b
    onA, onB = on_plat(pa), on_plat(pb)
    return f"""[State 0, lifts: rate]
type = VarSet
trigger1 = 1
fv = 1
value = cond({HZ} && {onA} && !{onB}, .55, cond({HZ} && {onB} && !{onA}, -.55, cond(fvar(0) > .5, -.3, cond(fvar(0) < -.5, .3, 0))))

[State 0, lifts: limits]
type = VarSet
trigger1 = fvar(0) + fvar(1) > 48 || fvar(0) + fvar(1) < -48
fv = 1
value = 0

[State 0, lift {pa}]
type = ModifyProjectile
trigger1 = var({20 + a}) = 1
id = {pa}
velocity = 0, fvar(1)

[State 0, lift {pb}]
type = ModifyProjectile
trigger1 = var({20 + b}) = 1
id = {pb}
velocity = 0, -fvar(1)

[State 0, lifts: offset]
type = VarAdd
trigger1 = 1
fv = 0
value = fvar(1)
"""

def hitdef(dmg, vx, vy, rearm, cond="1", extra=""):
    return f"""[State 0, hazard hit]
type = HitDef
trigger1 = {HZR} && ({cond}) && Time % {rearm} = 0
attr = S, NA
hitflag = MAFD
animtype = Back
air.animtype = Back
priority = 7, Hit
damage = {dmg}, 0
pausetime = 4, 6
sparkno = -1
guard.sparkno = -1
ground.type = High
ground.slidetime = 10
ground.hittime = 16
ground.velocity = {vx}, {vy}
air.velocity = {vx}, {vy}
air.hittime = 16
fall = 1
fall.recover = 1
fall.recovertime = 20
affectteam = B
getpower = 0, 0
givepower = 0, 0
{extra}
"""

def hazard_header(st, anim, spr=2, name=""):
    return f"""; ── hazard: {name} ──
[Statedef {st}]
type = A
physics = N
movetype = A
anim = {anim}
ctrl = 0
velset = 0, 0
sprpriority = {spr}

[State 0, free]
type = ScreenBound
trigger1 = 1
value = 0
movecamera = 0, 0

[State 0, untouchable]
type = NotHitBy
trigger1 = 1
value = SCA
time = 2

[State 0, hazards off]
type = AssertSpecial
trigger1 = !{HZR}
flag = invisible
"""

def spawn_helper(hid, st, x, y, cond="1", facing=1):
    return f"""[State 0, hazard {hid}]
type = Helper
trigger1 = NumHelper({hid}) = 0 && ({cond})
helpertype = normal
name = "hazard"
id = {hid}
stateno = {st}
postype = p1
pos = {x}, {y}
facing = {facing}
ownpal = 1
supermovetime = 0
pausemovetime = 0
"""

def hazard_cns(hz):
    """(controllers for the stage character's Statedef -2, hazard statedefs)"""
    k = hz[0]
    if k == "bumper":
        _, y, amp, per = hz
        w = 2 * math.pi / per
        return spawn_helper(6000, 6000, 0, y), hazard_header(6000, 300, 2, "repulsor node") + f"""
[State 0, drift]
type = PosSet
trigger1 = 1
x = {_f(amp)} * sin({_f(w)} * (root, {T}))
y = {y} + 6 * sin(Time * .05)

""" + hitdef(9, -6.5, -7.5, 30)
    if k == "pod":
        _, y, amp, per = hz
        w = 2 * math.pi / per
        catch = []
        for n in (1, 2, 3, 4):
            near = (f"{HZR} && var(1) = 0 && PlayerNoExist({n}) && player({n}), Alive && "
                    f"abs(player({n}), Pos X - Pos X) < 26 && player({n}), Pos Y - Pos Y > -26 && "
                    f"player({n}), Pos Y - Pos Y < 22 && player({n}), Vel Y > 0")
            catch.append(f"""[State 0, P{n} launched]
type = VelSet
trigger1 = {near}
redirectid = player({n}), ID
x = 0
y = -13

[State 0, P{n} launch flash]
type = Explod
trigger1 = {near}
anim = 380
postype = p1
pos = 0, -6
removetime = -2
ownpal = 1
sprpriority = 4

[State 0, P{n} cooldown]
type = VarSet
trigger1 = {near}
v = 1
value = 30
""")
        return spawn_helper(6010, 6010, 0, y), hazard_header(6010, 310, 1, "launch pod") + f"""
[State 0, patrol]
type = PosSet
trigger1 = 1
x = {_f(amp)} * sin({_f(w)} * (root, {T}))
y = {y}

[State 0, cooldown]
type = VarAdd
trigger1 = var(1) > 0
v = 1
value = -1

""" + "\n".join(catch)
    if k == "cyclone":
        _, y, amp, per, cyc, act = hz
        w = 2 * math.pi / per
        active = f"(root, {T}) % {cyc} < {act}"
        return spawn_helper(6020, 6020, 0, y), hazard_header(6020, 320, 3, "cyclone") + f"""
[State 0, wander]
type = PosSet
trigger1 = 1
x = {_f(amp)} * sin({_f(w)} * (root, {T}))
y = {y}

[State 0, calm]
type = AssertSpecial
trigger1 = !({active})
flag = invisible

""" + hitdef(2, -1.2, -5.8, 9, active)
    if k == "magma":
        _, rest, top, cyc = hz
        p = f"({T} % {cyc})"
        lvl = (f"cond({p} < {cyc - 420}, {rest}, cond({p} < {cyc - 330}, {rest} + ({top - rest}) * ({p} - {cyc - 420}) / 90.0, "
               f"cond({p} < {cyc - 60}, {top}, {top} + ({rest - top}) * ({p} - {cyc - 60}) / 60.0)))")
        kit = f"""[State 0, magma level]
type = VarSet
trigger1 = 1
fv = 5
value = ifelse({HZ}, {lvl}, {rest})

[State 0, magma about to rise]
type = VarSet
trigger1 = 1
v = 12
value = {HZ} && {p} >= {cyc - 560} && {p} < {cyc - 420}

""" + spawn_helper(6030, 6030, 0, rest)
        return kit, hazard_header(6030, 330, 4, "magma lake") + f"""
[State 0, level]
type = PosSet
trigger1 = 1
x = 0
y = root, fvar(5)

[State 0, bubbling]
type = ChangeAnim
trigger1 = root, var(12) && Anim != 331
value = 331

[State 0, calm]
type = ChangeAnim
trigger1 = !(root, var(12)) && Anim != 330
value = 330

[State 0, still visible when hazards are off]
type = AssertSpecial
trigger1 = 0
flag = invisible

""" + hitdef(10, -2, -9.5, 24, f"root, fvar(5) < {rest - 30}")
    if k == "wind":
        _, cyc, start, length, strength = hz
        gust = f"({HZ} && {T} % {cyc} >= {start} && {T} % {cyc} < {start + length})"
        pushes = "\n".join(f"""[State 0, wind P{n}]
type = PosAdd
trigger1 = {gust} && PlayerNoExist({n}) && player({n}), Alive
redirectid = player({n}), ID
x = var(11) * {strength} * (player({n}), Facing)
""" for n in (1, 2, 3, 4))
        kit = f"""[State 0, wind direction]
type = VarSet
trigger1 = 1
v = 11
value = ifelse(({T} / {cyc}) % 2 = 0, 1, -1)

[State 0, gusting]
type = VarSet
trigger1 = 1
v = 13
value = {gust}

{pushes}
""" + spawn_helper(6040, 6040, 0, -150)
        return kit, hazard_header(6040, 340, 5, "wind") + """
[State 0, follows the camera]
type = PosSet
trigger1 = 1
x = CameraPos X
y = -150

[State 0, faces the wind]
type = Turn
trigger1 = Facing != root, var(11)

[State 0, calm]
type = AssertSpecial
trigger1 = !(root, var(13))
flag = invisible
"""
    if k == "laser":
        _, cyc, warn, beam, end, xr = hz
        p = f"({T} % {cyc})"
        kit = f"""[State 0, laser target]
type = VarSet
trigger1 = {p} = {warn - 1}
fv = 6
value = (Random % {2 * xr + 1}) - {xr}

[State 0, laser phase]
type = VarSet
trigger1 = 1
v = 14
value = ifelse(!{HZ}, 0, cond({p} >= {warn} && {p} < {beam}, 1, cond({p} >= {beam} && {p} < {end}, 2, 0)))

""" + spawn_helper(6050, 6050, 0, -96)
        return kit, hazard_header(6050, 0, 4, "laser strafe") + f"""
[State 0, aim]
type = PosSet
trigger1 = 1
x = root, fvar(6)
y = -96

[State 0, idle]
type = ChangeAnim
trigger1 = root, var(14) = 0 && Anim != 0
value = 0

[State 0, warning]
type = ChangeAnim
trigger1 = root, var(14) = 1 && Anim != 350
value = 350

[State 0, beam]
type = ChangeAnim
trigger1 = root, var(14) = 2 && Anim != 351
value = 351

""" + hitdef(13, -3, -8.5, 15, "root, var(14) = 2")
    if k == "drone":
        _, per, y, (xl, xr) = hz
        kit = (spawn_helper(6060, 6060, xl, y, f"{HZ} && {T} % {per} = {per // 2} && ({T} / {per}) % 2 = 0", 1) +
               spawn_helper(6061, 6060, xr, y, f"{HZ} && {T} % {per} = {per // 2} && ({T} / {per}) % 2 = 1", -1))
        return kit, hazard_header(6060, 360, 3, "security drone") + f"""
[State 0, hatch flash]
type = Explod
trigger1 = Time = 0
anim = 380
postype = p1
pos = 0, 10
removetime = -2
ownpal = 1
sprpriority = 4

[State 0, fly]
type = VelSet
trigger1 = Time >= 20
x = 2.4
y = .5 * cos(Time * .12)

[State 0, rise out of the hatch]
type = VelSet
trigger1 = Time < 20
x = 0
y = -.6

[State 0, gone]
type = DestroySelf
trigger1 = Time > 420

""" + hitdef(9, -5, -6.5, 30, "Time >= 20")
    raise ValueError(k)

KIT_HEAD = """; {name} — stage character states (QuantumAI Arena, tools/brawlforge.py)
[Statedef 0]
type = S
physics = N
movetype = I
anim = 0
ctrl = 0
velset = 0, 0
sprpriority = 0

[State 0, idle]
type = Null
trigger1 = 0

; everything the stage character does runs here, in whatever state it is in
[Statedef -2]

[State 0, hide]
type = AssertSpecial
trigger1 = 1
flag = invisible
flag2 = noshadow
flag3 = nojugglecheck

[State 0, untouchable]
type = NotHitBy
trigger1 = 1
value = SCA
time = 2

[State 0, face right]
; the platforms' and hazards' directions are written for a stage character facing right
type = Turn
trigger1 = Facing < 0

[State 0, stay]
type = PosSet
trigger1 = 1
x = 0
y = 0

[State 0, free]
type = ScreenBound
trigger1 = 1
value = 0
movecamera = 0, 0

"""

def kit_cns(st):
    parts, states = [KIT_HEAD.format(name=st["name"])], []
    lifts = {}
    for i, p in enumerate(st["platforms"]):
        parts.append(platform_cns(i, p))
        m = p["motion"]
        if m and m[0] == "lift":
            lifts.setdefault(m[1], {})[m[2]] = i
    for g in lifts.values():
        parts.append(lift_cns(g[0], g[1]))
    for hz in st["hazards"]:
        kit, sd = hazard_cns(hz)
        parts.append(kit); states.append(sd)
    spawn, items = item_cns(st["items"])
    parts.append(spawn)
    parts.append(f"""[State 0, stage clock]
type = VarAdd
trigger1 = 1
v = 10
value = 1
""")
    return "\n".join(parts) + "\n" + "\n".join(states) + "\n" + items

# ── stage character sprites and animations ──
def _clsn(kind, box):
    b = [round(v * HD.S) for v in box]
    return f"{kind}Default: 1\n {kind}[0] = {b[0]},{b[1]},{b[2]},{b[3]}\n"

def kit_art(st):
    spr = [(0, 0, Image.new("RGBA", (1, 1), (0, 0, 0, 0)), 0, 0)]
    air = ["; stage character animations (tools/brawlforge.py)", "[Begin Action 0]", "0,0, 0,0, -1", ""]
    for i, p in enumerate(st["platforms"]):
        img, ax, ay = p["art"](p["hw"])
        g = 100 + 10 * i
        spr.append((g, 0, img, ax, ay))
        spr.append((g, 1, BS.ghost(img), ax, ay))
        air += [f"[Begin Action {g}]", f"{g},0, 0,0, -1", "",
                f"[Begin Action {g + 1}]"] + [f"{g},0, 0,0, 4\n0,0, 0,0, 4" if k % 2 == 0 else f"{g},0, 0,0, 6\n{g},1, 0,0, 3" for k in range(2)] + ["",
                f"[Begin Action {g + 2}]", f"{g},1, 0,0, -1", ""]
    for k in (1, 2, 3, 4):   # items on the ground
        img, ax, ay = item_image(k, KIT_SCALE)
        spr.append((200 + k, 0, img, ax, ay))
        air += [f"[Begin Action {200 + k}]", f"{200 + k},0, 0,0, -1", ""]
    s = KIT_SCALE; si = max(1, int(round(s)))
    for n in range(5):   # pick-up sparkle
        img = Image.new("RGBA", (int(40 * s), int(40 * s)), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        c, r = int(20 * s), (6 + n * 3) * s
        a = 255 - n * 45
        for j in range(8):
            ang = j * math.pi / 4
            d.line([(c + r * .4 * math.cos(ang), c + r * .4 * math.sin(ang)), (c + r * math.cos(ang), c + r * math.sin(ang))], fill=(255, 240, 160, a), width=si)
        spr.append((230, n, img, c, c))
    air += ["[Begin Action 230]"] + [f"230,{n}, 0,0, 3" for n in range(5)] + [""]
    for n in range(5):    # hazard flash
        img, ax, ay = BS.spr_flash(n); spr.append((380, n, img, ax, ay))
    air += ["[Begin Action 380]"] + [f"380,{n}, 0,0, 3" for n in range(5)] + [""]
    kinds = {h[0] for h in st["hazards"]}
    if "bumper" in kinds:
        for n in range(2):
            img, ax, ay = BS.spr_bumper(n); spr.append((300, n, img, ax, ay))
        air += ["[Begin Action 300]", _clsn("Clsn1", (-17, -17, 17, 17)) + "300,0, 0,0, 6", "300,1, 0,0, 6", ""]
    if "pod" in kinds:
        for n in range(2):
            img, ax, ay = BS.spr_pod(n); spr.append((310, n, img, ax, ay))
        air += ["[Begin Action 310]", "310,0, 0,0, 8", "310,1, 0,0, 8", ""]
    if "cyclone" in kinds:
        for n in range(4):
            img, ax, ay = BS.spr_cyclone(n); spr.append((320, n, img, ax, ay))
        air += ["[Begin Action 320]", _clsn("Clsn1", (-20, -118, 20, 0))] + [f"320,{n}, 0,0, 3" for n in range(4)] + [""]
    if "magma" in kinds:
        for n in range(4):
            img, ax, ay = BS.spr_magma(n); spr.append((330, n, img, ax, ay))
        box = _clsn("Clsn1", (-1500, -1, 1500, 220))
        air += ["[Begin Action 330]", box] + [f"330,{n}, 0,0, 8, , , 2,2" for n in range(2)] + ["",
                "[Begin Action 331]", box] + [f"330,{n}, 0,0, 5, , , 2,2" for n in (2, 3)] + [""]
    if "wind" in kinds:
        for n in range(4):
            img, ax, ay = BS.spr_gust(n); spr.append((340, n, img, ax, ay))
        air += ["[Begin Action 340]"] + [f"340,{n}, 0,0, 3" for n in range(4)] + [""]
    if "laser" in kinds:
        for n in range(2):
            img, ax, ay = BS.spr_laser("warn", n); spr.append((350, n, img, ax, ay))
            img, ax, ay = BS.spr_laser("beam", n); spr.append((351, n, img, ax, ay))
        air += ["[Begin Action 350]", "350,0, 0,0, 5", "350,1, 0,0, 5", "",
                "[Begin Action 351]", _clsn("Clsn1", (-16, -420, 16, 0)) + "351,0, 0,0, 3", "351,1, 0,0, 3", ""]
    if "drone" in kinds:
        for n in range(2):
            img, ax, ay = BS.spr_drone(n); spr.append((360, n, img, ax, ay))
        air += ["[Begin Action 360]", _clsn("Clsn1", (-18, -10, 18, 10)) + "360,0, 0,0, 4", "360,1, 0,0, 4", ""]
    return spr, "\n".join(air) + "\n"

# ── stage select: previews ──
PREV_W, PREV_H = 672, 378   # px (shown at .25 = 168x94.5 units, or smaller on the cards)

def preview(st, layers):
    """the stage as the camera first sees it, with its platforms and hazard"""
    zoom = .46     # about as far out as the camera goes: the whole stage
    vw, vh = 427 / zoom, 240 / zoom
    main = next(p for p in st["platforms"] if p["main"])
    row_floor = BS.R(main["y"])
    top = row_floor - vh * .66
    box = (BS.AX - vw / 2, top, BS.AX + vw / 2, top + vh)
    canvas = HD.new(BS.CW, BS.CH)
    for img, delta, extra in layers:
        canvas.alpha_composite(img)
    tint = None
    try:
        import hdbrawl
        if hdbrawl.has(st): tint = hdbrawl.tinter(st)
    except ImportError:
        pass
    def put(img, x, y, ax, ay):
        if tint: img = tint(img)
        canvas.alpha_composite(img, (int(HD.px(BS.C(x)) - ax), int(HD.px(BS.R(y)) - ay)))
    for p in st["platforms"]:
        img, ax, ay = p["art"](p["hw"])
        x, y = p["x"], p["y"]
        m = p["motion"]
        if m and m[0] == "orbit":
            _, r, per, ph, cx, cy = m[:6]
            rx = m[6] if len(m) > 6 else r
            x, y = cx + rx * math.cos(ph), cy + r * math.sin(ph)
        put(img, x, y, ax, ay)
    for hz in st["hazards"]:
        if hz[0] == "bumper":
            img, ax, ay = BS.spr_bumper(0); put(img, 0, hz[1], ax, ay)
        elif hz[0] == "pod":
            img, ax, ay = BS.spr_pod(0); put(img, -60, hz[1], ax, ay)
        elif hz[0] == "cyclone":
            img, ax, ay = BS.spr_cyclone(1); put(img, 80, hz[1], ax, ay)
        elif hz[0] == "magma":
            img, ax, ay = BS.spr_magma(0); img = img.resize((img.size[0] * 2, img.size[1] * 2)); put(img, 0, hz[1], ax * 2, ay * 2)
        elif hz[0] == "laser":
            img, ax, ay = BS.spr_laser("beam", 0); put(img, 70, -96, ax, ay)
        elif hz[0] == "drone":
            img, ax, ay = BS.spr_drone(0); put(img, 30, hz[2], ax, ay)
        elif hz[0] == "wind":
            img, ax, ay = BS.spr_gust(0); put(img, 0, -150, ax, ay)
    crop = canvas.crop(tuple(HD.px(v) for v in box)).resize((PREV_W, PREV_H), Image.LANCZOS)
    out = Image.new("RGBA", (PREV_W, PREV_H), (0, 0, 0, 255)); out.alpha_composite(crop)
    return out

def card_frames():
    """card outline (normal / selected) and the Random card; 4 px per unit"""
    w, h = 66 * 4, 39 * 4
    out = []
    for active in (0, 1):
        img = Image.new("RGBA", (w + 24, h + 24), (0, 0, 0, 0))
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        col = (90, 170, 255, 255) if active else (120, 124, 136, 255)
        d.rounded_rectangle([12, 12, w + 11, h + 11], radius=10, outline=col, width=8 if active else 5)
        if active:
            img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(9))); img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(4)))
        img.alpha_composite(lay)
        if active:
            ImageDraw.Draw(img).rounded_rectangle([16, 16, w + 7, h + 7], radius=8, outline=(230, 240, 255, 255), width=2)
        out.append(img)
    rnd = Image.new("RGBA", (PREV_W, PREV_H), (14, 14, 22, 255)); d = ImageDraw.Draw(rnd)
    for i in range(0, PREV_W, 24):
        d.line([(i, 0), (i - 200, PREV_H)], fill=(30, 30, 46, 255), width=10)
    fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "font", "Cinzel", "Cinzel-Black.ttf")
    from PIL import ImageFont
    f = ImageFont.truetype(fp, 200)
    d.text((PREV_W / 2 + 6, PREV_H / 2 + 10), "?", font=f, fill=(0, 0, 0, 200), anchor="mm")
    d.text((PREV_W / 2, PREV_H / 2), "?", font=f, fill=(220, 226, 240, 255), anchor="mm")
    return out, rnd

def lua_list(stages):
    rows = []
    for i, st in enumerate(stages):
        main = next(p for p in st["platforms"] if p["main"])
        edge = st.get("edge", main["hw"])
        def q(s): return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'
        rows.append(f"\t{{ id = {q(st['id'])}, name = {q(st['name'])}, def = {q('stages/' + st['folder'] + '/' + st['folder'] + '.def')}, "
                    f"preview = {i}, blurb = {q(st['blurb'])}, hazard = {q(st['hazard_text'])}, hashazard = {'true' if st['hazards'] or any((p['motion'] or ('',))[0] in ('vanish', 'lift') for p in st['platforms']) else 'false'},\n"
                    f"\t  rules = {{ pit = true, top = 520, side = 220, edge = {edge}, floor = {main['y']} }} }},")
    return ("-- QuantumAI Arena — the Brawl Room's stages. Generated by tools/brawlforge.py; edit tools/brawlstages.py instead.\n"
            "return {\n" + "\n".join(rows) + "\n}\n")

def build(out_root, data_dir=None, only=None):
    previews = []
    for st in BS.STAGES:
        d = os.path.join(out_root, st["folder"]); os.makedirs(d, exist_ok=True)
        kd = os.path.join(d, "kit"); os.makedirs(kd, exist_ok=True)
        for old in ("brawlkit",):     # Sky Ledger's earlier layout
            od = os.path.join(d, old)
            if os.path.isdir(od):
                import shutil; shutil.rmtree(od)
        if only and st["id"] not in only:
            continue
        layers, clear = st["bg"]()
        write_sffv2(os.path.join(d, st["folder"] + ".sff"), [(i, 0, img, HD.px(BS.AX), HD.px(BS.AY)) for i, (img, _, _) in enumerate(layers)])
        open(os.path.join(d, st["folder"] + ".def"), "w").write(stage_def(st, layers, clear))
        import music; music.apply(os.path.join(d, st["folder"] + ".def"), st["folder"])
        try:                       # an HD painting in art/brawl-hd/ replaces the drawn background
            import hdbrawl
            if hdbrawl.has(st):
                hdbrawl.apply(st, d)
                layers = hdbrawl.preview_layers(st)
            else:
                hdbrawl.light(st, d, [(i, 0, img, HD.px(BS.AX), HD.px(BS.AY)) for i, (img, _, _) in enumerate(layers)])
        except ImportError:
            pass
        spr, air = kit_art(st)
        try:                       # objects take the colours and tone of the HD painting
            import hdbrawl
            if hdbrawl.has(st):
                spr = hdbrawl.tint_sprites(st, spr)
        except ImportError:
            pass
        write_sffv2(os.path.join(kd, "kit.sff"), spr)
        open(os.path.join(kd, "kit.air"), "w").write(air)
        # every stage object (platforms, hazards, items, their effects) is drawn behind the
        # fighters: fighters go as low as sprpriority -10 (lying down, falling), so the kit
        # keeps its own order but below -10
        cns = re.sub(r"(sprpriority\s*=\s*)(-?\d+)", lambda m: m.group(1) + str(int(m.group(2)) - 20), kit_cns(st))
        open(os.path.join(kd, "kit.cns"), "w").write(KIT_CONST + "\n" + cns)
        open(os.path.join(kd, "kit.cmd"), "w").write("; the stage character has no commands\n[Statedef -1]\n")
        open(os.path.join(kd, "kit.def"), "w").write(KIT_DEF.format(name=st["name"]))
        if data_dir:
            previews.append((BS.STAGES.index(st), preview(st, layers)))
        print(st["id"], "->", d)
    if data_dir and not only:
        frames, rnd = card_frames()
        spr = [(1, i, img, 0, 0) for i, img in previews]
        spr += [(2, 0, frames[0], 12, 12), (2, 1, frames[1], 12, 12), (3, 0, rnd, 0, 0)]
        write_sffv2(os.path.join(data_dir, "brawlstages.sff"), spr)
        open(os.path.join(data_dir, "brawl_stages.lua"), "w").write(lua_list(BS.STAGES))
        print("stage select ->", data_dir)

if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--only=")]
    only = [x[7:] for x in sys.argv[1:] if x.startswith("--only=")]
    only = only[0].split(",") if only else None
    build(a[0] if a else "stages", a[1] if len(a) > 1 else None, only)
