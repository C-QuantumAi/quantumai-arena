#!/usr/bin/env python3
"""docs/STORY.md from data/arena/story.lua: every chapter of the Story Tower, who fights whom, where, and where it is written.
Run it after changing the story: python3 tools/storydoc.py"""
import os, re, json
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
STR = r"'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\""
un = lambda m: (m[0] or m[1]).replace("\\'", "'").replace('\\"', '"')

def strings(s): return [un(m) for m in re.findall(STR, s)]
def field(b, k):
    m = re.search(r"\b" + k + r" = (?:" + STR + r")", b); return un(m.groups()) if m else None
def table(b, k):
    m = re.search(r"\b" + k + r" = \{(.*?)\n?\t*\}", b, re.S); return strings(m.group(1)) if m else None
def blocks(t, head):
    i = t.index(head) + len(head); out = []; d = 0; q = None; s = None
    while True:
        c = t[i]
        if q:
            if c == "\\": i += 1
            elif c == q: q = None
        elif c in "'\"": q = c
        elif t.startswith("--", i): i = t.index("\n", i)
        elif c == "{":
            d += 1
            if d == 1: s = i
        elif c == "}":
            if d == 0: return out
            d -= 1
            if d == 0: out.append(t[s:i + 1])
        i += 1

def name(c): return json.load(open(os.path.join(ROOT, "specs", c + ".json"), encoding="utf-8"))["name"]
def stages():
    out = {}
    for l in open(os.path.join(ROOT, "data", "select.def"), encoding="utf-8"):
        m = re.match(r"\s*(stages/\S+?\.def)", l)
        if m:
            p = os.path.join(ROOT, m.group(1)); n = re.search(r'^\s*(?:displayname|name)\s*=\s*"?([^"\n;]+)', open(p, encoding="utf-8", errors="replace").read(), re.M)
            out[os.path.basename(p)[:-4]] = n.group(1).strip() if n else m.group(1)
    return out

def main():
    t = open(os.path.join(ROOT, "data", "arena", "story.lua"), encoding="utf-8").read(); st = stages(); L = []
    parts = strings(re.search(r"S\.parts = \{(.*?)\}", t).group(1)); ch = blocks(t, "S.chapters = {")
    L += ["# The story — QuantumAI Arena", "", "This page is written by `tools/storydoc.py` from `data/arena/story.lua`. Change the story there.", "",
          f"**Story Tower** has {len(ch)} chapters in {len(parts)} parts. Two timelines run into each other: the city of the future, and everything that is written in the Torah, the Tanakh, the Talmud and Midrash, and the Zohar.", "",
          "**How the biblical chapters are written:** every one of them names its source on the card before the fight. What the people say and do there follows that source. Two people who never met in the books only meet because the two timelines have run together, and each of them stays who the books say they are. The fighters who are not from the books (AXIS, Bulwark, Cipher, Volt, Yosef ben Ephraim, Lior ben Iftah, Israel, Super Stuntz, Rossella, Shoshana and General Theodore) come from the city of the future.", "",
          "**The last chapter** is three against three in Ayin Soph: Yosef, King David and Moses against Samael, the Sitra Achra and the Angel of Death. Every other chapter is one against one.", "",
          "**What is the story's own:** the city of the future and everybody in it, the marriage of Yosef ben Ephraim to Rossella and Shoshana, their son Noah Eliyahu, and the name Yehoshua for the Messiah, the son of David. The rest of the ending follows the places named on its cards.", ""]
    def cards(title, b):
        L.extend(["## " + title, ""])
        for c in b: L.extend([f"**{field(c, 'title')}** ({field(c, 'src')})", ""]); [L.extend([p, ""]) for p in table(c, "text")]
    cards("Before the first chapter", blocks(t, "S.prologue = {"))
    for i, p in enumerate(parts, 1):
        L += [f"## {'I II III IV V VI VII'.split()[i - 1]}. {p}", ""]
        for n, c in enumerate(ch, 1):
            if int(re.search(r"part = (\d+)", c).group(1)) != i: continue
            who = lambda k: [field(c, k)] if field(c, k) else table(c, k)
            a, b = (" + ".join(name(x) for x in who(k)) for k in ("p1", "p2")); s = field(c, "stage")
            L += [f"### {n}. {field(c, 'title')}", "", f"{a} against {b} · {st.get(s, s)} · *{field(c, 'src')}*", ""]
            for x in table(c, "text"): L += [x, ""]
            if re.search(r"\bafter = \{", c): L += ["After the fight:", ""]; [L.extend([x, ""]) for x in table(c, "after")]
    cards("After the last chapter", blocks(t, "S.epilogue = {"))
    open(os.path.join(ROOT, "docs", "STORY.md"), "w", encoding="utf-8").write("\n".join(L).rstrip() + "\n"); print(len(ch), "chapters")

if __name__ == "__main__": main()
