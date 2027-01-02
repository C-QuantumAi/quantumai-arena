"""Stores the soft pictures of finished .sff files (glows, fire, smoke) with a palette, the way charforge does for new ones.

  python3 tools/sffslim.py chars/*/*.sff        (files that are already small are left alone)
"""
import io, os, struct, sys
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def slim(path):
    import charforge; from PIL import Image
    d = open(path, "rb").read(); so, n, po, pn, lo, ll = struct.unpack_from("<6I", d, 36); head, nodes, rest = bytearray(d[:so]), bytearray(d[so:so + 28 * n]), d[so + 28 * n:lo]
    links = [struct.unpack_from("<HHHHhhHBBIIHH", nodes, i * 28) for i in range(n)]; first = min([r[9] for r in links if r[10]] or [ll]); out = bytearray(d[lo:lo + first]); new = {}
    for i, r in enumerate(links):
        if not r[10]: continue                   # a linked sprite: points at another one
        if r[9] not in new:
            b = d[lo + r[9]:lo + r[9] + r[10]]
            if r[7] == 12 and b[4:8] == b"\x89PNG" and b[4 + 25] == 6:
                p = charforge._sprite_png(r[0], Image.open(io.BytesIO(b[4:])).convert("RGBA"))
                if len(p) + 4 < len(b): b = struct.pack("<I", len(p)) + p
            new[r[9]] = (len(out), len(b)); out += b
        struct.pack_into("<II", nodes, i * 28 + 16, *new[r[9]])
    if len(out) >= ll: return path, len(d), len(d)
    struct.pack_into("<I", head, 36 + 20, len(out)); tail = d[lo + ll:]; assert not tail, path + ": has a second data block"
    with open(path + ".new", "wb") as f: f.write(head + nodes + rest + out)
    os.replace(path + ".new", path); return path, len(d), os.path.getsize(path)

if __name__ == "__main__":
    a = b = 0
    with Pool(int(os.environ.get("JOBS", "2"))) as pool:
        for p, x, y in pool.imap(slim, sys.argv[1:]): a += x; b += y; print(f"{p}: {x / 1e6:.1f} -> {y / 1e6:.1f} MB", flush=True)
    print(f"all: {a / 1e6:.0f} -> {b / 1e6:.0f} MB")
