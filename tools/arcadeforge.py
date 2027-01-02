#!/usr/bin/env python3
"""QuantumAI Arena — arcadeforge: sprites for the Arcade opponent picker (data/arena/arcade.sff).

  python3 tools/arcadeforge.py data/arena

1,0 cell frame · 1,1 selected cell frame · 1,2 "defeated" overlay · 1,3 Random cell
(4 px per unit; cells are 32 units square, drawn at .25).
2,n stage previews (art/stage-previews/<id>.png, 672x378, in STAGES order) · 2,99 Random stage.
Also writes data/arena/arcade_stages.lua (names and .def paths)."""

# the Arcade stages: id, name, .def, a line about it (previews are in-engine shots, art/stage-previews/)
STAGES = [
    ("vault", "Gates of Gehenna", "stages/vault.def", "The gates of hell stand open, lava pouring down the cavern walls."),
    ("ledger", "On the Ledger", "stages/ledger.def", "A web of chains and glowing blocks, the whole network awake."),
    ("rooftop", "Event Horizon", "stages/rooftop.def", "On the edge of a black hole, stars falling into the light."),
    ("mempool", "Mempool Station", "stages/mempool.def", "Late night on the local track. A train is coming in, and the wires are loose."),
    ("genesis", "Genesis Eruption", "stages/genesis.def", "A volcano erupts under a lightning storm: the world being made."),
    ("third-heights", "The Temple", "stages/third-heights/third-heights.def", "The Temple courtyard, as the fire on the altar rises like a lion."),
    ("eden", "Garden of Eden", "stages/eden.def", "The Garden of Eden: the tree of life, golden vines and still water."),
    ("desert", "Desert Storm", "stages/desert.def", "A desert military base as a sandstorm rolls in."),
    ("heaven", "Heaven's Gates", "stages/heaven/heaven.def", "The gates of heaven above the clouds, two angels standing guard."),
    ("sinai", "Mount Sinai", "stages/sinai.def", "The foot of Mount Sinai, the tablets of the Law blazing on the summit."),
    ("babylon", "Tower of Babylon", "stages/babylon.def", "An arena below the Tower of Babylon, behind the blue gates of the city."),
    ("egypt", "Sands of Egypt", "stages/egypt.def", "A pharaoh's arena between the pyramids and the Sphinx."),
    ("coliseum", "Roman Coliseum", "stages/coliseum.def", "The Roman Coliseum, the crowd on its feet for the next fight."),
    ("sodom", "Sodom & Gomorrah", "stages/sodom.def", "The cities burn below; a pillar of salt looks back."),
    ("jericho", "The Walls of Jericho", "stages/jericho.def", "The walls come down at the blast of the trumpets."),
    ("redsea", "Splitting The Red Sea", "stages/redsea.def", "Walls of water on either side as Israel crosses on dry ground."),
    ("ayinsoph", "Ayin Soph", "stages/ayinsoph.def", "The Infinite: a platform before the endless light."),
    ("lilith", "Lilith's Lair", "stages/lilith.def", "Lilith's throne room under the earth, a ring of burning runes."),
    ("cain", "The Land of Cain", "stages/cain.def", "Two altars still smoking, the sheep without a shepherd."),
    ("ark", "Noah's Ark", "stages/ark.def", "The deck in the great flood, a giant climbing out of the sea."),
    ("frozen", "Frozen in Time", "stages/frozen.def", "A dead city under snow, the tanks still where they stopped."),
    ("apocalypse", "Apocalypse Now", "stages/apocalypse.def", "The last train stands over a street of fire and lava."),
    ("sands", "Sands of Time", "stages/sands.def", "Egypt, Rome and a dragon, all under the same sand."),
    ("throne", "Samael's Throne", "stages/throne.def", "A cave of bones and green water, and his chair at the end of it."),
    ("endtimes", "End of Times", "stages/endtimes.def", "The holy city after the last war, the fires still burning."),
    ("sheba", "Land of Sheba", "stages/sheba.def", "The queen's temple above the great dam, incense on every step."),
    ("bethel", "The Temple and The Calf", "stages/bethel.def", "Jeroboam's temple, and the golden calf in front of its doors."),
    ("den", "Samson's Den", "stages/den.def", "Two cracked pillars, wheat in sheaves, and a temple on the hill."),
    ("cush", "Land of Cush", "stages/cush.def", "Temples and steep pyramids on the river, at the end of the day."),
    ("gath", "Land of Gath", "stages/gath.def", "The fortress of the Philistines, its forges lit under a storm."),
    ("shaul", "King Shaul's Throne", "stages/shaul.def", "The hall at Givah: his spear by the throne, and a harp beside it."),
    ("revolt", "Maccabean Revolt", "stages/revolt.def", "The hills of Modiin on fire, and war elephants in the valley below."),
    ("palace", "King Solomon's Palace", "stages/palace.def", "Six steps, twelve gold lions, and the throne everyone came to see."),
    ("agag", "Agag's Defeat", "stages/agag.def", "The last day of the war with Amalek, and one chariot leaving early."),
    ("prayer", "Samson's Last Prayer", "stages/prayer.def", "The house is full. They have stood him between the two pillars."),
]
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
from charforge import write_sffv2

S, C = 4, 32
HERE = os.path.dirname(os.path.abspath(__file__))

def frame(active):
    pad = 12
    img = Image.new("RGBA", (C * S + 2 * pad, C * S + 2 * pad), (0, 0, 0, 0))
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    col = (255, 150, 60, 255) if active else (110, 114, 126, 255)
    d.rectangle([pad, pad, pad + C * S - 1, pad + C * S - 1], outline=col, width=8 if active else 4)
    if active:
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(8)))
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(3)))
    img.alpha_composite(lay)
    if active:
        ImageDraw.Draw(img).rectangle([pad + 5, pad + 5, pad + C * S - 6, pad + C * S - 6], outline=(255, 236, 210, 255), width=2)
    return img, pad, pad

def defeated():
    img = Image.new("RGBA", (C * S, C * S), (6, 6, 10, 190)); d = ImageDraw.Draw(img)
    d.line([(26, 66), (54, 96), (104, 34)], fill=(90, 230, 140, 255), width=12, joint="curve")
    return img, 0, 0

def random_cell():
    img = Image.new("RGBA", (C * S, C * S), (16, 16, 22, 255)); d = ImageDraw.Draw(img)
    for x in range(-C * S, C * S, 16):
        d.line([(x, C * S), (x + C * S, 0)], fill=(30, 30, 44, 255), width=6)
    f = ImageFont.truetype(os.path.join(HERE, "..", "font", "Cinzel", "Cinzel-Black.ttf"), 84)
    d.text((C * S / 2 + 3, C * S / 2 + 4), "?", font=f, fill=(0, 0, 0, 200), anchor="mm")
    d.text((C * S / 2, C * S / 2), "?", font=f, fill=(220, 226, 240, 255), anchor="mm")
    return img, 0, 0

def build(out):
    spr = []
    for n, (img, ax, ay) in enumerate((frame(False), frame(True), defeated(), random_cell())):
        spr.append((1, n, img, ax, ay))
    root = os.path.join(HERE, "..")
    for n, (sid, name, d, blurb) in enumerate(STAGES):
        spr.append((2, n, Image.open(os.path.join(root, "art", "stage-previews", sid + ".png")).convert("RGBA"), 0, 0))
    rs = Image.new("RGBA", (672, 378), (16, 16, 22, 255)); d = ImageDraw.Draw(rs)
    for x in range(-378, 672, 24):
        d.line([(x, 378), (x + 378, 0)], fill=(30, 30, 44, 255), width=10)
    f = ImageFont.truetype(os.path.join(HERE, "..", "font", "Cinzel", "Cinzel-Black.ttf"), 220)
    d.text((339, 199), "?", font=f, fill=(0, 0, 0, 200), anchor="mm"); d.text((336, 189), "?", font=f, fill=(220, 226, 240, 255), anchor="mm")
    spr.append((2, 99, rs, 0, 0))
    write_sffv2(os.path.join(out, "arcade.sff"), spr)
    q = lambda t: '"' + t.replace('"', '\\"') + '"'
    with open(os.path.join(out, "arcade_stages.lua"), "w") as fh:
        fh.write("-- Arcade stage select list. Generated by tools/arcadeforge.py.\nreturn {\n")
        for n, (sid, name, d_, blurb) in enumerate(STAGES):
            fh.write(f"\t{{ id = {q(sid)}, name = {q(name)}, def = {q(d_)}, preview = {n}, blurb = {q(blurb)} }},\n")
        fh.write("}\n")
    print("arcade.sff ->", out)

if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "data/arena")
