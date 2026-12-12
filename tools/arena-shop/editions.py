"""Edition card art for the Arena Shop (and the NFT's image).

The card is the fighter's portrait tinted exactly the way the game tints the
fighter for that edition (charforge SKINS: Ikemen PalFX color / mul / add),
in a frame with the fighter and edition names.
"""
import json
import os
import urllib.request

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# PalFX (color, mul, add, sinadd) — must match tools/charforge.py SKINS 8 and 9
EDITION_FX = {
    "genesis": dict(color=200, mul=(256, 236, 190), add=(48, 34, 8), glow=(255, 214, 120), frame=(214, 170, 80)),
    "quantum": dict(color=40, mul=(170, 215, 256), add=(10, 40, 90), glow=(120, 200, 255), frame=(150, 110, 255)),
}

def palfx(img, color, mul, add):
    """Ikemen PalFX on an RGBA image: desaturate to color/256, multiply by mul/256, then add."""
    import numpy as np
    a = np.asarray(img.convert("RGBA")).astype("float32")
    rgb, al = a[..., :3], a[..., 3:]
    grey = rgb.mean(axis=2, keepdims=True)
    k = color / 256.0
    rgb = grey + (rgb - grey) * k
    rgb = rgb * (np.array(mul, dtype="float32") / 256.0) + np.array(add, dtype="float32")
    out = np.concatenate([rgb.clip(0, 255), al], axis=2).astype("uint8")
    return Image.fromarray(out, "RGBA")

def _font(root, px, weight="Black"):
    return ImageFont.truetype(os.path.join(root, "font", "Cinzel", f"Cinzel-{weight}.ttf"), px)

def render(root, fighter, edition, fighter_name, edition_name, size=768):
    fx = EDITION_FX[edition]
    W = H = size
    card = Image.new("RGBA", (W, H), (10, 11, 16, 255))
    d = ImageDraw.Draw(card)
    # background: radial glow in the edition colour
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for i in range(18, 0, -1):
        r = int(W * .05 * i)
        gd.ellipse([W // 2 - r, H * 0.42 - r, W // 2 + r, H * 0.42 + r], fill=fx["glow"] + (int(10 + 3 * (18 - i)),))
    card.alpha_composite(glow.filter(ImageFilter.GaussianBlur(30)))
    if edition == "quantum":   # holo scanlines
        for y in range(0, H, 6):
            d.line([(0, y), (W, y)], fill=(120, 200, 255, 18))
    # the fighter, tinted like in game
    src = os.path.join(root, "art", fighter, "portrait.png")
    por = Image.open(src).convert("RGBA")
    por = palfx(por, fx["color"], fx["mul"], fx["add"])
    scale = (H * .80) / por.height
    por = por.resize((int(por.width * scale), int(por.height * scale)), Image.LANCZOS)
    rim = Image.new("RGBA", por.size, fx["glow"] + (0,))
    rim.putalpha(por.getchannel("A").filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * .7)))
    x, y = (W - por.width) // 2, int(H * .06)
    card.alpha_composite(rim, (x, y))
    card.alpha_composite(por, (x, y))
    # bottom plate + names
    plate = Image.new("RGBA", (W, int(H * .24)), (0, 0, 0, 0))
    pd = ImageDraw.Draw(plate)
    for i in range(plate.height):
        pd.line([(0, i), (W, i)], fill=(8, 9, 13, int(235 * min(1, i / (plate.height * .45)))))
    card.alpha_composite(plate, (0, H - plate.height))
    f1, f2 = _font(root, int(W * .075)), _font(root, int(W * .04), "Bold")
    for text, font, yy, col in ((fighter_name.upper(), f1, H * .80, (240, 240, 245)),
                                (edition_name.upper(), f2, H * .895, fx["frame"])):
        tw = d.textlength(text, font=font)
        d.text(((W - tw) / 2, yy), text, font=font, fill=col)
    # frame
    m = int(W * .025)
    d.rounded_rectangle([m, m, W - m, H - m], radius=int(W * .04), outline=fx["frame"] + (255,), width=max(3, W // 160))
    d.rounded_rectangle([m * 2, m * 2, W - m * 2, H - m * 2], radius=int(W * .03), outline=fx["frame"] + (90,), width=max(1, W // 400))
    small = _font(root, int(W * .028), "Bold")
    tag = "QUANTUMAI ARENA"
    d.text(((W - d.textlength(tag, font=small)) / 2, m * 2.6), tag, font=small, fill=(220, 225, 235, 200))
    return card.convert("RGB")

def ipfs_upload(path):
    """Upload + pin a file with Blockfrost IPFS; returns the CID."""
    pid = os.environ.get("BLOCKFROST_IPFS_PROJECT_ID", "")
    if not pid:
        raise SystemExit("Set BLOCKFROST_IPFS_PROJECT_ID to upload to IPFS.")
    boundary = "----arena" + os.urandom(8).hex()
    data = open(path, "rb").read()
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{os.path.basename(path)}\"\r\n"
            f"Content-Type: image/png\r\n\r\n").encode() + data + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request("https://ipfs.blockfrost.io/api/v0/ipfs/add", data=body, method="POST",
                                 headers={"project_id": pid, "Content-Type": f"multipart/form-data; boundary={boundary}"})
    cid = json.load(urllib.request.urlopen(req, timeout=60))["ipfs_hash"]
    pin = urllib.request.Request(f"https://ipfs.blockfrost.io/api/v0/ipfs/pin/add/{cid}", data=b"", method="POST",
                                 headers={"project_id": pid})
    urllib.request.urlopen(pin, timeout=60).read()
    return cid
