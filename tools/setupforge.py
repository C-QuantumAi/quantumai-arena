#!/usr/bin/env python3
"""QuantumAI Arena — setupforge: the pictures of the first-start screen (data/arena/seats.lua).

Draws a full keyboard, a laptop keyboard without a number pad and a controller, and writes them to data/arena/setup.sff with
the place of every key and button in data/arena/setup_keys.lua. Letters are not drawn on the keys: they depend on the
keyboard's layout, so the game writes them. The controller is our own shape, not any maker's.
  python3 tools/setupforge.py [--preview out.png]
Sprites: 1,0 full keyboard  1,1 laptop keyboard  2,0 controller  3,0-3 square, triangle, cross, circle
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from charforge import write_sffv2
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = 6            # pixels per screen unit (the screen is 427 x 240 units)
P = 11.2         # one key, in units
F = lambda n: ImageFont.truetype(os.path.join(ROOT, "font/Open_Sans/OpenSans-Regular.ttf"), n)

def main_block():
    K = []
    def row(y, x, *keys):
        for k in keys:
            name, w, label = k if isinstance(k, tuple) else (k, 1, "")
            K.append([name, x, y, w, 1, label]); x += w
    row(1.25, 0, ("BACKQUOTE", 1, ""), *[(str(d), 1, str(d)) for d in "1234567890"], ("MINUS", 1, "-"), ("EQUALS", 1, "="), ("BACKSPACE", 2, "back"))
    row(2.25, 0, ("TAB", 1.5, "Tab"), *"qwertyuiop", ("LEFTBRACKET", 1, ""), ("RIGHTBRACKET", 1, ""), ("BACKSLASH", 1.5, ""))
    row(3.25, 0, ("CAPSLOCK", 1.75, "Caps"), *"asdfghjkl", ("SEMICOLON", 1, ""), ("QUOTE", 1, ""), ("RETURN", 2.25, "Enter"))
    row(4.25, 0, ("LSHIFT", 2.25, "Shift"), *"zxcvbnm", ("COMMA", 1, ""), ("PERIOD", 1, ""), ("SLASH", 1, ""), ("RSHIFT", 2.75, "Shift"))
    return K, row

def full():
    K, row = main_block()
    row(0, 0, ("ESCAPE", 1, "Esc")); row(0, 2, *[(f"F{i}", 1, f"F{i}") for i in range(1, 5)]); row(0, 6.5, *[(f"F{i}", 1, f"F{i}") for i in range(5, 9)]); row(0, 11, *[(f"F{i}", 1, f"F{i}") for i in range(9, 13)])
    row(5.25, 0, ("LCTRL", 1.25, "Ctrl"), ("LGUI", 1.25, ""), ("LALT", 1.25, "Alt"), ("SPACE", 6.25, ""), ("RALT", 1.25, "Alt"), ("RGUI", 1.25, ""), ("MENU", 1.25, ""), ("RCTRL", 1.25, "Ctrl"))
    for y, names in ((1.25, ("INSERT", "HOME", "PAGEUP")), (2.25, ("DELETE", "END", "PAGEDOWN"))): row(y, 15.25, *[(n, 1, "") for n in names])
    K.append(["UP", 16.25, 4.25, 1, 1, "^"]); row(5.25, 15.25, ("LEFT", 1, "<"), ("DOWN", 1, "v"), ("RIGHT", 1, ">"))
    x = 18.5
    row(1.25, x, ("NUMLOCKCLEAR", 1, "Num"), ("KP_DIVIDE", 1, "/"), ("KP_MULTIPLY", 1, "*"), ("KP_MINUS", 1, "-")); row(2.25, x, ("KP_7", 1, "7"), ("KP_8", 1, "8"), ("KP_9", 1, "9")); row(3.25, x, ("KP_4", 1, "4"), ("KP_5", 1, "5"), ("KP_6", 1, "6")); row(4.25, x, ("KP_1", 1, "1"), ("KP_2", 1, "2"), ("KP_3", 1, "3")); row(5.25, x, ("KP_0", 2, "0"), ("KP_PERIOD", 1, "."))
    K.append(["KP_PLUS", x + 3, 2.25, 1, 2, "+"]); K.append(["KP_ENTER", x + 3, 4.25, 1, 2, "Ent"])
    return K, 22.5, 6.25

def laptop():
    K, row = main_block()
    row(0.1, 0, *[(n, 15 / 14, n if n != "ESCAPE" else "Esc") for n in ["ESCAPE"] + [f"F{i}" for i in range(1, 13)]], ("DELETE", 15 / 14, "Del"))
    row(5.25, 0, ("LCTRL", 1.25, "Ctrl"), ("FN", 1, ""), ("LGUI", 1, ""), ("LALT", 1.25, "Alt"), ("SPACE", 5.5, ""), ("RALT", 1, "Alt"), ("RCTRL", 1, "Ctrl"), ("LEFT", 1, "<"))
    K.append(["UP", 13, 5.25, 1, .5, "^"]); K.append(["DOWN", 13, 5.75, 1, .5, "v"]); K.append(["RIGHT", 14, 5.25, 1, 1, ">"])
    return K, 15, 6.25

def shade(size, top, bottom):
    g = Image.new("RGB", (1, size[1])); [g.putpixel((0, y), tuple(int(a + (b - a) * y / max(1, size[1] - 1)) for a, b in zip(top, bottom))) for y in range(size[1])]; return g.resize(size)

def keyboard(K, w, h):
    m = 4.0; W, H = round((w * P + 2 * m) * S), round((h * P + 2 * m) * S); im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); mask = Image.new("L", (W, H), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, W - 1, H - 1), 5 * S, fill=255); im.paste(shade((W, H), (38, 44, 60), (16, 20, 30)), (0, 0), mask); d = ImageDraw.Draw(im); d.rounded_rectangle((2, 2, W - 3, H - 3), 5 * S - 2, outline=(92, 106, 138, 255), width=3); geo = {}
    for name, x, y, kw, kh, label in K:
        x0, y0, x1, y1 = (x * P + m + .45) * S, (y * P + m + .45) * S, ((x + kw) * P + m - .45) * S, ((y + kh) * P + m - .45) * S; d.rounded_rectangle((x0, y0 + 3, x1, y1 + 3), 1.7 * S, fill=(6, 8, 14, 255)); d.rounded_rectangle((x0, y0, x1, y1), 1.7 * S, fill=(54, 62, 82, 255)); d.rounded_rectangle((x0 + 5, y0 + 3, x1 - 5, y1 - 8), 1.4 * S, fill=(74, 84, 108, 255)); geo[name] = (x * P + m, y * P + m, kw * P, kh * P)
        if label in "^v<>" and len(label) == 1:
            cx, cy, r = (x0 + x1) / 2, (y0 + y1) / 2 - 2, min(13, (y1 - y0) * .26); pts = dict(zip("^v<>", ([(-1, .7), (1, .7), (0, -.8)], [(-1, -.7), (1, -.7), (0, .8)], [(.7, -1), (.7, 1), (-.8, 0)], [(-.7, -1), (-.7, 1), (.8, 0)])))[label]; d.polygon([(cx + a * r, cy + b * r) for a, b in pts], fill=(226, 232, 246, 255))
        elif label: d.text(((x0 + x1) / 2, (y0 + y1) / 2 - 3), label, font=F(22 if len(label) > 2 else 27), fill=(206, 214, 232, 255), anchor="mm")
    return im, geo

def controller():
    W, H = 150, 104; k = S * 2; L = Image.new("L", (W * k // 2, H * k // 2), 0); im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); s = lambda *v: [q * S for q in v]
    body = Image.new("L", im.size, 0); b = ImageDraw.Draw(body); b.rounded_rectangle(s(22, 20, 128, 72), 20 * S, fill=255); b.ellipse(s(8, 18, 64, 74), fill=255); b.ellipse(s(86, 18, 142, 74), fill=255); b.polygon(s(9, 44, 44, 66, 30, 97, 14, 101, 5, 90), fill=255); b.polygon(s(141, 44, 106, 66, 120, 97, 136, 101, 145, 90), fill=255); body = body.filter(ImageFilter.GaussianBlur(5 * S)).point(lambda v: 255 if v > 126 else 0).filter(ImageFilter.GaussianBlur(1.2))
    bump = Image.new("L", im.size, 0); u = ImageDraw.Draw(bump)
    for x0 in (20, 104): u.rounded_rectangle(s(x0, 12.5, x0 + 26, 30), 4 * S, fill=255); u.rounded_rectangle(s(x0 + 3, 1.5, x0 + 23, 20), 5 * S, fill=170)
    im.paste(shade(im.size, (84, 94, 120), (48, 56, 76)), (0, 0), bump); im.paste(shade(im.size, (62, 70, 94), (20, 24, 36)), (0, 0), body); rim = ImageChops.subtract(body, body.filter(ImageFilter.MinFilter(7))); im.paste((118, 132, 166), (0, 0), rim); d = ImageDraw.Draw(im); C = lambda x, y, r, f, o=None: d.ellipse(s(x - r, y - r, x + r, y + r), fill=f, outline=o, width=4)
    for x in (56, 94): C(x, 62, 11.5, (14, 17, 26, 255), (88, 100, 128, 255)); C(x, 61.4, 8.4, (58, 66, 88, 255), (104, 118, 150, 255)); C(x, 61.2, 5.2, (44, 50, 70, 255))
    d.rounded_rectangle(s(27.4, 33, 36.6, 55), 2 * S, fill=(14, 17, 26, 255)); d.rounded_rectangle(s(21, 39.4, 43, 48.6), 2 * S, fill=(14, 17, 26, 255)); d.rounded_rectangle(s(28.4, 34, 35.6, 54), 1.6 * S, fill=(70, 80, 104, 255)); d.rounded_rectangle(s(22, 40.4, 42, 47.6), 1.6 * S, fill=(70, 80, 104, 255))
    for x, y in ((118, 33.5), (118, 54.5), (107.5, 44), (128.5, 44)): C(x, y, 6.2, (12, 15, 24, 255)); C(x, y - .4, 5.5, (64, 73, 96, 255), (112, 126, 158, 255))
    for x in (64, 86): d.rounded_rectangle(s(x - 4.4, 32, x + 4.4, 36.6), 2.2 * S, fill=(92, 104, 132, 255))
    d.rounded_rectangle(s(69.5, 40, 80.5, 45), 2.4 * S, fill=(0, 150, 255, 235))
    geo = dict(X=(107.5, 44, 6), B=(128.5, 44, 6), Y=(118, 33.5, 6), A=(118, 54.5, 6), LB=(33, 24, 0), RB=(117, 24, 0), LT=(33, 6.5, 0), RT=(117, 6.5, 0), DP=(32, 44, 11), LS=(56, 62, 11), RS=(94, 62, 11), BACK=(64, 34.3, 0), START=(86, 34.3, 0)); geo["LB"] = (33, 16.5, 0); geo["RB"] = (117, 16.5, 0); return im, geo

def signs():
    out = []
    for i in range(4):
        im = Image.new("RGBA", (72, 72), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = ((238, 150, 196, 255), (110, 224, 178, 255), (134, 176, 250, 255), (250, 128, 120, 255))[i]
        if i == 0: d.rounded_rectangle((15, 15, 57, 57), 3, outline=c, width=7)
        if i == 1: d.line([(36, 12), (61, 55), (11, 55), (36, 12), (48, 32)], fill=c, width=7, joint="curve")
        if i == 2: d.line((15, 15, 57, 57), fill=c, width=8); d.line((57, 15, 15, 57), fill=c, width=8)
        if i == 3: d.ellipse((12, 12, 60, 60), outline=c, width=7)
        out.append(im)
    return out

if __name__ == "__main__":
    f, fg = keyboard(*full()); l, lg = keyboard(*laptop()); p, pg = controller(); sg = signs()
    write_sffv2(os.path.join(ROOT, "data/arena/setup.sff"), [(1, 0, f, 0, 0), (1, 1, l, 0, 0), (2, 0, p, 0, 0)] + [(3, i, im, 36, 36) for i, im in enumerate(sg)])
    num = lambda t: ", ".join(f"{v:g}" for v in t); tab = lambda g: "{ " + ", ".join(f"['{k}'] = {{ {num([round(q, 2) for q in v])} }}" for k, v in g.items()) + " }"
    open(os.path.join(ROOT, "data/arena/setup_keys.lua"), "w").write("-- Where the keys and buttons are on the pictures in setup.sff, in screen units. Made by tools/setupforge.py.\nreturn {\n\tscale = %g,\n\tfull = { w = %g, h = %g, keys = %s },\n\tlaptop = { w = %g, h = %g, keys = %s },\n\tpad = { w = 150, h = 104, keys = %s },\n}\n" % (S, f.width / S, f.height / S, tab(fg), l.width / S, l.height / S, tab(lg), tab(pg)))
    print("setup.sff", f.size, l.size, p.size)
    if "--preview" in sys.argv:
        o = Image.new("RGB", (max(f.width, l.width + p.width) + 40, f.height + max(l.height, p.height) + 60), (12, 16, 30)); o.paste(f, (20, 20), f); o.paste(l, (20, f.height + 40), l); o.paste(p, (l.width + 40, f.height + 40), p); [o.paste(s, (l.width + 40 + i * 80, 30 + f.height + p.height - 60), s) for i, s in enumerate(sg)]; o.resize((o.width // 2, o.height // 2), Image.LANCZOS).save(sys.argv[sys.argv.index("--preview") + 1])
