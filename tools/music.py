"""Background music: which track plays where.

The stages' and menus' tracks are by Tanner Helland (https://github.com/tannerhelland/free-music),
licensed CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). They are
re-encoded (loudness-normalised to -16 LUFS, Ogg Vorbis q3) into sound/; see
sound/CREDITS.txt. Only his original compositions are used (no covers).

The stage builders call apply() after writing a stage .def, so a rebuilt stage
keeps its music. Run this file to (re)apply everything to the current files:

    python3 tools/music.py
"""
import os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# file in sound/ -> original title (for the credits)
TRACKS = {
    "destiny": "Destiny",
    "dark-knight": "Dark Knight",
    "find-you-march": "Find You (march remix)",
    "syntheticity": "Syntheticity",
    "assault-on-mist-castle": "Assault on Mist Castle",
    "defiance": "Defiance",
    "retribution": "Retribution",
    "king-of-the-desert": "King of the Desert",
    "thugs": "Thugs",
    "reign-of-anarchy": "Reign of Anarchy",
    "march-of-the-zargansk": "March of the Zargansk",
    "ominosity": "Ominosity",
    "unknown": "Unknown",
    "daybreak": "Daybreak",
    "the-forest-awakes": "The Forest Awakes",
    "cyarons-gate": "Cyaron's Gate",
    "fate": "Fate",
    "crossroads": "Crossroads",
    "the-journey": "The Journey (Kroc's Theme)",
    "now-or-never": "Now or Never",
    "faith": "Faith",
    "deeper": "Deeper",
    "tiberian-national-anthem": "Tiberian National Anthem",
    "wild-waters": "Wild Waters",
}

# file in sound/ -> original title, by Kevin MacLeod (incompetech.com), CC BY 4.0. Played by data/arena/tower.lua: the
# choir and drums of the last battle of the story, and the quiet choir behind its cards.
MACLEOD = {
    "magistar": "Magistar",
    "arcadia": "Arcadia",
    "five-armies": "Five Armies",
    "truth-of-the-legend": "Truth of the Legend",
    "all-this": "All This",
    "ascending-the-vale": "Ascending the Vale",
}

# menus (data/arena/system.def [Music])
MOTIF = {
    "title.bgm": "destiny",        # title screen and main menu
    "option.bgm": "destiny",       # same file: keeps playing, no restart
    "replay.bgm": "destiny",
    "select.bgm": "dark-knight",   # character select
    "vs.bgm": "dark-knight",       # same file: carries on into the VS screen
    "victory.bgm": "find-you-march",
}

# stage id (its .def file name) -> track
STAGES = {
    # arcade
    "vault": "ominosity",              # Gates of Gehenna
    "ledger": "syntheticity",          # On the Ledger
    "rooftop": "unknown",              # Event Horizon
    "mempool": "thugs",                # Mempool Station
    "genesis": "retribution",          # Genesis Eruption
    "third-heights": "defiance",       # The Temple
    "eden": "the-forest-awakes",       # Garden of Eden
    "desert": "king-of-the-desert",    # Desert Storm
    "heaven": "daybreak",              # Heaven's Gates
    "sinai": "fate",                   # Mount Sinai
    "babylon": "crossroads",           # Tower of Babylon
    "egypt": "the-journey",            # Sands of Egypt
    "coliseum": "now-or-never",        # Roman Coliseum
    "sodom": "deeper",                 # Sodom & Gomorrah
    "jericho": "tiberian-national-anthem",  # The Walls of Jericho
    "redsea": "wild-waters",           # Splitting The Red Sea
    "ayinsoph": "faith",               # Ayin Soph
    "lilith": "reign-of-anarchy",      # Lilith's Lair
    "cain": "march-of-the-zargansk",   # The Land of Cain
    "ark": "ominosity",                # Noah's Ark
    "frozen": "cyarons-gate",          # Frozen in Time
    "apocalypse": "assault-on-mist-castle",  # Apocalypse Now
    "sands": "crossroads",             # Sands of Time
    "throne": "dark-knight",           # Samael's Throne
    "endtimes": "fate",                # End of Times
    "sheba": "the-journey",            # Land of Sheba
    "bethel": "reign-of-anarchy",      # The Temple and The Calf
    "den": "retribution",              # Samson's Den
    "cush": "king-of-the-desert",      # Land of Cush
    "gath": "tiberian-national-anthem",  # Land of Gath
    "shaul": "all-this",               # King Shaul's Throne
    "revolt": "five-armies",           # Maccabean Revolt
    "palace": "ascending-the-vale",    # King Solomon's Palace
    "agag": "truth-of-the-legend",     # Agag's Defeat
    "prayer": "defiance",              # Samson's Last Prayer
    # brawl
    "skyledger": "cyarons-gate",
    "bastion": "assault-on-mist-castle",
    "canopy": "the-forest-awakes",
    "citadel": "dark-knight",
    "magmacore": "retribution",
    "paperisle": "daybreak",
    "starhull": "syntheticity",
    "neonexchange": "thugs",
    "blockrun": "march-of-the-zargansk",
    "crystalrift": "ominosity",
    "voidterminal": "reign-of-anarchy",
}


def track_path(name):
    return "sound/%s.ogg" % name


def apply(def_path, sid=None):
    """Set bgmusic in a stage .def's [Music] section (no-op for stages without a track)."""
    sid = sid or os.path.splitext(os.path.basename(def_path))[0]
    name = STAGES.get(sid)
    if not name:
        return False
    txt = open(def_path, encoding="utf-8", errors="replace").read()
    new = re.sub(r"(?im)^(\s*bgmusic\s*=).*$", r"\1 " + track_path(name), txt, count=1)
    if "bgmusic" not in txt.lower():
        new = txt.rstrip() + "\n\n[Music]\nbgmusic = %s\nbgmvolume = 100\n" % track_path(name)
    if new != txt:
        open(def_path, "w", encoding="utf-8").write(new)
    return True


def apply_motif(system_def):
    txt = open(system_def, encoding="utf-8").read()
    m = re.search(r"(?ims)^\[Music\]\s*\n(.*?)(?=^\[)", txt)
    body = "".join("%s = %s\n" % (k, track_path(v)) for k, v in MOTIF.items()) + "\n"
    txt = txt[:m.start(1)] + body + txt[m.end(1):]
    open(system_def, "w", encoding="utf-8").write(txt)


def credits():
    lines = ["Music in this folder: Tanner Helland, https://github.com/tannerhelland/free-music",
             "Licence: Creative Commons Attribution 4.0 International (CC BY 4.0),",
             "https://creativecommons.org/licenses/by/4.0/",
             "Changes: re-encoded to Ogg Vorbis and loudness-normalised (-16 LUFS); otherwise unchanged.",
             ""]
    for f, t in TRACKS.items():
        lines.append("%-28s \"%s\" by Tanner Helland (CC BY 4.0)" % (f + ".ogg", t))
    lines += ["", "And six tracks by Kevin MacLeod, https://incompetech.com", "Licence: Creative Commons: By Attribution 4.0, https://creativecommons.org/licenses/by/4.0/",
              "Changes: re-encoded to Ogg Vorbis and loudness-normalised; otherwise unchanged.", ""]
    for f, t in MACLEOD.items():
        lines.append("%-28s \"%s\" by Kevin MacLeod (incompetech.com), CC BY 4.0" % (f + ".ogg", t))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    done = []
    for dp, _, fs in os.walk(os.path.join(ROOT, "stages")):
        for f in fs:
            if f.endswith(".def") and f != "kit.def":
                if apply(os.path.join(dp, f)):
                    done.append(os.path.splitext(f)[0])
    apply_motif(os.path.join(ROOT, "data", "arena", "system.def"))
    open(os.path.join(ROOT, "sound", "CREDITS.txt"), "w").write(credits())
    missing = [s for s in STAGES if s not in done]
    gone = [t for t in set(STAGES.values()) | set(MOTIF.values()) if not os.path.exists(os.path.join(ROOT, track_path(t)))]
    print("stages:", len(done), "missing stage files:", missing, "missing tracks:", gone)
