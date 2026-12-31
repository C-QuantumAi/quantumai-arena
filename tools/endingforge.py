#!/usr/bin/env python3
"""Arcade endings: chars/<id>/ending.def + ending.sff for every fighter.

When a player clears Arcade mode, the engine plays the storyboard named by the fighter's
[Arcade] ending.storyboard (charforge writes "ending.def"). Each ending is three scenes:
the fighter's portrait over their home stage with two short typed paragraphs, then THE END.

    python3 tools/endingforge.py            # write every fighter's ending
    python3 tools/endingforge.py --preview out_dir   # also save PNG mock-ups of each scene
"""
import os, re, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import charforge
from charforge import write_sffv2
charforge.SPRITE_COLORS = 0          # keep endings in full colour (dark gradients band at 256)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
W, H = 427, 240                   # storyboard localcoord
BG_SCALE = 2                      # background sprite is drawn at 1/2: 854 x 480 pixels
TEXT_X, TEXT_W = 196, 212         # text column (localcoord)
BODY_SC, TITLE_SC = .34, .5       # font scales (fonts are 27 units tall at scale 1)
DELAY = 1.5                       # frames per typed character

ENDINGS = {
    "yosef": ("The last challenger falls, and the walls above the city stand unbroken.",
              "Yosef ben Ephraim sheathes his blade and returns to the watch. The lions on his armour catch the first light. As long as he stands, the city sleeps."),
    "lior": ("Lior folds his wings over the silent Arena. The darkness that came to the gates has been answered.",
             "He returns to his post on the Third Heights, the flaming sword lowered but never put away. Dawn comes, as it always does."),
    "israel": ("Dusk settles over the Old City. Israel stands alone on the wall, knuckles bruised, the Arena behind him.",
               "No crowd, no medal. He watches the lights come on, one window at a time, and keeps watch until morning."),
    "stuntz": ("The cameras keep rolling after the last fall. Super Stuntz walks out of the smoke without a scratch.",
               "The director calls cut. Stuntz asks for one more take. Nobody has ever said no to him."),
    "axis": ("The Vault goes quiet. AXIS logs the final result: every challenger, every frame, every outcome.",
             "Then it does something no assistant was built to do. It saves the record, and calls it a memory."),
    "bulwark": ("The last challenger hits the floor and does not get up. Bulwark walks back to cold storage.",
                "The vault door swings shut behind him with a sound like a closing ledger. Whatever is inside stays safe."),
    "cipher": ("The final key-shard lands. The channel is clear, and Cipher delivers the message no one could intercept.",
               "What it said stays secret. The courier is already gone, moving on to the next delivery."),
    "volt": ("The final bell rings like a market close. Volt has never been this far up on a trade.",
             "He cashes out, books a flight, and is back in the Arena by morning. The market never sleeps, and neither does he."),
    "rossella": ("The ruins are quiet now. Rossella wipes her knives clean and counts the challengers she left behind.",
                 "All of them. She does not wait for applause. By the time anyone looks for her, she is gone."),
    "angel": ("Every eye on every feather closes at once. The Angel of Death has gathered what was owed.",
              "It spreads its black wings over the ruins and is gone, leaving only ash and silence."),
    "sitra": ("The three crowned heads turn as one. The Sitra Achra has fed, and the dead branches of the world grow longer.",
              "But somewhere a light is still burning. The Other Side will be waiting for it."),
    "satan": ("The cathedral burns behind him. The Adversary has taken the Arena.",
              "Yet the victory tastes of ash. Every fire he lights only shows how far he fell, and somewhere above, the host is already gathering."),
    "nephilim": ("The giant lowers his runed greatsword among the broken arches. No challenger is left standing.",
                 "He remembers the world before the flood. He sits down among the stones and waits, as he has always waited."),
    "theodore": ("Mission complete. General Theodore files his report: every hostile neutralised, no losses on his side.",
                 "Then he checks the chamber of his M4 and reports for the next assignment. Retirement can wait."),
    "michael": ("Who is like God? No challenger could answer. Michael lowers his sword over the field.",
                "He returns to the head of the heavenly host. The dragon was cast down once, and the gates will hold."),
    "gabriel": ("The last note of the trumpet fades across the field. Gabriel has delivered the word.",
                "He returns to stand in the Presence and waits for the next message. When it comes, the whole earth will hear it."),
    "raphael": ("The battle is over. Raphael kneels beside the fallen, friend and foe alike, and mends their wounds.",
                "Then he takes up his staff and walks the long road again. Somewhere, a traveller needs a companion."),
    "uriel": ("The judgement has fallen. Uriel stands in the light of his own fire, watching the world turn below.",
              "He returns to his watch over the seasons and the stars. Darkness will come again, and he will answer it."),
    "metatron": ("The scribe closes the record: every bout, every blow, every name, written in lines of light.",
                 "Metatron returns the cube to its place beside the Throne. Nothing in the Arena was ever outside his book."),
    "lilith": ("One by one the circles on the floor go dark. Lilith draws in the last breath of the fight and smiles.",
               "She was here before the first wall was built. She folds her wings of shadow, takes her throne, and waits for someone else to knock."),
    "cain": ("The blade goes back into his belt. The ground drinks what fell on it, and gives him nothing for it, as always.",
             "Cain walks on, east of Eden. No one will lift a hand against him, and no one will ask him to stay."),
    "noah": ("The rain stops. For the first time in forty days there is no sound on the water but the ship itself, breathing.",
             "Noah sets down the hammer and opens the window. He lets the dove go, and he waits. He has always been good at waiting."),
    "ramses": ("The dust settles on the arena, and the scribes are already carving. In stone, he has won before the fight was over.",
             "Ramses crosses the khopeshes on his chest and turns to face the sun. It rises, as it always has, exactly where he told it to."),
    "titus": ("The crowd does not stop for an hour. Titus raises one sword, lowers it, and waits for them to finish.",
             "Rome will build him an arch, and someone will carve this fight on it. He wonders, briefly, how they will draw the other side."),
    "nimrod": ("The bricks go up again before the dust is down. Nimrod counts the courses, and finds one more than yesterday.",
             "He looks up at the tower, then past it. He has hunted everything that walks. He puts an arrow to the string and aims at the sky."),
    "moses": ("The water comes back to where it was. On the far shore, for the first time, no one is giving them orders.",
             "Moses leans on the staff and looks at the mountains ahead. It is eleven days\' walk from here. He has a feeling it will take longer."),
    "david": ("They are singing in the streets already, and they have the number wrong again. David has stopped correcting them.",
             "At night he puts the crown on a chair and takes down the harp. The sling hangs on the nail beside it, where he can reach it."),
    "goliath": ("No one else comes down into the valley. Goliath waits until dark, to be sure, and then he waits a little longer.",
             "He picks up the shield. Somewhere on the far hill a boy is putting a stone into a bag, but it is too far away to see."),
    "samael": ("It is quiet again. Samael turns the sword so that the drop at its point will not fall on anyone by accident.",
             "He opens the list and finds a name he wrote there himself, a long time ago. He looks at it for a while, and closes the book."),
    "shemyaza": ("The broken chains drag behind him up the mountain. Shemyaza stands where two hundred of them once held out their hands.",
             "Snow has covered the place. He says the oath again, out loud, all of it, and waits to hear if anyone answers."),
    "kokabiel": ("He lies on his back on the warm stones and counts. It takes Kokabiel most of the night, and he gets the same number as before.",
             "One of them is out of place. He thinks about it, and decides to leave it there for someone down here to find."),
    "azazel": ("The forge is still warm. Azazel hangs up the sword and starts on the next one before he has thought about who it is for.",
             "Far out in the desert a goat is coming over the dune with a red thread on its horn. He puts out a bowl of water."),
    "armilus": ("They bring him the last crown on a cushion. Armilus puts it on, and it does not fit over the others.",
             "He stands in the empty city until evening. The crack beside his eye is a little longer than it was this morning."),
    "makeda": ("The caravan is loaded before the heat comes up. Makeda walks along it once and touches every animal on the neck.",
             "She still has one question left, folded in her sleeve. She has decided it is a better question than anyone here deserves."),
}

def home_stages():
    out = {}
    for line in open(os.path.join(ROOT, "data", "select.def"), encoding="utf-8"):
        m = re.match(r"\s*([a-z]+)\s*,\s*stages/([^,]+)\.def", line)
        if m and m.group(1) not in out:
            out[m.group(1)] = os.path.basename(m.group(2))
    return out

def font(name, size):
    p = {"body": "font/Open_Sans/OpenSans-Regular.ttf", "title": "font/Cinzel/Cinzel-Black.ttf"}[name]
    return ImageFont.truetype(os.path.join(ROOT, p), size)

def wrap(text, sc, width):
    """Break into lines that fit `width` localcoord units at scale `sc` (font size 27)."""
    f = font("body", 27)
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if f.getlength(t) * sc > width and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines

def background(stage):
    src = os.path.join(ROOT, "art", "stages-hd", stage + ".jpg")
    if not os.path.exists(src):
        src = os.path.join(ROOT, "art", "stages-hd", "vault.jpg")
    im = Image.open(src).convert("RGB")
    bw, bh = W * BG_SCALE, H * BG_SCALE
    r = max(bw / im.width, bh / im.height)
    im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    im = im.crop(((im.width - bw) // 2, (im.height - bh) // 2, (im.width - bw) // 2 + bw, (im.height - bh) // 2 + bh))
    im = ImageEnhance.Brightness(im.filter(ImageFilter.GaussianBlur(3))).enhance(.42)
    # darker panel behind the text column, fading in from the left
    shade = Image.new("L", (bw, bh), 0)
    d = ImageDraw.Draw(shade)
    x0 = (TEXT_X - 30) * BG_SCALE
    for x in range(x0, bw):
        d.line([(x, 0), (x, bh)], fill=min(150, int((x - x0) * 150 / (40 * BG_SCALE))))
    im = Image.composite(Image.new("RGB", (bw, bh), (6, 8, 14)), im, shade)
    return im.convert("RGBA")

def portrait(cid, edition=False):
    p = Image.open(os.path.join(ROOT, "art", cid, *(["edition"] if edition else []), "portrait.png")).convert("RGBA")
    # fade the bottom edge so the portrait sits in the scene
    a = p.getchannel("A")
    fade = Image.new("L", p.size, 255)
    d = ImageDraw.Draw(fade)
    for y in range(p.height - 70, p.height):
        d.line([(0, y), (p.width, y)], fill=int(255 * (p.height - y) / 70))
    from PIL import ImageChops
    p.putalpha(ImageChops.multiply(a, fade))
    return p

def scene_text(name, paras):
    """Lines, y positions and timings for the two text scenes."""
    scenes = []
    for k, para in enumerate(paras):
        lines = wrap(para, BODY_SC, TEXT_W)
        lh = 13
        top = 120 - (len(lines) * lh) // 2 + (10 if k == 0 else 0)
        n = len(para)
        scenes.append({"lines": lines, "top": top, "lh": lh,
                       "end": int(n * DELAY) + 40 + 200})
    return scenes

def write_ending(cid, name, stage, preview_dir=None, edition=False):
    paras = ENDINGS[cid]
    outdir = os.path.join(ROOT, "chars", cid)
    bg, por = background(stage), portrait(cid, edition); out = "ending-edition" if edition else "ending"     # edition: the look of the QuantumAI and Divine Editions
    psc = 214 / por.height                      # portrait about 214 units tall
    write_sffv2(os.path.join(outdir, out + ".sff"),
                [(0, 0, bg, 0, 0), (1, 0, por, 0, por.height)])
    sc = scene_text(name, paras)
    L = []
    L.append(f"; {name} - Arcade ending (tools/endingforge.py). Any button advances the text.\n")
    L.append("[Info]\nname = %s ending\nlocalcoord = %d, %d\n" % (name, W, H))
    L.append(f"[SceneDef]\nspr = {out}.sff\nfont1 = Open_Sans.def\nfont2 = Cinzel_Black.def\nstartscene = 0\n"
             "key.skip = a, b, c, x, y, z, s\nstopmusic = 1\n")
    for k, s in enumerate(sc):
        L.append(f"[Scene {k}]")
        if k == 0:
            L.append("fadein.time = 40\nfadein.col = 0, 0, 0")
            L.append("bgm = sound/faith.ogg\nbgm.loop = 1")
        else:
            L.append("fadein.time = 12\nfadein.col = 0, 0, 0")
        L.append(f"end.time = {s['end']}\nfadeout.time = 16\nfadeout.col = 0, 0, 0\nclearcolor = 0, 0, 0\nlayerall.pos = 0, 0")
        L.append(f"layer0.spr = 0, 0\nlayer0.offset = 0, 0\nlayer0.scale = {1 / BG_SCALE:g}, {1 / BG_SCALE:g}\nlayer0.layerno = 0")
        L.append(f"layer1.spr = 1, 0\nlayer1.offset = 6, {H}\nlayer1.scale = {psc:.4f}, {psc:.4f}\nlayer1.layerno = 1")
        n = 2
        if k == 0:
            L.append(f"layer{n}.text = {name.upper()}\nlayer{n}.font = 2, 0, 1, 238, 196, 92, 255, -1\n"
                     f"layer{n}.offset = {TEXT_X}, {s['top'] - 18}\nlayer{n}.scale = {TITLE_SC}, {TITLE_SC}\n"
                     f"layer{n}.textdelay = 0\nlayer{n}.textwindow = 0, 0, {W}, {H}\nlayer{n}.layerno = 2")
            n += 1
        text = "\\n".join(s["lines"])
        L.append(f"layer{n}.text = {text}\nlayer{n}.font = 1, 0, 1, 236, 240, 250, 255, -1\n"
                 f"layer{n}.offset = {TEXT_X}, {s['top']}\nlayer{n}.scale = {BODY_SC}, {BODY_SC}\n"
                 f"layer{n}.textdelay = {DELAY:g}\nlayer{n}.textspacing = 0, {s['lh'] / BODY_SC - 28:.1f}\n"
                 f"layer{n}.textwindow = {TEXT_X}, 0, {W}, {H}\nlayer{n}.starttime = 24\nlayer{n}.layerno = 2")
        L.append("")
    k = len(sc)
    L.append(f"[Scene {k}]\nfadein.time = 30\nfadein.col = 0, 0, 0\nend.time = 300\nfadeout.time = 60\nfadeout.col = 0, 0, 0\n"
             f"clearcolor = 0, 0, 0\nlayerall.pos = {W // 2}, 0\n"
             f"layer0.text = THE END\nlayer0.font = 2, 0, 0, 238, 196, 92, 255, -1\nlayer0.offset = 0, 116\n"
             f"layer0.scale = .8, .8\nlayer0.textdelay = 0\nlayer0.textwindow = 0, 0, {W}, {H}\n"
             f"layer1.text = Thank you for playing QuantumAI Arena\nlayer1.font = 1, 0, 0, 170, 180, 205, 255, -1\n"
             f"layer1.offset = 0, 140\nlayer1.scale = .3, .3\nlayer1.textdelay = 0\nlayer1.textwindow = 0, 0, {W}, {H}\n"
             f"layer1.starttime = 50\n")
    open(os.path.join(outdir, out + ".def"), "w", encoding="utf-8").write("\n".join(L))
    if preview_dir:
        mock(cid, name, bg, por, psc, sc, preview_dir)

def mock(cid, name, bg, por, psc, sc, outdir):
    """Approximate each scene at 3x so the layout can be checked without the engine."""
    S = 3
    shots = []
    for k, s in enumerate(sc):
        im = bg.resize((W * S, H * S), Image.LANCZOS)
        p = por.resize((round(por.width * psc * S), round(por.height * psc * S)), Image.LANCZOS)
        im.alpha_composite(p, (6 * S, H * S - p.height))
        d = ImageDraw.Draw(im)
        fb, ft = font("body", round(27 * BODY_SC * S)), font("title", round(27 * TITLE_SC * S))
        if k == 0:
            d.text((TEXT_X * S, (s["top"] - 18) * S), name.upper(), font=ft, fill=(238, 196, 92), anchor="ls")
        for i, line in enumerate(s["lines"]):
            d.text((TEXT_X * S, (s["top"] + i * s["lh"]) * S), line, font=fb, fill=(236, 240, 250), anchor="ls")
        shots.append(im)
    sheet = Image.new("RGBA", (W * S, H * S * len(shots)))
    for i, im in enumerate(shots):
        sheet.paste(im, (0, i * H * S))
    sheet.convert("RGB").save(os.path.join(outdir, f"ending_{cid}.jpg"), quality=88)

if __name__ == "__main__":
    import json
    prev = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    only = [a for a in sys.argv[1:] if not a.startswith("--") and a != prev]
    if prev:
        os.makedirs(prev, exist_ok=True)
    homes = home_stages()
    for cid in sorted(ENDINGS):
        if only and cid not in only:
            continue
        spec = json.load(open(os.path.join(ROOT, "specs", cid + ".json")))
        write_ending(cid, spec["name"], homes.get(cid, "vault"), prev)
        if spec.get("edition"): write_ending(cid, spec["name"], homes.get(cid, "vault"), edition=True)
        print(cid, homes.get(cid), os.path.getsize(os.path.join(ROOT, "chars", cid, "ending.sff")))
