"""YouTube thumbnails (1280x720 JPG) for long videos, from the "thumbnails" specs of a script.json.

Style (channel/editorial-rules.md "Titles and thumbnails"): Anton font, electric yellow accent,
red marker on the key detail, soft shadow, subject visible, nothing in the bottom-right corner.
Never the same image twice in one set (checked here).

Spec types:
- {"type": "photo", "image": path, "crop": [l,t,r,b]?, "place": "full"|"right", "fade_left": 0.6?,
   "lines": [[text, color, size, [x, y]], ...], "ring": [x, y, r]?, "arrow": [[x1,y1],[x2,y2]]?,
   "ring_rel": [fx, fy, r, dx, dy]?  (place "right": ring at a fraction of the placed photo)}
- {"type": "cards", "title": [text, color, size], "cards": [[label, color], ...]}  (red cards glow)
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
FONT = str(ROOT / "assets/fonts/Anton-Regular.ttf")
W, H = 1280, 720
BG, PANEL = (12, 17, 28), (22, 32, 51)
COLORS = {"yellow": (255, 230, 0), "white": (245, 245, 245), "cyan": (0, 200, 255), "red": (255, 59, 48)}


def _f(size):
    return ImageFont.truetype(FONT, size)


def _grade(img, sat=1.35, con=1.15):
    return ImageEnhance.Contrast(ImageEnhance.Color(img).enhance(sat)).enhance(con)


def _vignette(img, strength=170):
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).ellipse((-W * 0.25, -H * 0.35, W * 1.25, H * 1.35), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(160)).point(lambda v: 255 - int((255 - v) * strength / 255))
    return Image.composite(img, Image.new("RGB", img.size, (0, 0, 0)), m)


def _left_dark(img, until=0.6):
    m = Image.new("L", (img.width, 1))
    for x in range(img.width):
        m.putpixel((x, 0), int(235 * max(0.0, 1 - x / (img.width * until)) ** 0.8))
    return Image.composite(Image.new("RGB", img.size, BG), img, m.resize(img.size))


def _glow(base, draw_fn, color, radius=22, passes=2):
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer))
    halo = Image.new("RGBA", base.size, color + (0,))
    halo.putalpha(layer.getchannel("A").filter(ImageFilter.GaussianBlur(radius)))
    out = base.convert("RGBA")
    for _ in range(passes):
        out = Image.alpha_composite(out, halo)
    return Image.alpha_composite(out, layer).convert("RGB")


def _text(base, xy, s, size, fill, anchor="la"):
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((xy[0] + 6, xy[1] + 8), s, font=_f(size), fill=(0, 0, 0, 230), anchor=anchor)
    out = Image.alpha_composite(base.convert("RGBA"), sh.filter(ImageFilter.GaussianBlur(8)))
    ImageDraw.Draw(out).text(xy, s, font=_f(size), fill=fill, anchor=anchor)
    return out.convert("RGB")


def _ring(d, x, y, r):
    d.ellipse((x - r, y - r, x + r, y + r), outline=COLORS["red"] + (255,), width=13)


def _arrow(d, a, b):
    red = COLORS["red"] + (255,)
    d.line((tuple(a), tuple(b)), fill=red, width=15)
    ang, L = math.atan2(b[1] - a[1], b[0] - a[0]), 46
    d.polygon([tuple(b), (b[0] - L * math.cos(ang - 0.5), b[1] - L * math.sin(ang - 0.5)),
               (b[0] - L * math.cos(ang + 0.5), b[1] - L * math.sin(ang + 0.5))], fill=red)


def _photo(spec):
    src = Image.open(ROOT / spec["image"]).convert("RGB")
    if spec.get("crop"):
        src = src.crop(tuple(spec["crop"]))
    if spec.get("place", "full") == "full":
        img = _vignette(_grade(ImageOps.fit(src, (W, H), Image.LANCZOS, centering=(0.5, 0.45))))
        if spec.get("fade_left"):
            img = _left_dark(img, spec["fade_left"])
        origin, size = (0, 0), (W, H)
    else:  # "right": photo at full height on the right, fading into the background on its left
        lw = int(src.width * H / src.height)
        px = W - lw + 40
        ph = _grade(src.resize((lw, H), Image.LANCZOS), sat=1.25, con=1.35)
        fade = Image.new("L", (lw, 1))
        for x in range(lw):
            fade.putpixel((x, 0), int(255 * min(1.0, x / 260) ** 1.4))
        img = Image.new("RGB", (W, H), BG)
        img.paste(ph, (px, 0), fade.resize((lw, H)))
        img = _vignette(img, 150)
        origin, size = (px, 0), (lw, H)

    def marks(d):
        if spec.get("ring"):
            _ring(d, *spec["ring"])
        if spec.get("ring_rel"):
            fx, fy, r, dx, dy = spec["ring_rel"]
            _ring(d, origin[0] + int(fx * size[0]) + dx, origin[1] + int(fy * size[1]) + dy, r)
        if spec.get("arrow"):
            _arrow(d, *spec["arrow"])

    img = _glow(img, marks, (0, 0, 0), radius=8)
    for text, color, sz, xy in spec.get("lines", []):
        img = _text(img, tuple(xy), text, sz, COLORS[color])
    return img


def _cards(spec):
    img = Image.new("RGB", (W, H), BG)
    cards = spec["cards"]
    bw, gap, y0 = 240, 40, 360
    x0 = (W - (len(cards) * bw + (len(cards) - 1) * gap)) // 2

    def draw(d, only):
        for i, (label, color) in enumerate(cards):
            if i not in only:
                continue
            x, c = x0 + i * (bw + gap), COLORS[color] + (255,)
            d.rounded_rectangle((x, y0, x + bw, y0 + bw), 26, fill=PANEL + (255,), outline=c, width=10)
            d.text((x + bw // 2, y0 + bw // 2 + 4), label, font=_f(140), fill=c, anchor="mm")

    calm = [i for i, c in enumerate(cards) if c[1] != "red"]
    hot = [i for i, c in enumerate(cards) if c[1] == "red"]
    img = _glow(img, lambda d: draw(d, calm), COLORS["cyan"], radius=14, passes=1)
    img = _glow(img, lambda d: draw(d, hot), COLORS["red"], radius=34, passes=3)
    text, color, sz = spec["title"]
    return _text(img, (W // 2, 170), text, sz, COLORS[color], anchor="mm")


def make_thumbnails(specs, out_dir: Path):
    """Write thumb_A.jpg, thumb_B.jpg... Returns the paths. Refuses an image used twice."""
    used = [s["image"] for s in specs if s.get("image")]
    dup = {u for u in used if used.count(u) > 1}
    if dup:
        raise ValueError(f"Same image in several thumbnails (never reuse one): {', '.join(dup)}")
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for letter, spec in zip("ABCDEFGH", specs):
        img = _photo(spec) if spec["type"] == "photo" else _cards(spec)
        p = out_dir / f"thumb_{letter}.jpg"
        img.save(p, quality=92)
        if p.stat().st_size > 2_000_000:
            img.save(p, quality=80)
        paths.append(p)
    return paths
