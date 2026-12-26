#!/usr/bin/env python3
"""
QuantumAI Arena — fxforge: effects every fighter shares (data/arena/qfx/).
  100  lens streak for heavy hits      101  lens flare for supers      110  small streak for blocked hits
  200  water   210  dust
  300  blue power-up aura (QuantumAI Edition)   310  gold power-up aura (Divine Edition)
Debris is a small particle simulation (throw, gravity, air drag, wind) drawn frame by frame.
data/arena/impact.zss decides when they appear.   python3 tools/fxforge.py
"""
import os, sys, numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import charforge
from charforge import write_sffv2
charforge.SPRITE_COLORS = 0
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "data", "arena", "qfx")
RES = 3.0     # sprite pixels per game unit

def rgba(rgb, al):
    al = np.clip(al, 0, 1); keep = al > .012
    im = np.dstack([np.where(keep[..., None], np.clip(rgb, 0, 255), 0), np.where(keep, al * 255, 0)]).round().astype(np.uint8); ys, xs = np.nonzero(keep)
    if not len(ys): return Image.new("RGBA", (2, 2)), 0, 0
    return Image.fromarray(im[ys.min():ys.max() + 1, xs.min():xs.max() + 1], "RGBA"), int(xs.min()), int(ys.min())

def streak(w, h, length, thick, glow, core, col, k, rays=0):
    """anamorphic: light smeared sideways, hot in the middle, blue at the ends"""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); dx, dy = np.abs(xx - w / 2), np.abs(yy - h / 2)
    line = np.exp(-dx / length) * np.exp(-(dy / thick) ** 2) * np.clip(1 - dx / (w / 2 - 2), 0, 1); wide = .38 * np.exp(-dx / (length * .55)) * np.exp(-dy / glow) * np.clip(1 - dx / (w / 2 - 2), 0, 1) * np.clip(1 - dy / (h / 2 - 2), 0, 1); hot = np.exp(-(dx ** 2 + (dy * 1.35) ** 2) / core ** 2)
    if rays:
        an = np.arctan2(yy - h / 2, xx - w / 2); hot = np.maximum(hot, .5 * np.abs(np.cos(an * rays)) ** 24 * np.exp(-np.hypot(dx, dy) / (core * 1.6)))
    al = np.clip((line + wide + hot) * k, 0, 1); t = np.clip(hot * 1.3 + line * .55, 0, 1)[..., None]
    return rgba(np.float32(col) * (1 - t) + 255 * t, al)

def debris(kind, frames, seed):
    """a burst thrown up and away from the blow, simulated and drawn frame by frame"""
    rng = np.random.default_rng(seed); W, H, ox, oy = 760, 640, 260, 380; dt = 1 / 30.
    n, col, g, drag, v0, (r0, r1), fogk = dict(water=(330, (196, 226, 234), 1150, 1.1, 900, (.9, 3.0), .95), dust=(210, (188, 164, 128), 520, 3.0, 620, (1.0, 3.6), 1.9))[kind]
    an = rng.normal(-.85, .75, n); sp = v0 * np.clip(rng.gamma(1.9, .30, n), .05, 1.6); x = np.stack([rng.normal(0, 9, n), rng.normal(0, 16, n)], 1); v = np.stack([np.cos(an) * sp, np.sin(an) * sp], 1)
    r = r0 + (r1 - r0) * rng.random(n) ** 2.6; life = rng.uniform(.45, 1.0, n); lum = rng.uniform(.5, 1, n); out = []
    for f in range(frames):
        a = f / (frames - 1); acc = np.zeros((H, W), np.uint8); soft = np.zeros((H // 4, W // 4), np.float32)
        for i in range(n):
            fade = float(np.clip((life[i] - a) / .35, 0, 1))
            if fade <= 0: continue
            p = x[i] + (ox, oy); q = p - v[i] * dt * .5
            cv2.line(acc, tuple(int(c * 16) for c in q), tuple(int(c * 16) for c in p), int(255 * fade * lum[i]), max(1, int(round(r[i] * (1 - .3 * a)))), cv2.LINE_AA, 4)
            px, py = int(p[0] / 4), int(p[1] / 4)
            if 0 <= px < W // 4 and 0 <= py < H // 4: soft[py, px] += fade
        fog = cv2.resize(cv2.GaussianBlur(soft, (0, 0), 4.5 + 6 * a), (W, H), interpolation=cv2.INTER_CUBIC) * fogk * (1 - a * .55); fog = np.clip(fog - .004, 0, .5)
        al = acc.astype(np.float32) / 255 * .95; hi = np.clip(al * (.9 if kind == "water" else .2), 0, 1)[..., None] * .6; c = np.float32(col)
        out.append((*rgba(c * (1 - hi) + 255 * hi, al + fog * (1 - al)), ox, oy))
        v *= np.exp(-drag * dt); v[:, 1] += g * dt; v[:, 0] += 24 * dt; x = x + v * dt
    return out

BODY = 166.0  # units: the fighter height the aura is drawn for (charforge edition_aura scales it to each fighter)
def loop_noise(w, h, turns, fx, fy, seed):
    """noise that climbs and meets itself again after `turns` periods of its own height: (frame 0-1) -> h x w array"""
    rng = np.random.default_rng(seed); n = 128; f = np.fft.fftfreq(n) * n; k = np.hypot(*np.meshgrid(f, f)); amp = np.where((k > .5) & (k < 14), 1 / np.maximum(k, 1) ** 1.25, 0)
    a = np.real(np.fft.ifft2(amp * np.exp(2j * np.pi * rng.random((n, n))))).astype(np.float32); a = (np.argsort(np.argsort(a.ravel())).reshape(n, n) / (n * n - 1)).astype(np.float32); a = np.pad(a, ((0, 1), (0, 1)), mode="wrap")
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); X, Y = (xx / w * fx * n) % n, yy / h * fy * n
    return lambda t: cv2.remap(a, X, (Y + t * turns * n) % n, cv2.INTER_LINEAR)

def aura(frames, cols, seed):
    """the power-up: a sheath of flame climbing round the body and tearing off in tongues above it, seamless loop"""
    res = 2.0; w, h = int(210 * res), int(BODY * 1.42 * res); ox, oy = w // 2, h - int(8 * res); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); v = (oy - yy) / (BODY * res); x = (xx - ox) / (BODY * res); out = []
    prof = np.interp(v, [-.05, 0, .12, .42, .78, .98, 1.14, 1.32], [.10, .30, .40, .43, .39, .29, .13, 0.]).astype(np.float32)
    big, mid, fine = loop_noise(w, h, 1, .9, .55, seed), loop_noise(w, h, 2, 2.2, .9, seed + 1), loop_noise(w, h, 3, 4.6, 1.5, seed + 2); lo, md, hi = (np.float32(c) for c in cols)
    for f in range(frames):
        t = f / frames; n = big(t) * .50 + mid(t) * .32 + fine(t) * .18; sway = (big((t + .5) % 1) - .5) * .16 * np.clip(v, 0, 1.3); e = 1 - np.abs(x + sway) / np.maximum(prof, 1e-3); e = np.where(prof > .004, e, -3)
        d = e + (n - .5) * (1.15 + .9 * np.clip(v - .2, 0, 1.2)) - .10                       # >0 inside the flame; the noise tears its edge into tongues
        body = np.clip(d / .10, 0, 1) * np.clip(1.35 - d * .95, .30, 1); edge = np.exp(-((d - .13) / .10) ** 2); hot = np.exp(-((d - .24) / .09) ** 2) * np.clip(mid(t) * 1.7 - .45, 0, 1)
        halo = np.clip(1 + d / .55, 0, 1) ** 2.2 * .24 * (prof > .004); fade = np.clip((v + .045 - .55 * x * x) / .06, 0, 1) * np.clip((1.36 - v) / .30, 0, 1) * np.clip((w / 2 - np.abs(xx - ox)) / (16 * res), 0, 1)
        al = np.clip(np.maximum(halo, body * .44 + edge * .44 + hot * .26), 0, .94) * fade; k = np.clip(edge * .8 + body * .35, 0, 1)[..., None]; q = np.clip(hot * 1.1 + edge * .35, 0, 1)[..., None]
        col = lo * (1 - k) + md * k; col = col * (1 - q) + hi * q; out.append((*rgba(col, al), ox, oy))
    return out

def main():
    os.makedirs(OUT, exist_ok=True); sprites = []; air = ["; QuantumAI Arena shared effects, made by tools/fxforge.py", ""]; sc = round(1 / RES, 6)
    def put(no, frames, seq):
        for i, (im, x0, y0, ax, ay) in enumerate(frames): sprites.append((no, i, im, ax - x0, ay - y0))
        air.append(f"[Begin Action {no}]"); air.extend(seq); air.append("")
    for no, args, seq in ((100, (1500, 150, 250, 3.0, 9, 26, (120, 185, 255), 1.0), [(2, 1.0, .75), (2, .92, 1.0), (2, .70, 1.12), (3, .42, 1.2), (3, .18, 1.26)]),
                          (101, (2100, 360, 400, 4.2, 15, 46, (130, 190, 255), 1.0, 6), [(3, .55, .5), (3, 1.0, .9), (4, .95, 1.05), (4, .75, 1.12), (4, .5, 1.18), (5, .26, 1.22), (5, .1, 1.25)]),
                          (110, (640, 80, 100, 2.0, 5, 13, (150, 200, 255), .9), [(2, .9, .8), (2, .6, 1.0), (3, .28, 1.1)])):
        im, x0, y0 = streak(*args); w, h = args[:2]
        put(no, [(im, x0, y0, w // 2, h // 2)], [f"{no},0, 0,0, {t}, , AS{int(a * 256)}D256, {round(sc * k, 5)}, {sc}" for t, a, k in seq])
    for no, kind in ((200, "water"), (210, "dust")):
        fr = debris(kind, 18, no); put(no, fr, [f"{no},{i}, 0,0, 2, , , {sc}, {sc}" for i in range(len(fr))])
    for no, cols, seed in ((300, ((18, 62, 240), (52, 150, 255), (214, 242, 255)), 41), (310, ((255, 118, 6), (255, 196, 44), (255, 250, 214)), 47)):
        fr = aura(16, cols, seed); put(no, fr, [f"{no},{i}, 0,0, 3, , , .5, .5" for i in range(len(fr))])
    write_sffv2(os.path.join(OUT, "qfx.sff"), sprites); open(os.path.join(OUT, "qfx.air"), "w").write("\n".join(air))
    open(os.path.join(OUT, "qfx.def"), "w").write("; QuantumAI Arena shared effects (tools/fxforge.py). Registered by data/arena/arena.lua, [Common] Fx1.\n[Info]\nprefix = QF\nfx.scale = 1\nlocalcoord = 427, 240\n\n[Files]\nsff = qfx.sff\nair = qfx.air\n")
    print(len(sprites), "sprites", os.path.getsize(os.path.join(OUT, "qfx.sff")) // 1024, "KB"); return sprites

if __name__ == "__main__":
    S = main()
    if len(sys.argv) > 1:      # contact sheet
        o = Image.new("RGB", (2000, 1200), (40, 60, 70)); x = y = 0
        for g, n, im, ax, ay in S:
            if g < 200: k = 900 / im.width; t = im.resize((900, max(1, int(im.height * k)))); o.paste(t, (0 if g != 101 else 950, 0 if g != 110 else 120), t)
            elif n in (1, 4, 8, 12): t = im.resize((im.width * 3 // 5, im.height * 3 // 5)); o.paste(t, ((n // 4) * 460, 190 + (g - 200) // 10 * 480), t)
        o.save(sys.argv[1])
