"""QuantumAI Arena — HD drawing helpers.

The procedural art tools (stageforge, brawlforge, uiforge) describe their
pictures in game units (a 240-unit-tall screen). HD draws the same shapes at
S pixels per unit, so the art is native at 1080p (S = 4.5: 240 x 4.5 = 1080);
the stage / motif then shows each sprite at 1/S ("scalestart" on a BG).

  img = HD.new(w, h, fill)            # an image w x h units big (w*S x h*S pixels)
  d = HD.draw(img)                    # ImageDraw-like; coordinates in units
  d = HD.ldraw(img)                   # same, alpha-composited per primitive (LDraw)
  img.filter(HD.blur(r))              # blur radius in units
  HD.font(path, size)                 # a font whose size is in units
"""
from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 4.5   # pixels per game unit (1080p)

def _scale_xy(xy):
    if isinstance(xy, (list, tuple)):
        if len(xy) and isinstance(xy[0], (list, tuple)):
            return [(p[0] * S, p[1] * S) for p in xy]
        return [v * S for v in xy]
    return xy

class _Font:
    """A unit-sized font; HD.draw scales it at draw time."""
    def __init__(self, path, size):
        self.path, self.size = path, size
        self.pil = ImageFont.truetype(path, max(1, int(round(size * S))))

def _w(k):
    if "width" in k and k["width"]:
        k["width"] = max(1, int(round(k["width"] * S)))
    if "radius" in k and k["radius"]:
        k["radius"] = k["radius"] * S
    if "font" in k and isinstance(k["font"], _Font):
        k["font"] = k["font"].pil
    elif "font" in k and hasattr(k["font"], "size") and hasattr(k["font"], "path"):
        try:
            k["font"] = ImageFont.truetype(k["font"].path, max(1, int(round(k["font"].size * S))))
        except Exception:
            pass
    return k

class _Draw:
    def __init__(self, img, composite):
        self.img, self.composite = img, composite

    def _do(self, fn):
        if self.composite:
            layer = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
            fn(ImageDraw.Draw(layer))
            self.img.alpha_composite(layer)
        else:
            fn(ImageDraw.Draw(self.img))

    def line(self, xy, **k):
        self._do(lambda d: d.line(_scale_xy(xy), **_w(k)))
    def rectangle(self, xy, **k):
        self._do(lambda d: d.rectangle(_scale_xy(xy), **_w(k)))
    def rounded_rectangle(self, xy, **k):
        self._do(lambda d: d.rounded_rectangle(_scale_xy(xy), **_w(k)))
    def ellipse(self, xy, **k):
        self._do(lambda d: d.ellipse(_scale_xy(xy), **_w(k)))
    def polygon(self, xy, **k):
        self._do(lambda d: d.polygon(_scale_xy(xy), **_w(k)))
    def arc(self, xy, start, end, **k):
        self._do(lambda d: d.arc(_scale_xy(xy), start, end, **_w(k)))
    def point(self, xy, fill=None):
        # a point is a 1-unit dot
        pts = xy if isinstance(xy, list) else [xy]
        r = S / 2
        self._do(lambda d: [d.ellipse([p[0] * S - r, p[1] * S - r, p[0] * S + r, p[1] * S + r], fill=fill) for p in pts])
    def text(self, xy, text, **k):
        self._do(lambda d: d.text((xy[0] * S, xy[1] * S), text, **_w(k)))
    def textlength(self, text, font=None):
        f = font.pil if isinstance(font, _Font) else font
        return ImageDraw.Draw(self.img).textlength(text, font=f) / S

class HD:
    S = S

    @staticmethod
    def new(w, h, fill=(0, 0, 0, 0)):
        return Image.new("RGBA", (int(round(w * S)), int(round(h * S))), fill)

    @staticmethod
    def draw(img):
        return _Draw(img, False)

    @staticmethod
    def ldraw(img):
        return _Draw(img, True)

    @staticmethod
    def blur(r):
        return ImageFilter.GaussianBlur(r * S)

    @staticmethod
    def font(path, size):
        return _Font(path, size)

    @staticmethod
    def px(v):
        return int(round(v * S))
