#!/usr/bin/env python3
"""
QuantumAI Arena — neonforge
The interface kit: metal and neon frames, hexagon buttons with icons, player cards, name plates, title lettering,
button hints. Everything is drawn here, four times too large, and stored at 1080p size (4.5 pixels per unit).
  python3 tools/neonforge.py            -> data/arena/neon.sff + neon_kit.lua (drawn by data/arena/neon.lua)
  python3 tools/neonforge.py --preview <dir> [names]
Icons: Material Design Icons (pictogrammers.com, Apache 2.0), kept in art/ui/icons. Lettering: Cinzel and Roboto (OFL).
Used by uiforge / motifforge for the logo, the title menu's hexagons and the fighter select's plates and cells.
"""
import os, sys, math, json, subprocess, io, random
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, ".."); FONT = os.path.join(ROOT, "font"); ICONS = os.path.join(ROOT, "art", "ui", "icons")
P = 4.5; Q = 4; Z = P * Q      # pixels per unit: stored, and while drawing
c3 = lambda s: np.float32([int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)])
CYAN, ICE, DEEP, STEEL, GOLD, AMBER, WHITE, INK = c3("58d6ee"), c3("c8f6ff"), c3("0a1a26"), c3("8fa6b4"), c3("ffcf78"), c3("ff9a3c"), c3("f2f8fc"), c3("05080e")
PLAYER = [c3("4cc4f4"), c3("ff9146"), c3("46dc82"), c3("b36cf6")]      # P1 to P4, as in the fights

# ── drawing ──
def px(v): return int(round(v * Z))
def canvas(w, h): return np.zeros((px(h), px(w), 4), np.float32)      # premultiplied, 0..1
def shape(cv, fn):
    """mask drawn with PIL; the callback gets a pen that takes units"""
    im = Image.new("L", (cv.shape[1], cv.shape[0])); fn(Pen(ImageDraw.Draw(im))); return np.asarray(im).astype(np.float32) / 255
class Pen:
    def __init__(self, d): self.d = d
    def poly(self, pts, v=255): self.d.polygon([(x * Z, y * Z) for x, y in pts], fill=v)
    def line(self, pts, w, v=255, closed=False):
        p = [(x * Z, y * Z) for x, y in pts]; p = p + p[:2] if closed else p; self.d.line(p, fill=v, width=max(1, int(round(w * Z))), joint="curve")
    def rect(self, x, y, w, h, v=255): self.d.rectangle([x * Z, y * Z, (x + w) * Z - 1, (y + h) * Z - 1], fill=v)
    def dot(self, x, y, r, v=255): self.d.ellipse([(x - r) * Z, (y - r) * Z, (x + r) * Z, (y + r) * Z], fill=v)
    def ring(self, x, y, r, w, v=255): self.d.ellipse([(x - r) * Z, (y - r) * Z, (x + r) * Z, (y + r) * Z], outline=v, width=int(round(w * Z)))
    def arc(self, x, y, r, a, b, w, v=255): self.d.arc([(x - r) * Z, (y - r) * Z, (x + r) * Z, (y + r) * Z], a, b, fill=v, width=int(round(w * Z)))
    def text(self, x, y, s, f, v=255, anchor="mm"): self.d.text((x * Z, y * Z), s, font=f, fill=v, anchor=anchor)
def blur(m, r): return cv2.GaussianBlur(m, (0, 0), max(.3, r * Z))
def over(cv, col, a):
    a = np.clip(a, 0, 1)[..., None]; cv[..., :3] = cv[..., :3] * (1 - a) + np.asarray(col, np.float32) * a; cv[..., 3:] = cv[..., 3:] * (1 - a) + a
def under(cv, col, a):
    a = np.clip(a, 0, 1)[..., None]; r = 1 - cv[..., 3:]; cv[..., :3] += np.asarray(col, np.float32) * a * r; cv[..., 3:] += a * r
def lit(cv, col, m, r=.9, k=1.0, core=None, kc=1.0):
    """a neon line: glow in the colour, then the line itself, lighter"""
    over(cv, col, blur(m, r) * .8 * k); over(cv, col, blur(m, r * .35) * .9 * k); over(cv, core if core is not None else col * .45 + ICE * .55, m * kc)
def ys(cv): return (np.arange(cv.shape[0], dtype=np.float32)[:, None] + .5) / Z
def xs(cv): return (np.arange(cv.shape[1], dtype=np.float32)[None] + .5) / Z
def done(cv):
    h, w = cv.shape[0] // Q * Q, cv.shape[1] // Q * Q; o = cv2.resize(cv[:h, :w], (w // Q, h // Q), interpolation=cv2.INTER_AREA); a = o[..., 3:]
    return Image.fromarray(np.dstack([np.where(a > .002, o[..., :3] / np.maximum(a, .002), 0), a]).clip(0, 1).__mul__(255).round().astype(np.uint8), "RGBA")
def noise(shape_, r, seed, amp=1.):
    n = np.random.default_rng(seed).normal(0, 1, (shape_[0] // 8 + 2, shape_[1] // 8 + 2)).astype(np.float32); n = cv2.GaussianBlur(n, (0, 0), max(.4, r * Z / 8)); n = (n - n.mean()) / max(1e-6, n.std()); return cv2.resize(n, (shape_[1], shape_[0]), interpolation=cv2.INTER_CUBIC) * amp
_f = {}
def font(kind, size):
    k = (kind, round(size, 2))
    if k not in _f: _f[k] = ImageFont.truetype(os.path.join(FONT, dict(title="Cinzel/Cinzel-Black.ttf", serif="Cinzel/Cinzel-Bold.ttf", bold="Roboto/Roboto-CondBold.ttf", text="Roboto/Roboto-CondMedium.ttf")[kind]), int(round(size * Z)))
    return _f[k]
def textw(s, f): return f.getlength(s) / Z
def icon(name, size):
    """an icon as a mask, `size` units square"""
    n = px(size); r = subprocess.run(["rsvg-convert", "-w", str(n), "-h", str(n), os.path.join(ICONS, name + ".svg")], capture_output=True, check=True).stdout
    return np.asarray(Image.open(io.BytesIO(r)).convert("RGBA")).astype(np.float32)[..., 3] / 255
def put(cv, m, x, y):
    """a small mask placed on an empty one of the canvas' size, its top left corner at x, y"""
    o = np.zeros(cv.shape[:2], np.float32); X, Y = px(x), px(y); h, w = m.shape; x0, y0 = max(0, X), max(0, Y); x1, y1 = min(o.shape[1], X + w), min(o.shape[0], Y + h)
    if x1 > x0 and y1 > y0: o[y0:y1, x0:x1] = m[y0 - Y:y1 - Y, x0 - X:x1 - X]
    return o
def metal(cv, m, bevel=.55, tone="steel", edge=.22, shadow=.8, grit=.02, seed=5):
    """polished metal in the shape of a mask: a bevel lit from the top left, a horizon across the middle, a dark rim and a shadow"""
    T = dict(steel=[(0, "f4f9fd"), (.30, "b9c6d2"), (.50, "76848f"), (.56, "9aa9b5"), (.80, "d3dde6"), (1, "7d8b98")], silver=[(0, "ffffff"), (.35, "dfe8f0"), (.52, "9fb0bf"), (.60, "c4d0dc"), (1, "f2f7fb")], graphite=[(0, "dbe3ea"), (.22, "aab4be"), (.48, "66717c"), (.54, "828d98"), (.80, "b4bec8"), (1, "65707b")], gold=[(0, "fff4d0"), (.32, "ffd585"), (.52, "b77a2c"), (.6, "e0a548"), (1, "ffe2a0")], dark=[(0, "7f8c98"), (.4, "4a545e"), (.55, "262d35"), (1, "4d5963")])[tone]
    b = m > .5; rows = np.where(b.any(1))[0]
    if not len(rows): return
    y = np.clip((np.arange(m.shape[0]) - rows[0]) / max(1, rows[-1] - rows[0]), 0, 1); ramp = np.stack([np.interp(y, [t for t, _ in T], [c3(c)[i] for _, c in T]) for i in range(3)], -1)[:, None]
    d = cv2.distanceTransform(b.astype(np.uint8), cv2.DIST_L2, 5) / Z; h = np.minimum(d, bevel) / bevel; h = cv2.GaussianBlur((1 - (1 - h) ** 2).astype(np.float32), (0, 0), .9); gx, gy = np.gradient(h, axis=1) * Z * bevel, np.gradient(h, axis=0) * Z * bevel
    l = np.clip(-gx * .55 - gy * .80, -1, 1); col = ramp + np.clip(l, 0, 1)[..., None] * .55 + np.clip(l, -1, 0)[..., None] * .50 + noise(m.shape, .35, seed, grit)[..., None]
    if shadow: over(cv, INK, blur(np.roll(np.roll(m, px(.45), 0), px(.35), 1), .55) * shadow)
    if edge: k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * px(edge) + 1,) * 2); over(cv, c3("0b1016"), cv2.GaussianBlur(cv2.dilate(m, k), (0, 0), .8) * .95)
    over(cv, np.clip(col, 0, 1), m)

# ── hexagon buttons of the title menu ──
HEX_W, HEX_H, PAD = 48, 42, 9
MENU = [("", "", ""), ("arcade", "ARCADE\nMODE", "arcade"), ("menuversus", "VERSUS", "sword-cross"), ("versus", "ONE VS\nONE", "boxing-glove"), ("teamversus", "TEAM\nVERSUS", "account-group"), ("survival", "SURVIVAL", "heart-pulse"), ("training", "TRAINING\nMODE", "crosshairs"), ("watch", "WATCH\nMODE", "eye"),
        ("addfighters", "ADD\nFIGHTERS", "account-plus"), ("menusettings", "SETTINGS", "cogs"), ("controls", "CONTROLS", "controller-classic"), ("options", "OPTIONS", "tune-variant"), ("exit", "QUIT\nGAME", "power"), ("back", "BACK", "undo-variant"), ("storymode", "STORY\nTOWER", "chess-rook"), ("tower", "THE\nSTORY", "book-open-variant"), ("vault", "THE\nVAULT", "safe"),
        ("extras", "EXTRAS", "trophy"), ("brawl", "BRAWL\nROOM", "sword"), ("menunetwork", "ONLINE", "web"), ("serverhost", "HOST A\nMATCH", "server-network"), ("serverjoin", "JOIN A\nMATCH", "lan-connect"), ("bossrush", "BOSS\nRUSH", "skull"), ("timeattack", "TIME\nATTACK", "timer-outline"), ("netplayversus", "ONLINE\nVERSUS", "sword-cross"), ("netplayteamcoop", "ONLINE\nARCADE", "account-multiple"), ("netplaysurvivalcoop", "ONLINE\nSURVIVAL", "heart-pulse")]
def hexa(cx, cy, r, sq): return [(cx + r * math.cos(math.radians(a)), cy + r * sq * math.sin(math.radians(a))) for a in range(0, 360, 60)]
def hexbutton(label, ic, active=False, seed=0):
    k = 1.14 if active else 1.; w, h = HEX_W * k + 2 * PAD, HEX_H * k + 2 * PAD; cv = canvas(w, h); cx, cy = w / 2, h / 2; r = HEX_W * k / 2; sq = (HEX_H / 2) / (HEX_W / 2 * math.sin(math.radians(60))); rnd = random.Random(seed * 31 + 7); H = lambda f: hexa(cx, cy, r * f, sq)
    full = shape(cv, lambda d: d.poly(H(1))); over(cv, INK, blur(np.roll(full, px(1.2), 0), 1.6) * .75)
    if active:      # the broken neon outline round the chosen one
        pts = []
        for a, b in zip(H(1.055), H(1.055)[1:] + H(1.055)[:1]):
            for t in np.linspace(0, 1, 9)[:-1]: o = .55 * (1 if rnd.random() < .5 else -.25); x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t; q = math.hypot(x - cx, y - cy); pts.append((x + (x - cx) / q * o, y + (y - cy) / q * o))
        m = shape(cv, lambda d: d.line(pts, .55, closed=True)); over(cv, CYAN, blur(shape(cv, lambda d: d.line(H(1.02), 2.2, closed=True)), 3.0) * .95); over(cv, CYAN, blur(m, 1.2)); lit(cv, CYAN, m, .8)
    rim = np.clip(full - shape(cv, lambda d: d.poly(H(.885))), 0, 1); metal(cv, rim, .8, "gold" if active else "dark", .18, 0, .03, seed)
    cuts = shape(cv, lambda d: [d.line([(cx + (x - cx) * .885, cy + (y - cy) * .885), (x, y)], .22) for p, q in zip(H(1), H(1)[1:] + H(1)[:1]) for t in (.16, .84) for x, y in [(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)]]); over(cv, INK, cuts * rim * .75)
    face = shape(cv, lambda d: d.poly(H(.885))); yy = (ys(cv) - cy) / (HEX_H * k / 2); base = (c3("1d2a35") if not active else c3("12303c")) * (1 - .42 * np.clip(yy * .5 + .5, 0, 1))[..., None] + noise(face.shape, .5, seed + 40, .010)[..., None]; over(cv, np.broadcast_to(base, cv.shape[:2] + (3,)), face)
    over(cv, CYAN, face * (np.sin(ys(cv) * 2 * np.pi / .9) > .55) * (.05 if not active else .07)); over(cv, CYAN if active else c3("2f6f86"), face * np.clip(1 - np.hypot((xs(cv) - cx) / (r * .95), (ys(cv) - cy) / (r * .8)), 0, 1) * (.38 if active else .22))
    inner = np.clip(shape(cv, lambda d: d.poly(H(.858))) - shape(cv, lambda d: d.poly(H(.835))), 0, 1); over(cv, CYAN, blur(inner, .5) * (.9 if active else .45)); over(cv, ICE if active else c3("6fb9cc"), inner * (1. if active else .75))
    E = H(.84); tr = []; cr = []      # circuit lines that come in from the edge and end in a dot, and a crack or two
    for i in range(5 if active else 4):
        a = rnd.choice([0, 1, 2, 3, 4, 5]); t = rnd.uniform(.15, .85); p, q = E[a], E[(a + 1) % 6]; x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t; g = math.atan2(cy - y, cx - x); g = round(g / (math.pi / 4)) * math.pi / 4; l1, l2 = rnd.uniform(1.6, 3.4), rnd.uniform(2.2, 4.6); x1, y1 = x + math.cos(g) * l1, y + math.sin(g) * l1; g2 = g + rnd.choice((-1, 1)) * math.pi / 4; tr.append([(x, y), (x1, y1), (x1 + math.cos(g2) * l2, y1 + math.sin(g2) * l2)])
    for i in range(2): a = rnd.randrange(6); p, q = E[a], E[(a + 1) % 6]; t = rnd.uniform(.2, .8); x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t; g = math.atan2(cy - y, cx - x) + rnd.uniform(-.7, .7); L = [(x, y)]; [L.append((L[-1][0] + math.cos(g + rnd.uniform(-.8, .8)) * 1.5, L[-1][1] + math.sin(g + rnd.uniform(-.8, .8)) * 1.5)) for _ in range(5)]; cr.append(L)
    over(cv, INK, shape(cv, lambda d: [d.line(l, .34) for l in cr]) * face * .8); m = shape(cv, lambda d: [(d.line(l, .26), d.ring(l[-1][0], l[-1][1], .62, .22)) for l in tr]) * face; g_ = CYAN if active else c3("34d3a4"); over(cv, g_, blur(m, .6) * .8); over(cv, g_ * .7 + ICE * .3, m * .95)
    lines = label.split("\n") if label else []; S = 6.1 * k; f = font("bold", S); top = cy + (.2 if len(lines) > 1 else 1.8) * k; col = GOLD if active else c3("eef6fa"); ih = 12.2 * k
    if ic: m = put(cv, icon(ic, ih), cx - ih / 2, (top - ih - .1 * k) if len(lines) > 1 else top - ih); glow_ = AMBER if active else CYAN; over(cv, glow_, blur(m, 1.) * .55); yy = np.clip((ys(cv) - (top - ih)) / ih, 0, 1)[..., None]; over(cv, np.broadcast_to((c3("fff0c4") * (1 - yy) + c3("ffb64e") * yy) if active else (c3("e6f8fd") * (1 - yy) + c3("7fbfd2") * yy), cv.shape[:2] + (3,)), m)
    m = shape(cv, lambda d: [d.text(cx, top + (i + .5) * S * .98 + .4 * k, l, f) for i, l in enumerate(lines)]); over(cv, INK, blur(np.roll(m, px(.3), 0), .35) * .9); (over(cv, AMBER, blur(m, .9) * .6) if active else None); over(cv, col, m)
    return done(cv)

def logo():
    w, h = 222, 62; cv = canvas(w, h); f = font("title", 30 * 207 / textw("QUANTUMAI", font("title", 30))); m = shape(cv, lambda d: d.text(6, 1, "QUANTUMAI", f, anchor="la")); over(cv, c3("0f7fa4"), blur(m, 2.2) * .55); metal(cv, m, .95, "graphite", .5, .95, .022, 9)
    rnd = random.Random(12); b = m > .5; cr = []
    for _ in range(26):      # cyan light in hairline circuits
        x, y = rnd.uniform(8, 212), rnd.uniform(8, 27); g = rnd.choice([0, 45, 90, 135, 180, 225, 270, 315]) * math.pi / 180; L = [(x, y)]
        for _ in range(3): g += rnd.choice((-1, 0, 1)) * math.pi / 4; L.append((L[-1][0] + math.cos(g) * rnd.uniform(1, 3), L[-1][1] + math.sin(g) * rnd.uniform(1, 3)))
        cr.append(L)
    c = shape(cv, lambda d: [d.line(l, .17) for l in cr]) * (cv2.erode(m, np.ones((px(.5),) * 2)) > .5); over(cv, CYAN, blur(c, .5) * m * .9); over(cv, ICE, c)
    for x, y, L in ((8.6, 19.5, 11), (207, 19, 12)): d_ = np.abs(ys(cv) - y); s = np.exp(-(d_ / .22) ** 2) * np.clip(1 - np.abs(xs(cv) - x) / L, 0, 1) ** 2; over(cv, CYAN, blur(s, .8) * .9); over(cv, WHITE, s); over(cv, CYAN, np.exp(-(np.hypot(xs(cv) - x, ys(cv) - y) / 2.6) ** 2) * .8); over(cv, WHITE, np.exp(-(np.hypot(xs(cv) - x, ys(cv) - y) / .8) ** 2))
    f = font("title", 18.5); x = 8.5; L = []
    for ch in "ARENA": L.append((ch, x)); x += textw(ch, f) + 4.6
    m = shape(cv, lambda d: [d.text(a, 34.2, ch, f, anchor="la") for ch, a in L]); over(cv, c3("0f7fa4"), blur(m, 1.6) * .6); metal(cv, m, .55, "silver", .35, .9, .03, 3)
    e = x - 3; m = shape(cv, lambda d: (d.line([(5, 54.2), (8, 56.6), (18, 56.6), (20, 55.2), (e - 14, 55.2), (e - 12, 56.6), (e - 3, 56.6), (e, 54.2)], .34), d.line([(e + 6, 55.2), (214, 55.2)], .28, 200), [d.line([(a, 57.8), (a + 2, 56.2)], .5) for a in (9.5, 11.5, 13.5, e - 11, e - 9, e - 7)])); over(cv, CYAN, blur(m, .8) * .7); over(cv, c3("dbe9f1"), m * (1 - .6 * np.clip((xs(cv) - 130) / 84, 0, 1))); return done(cv)

# ── frames ──
def corner_frame(col, strong=True, fill=.80, ch=6., R=15):
    """3 x 3 parts of a panel with cut corners: an outer line with heavy brackets at the corners, a fine inner line. Returns {name: image}"""
    w = h = 3 * R; cv = canvas(w, h); o = 1.6; C = lambda i: [(o + i + ch, o + i), (w - o - i - ch, o + i), (w - o - i, o + i + ch), (w - o - i, h - o - i - ch), (w - o - i - ch, h - o - i), (o + i + ch, h - o - i), (o + i, h - o - i - ch), (o + i, o + i + ch)]
    inside = shape(cv, lambda d: d.poly(C(0))); over(cv, c3("07141d") * .55 + col * .045, inside * fill); over(cv, col, inside * np.clip(blur(1 - inside, 2.6) * 1.2, 0, 1) * .16)
    m = shape(cv, lambda d: d.line(C(0), .28, closed=True)); lit(cv, col, m, .8, .75, col * .7 + ICE * .3, .85); m = shape(cv, lambda d: d.line(C(1.9), .16, closed=True)); over(cv, col, m * .42)
    if strong:
        def br(d):
            for sx in (0, 1):
                for sy in (0, 1): X = lambda v: w - v if sx else v; Y = lambda v: h - v if sy else v; d.line([(X(o + ch + 6.5), Y(o)), (X(o + ch), Y(o)), (X(o), Y(o + ch)), (X(o), Y(o + ch + 6.5))], .85)
        lit(cv, col, shape(cv, br), 1.1, .8, col * .25 + ICE * .75)
    im = done(cv); n = round(R * P); return {k: im.crop((n * i, n * j, n * (i + 1), n * (j + 1))) for (k, i, j) in (("tl", 0, 0), ("t", 1, 0), ("tr", 2, 0), ("l", 0, 1), ("c", 1, 1), ("r", 2, 1), ("bl", 0, 2), ("b", 1, 2), ("br", 2, 2))}

def card_frame(col, R=8, hot=False):
    """the straight frame of a player card, cell or picture"""
    w = 3 * R; cv = canvas(w, w); o = 2.6; m = shape(cv, lambda d: d.line([(o, o), (w - o, o), (w - o, w - o), (o, w - o)], .95 if hot else .5, closed=True)); m = np.maximum(m, shape(cv, lambda d: [d.rect(x - .25, y - .25, .5, .5) for x in (o, w - o) for y in (o, w - o)])); over(cv, col, blur(m, 1.5) * (1. if hot else .75)); lit(cv, col, m, .7, 1, col * (.35 if hot else .6) + ICE * (.65 if hot else .4))
    im = done(cv); n = round(R * P); return {k: im.crop((n * i, n * j, n * (i + 1), n * (j + 1))) for (k, i, j) in (("tl", 0, 0), ("t", 1, 0), ("tr", 2, 0), ("l", 0, 1), ("r", 2, 1), ("bl", 0, 2), ("b", 1, 2), ("br", 2, 2))}

def card_bg(col, seed, w=99, h=92):
    """behind the fighter on a player card: dark in the middle, smoke and light in the player's colour, sparks"""
    cv = canvas(w, h); X, Y = xs(cv) / w, ys(cv) / h; n = noise(cv.shape[:2], 9, seed) * .5 + noise(cv.shape[:2], 3.5, seed + 1) * .22; e = np.clip(np.hypot((X - .5) * 1.25, (Y - .42) * 1.05) * 1.5 - .18 + n * .22, 0, 1.15); low = np.clip((Y - .55) / .45, 0, 1); k = np.clip(e * .62 + low * .30 + .10 * n * (e > .1), 0, 1)
    over(cv, np.clip(c3("0a0d14") * (1 - k)[..., None] + col * (.60 * k)[..., None] + (c3("20242c") * np.clip(low + n * .5 - .4, 0, 1)[..., None]) * .5, 0, 1), np.ones(cv.shape[:2], np.float32)); rng = np.random.default_rng(seed); S = []
    for _ in range(46): x, y = rng.uniform(2, w - 2), h * (1 - rng.uniform(0, 1) ** 1.7 * .9); a = rng.uniform(-2.2, -.9); l = rng.uniform(.3, 1.5); S.append((x, y, x + math.cos(a) * l, y + math.sin(a) * l, rng.uniform(.12, .34)))
    m = shape(cv, lambda d: [d.line([(a, b), (c, e_)], s) for a, b, c, e_, s in S]); warm = col * .55 + c3("ffc27a") * .45; over(cv, warm, blur(m, .8) * .9); over(cv, warm * .4 + WHITE * .6, m); over(cv, INK, np.clip((.10 - Y) / .10, 0, 1) * .5); return done(cv)

def bar(col, w=99, h=12.5, top=True):
    """header (top) or name bar (bottom) of a card: glassy, with a bright line on the inner side"""
    cv = canvas(w, h); Y = ys(cv) / h; X = xs(cv) / w; u = Y if top else 1 - Y; over(cv, np.clip(c3("0a1018") * (.75 - .25 * u)[..., None] + col * (.42 * (1 - u) + .14)[..., None] * (1. if top else .45), 0, 1) + np.zeros(cv.shape[:2] + (1,), np.float32), np.ones(cv.shape[:2], np.float32) * (.92 if top else .84)); over(cv, WHITE, (Y < .5) * (.06 if top else .03) * np.ones_like(X)); y = h - .55 if top else .55; m = np.exp(-((ys(cv) - y) / .30) ** 2) * np.ones_like(X); g = np.exp(-((ys(cv) - y) / 1.5) ** 2) * (.25 + .75 * np.exp(-((X - .5) / .30) ** 2)); over(cv, col, g * .85); over(cv, col * .5 + ICE * .5, m * (.55 + .45 * np.exp(-((X - .5) / .28) ** 2))); return done(cv)

def rowbar(col, w=150, h=13):
    """the chosen row of a list"""
    cv = canvas(w, h); X = xs(cv) / w; Y = ys(cv) / h; f = np.clip((1 - X) * 1.25, 0, 1) ** .7 * .85 + .15; over(cv, col * .55, f * (.42 + .16 * np.cos((Y - .5) * 5)) * np.ones_like(Y)); [over(cv, col * .5 + ICE * .5, np.exp(-((ys(cv) - y) / .17) ** 2) * f * .75) for y in (.35, h - .35)]; m = shape(cv, lambda d: d.rect(.3, .35, .95, h - .7)); lit(cv, col, m, .8); return done(cv)

def bolt(d, a, b, rnd, w, rough=.13, fork=2):
    L = [a, b]; s = math.hypot(b[0] - a[0], b[1] - a[1]) * rough
    for _ in range(6):
        N = [L[0]]
        for p, q in zip(L, L[1:]): mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2; dx, dy = q[1] - p[1], p[0] - q[0]; n = math.hypot(dx, dy) or 1; o = rnd.uniform(-s, s); N += [(mx + dx / n * o, my + dy / n * o), q]
        L = N; s *= .52
    d.line(L, w)
    for _ in range(fork): i = rnd.randrange(8, len(L) - 8); p = L[i]; g = math.atan2(b[1] - a[1], b[0] - a[0]) + rnd.choice((-1, 1)) * rnd.uniform(.4, 1.0); l = rnd.uniform(4, 11); bolt(d, p, (p[0] + math.cos(g) * l, p[1] + math.sin(g) * l), rnd, w * .6, .18, 0)
def firebar(f, w=168, h=24):
    """FIGHT!: a bright framed bar with lightning running through it (three pictures)"""
    cv = canvas(w, h); x0, y0, x1, y1 = 7, 4, w - 7, h - 4; rnd = random.Random(70 + f); B = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; X = xs(cv) / w; fill = shape(cv, lambda d: d.poly(B)); over(cv, c3("0c4058"), fill * .88); over(cv, CYAN, fill * np.clip(np.abs(ys(cv) - h / 2) / (h / 2 - 4), 0, 1) ** 2.2 * .55); over(cv, CYAN, fill * np.clip(.55 - X, 0, 1) * .35); m = shape(cv, lambda d: d.line(B, .5, closed=True)); over(cv, CYAN, blur(m, 2.2) * .9); lit(cv, CYAN, m, 1.0, 1, ICE)
    lit(cv, ICE, shape(cv, lambda d: [d.line([(X_(6), Y_(1.9)), (X_(1.9 + 0), Y_(1.9)), (X_(1.9), Y_(6))], .6) for X_ in (lambda v: v + 2.4, lambda v: w - v - 2.4) for Y_ in (lambda v: v, lambda v: h - v)]), .7)
    m = shape(cv, lambda d: (bolt(d, (w * .62, h * rnd.uniform(.42, .6)), (w - 1, h * rnd.uniform(.35, .65)), rnd, .34, .10, 4), bolt(d, (1, h * rnd.uniform(.4, .6)), (x0 + 5, h * rnd.uniform(.35, .65)), rnd, .26, .2, 1))); over(cv, CYAN, blur(m, 1.3)); over(cv, CYAN, blur(m, .4)); over(cv, WHITE, m); return done(cv)

def pill(col, w=44, h=10.5):
    cv = canvas(w, h); B = [(4.6, 1), (w - 3, 1), (w - 1, 3), (w - 1, h - 3), (w - 3, h - 1), (4.6, h - 1), (1, h / 2)]; over(cv, col * .35, shape(cv, lambda d: d.poly(B)) * .55); lit(cv, col, shape(cv, lambda d: d.line(B, .32, closed=True)), .7); return done(cv)
def chevron(col, left=False, dim=False):
    cv = canvas(7, 9); m = shape(cv, lambda d: d.line([(4.9, 1.7), (2.1, 4.5), (4.9, 7.3)] if left else [(2.1, 1.7), (4.9, 4.5), (2.1, 7.3)], .95)); over(cv, col, blur(m, .9) * (.4 if dim else .9)); over(cv, col * (.9 if dim else .4) + ICE * (.1 if dim else .6), m * (.75 if dim else 1)); return done(cv)
def rule(col, w=200, h=3, k=1.):
    cv = canvas(w, h); X = np.abs(xs(cv) / w - .5) * 2; f = np.clip((1 - X) * 1.6, 0, 1); m = np.exp(-((ys(cv) - h / 2) / .16) ** 2) * f; over(cv, col, np.exp(-((ys(cv) - h / 2) / .7) ** 2) * f * .45 * k); over(cv, col * .6 + ICE * .4, m * k); return done(cv)
def band(col, w=12, h=18):
    """left end of an information band (the right one is the same picture turned round); the middle is a plain veil with two lines"""
    cv = canvas(w, h); B = [(2, 1.5), (w, 1.5), (w, h - 1.5), (2, h - 1.5)]; over(cv, c3("0b1722"), shape(cv, lambda d: d.poly(B)) * .86); over(cv, STEEL * .6 + col * .4, shape(cv, lambda d: [d.rect(2, y, w - 2, .2) for y in (1.5, h - 1.7)]) * .6); lit(cv, col, shape(cv, lambda d: [d.line([(6.2, Y(1.2)), (2.6, Y(1.2)), (1.5, Y(2.3)), (1.5, Y(5.4))], .62) for Y in (lambda v: v, lambda v: h - v)]), .8, .7, ICE); return done(cv)
def button(col, w=114, h=16, hot=False):
    """a button with one corner cut"""
    cv = canvas(w, h); B = [(1.5, 1.5), (w - 1.5, 1.5), (w - 1.5, h - 1.5), (6.2, h - 1.5), (1.5, h * .42)]; fill = shape(cv, lambda d: d.poly(B)); over(cv, c3("16303f") if not hot else c3("1b6a88"), fill * .86); over(cv, WHITE, fill * np.clip(.5 - ys(cv) / h, 0, 1) * .16); m = shape(cv, lambda d: d.line(B, .32 if not hot else .6, closed=True)); lit(cv, col, m, .8 if not hot else 1.3, .55 if not hot else 1, None if hot else STEEL * .5 + col * .5); return done(cv)

def headline(w=427, h=36, tab=True):
    """the frame round a page title: lines that come in from both sides, step down and run on under it, with a tab for a second line"""
    cv = canvas(w, h); c = w / 2; half = lambda X: [[(X(150), 10.5), (X(122), 10.5), (X(113), 21), (X(50), 21), (X(42), 29.5), (X(0), 29.5)] if tab else [(X(150), 10.5), (X(122), 10.5), (X(113), 21), (X(0), 21)]]
    L = lambda v: c - v; R_ = lambda v: c + v; fade = np.clip((150 - np.abs(xs(cv) - c)) / 34, 0, 1); m = shape(cv, lambda d: [d.line(p, .36) for X in (L, R_) for p in half(X)]) * fade
    if tab: under(cv, c3("0b2733"), shape(cv, lambda d: d.poly([(L(50), 21), (R_(50), 21), (R_(42), 29.5), (L(42), 29.5)])) * .62)
    lit(cv, CYAN, m, .9, .9); s = shape(cv, lambda d: [(d.poly([(X(123.5), 10), (X(120.3), 10), (X(112), 20), (X(115.2), 20)]), d.poly([(X(51.5), 20.5), (X(48.6), 20.5), (X(41.6), 29), (X(44.5), 29)]) if tab else None) for X in (L, R_)]); lit(cv, CYAN, s, 1.0, .9, CYAN * .5 + ICE * .5); k = shape(cv, lambda d: [(d.line([(X(a), 12.6), (X(a - 1.3), 14.4)], .5) if a > 100 else (d.line([(X(a), 23.4), (X(a - 1.3), 25.8)], .6) if tab else None)) for X in (L, R_) for a in list(np.arange(128, 139, 1.9)) + list(np.arange(54, 68, 1.9))]); over(cv, CYAN, k * .5); return done(cv)
def emblem(w=150, h=33):
    """behind the title of the fighter select: a winged shield of metal, with circuit lines to both sides"""
    cv = canvas(w, h); c = w / 2; L = lambda v: c - v; R_ = lambda v: c + v; ln = shape(cv, lambda d: [(d.line([(X(74), 10), (X(60), 10), (X(50), 17.6), (X(18), 17.6)], .34), d.line([(X(66), 12), (X(58), 12), (X(54), 15)], .2), d.line([(X(40), 20.6), (X(14), 20.6)], .2), [d.rect(X(a), 9.4, 1, 1.1) for a in (77 - 3.4, 77 - 5.2)]) for X in (L, R_)]); lit(cv, CYAN, ln, .9); over(cv, CYAN, shape(cv, lambda d: [d.line([(X(a), 21.6), (X(a - 1.4), 23.6)], .8) for X in (L, R_) for a in np.arange(20, 36, 2.3)]) * .8)
    wing = shape(cv, lambda d: [(d.poly([(X(17.5), 1.5), (X(13.5), 9), (X(4.5), 4.4), (X(2.2), 5.6), (X(2.2), 8.4), (X(12), 13.5), (X(12), 20.5), (X(0), 27.2), (X(0), 32), (X(15.6), 22.8), (X(15.6), 12.4)]), d.poly([(X(8), .6), (X(1), 4), (X(0), 4), (X(0), 2.2)])) for X in (L, R_)]); metal(cv, wing, .8, "steel", .3, .9, .04, 4); core = shape(cv, lambda d: d.poly([(L(8.6), 12.6), (c, 8.4), (R_(8.6), 12.6), (R_(8.6), 18.6), (c, 23.6), (L(8.6), 18.6)])); metal(cv, core, .8, "dark", .25, .5, .04, 6); return done(cv)
def badge(text="BRAWL", w=66, h=27):
    """a winged plate with a word on it, lit orange from behind"""
    cv = canvas(w, h); c, y = w / 2, h / 2; L = lambda v: c - v; R_ = lambda v: c + v; hot = c3("ff7a28"); dia = shape(cv, lambda d: d.poly([(c, .8), (R_(13), y), (c, h - .8), (L(13), y)])); wing = shape(cv, lambda d: [d.poly([(X(a), y - b), (X(a - 9), y - b + 2.1), (X(a - 9), y - b + 3.9), (X(a - 2.2), y - b + 2.2)]) for X in (L, R_) for a, b in ((32.4, 7.2), (31, 3.6), (29.8, 0.2), (28.8, -3.2))]); over(cv, hot, blur(np.maximum(dia, wing), 2.) * .9); metal(cv, wing, .5, "steel", .2, .5); over(cv, hot, np.clip(dia - shape(cv, lambda d: d.poly([(c, 2.6), (R_(11), y), (c, h - 2.6), (L(11), y)])), 0, 1)); metal(cv, shape(cv, lambda d: d.poly([(c, 2.4), (R_(11.2), y), (c, h - 2.4), (L(11.2), y)])), .7, "dark", .2, 0)
    pl = [(L(25), y - 6.6), (L(20), y - 8), (R_(20), y - 8), (R_(25), y - 6.6), (R_(22.5), y), (R_(25), y + 6.6), (R_(20), y + 8), (L(20), y + 8), (L(25), y + 6.6), (L(22.5), y)]; metal(cv, shape(cv, lambda d: d.poly(pl)), .9, "dark", .3, .8); m = shape(cv, lambda d: d.line(pl, .34, closed=True)); over(cv, hot, blur(m, 1.) * .9); over(cv, c3("ffc489"), m); metal(cv, shape(cv, lambda d: d.text(c, y + .2, text, font("title", 13.6))), .6, "silver", .35, .9); return done(cv)
def plate(col, side=1, w=170, h=42):
    """a player's name plate on the fighter select: tab on top, frame that fades towards the middle of the screen"""
    cv = canvas(w, h); X = xs(cv); f = np.clip((w - 4 - X) / (w * .62), 0, 1) ** .9; B = [(2, 13), (4.5, 11.6), (w, 11.6), (w, h - 4), (5, h - 4), (2, h - 7)]; over(cv, c3("08141d") * .6 + col * .12, shape(cv, lambda d: d.poly(B)) * f * .80); grid = ((X % 2.) < .12) | ((ys(cv) % 2.) < .12); over(cv, col, shape(cv, lambda d: d.poly(B)) * grid * f * .12)
    m = shape(cv, lambda d: d.line([(w, 11.6), (4.5, 11.6), (2, 13.6), (2, h - 7), (5, h - 4), (w, h - 4)], .42)) * f; lit(cv, col, m, 1.1); T = [(2, 11), (2, 2), (4, .9), (25, .9), (33, 11)]; over(cv, c3("08141d") * .55 + col * .16, shape(cv, lambda d: d.poly(T)) * .85); lit(cv, col, shape(cv, lambda d: d.line(T, .36)), .9)
    lit(cv, col, shape(cv, lambda d: [d.poly([(a, 9.2), (a + 1.5, 9.2), (a + 2.9, 11.2), (a + 1.4, 11.2)]) for a in np.arange(35, 52, 2.6)]) * np.clip((56 - X) / 16, 0, 1), .5, .7, col); lit(cv, col, shape(cv, lambda d: d.poly([(2, h - 6), (4.4, h - 3.2), (18, h - 3.2), (21, h - 1.2), (4, h - 1.2), (2, h - 3)])), .8, .9, col * .7 + ICE * .3); return done(cv)
def tab(text="FIGHTERS", w=136, h=14):
    """the tab on top of the fighters strip"""
    cv = canvas(w, h); c = w / 2; L = lambda v: c - v; R_ = lambda v: c + v; lit(cv, CYAN, shape(cv, lambda d: [(d.line([(X(66), 11.6), (X(46), 11.6), (X(41), 8)], .34), d.poly([(X(56), 12.4), (X(50), 12.4), (X(44), 6.2), (X(48.6), 6.2)])) for X in (L, R_)]), .9, .9); pl = shape(cv, lambda d: d.poly([(L(36), 1), (R_(36), 1), (R_(44), h - .6), (L(44), h - .6)])); metal(cv, pl, .8, "dark", .25, .7); inn = shape(cv, lambda d: d.poly([(L(35.2), 2.1), (R_(35.2), 2.1), (R_(41.8), h - 1.5), (L(41.8), h - 1.5)])); over(cv, c3("161d26"), inn * .9); over(cv, CYAN, np.exp(-((ys(cv) - 1.9) / .16) ** 2) * (np.abs(xs(cv) - c) < 35) * .8)
    metal(cv, shape(cv, lambda d: d.text(c, h / 2 + .5, text, font("serif", 8.6))), .35, "silver", .22, .8); return done(cv)
def cell(kind, s=20.):
    """20 units: the cell of a roster of 41 to 54 (bigger and smaller ones are scaled)"""
    cv = canvas(s, s); B = lambda i: [(i, i), (s - i, i), (s - i, s - i), (i, s - i)]
    if kind in ("empty", "random"): over(cv, c3("070b11"), np.ones(cv.shape[:2], np.float32) * .86); g = ((xs(cv) % 2.5) < .11) | ((ys(cv) % 2.5) < .11); over(cv, STEEL, g * (.13 if kind == "empty" else .06))
    if kind == "empty": over(cv, c3("5c6a78"), shape(cv, lambda d: d.line(B(.3), .55, closed=True))); over(cv, c3("a7b4c0"), np.exp(-((ys(cv) - .35) / .14) ** 2) * .5 * np.ones_like(xs(cv)))
    if kind == "face": over(cv, INK, shape(cv, lambda d: d.line(B(.55), .2, closed=True)) * .6); over(cv, c3("6f93a8"), shape(cv, lambda d: d.line(B(.18), .36, closed=True)) * .95)
    if kind == "random": c = s / 2; over(cv, CYAN, np.exp(-(np.hypot(xs(cv) - c, ys(cv) - c) / 6) ** 2) * .30); m = shape(cv, lambda d: (d.line(B(.35), .3, closed=True), [d.arc(c, c, 6.6, a + 12, a + 78, .34) for a in (0, 90, 180, 270)], d.arc(c, c, 7.7, 30, 60, .22), d.arc(c, c, 7.7, 210, 240, .22), [d.line([(X(5), Y(.5)), (X(.5), Y(.5)), (X(.5), Y(5))], .8) for X in (lambda v: v, lambda v: s - v) for Y in (lambda v: v, lambda v: s - v)])); lit(cv, CYAN, m, .8); m = shape(cv, lambda d: d.text(c, c + .2, "?", font("bold", 11.5))); over(cv, CYAN, blur(m, .9)); over(cv, c3("d8f8ff"), m)
    return done(cv)
def cursor(col, s=20., pad=4., bright=True):
    w = s + 2 * pad; cv = canvas(w, w); i = pad - .2; B = [(i, i), (w - i, i), (w - i, w - i), (i, w - i)]; m = shape(cv, lambda d: d.line(B, 1.15 if bright else .8, closed=True)); m = np.maximum(m, shape(cv, lambda d: [d.rect(x - .5, y - .5, 1, 1) for x in (i, w - i) for y in (i, w - i)])); hole = shape(cv, lambda d: d.rect(pad + .2, pad + .2, s - .4, s - .4)); over(cv, col, blur(m, 1.5) * (1. if bright else .6)); cv *= (1 - .55 * hole)[..., None]; over(cv, col, m); over(cv, WHITE if bright else col * .5 + ICE * .5, shape(cv, lambda d: d.line(B, .34, closed=True)) * .9); return done(cv)
def celltag(n, col):
    cv = canvas(11, 7); over(cv, col, shape(cv, lambda d: d.poly([(0, 0), (10.4, 0), (7.4, 6.4), (0, 6.4)]))); over(cv, INK, shape(cv, lambda d: d.text(4.2, 3.35, f"P{n}", font("bold", 5.6))) * 0); m = shape(cv, lambda d: d.text(4.2, 3.35, f"P{n}", font("bold", 5.6))); over(cv, INK, blur(m, .3) * .8); over(cv, WHITE, m); return done(cv)
def foot(left=True, w=86, h=21):
    cv = canvas(w, h); B = [(0, 1.2), (w - 15, 1.2), (w - 2, h), (0, h)] if left else [(15, 1.2), (w, 1.2), (w, h), (2, h)]; over(cv, c3("0b2230"), shape(cv, lambda d: d.poly(B)) * .74); lit(cv, CYAN, shape(cv, lambda d: d.line(B[:3] if left else [B[3], B[0], B[1]], .3)), .9, .6, CYAN * .7 + ICE * .3); return done(cv)
def coin(s=11):
    cv = canvas(s, s); c = s / 2; m = shape(cv, lambda d: (d.ring(c, c, 4.5, .5), d.ring(c, c, 3.3, .28), [d.line([(c + math.cos(a) * 3.6, c + math.sin(a) * 3.6), (c + math.cos(a) * 4.3, c + math.sin(a) * 4.3)], .3) for a in np.arange(0, 6.28, .52)], d.text(c, c + .1, "Q", font("bold", 5.2)))); over(cv, CYAN, blur(m, .7) * .7); over(cv, c3("9fe6f5"), m); return done(cv)

# ── button hints ──
def keycap(label, s=9.5):
    f = font("bold", 5.4); w = max(s, textw(label, f) + 4.4); cv = canvas(w + 1, s + 1); R = lambda i: [(i + 1.2, i), (w + 1 - i - 1.2, i), (w + 1 - i, i + 1.2), (w + 1 - i, s + 1 - i - 1.2), (w + 1 - i - 1.2, s + 1 - i), (i + 1.2, s + 1 - i), (i, s + 1 - i - 1.2), (i, i + 1.2)]; over(cv, c3("dfe9f0"), shape(cv, lambda d: d.poly(R(.4)))); over(cv, c3("1a2632"), shape(cv, lambda d: d.poly(R(.85)))); over(cv, c3("2c3c4b"), shape(cv, lambda d: d.poly(R(.85))) * (ys(cv) < s * .55) * .6); over(cv, WHITE, shape(cv, lambda d: d.text((w + 1) / 2, (s + 1) / 2 + .1, label, f))); return done(cv)
def arrows(which, s=10.5):
    cv = canvas(s, s); c = s / 2; col = c3("dfe9f0"); arm = 1.75; L = 4.6; X = [(c - arm, c - L), (c + arm, c - L), (c + arm, c - arm), (c + L, c - arm), (c + L, c + arm), (c + arm, c + arm), (c + arm, c + L), (c - arm, c + L), (c - arm, c + arm), (c - L, c + arm), (c - L, c - arm), (c - arm, c - arm)]; over(cv, col, shape(cv, lambda d: d.line(X, .55, closed=True))); D = dict(l=(-1, 0), r=(1, 0), u=(0, -1), d=(0, 1))
    for k in which: dx, dy = D[k]; over(cv, WHITE, shape(cv, lambda d: d.rect(c - arm + .5 if dy else min(c + dx * .6, c + dx * (L - .5)), c - arm + .5 if dx else min(c + dy * .6, c + dy * (L - .5)), 2 * arm - 1 if dy else L - 1.1, 2 * arm - 1 if dx else L - 1.1)))
    return done(cv)
def padbutton(kind, s=10.5):
    cv = canvas(s, s); c = s / 2; col = dict(A="7ed957", B="ef5350", X="58a6ff", Y="ffd24d", cross="8fb4ff", circle="ff6b74", square="e58ad0", triangle="5fd9b0")[kind]; col = c3(col); over(cv, INK, shape(cv, lambda d: d.dot(c, c, 4.5)) * .75); over(cv, col, blur(shape(cv, lambda d: d.ring(c, c, 4.5, .55)), .5) * .5); over(cv, col, shape(cv, lambda d: d.ring(c, c, 4.5, .55)))
    f = dict(cross=lambda d: (d.line([(c - 1.9, c - 1.9), (c + 1.9, c + 1.9)], .75), d.line([(c + 1.9, c - 1.9), (c - 1.9, c + 1.9)], .75)), circle=lambda d: d.ring(c, c, 2.3, .72), square=lambda d: d.line([(c - 1.8, c - 1.8), (c + 1.8, c - 1.8), (c + 1.8, c + 1.8), (c - 1.8, c + 1.8)], .7, closed=True), triangle=lambda d: d.line([(c, c - 2.2), (c + 2.1, c + 1.5), (c - 2.1, c + 1.5)], .7, closed=True)).get(kind, lambda d: d.text(c, c + .15, kind, font("bold", 6.6))); over(cv, col * .7 + WHITE * .3, shape(cv, f)); return done(cv)

# ── titles in metal ──
TITLES = ["THE END", "ARCADE MODE", "ONE VS ONE", "TEAM VERSUS", "SURVIVAL", "TIME ATTACK", "TRAINING MODE", "WATCH MODE", "CHOOSE YOUR FIGHTERS", "WELCOME TO THE ARENA", "KEYBOARD", "CONTROLLERS", "EDITIONS & QAI CREDITS", "YOUR RECORD", "BRAWL ROOM", "BRAWL ROOM  ·  FREE FOR ALL", "WHO DO YOU LEAD?", "ADD FIGHTERS", "THE INCURSION", "CHOOSE A STAGE", "CHOOSE THE STAGE", "CHOOSE YOUR OPPONENT", "THE STORY", "THE VAULT", "YOUR CONTROLS", "OPTIONS", "CONTROLS", "PAUSE", "HOW TO BRAWL", "BRAWL RESULTS", "GAME SETTINGS", "VIDEO SETTINGS", "AUDIO SETTINGS", "ENGINE SETTINGS", "NETPLAY SETTINGS", "TRAINING MENU", "COMMAND LIST", "ONLINE VERSUS", "ONLINE ARCADE", "ONLINE SURVIVAL", "CONTINUE?", "BOSS RUSH"]
def title(text, size=17.):
    f = font("title", size); w = textw(text, f) + 6; cv = canvas(w, size * 1.35); m = shape(cv, lambda d: d.text(w / 2, size * .68, text, f)); over(cv, c3("10506a"), blur(m, 1.5) * .55); metal(cv, m, .62, "silver", .34, .9, .03, 8); return done(cv)

ROW_ICONS = dict(players="account-group", level="chip", stocks="heart-pulse", items="package-variant-closed", stage="image", hazards="alert", howto="controller-classic", fight="sword-cross", back="undo-variant", menugame="sword-cross", menuvideo="monitor", menuaudio="volume-high", menuinput="controller-classic", menuengine="cog", menunetplay="web", menutag="account-switch", menusimul="account-group", menuturns="account-multiple",
                 portchange="lan", rollbackport="lan", netcode="server-network", framedelay="timer-outline", default="restart", savereturn="content-save", setupguide="school", keyboard="keyboard", gamepad="gamepad-variant", detected="usb", autodetect="creation", buttonnames="format-list-bulleted", stickanddpad="arrow-all", buttonassist="gesture-tap", socd="swap-horizontal", sticksens="speedometer", triggersens="speedometer", inputdefault="restart",
                 reset="refresh", reload="restart", commandlist="format-list-bulleted", characterchange="account-switch", exit="exit-to-app", menutraining="crosshairs", language="translate", difficulty="skull", roundtime="timer-outline", lifemul="heart", singlevsteamlife="scale-balance", gamespeed="speedometer", roundsnumsingle="flag-checkered", roundsnumtag="flag-checkered", roundsnumsimul="flag-checkered", maxdrawgames="scale-balance", credits="gold", aipalette="palette", aisurvivalpalette="palette", airamping="trending-up", quickcontinue="run-fast", autoguard="shield-half-full", dizzy="star-four-points", guardbreak="shield", redlife="heart-pulse", teamduplicates="content-duplicate", teamlifeshare="scale-balance", teampowershare="flash",
                 losekotag="skull", losekosimul="skull", mintag="account-multiple", maxtag="account-group", minsimul="account-multiple", maxsimul="account-group", minturns="account-multiple", maxturns="account-group", turnsrecoverybase="heart", turnsrecoverybonus="heart-pulse", resolution="aspect-ratio", fullscreen="fullscreen", vsync="monitor", keepaspect="aspect-ratio", windowscalemode="window-maximize", msaa="creation", stageeffects="weather-hazy", model="cube-outline", enablemodel="cube-outline", enablemodelshadow="cube-outline", mastervolume="volume-high", bgmvolume="volume-high", sfxvolume="volume-high", audioducking="ear-hearing", stereoeffects="pan-horizontal", panningrange="pan-horizontal", rumble="vibrate", aspectratio="aspect-ratio", renderer="chip", shaders="creation",
                 debugkeys="bug", debugmode="bug", vsscreenloading="timer-outline", turnsloading="timer-outline", dummycontrol="robot", ailevel="chip", dummymode="human-greeting", guardmode="shield", fallrecovery="arrow-u-left-top", buttonjam="gesture-tap", distance="ruler", fighter="account-switch", skin0="account", skin1="creation", skin2="star-four-points", nft="image", wallet="safe", walletrefresh="refresh", record="trophy", about="book-open-variant", empty="circle-small")
ROW_ICONS["return"] = "undo-variant"

# ── the pictures of system.sff and menu.sff (motifforge puts them in) ──
def menu_sprites():
    """51,n = hexagon n of MENU, 52,n = the same one chosen; the axis is the middle"""
    out = []
    for n, (it, lab, ic) in enumerate(MENU):
        for a in (False, True): im = hexbutton(lab, ic, a, n); out.append((52 if a else 51, n, im, im.width // 2, im.height // 2))
    return out
def versus_bg():
    """behind the Versus screen: the train station, dark, blue on the left and orange on the right of a slanting line of light"""
    w, h = 1922, 1080; im = Image.open(os.path.join(ROOT, "art", "menus-hd", "select.jpg")).convert("RGB"); k = max(w / im.width, h / im.height); im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS).crop((0, 0, w, h)); a = cv2.GaussianBlur(np.asarray(im).astype(np.float32) / 255, (0, 0), 3.2); y, x = np.mgrid[0:h, 0:w].astype(np.float32); d = (x - w / 2 - (h / 2 - y) * .26) / 4.5; lum = a.mean(2, keepdims=True); side = 1 / (1 + np.exp(-d / 3.)); tint = PLAYER[0] * (1 - side[..., None]) + PLAYER[1] * side[..., None]
    a = (a * .42 + lum * tint * .62) * (.34 + .50 * np.exp(-(np.abs(d) / 120) ** 2))[..., None]; a += tint * (np.exp(-np.abs(d) / 9.) * .34 + np.exp(-(d / 46) ** 2) * .10)[..., None]; rnd = random.Random(5); m = Image.new("L", (w, h)); dr = ImageDraw.Draw(m); L = [(w / 2 + h / 2 * .26, 0), (w / 2 - h / 2 * .26, h)]; s = 26
    for _ in range(8):
        N = [L[0]]
        for p, q in zip(L, L[1:]): N += [((p[0] + q[0]) / 2 + rnd.uniform(-s, s), (p[1] + q[1]) / 2), q]
        L = N; s *= .56
    dr.line(L, fill=255, width=5, joint="curve"); m = np.asarray(m).astype(np.float32) / 255; g = cv2.GaussianBlur(m, (0, 0), 14) * 5 + cv2.GaussianBlur(m, (0, 0), 4) * 1.4; a = a + g[..., None] * (tint * .6 + .4) * .55 + cv2.GaussianBlur(m, (0, 0), .9)[..., None] * .95; a *= (1 - .55 * np.clip((y / h - .74) / .26, 0, 1) ** 1.3)[..., None]
    return Image.fromarray((a.clip(0, 1) * 255).round().astype(np.uint8)).convert("RGBA")
def versus_mark():
    w, h = 96, 62; cv = canvas(w, h); f = font("title", 47); m = shape(cv, lambda d: d.text(w / 2, h / 2, "VS", f)); over(cv, CYAN, blur(m * (xs(cv) < w / 2), 2.6) * .95); over(cv, c3("ff7a28"), blur(m * (xs(cv) >= w / 2), 2.6) * .95); metal(cv, m, 1.3, "silver", .5, .9, .02, 7); return done(cv)
def system_sprites():
    k = lambda u: int(round(u * P)); B = Image.new("RGBA", (2, 2)); vs = versus_mark()
    return [(0, 2, versus_bg(), 0, 0), (1, 0, logo(), 0, 0), (10, 0, cell("empty", 24), 0, 0), (10, 3, cell("random", 24), 0, 0), (10, 1, cursor(PLAYER[0], 24), k(4), k(4)), (10, 2, cursor(PLAYER[1], 24), k(4), k(4)), (20, 0, vs, vs.width // 2, vs.height // 2), (60, 0, B, 0, 0), (61, 0, B, 0, 0), (61, 1, B, 0, 0)]

def sprites():
    """(group, number, image, axis x, axis y), and the names for neon_kit.lua"""
    out = []; kit = {}
    def add(name, im, ax=0, ay=0): n = len(out); out.append((1, n, im, int(round(ax)), int(round(ay)))); kit[name] = (n, im.width, im.height)
    for nm, col in (("cyan", CYAN), ("gold", GOLD)): [add(f"panel_{nm}_{k}", im) for k, im in corner_frame(col).items()]
    for nm, col in [(f"p{i + 1}", c) for i, c in enumerate(PLAYER)] + [("off", c3("77828e")), ("pick", c3("ffe17a"))]: [add(f"card_{nm}_{k}", im) for k, im in card_frame(col, hot=nm == "pick").items()]
    for i, col in enumerate(PLAYER + [c3("59636e")]): nm = f"p{i + 1}" if i < 4 else "off"; add(f"bg_{nm}", card_bg(col, 20 + 3 * i)); add(f"head_{nm}", bar(col)); add(f"name_{nm}", bar(col, top=False))
    add("row", rowbar(CYAN)); [add(f"fight_{f}", firebar(f)) for f in range(3)]; add("pill", pill(CYAN)); add("left", chevron(CYAN, True)); add("right", chevron(CYAN)); add("left_dim", chevron(c3("7fb6c8"), True, True)); add("right_dim", chevron(c3("7fb6c8"), False, True)); add("rule", rule(CYAN)); add("foot", rule(CYAN, 427, 4)); add("band", band(CYAN)); add("band_r", band(CYAN).transpose(Image.FLIP_LEFT_RIGHT)); add("button", button(CYAN)); add("button_on", button(CYAN, hot=True))
    add("headline", headline()); add("headline_plain", headline(tab=False)); add("emblem", emblem()); add("brawl", badge()); add("plate_1", plate(PLAYER[0])); add("plate_2", plate(PLAYER[1]).transpose(Image.FLIP_LEFT_RIGHT)); add("tab", tab()); add("vs", versus_mark()); add("foot_l", foot()); add("foot_r", foot(False, 66)); add("coin", coin())
    [add(f"cell_{k}", cell(k)) for k in ("empty", "face", "random")]; [add(f"cursor_{i + 1}", cursor(c)) for i, c in enumerate(PLAYER)]; add("cursor_gold", cursor(c3("ffe17a"))); [add(f"mark_{i + 1}", cursor(c, bright=False)) for i, c in enumerate(PLAYER)]; [add(f"tag_{i + 1}", celltag(i + 1, c)) for i, c in enumerate(PLAYER)]
    [add(f"key_{n}", keycap(l)) for n, l in (("enter", "Enter"), ("esc", "Esc"), ("tab", "Tab"), ("wasd", "WASD"))]; [add(f"dpad_{w}", arrows(w)) for w in ("lr", "ud", "lrud")]; [add(f"pad_{k}", padbutton(k)) for k in ("A", "B", "cross", "circle")]
    for n in sorted(set(ROW_ICONS.values())): cv = canvas(11, 11); m = put(cv, icon(n, 10), .5, .5); over(cv, INK, blur(m, .35) * .6); over(cv, c3("d6edf5"), m); add("icon_" + n, done(cv))
    for t in TITLES: add("title_" + t, title(t))
    return out, kit

def build(out_dir):
    sys.path.insert(0, HERE); from charforge import write_sffv2
    out, kit = sprites(); write_sffv2(os.path.join(out_dir, "neon.sff"), out); L = ["-- made by tools/neonforge.py: the pictures of data/arena/neon.sff (name = { number, width, height } in pixels, 4.5 to a unit) and the icon of every menu row", "return {", "\tpics = {"] + [f"\t\t[{json.dumps(k, ensure_ascii=False)}] = {{ {v[0]}, {v[1]}, {v[2]} }}," for k, v in kit.items()] + ["\t},", "\ticons = {"] + [f"\t\t[{json.dumps(k)}] = {json.dumps(v)}," for k, v in ROW_ICONS.items()] + ["\t},", "}"]
    open(os.path.join(out_dir, "neon_kit.lua"), "w", encoding="utf-8").write("\n".join(L) + "\n"); print(len(out), "pictures", os.path.getsize(os.path.join(out_dir, "neon.sff")) // 1024, "KB")

if __name__ == "__main__":
    if "--preview" in sys.argv:
        d = sys.argv[sys.argv.index("--preview") + 1]; os.makedirs(d, exist_ok=True); out, kit = sprites(); [out[v[0]][2].save(os.path.join(d, k.replace("?", "q") + ".png")) for k, v in kit.items()]
        [hexbutton(l, i, a, n).save(os.path.join(d, f"hex_{it or 'blank'}_{int(a)}.png")) for n, (it, l, i) in enumerate(MENU) for a in (False, True)]; logo().save(os.path.join(d, "logo.png"))
    else: build(os.path.join(ROOT, "data", "arena"))
