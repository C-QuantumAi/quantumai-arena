#!/usr/bin/env python3
"""
QuantumAI Arena — hdbrawl
HD painted backdrops for the Brawl Room (art/brawl-hd/<stage id>.jpg).

The Brawl stages keep everything that plays: platforms, ledges, blast zones, hazards
and items come from each stage's kit/ (tools/brawlforge.py). This only replaces what
is drawn behind them: the painting, at its own resolution, plus animation made from
the painting itself (its own lights breathing and flickering, lightning, twinkling
stars) and drifting particles (embers, rain, dust, leaves, sparkles).

The Brawl camera zooms between 0.4 and 0.75. Every layer sets a small zoomdelta, so the
engine barely scales it with the zoom (stage.go: zoom = z + (1 - z)(1 - zoomdelta); the
default zoomdelta is 1, which would shrink it with the camera): the painting always fills
the screen and is never stretched much past its own size.

  python3 tools/hdbrawl.py              # every stage that has a painting, + the select previews
  python3 tools/hdbrawl.py citadel      # one stage (previews are only rebuilt for a full run)
"""
import os, sys, re
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import hdstageforge as H

ROOT = H.ROOT
UNITS_H = 280                 # the painting's height in units (the screen is 240: room for scrolling and the zoom)
DX, DY = 0.04, 0.02           # parallax: tiny
ZD = 0.04                     # zoomdelta: the engine's default (1) scales a BG fully with the camera zoom,
                              # so at the Brawl zoom (0.4-0.75) the painting shrank; 0.04 keeps it ~full size

def painting_path(sid):
    return os.path.join(ROOT, "art", "brawl-hd", sid + ".jpg")

def has(st):
    return os.path.exists(painting_path(st["id"]))

def hue(a, h0, h1, slo=0.35, vlo=0.5):
    h, s, v = H.hsv(a)
    if h0 <= h1:
        band = H.smooth(h, h0 - 8, h0) * (1 - H.smooth(h, h1, h1 + 8))
    else:   # wraps through red
        band = np.clip(H.smooth(h, h0 - 8, h0) + (1 - H.smooth(h, h1, h1 + 8)), 0, 1)
    return band * H.smooth(s, slo, slo + 0.3) * H.smooth(v, vlo, vlo + 0.3)

def stars_of(a, lo=0.72):
    from PIL import ImageFilter
    w = H.mask_white(a, lo, 0.4)
    big = np.asarray(Image.fromarray((w * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5))).astype(np.float32) / 255
    return np.clip(w - big * 1.6, 0, 1) * (big < 0.35)

P = H.particles
W0, H0 = 2576, 1438

# each spec: pulses (name, overlay, period ticks, min, max), flashes, twinkle, drift (name, texture, velocity, delta, alpha)
def sp_skyledger(img, a):      # nebula
    return dict(
        pulses=[("nebula", H.overlay(img, H.mask_bright(a, 0.5), blur=16, gain=1.0), 150, 10, 110)],
        twinkle=stars_of(a, 0.7), flashes=[],
        drift=[("dust", P(W0, H0, 90, (200, 190, 255), 21, 0.8, 2.0), (-0.12, 0.03), 0.06, 150)])

def sp_bastion(img, a):        # haunted castle
    torches = np.maximum(hue(a, 260, 320, 0.3, 0.55), np.maximum(hue(a, 90, 150, 0.4, 0.55), H.mask_fire(a, 0.6)))
    slime = hue(a, 80, 140, 0.5, 0.45) * H.region(a.shape[:2], (0.1, 0.7, 0.9, 1.0))
    return dict(
        pulses=[("torches", H.overlay(img, torches, blur=10, gain=1.3), 20, 30, 170),
                ("slime", H.overlay(img, slime, blur=12, gain=1.2), 70, 20, 150),
                ("windows", H.overlay(img, hue(a, 150, 200, 0.2, 0.5), blur=14), 120, 0, 90)],
        flashes=[],
        drift=[("wisps", P(W0, H0, 80, (170, 255, 150), 22, 1.0, 2.6), (0.04, -0.35), 0.06, 220),
               ("embers", P(W0, H0, 60, (220, 140, 255), 23, 0.9, 2.2), (-0.04, -0.3), 0.07, 200)])

def sp_canopy(img, a):         # jungle
    sun = H.mask_bright(a, 0.72) * H.region(a.shape[:2], (0.3, 0.0, 0.85, 0.75))
    return dict(
        pulses=[("sunrays", H.overlay(img, sun, blur=18, gain=1.0), 160, 10, 100),
                ("coins", H.overlay(img, hue(a, 38, 58, 0.5, 0.65), blur=6, gain=1.4), 40, 0, 160)],
        flashes=[],
        drift=[("pollen", P(W0, H0, 70, (255, 240, 170), 24, 0.9, 2.2), (0.08, 0.12), 0.06, 200),
               ("leaves", P(W0, H0, 26, (90, 150, 60), 25, 2.0, 3.6, streak=10), (0.22, 0.35), 0.08, 230)])

def sp_citadel(img, a):        # storm and tornado
    bolts = H.mask_white(a, 0.7, 0.3) * H.region(a.shape[:2], (0.3, 0.05, 0.75, 0.65))
    return dict(
        pulses=[("torches", H.overlay(img, H.mask_fire(a, 0.6), blur=8, gain=1.3), 18, 30, 170),
                ("tesla", H.overlay(img, hue(a, 190, 230, 0.3, 0.6), blur=10, gain=1.3), 12, 30, 200)],
        flashes=[("bolt", H.overlay(img, bolts, gain=1.5)), ("boltglow", H.overlay(img, bolts, blur=40, gain=2.0))],
        drift=[("rain", P(W0, H0, 260, (190, 205, 230), 26, 0.6, 1.2, streak=28), (-0.35, 1.6), 0.08, 150),
               ("debris", P(W0, H0, 30, (40, 40, 46), 27, 1.5, 3.0), (0.9, -0.1), 0.09, 255)])

def sp_magmacore(img, a):      # lava cave
    lava = H.mask_fire(a, 0.55)
    return dict(
        pulses=[("lava", H.overlay(img, lava, blur=12, gain=1.2), 70, 30, 190),
                ("crystals", H.overlay(img, H.mask_fire(a, 0.75), gain=1.0), 30, 0, 110)],
        flashes=[],
        drift=[("embers", P(W0, H0, 200, (255, 150, 50), 28, 1.0, 3.0), (0.06, -0.6), 0.07, 255),
               ("ash", P(W0, H0, 60, (70, 50, 45), 29, 1.0, 2.2), (0.15, 0.2), 0.08, 200)])

def sp_paperisle(img, a):      # trees and clouds
    return dict(
        pulses=[("sun", H.overlay(img, H.mask_bright(a, 0.8) * H.region(a.shape[:2], (0.55, 0.0, 1.0, 0.6)), blur=20), 180, 10, 90),
                ("pickups", H.overlay(img, np.maximum(hue(a, 40, 60, 0.5, 0.7), hue(a, 215, 245, 0.5, 0.6)) * H.region(a.shape[:2], (0.45, 0.3, 1.0, 0.5)), blur=5, gain=1.4), 36, 0, 170)],
        flashes=[],
        drift=[("fluff", P(W0, H0, 50, (255, 250, 235), 30, 1.2, 2.6), (0.18, -0.08), 0.06, 220),
               ("fireflies", P(W0, H0, 30, (220, 255, 150), 31, 1.2, 2.4), (-0.05, -0.12), 0.07, 220)])

def sp_starhull(img, a):       # space station
    thrust = hue(a, 195, 235, 0.3, 0.55)
    return dict(
        pulses=[("thrusters", H.overlay(img, thrust, blur=14, gain=1.3), 16, 50, 200),
                ("lights", H.overlay(img, H.mask_white(a, 0.85, 0.4), blur=3, gain=1.3), 50, 0, 150)],
        flashes=[("sparks", H.overlay(img, H.mask_fire(a, 0.6) * H.region(a.shape[:2], (0.65, 0.15, 0.85, 0.5)), blur=4, gain=1.8))],
        twinkle=stars_of(a, 0.6),
        drift=[("stars", P(W0, H0, 90, (210, 225, 255), 32, 0.6, 1.4), (-0.6, 0), 0.05, 180)])

def sp_neonexchange(img, a):   # city rooftops
    neon = np.maximum(hue(a, 270, 340, 0.4, 0.55), hue(a, 175, 230, 0.4, 0.6))
    return dict(
        pulses=[("neon", H.overlay(img, neon, blur=10, gain=1.3), 34, 30, 170),
                ("signs", H.overlay(img, neon, gain=1.0), 9, 0, 70),
                ("windows", H.overlay(img, hue(a, 25, 50, 0.3, 0.6), blur=4), 90, 0, 110)],
        flashes=[],
        drift=[("steam", H.smoke(W0, H0, 33, col=(170, 160, 200), amax=40), (-0.12, -0.05), 0.06, 255),
               ("drizzle", P(W0, H0, 120, (180, 170, 230), 34, 0.5, 1.0, streak=18), (-0.1, 1.1), 0.07, 110)])

def sp_crystalrift(img, a):    # crystal cave
    return dict(
        pulses=[("crystals", H.overlay(img, hue(a, 260, 300, 0.35, 0.55), blur=12, gain=1.2), 90, 20, 170),
                ("shafts", H.overlay(img, H.mask_white(a, 0.6, 0.3) * H.region(a.shape[:2], (0.25, 0.0, 0.8, 0.45)), blur=20), 140, 0, 100)],
        twinkle=stars_of(a, 0.65), flashes=[],
        drift=[("sparkles", P(W0, H0, 120, (220, 170, 255), 35, 0.8, 2.0), (0.03, -0.18), 0.06, 230),
               ("mist", H.smoke(W0, H0, 36, col=(120, 80, 160), amax=45), (0.1, 0), 0.06, 255)])

def sp_voidterminal(img, a):   # inside the black hole
    return dict(
        pulses=[("swirl", H.overlay(img, H.mask_bright(a, 0.45), blur=16, gain=1.1), 100, 20, 160),
                ("streaks", H.overlay(img, H.mask_bright(a, 0.65), gain=1.0), 44, 0, 110)],
        twinkle=stars_of(a, 0.6), flashes=[],
        drift=[("motes", P(W0, H0, 110, (200, 190, 255), 37, 0.6, 1.6, streak=8), (0.25, 0.25), 0.06, 170)])

SPECS = dict(skyledger=sp_skyledger, bastion=sp_bastion, canopy=sp_canopy, citadel=sp_citadel,
             magmacore=sp_magmacore, paperisle=sp_paperisle, starhull=sp_starhull,
             neonexchange=sp_neonexchange, crystalrift=sp_crystalrift, voidterminal=sp_voidterminal)

def sheet(name, sh, W, Hh, SC, vw=80, vh=44):
    """a transparent sheet (sprite 901,0) over the whole picture, filled in by its shader"""
    return f"[BG {name}]\ntype = normal\nspriteno = 901, 0\nstart = 0, 122\ndelta = {DX}, {DY}\nzoomdelta = {ZD}, {ZD}\nscalestart = {round(SC * W / vw, 6)}, {round(SC * Hh / vh, 6)}\nmask = 1\nlayerno = 0\n" + H.shade(*sh)

def light(st, folder_dir, sprites):
    """beams, haze and particles for a Brawl stage that is drawn in layers instead of painted (Block Run)"""
    import livingstages
    sid, fold = st["id"], st["folder"]; img = Image.new("RGB", (W0, H0)); liv = livingstages.make(livingstages.DRAWN, sid, img, H.arr(img)); SC = UNITS_H / H0
    sprites = list(sprites) + [(g, n, Image.fromarray(px, "RGBA"), 0, 0) for g, n, px in liv["data"]] + [(901, 0, Image.new("RGBA", (80, 44), (0, 0, 0, 0)), 40, 22)]
    H.write_sffv2(os.path.join(folder_dir, fold + ".sff"), sprites); dpath = os.path.join(folder_dir, fold + ".def"); txt = open(dpath).read()
    txt = txt.replace("[BG layer 2]", sheet("beams", liv["living"], W0, H0, SC) + "\n[BG layer 2]", 1)
    open(dpath, "w").write(txt.rstrip("\n") + "\n\n" + "\n".join(sheet(n, sh, W0, H0, SC) for n, sh, _ in liv["veils"]))
    print(f"{sid}: light and particles over {len(sprites)} sprites")

def apply(st, folder_dir):
    """replace the stage's background (its .sff and the [BG] part of its .def); the kit is untouched"""
    sid, fold = st["id"], st["folder"]
    img = Image.open(painting_path(sid)).convert("RGB")
    W, Hh = img.size
    a = H.arr(img)
    sp = SPECS[sid](img, a)
    import livingstages
    living = livingstages.make(livingstages.BRAWL, sid, img, a)      # moving sky, water and fire, beams, mist, particles, lens streaks
    lit = dict(pulses=sp["pulses"], flashes=[]); H.more_light(lit, living, img, a)
    sp["flashes"] = list(sp.get("flashes", [])) + [(n, ov) for n, ov, _ in lit["flashes"]]
    K = Hh / UNITS_H
    SC = round(1 / K, 6)
    ax, ay = W // 2, Hh // 2
    sprites, bgs, actions = [], [], []
    def bg(name, body, scale=1):
        s = round(SC * scale, 6)
        bgs.append(f"[BG {name}]\n{body}start = 0, 122\ndelta = {DX}, {DY}\nzoomdelta = {ZD}, {ZD}\nscalestart = {s}, {s}\nmask = 1\nlayerno = 0\n")
    sprites.append((0, 0, living.get("base", img).convert("RGBA"), ax, ay))
    for grp, num, px in living.get("data", ()): sprites.append((grp, num, Image.fromarray(px, "RGBA"), 0, 0))
    bg("painting", "type = normal\nspriteno = 0, 0\n" + (H.shade(*living["living"]) if living else ""))
    no = 100
    def add_overlay(name, ov, lines):
        nonlocal no
        c, x0, y0 = H.crop(ov)
        if ov.info.get("half"):
            c = c.resize((max(1, c.width // 2), max(1, c.height // 2)), Image.LANCZOS)
            sprites.append((no, 0, c, (ax - x0) // 2, (ay - y0) // 2))
            bg(name, f"type = anim\nactionno = {no}\n", scale=2)
        else:
            sprites.append((no, 0, c, ax - x0, ay - y0))
            bg(name, f"type = anim\nactionno = {no}\n")
        actions.append(f"[Begin Action {no}]\n" + "\n".join(lines(no)) + "\n")
        no += 1
    for name, ov, period, amin, amax in sp["pulses"]:
        add_overlay(name, ov, lambda n, p=period, lo=amin, hi=amax: H.pulse_action(n, p, lo, hi))
    for k, (name, ov) in enumerate(sp.get("flashes", [])):
        add_overlay(name, ov, lambda n, s=sum(map(ord, sid)): H.flash_action(n, s))
    if sp.get("twinkle") is not None:
        m = sp["twinkle"]
        groups = np.random.default_rng(5).integers(0, 3, size=m.shape)
        for k in range(3):
            c, x0, y0 = H.crop(H.overlay(img, m * (groups == k), blur=2, gain=2.0))
            sprites.append((no, k, c, ax - x0, ay - y0))
        bg("twinkle", f"type = anim\nactionno = {no}\n")
        actions.append(f"[Begin Action {no}]\n" + "\n".join(f"{no},{k}, 0,0, 9, , AS{v}D256" for k in range(3) for v in (0, 120, 255, 120)) + "\n")
        no += 1
    # mist, particles and splashes: an empty sheet over the whole painting, filled in by its shader
    if living.get("veils"):
        vw, vh = 80, 44; sprites.append((901, 0, Image.new("RGBA", (vw, vh), (0, 0, 0, 0)), vw // 2, vh // 2))
        for name, sh, delta in living["veils"]: bgs.append(sheet(name, sh, W, Hh, SC, vw, vh))
    g = 1
    for name, tex, vel, d, alpha in sp["drift"]:
        sprites.append((g, 0, tex, tex.width // 2, tex.height // 2))
        add = "trans = add\n" + (f"alpha = {alpha},256\n" if alpha < 255 else "") if "steam" not in name and "mist" not in name else ""
        bgs.append(f"[BG {name}]\ntype = normal\nspriteno = {g}, 0\nstart = 0, 122\ndelta = {d}, {d}\nzoomdelta = {ZD}, {ZD}\nscalestart = {SC}, {SC}\nmask = 1\nlayerno = 0\ntile = 1,1\nvelocity = {vel[0]}, {vel[1]}\n{add}" + (H.shade("rest", (), None, None) if name in living.get("rest", ()) else ""))
        g += 1
    H.write_sffv2(os.path.join(folder_dir, fold + ".sff"), sprites)
    dpath = os.path.join(folder_dir, fold + ".def")
    txt = open(dpath).read()
    head = txt[:txt.index("\n[BG ") + 1] if "\n[BG " in txt else txt
    edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]).mean(0).astype(int)
    head = re.sub(r"bgclearcolor = .*", f"bgclearcolor = {edge[0]}, {edge[1]}, {edge[2]}", head)
    head = head.replace("(tools/brawlforge.py, tools/brawlstages.py)", "(tools/brawlforge.py, tools/brawlstages.py; HD backdrop tools/hdbrawl.py from art/brawl-hd/" + sid + ".jpg)")
    open(dpath, "w").write(head + "\n" + "\n".join(bgs) + "\n" + "\n".join(actions))
    kb = os.path.getsize(os.path.join(folder_dir, fold + ".sff")) // 1024
    print(f"{sid}: HD backdrop, {len(sprites)} sprites, {kb} KB")

_LUT = {}
def _lut(sid):
    """the painting's own colour for every brightness: average colour of its pixels at that
    brightness (a gradient map), so objects recoloured with it sit in the picture's palette"""
    if sid in _LUT: return _LUT[sid]
    a = np.asarray(Image.open(painting_path(sid)).convert("RGB").resize((640, 358))).reshape(-1, 3).astype(np.float32)
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
    order = np.argsort(lum)
    a, lum = a[order], lum[order]
    lut = np.zeros((256, 3), np.float32)
    # spread the picture's brightness range over 0..255 (objects keep their own light and shade)
    q = np.linspace(0, len(a) - 1, 33).astype(int)
    ctr = np.array([a[q[i]:q[i + 1] + 1].mean(0) for i in range(32)])
    for v in range(256):
        f = v / 255 * 31
        i = min(30, int(f)); w = f - i
        lut[v] = ctr[i] * (1 - w) + ctr[i + 1] * w
    _LUT[sid] = lut
    return lut

TINT = 0.68        # how far objects move to the painting's colours (the rest keeps their own detail)

def tinter(st):
    lut = _lut(st["id"])
    def f(img):
        im = img.convert("RGBA")
        x = np.asarray(im).astype(np.float32)
        rgb = x[..., :3]
        lum = np.clip(rgb @ np.array([0.299, 0.587, 0.114], np.float32), 0, 255).astype(np.int32)
        mapped = lut[lum]
        # keep the object's own shading: scale the mapped colour by its relative brightness
        out = rgb * (1 - TINT) + mapped * TINT
        x[..., :3] = np.clip(out, 0, 255)
        return Image.fromarray(x.astype(np.uint8), "RGBA")
    return f

def tint_sprites(st, spr):
    """kit sprites (platforms, hazards, items, effects) recoloured to the painting"""
    f = tinter(st)
    return [(g, n, f(img), ax, ay) for g, n, img, ax, ay in spr]

def preview_layers(st):
    """for brawlforge.preview: the painting filling the preview's view (the camera never shows past it)"""
    import brawlforge as BF
    BS, HD = BF.BS, BF.HD
    zoom = .46
    vw, vh = 427 / zoom, 240 / zoom
    main = next(p for p in st["platforms"] if p["main"])
    top = BS.R(main["y"]) - vh * .66
    box = (BS.AX - vw / 2, top, BS.AX + vw / 2, top + vh)
    canvas = HD.new(BS.CW, BS.CH)
    x0, y0, x1, y1 = (int(HD.px(v)) for v in box)
    pic = Image.open(painting_path(st["id"])).convert("RGBA").resize((x1 - x0, y1 - y0), Image.LANCZOS)
    canvas.alpha_composite(pic, (x0, y0))
    return [(canvas, (0, 0), "")]

def rebuild_select():
    """brawlstages.sff previews + brawl_stages.lua for every Brawl stage"""
    import brawlforge as BF
    BS = BF.BS
    prev = []
    for i, st in enumerate(BS.STAGES):
        layers = preview_layers(st) if has(st) else [(img, d, e) for img, d, e in st["bg"]()[0]]
        prev.append((1, i, BF.preview(st, layers), 0, 0))
    frames, rnd = BF.card_frames()
    prev += [(2, 0, frames[0], 12, 12), (2, 1, frames[1], 12, 12), (3, 0, rnd, 0, 0)]
    data = os.path.join(ROOT, "data", "arena")
    H.write_sffv2(os.path.join(data, "brawlstages.sff"), prev)
    open(os.path.join(data, "brawl_stages.lua"), "w").write(BF.lua_list(BS.STAGES))
    print("brawl stage select previews ->", data)

if __name__ == "__main__":
    import brawlforge as BF
    only = set(sys.argv[1:])
    for st in BF.BS.STAGES:
        if has(st) and (not only or st["id"] in only):
            apply(st, os.path.join(ROOT, "stages", st["folder"]))
    if not only:
        rebuild_select()
