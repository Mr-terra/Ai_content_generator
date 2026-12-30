"""Contact sheets of the images a week's scripts will use, to check them before rendering.

Usage: .venv/Scripts/python.exe preview_images.py weeks/YYYY-Www [weeks/... or script.json ...]

For each script: downloads (or reuses from cache) the image of every scene, exactly as
make_short.py would pick it, and writes output/tests/preview/<week>/<script>.jpg: one tile per picture
(scenes with "images" have several: 3a, 3b...; animated scenes show one frame, marked [2D] or [3D])
with its number, source and query. Check for off-topic images, logos, brands, text and people
presented as the story's real protagonists (channel/media.md), then fix the scene's
image_query / image_pick / image_source and run again.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from src.clips import animated, short_clip
from src.images import credit_of, fetch_image, open_rgb
from src.subtitles import proportional_words
from src.voice import strip_markers

TILE_W, TILE_H, LABEL = 360, 640, 70


def sources_of(obj, default):
    s = obj.get("image_source", default)
    return [s] if isinstance(s, str) else list(s)


def sheet(script: Path, cfg):
    data = json.loads(script.read_text(encoding="utf-8-sig"))
    default = sources_of(data, cfg.get("image_sources", ["pixabay", "pexels", "nasa"]))
    tiles = []  # (label, scene, picture entry)
    for i, sc in enumerate(data["scenes"]):
        pics = [sc] if animated(sc) else sc.get("images") or [sc]
        tiles += [(f"{i}{'abcdef'[k] if len(pics) > 1 else ''}", sc, e) for k, e in enumerate(pics)]
    n = len(tiles)
    cols = min(n, 4)
    rows = (n + cols - 1) // cols
    out = Image.new("RGB", (cols * TILE_W, rows * (TILE_H + LABEL)), (20, 20, 20))
    draw = ImageDraw.Draw(out)
    try:
        font = ImageFont.truetype("assets/fonts/Montserrat-ExtraBold.ttf", 20)
    except OSError:
        font = ImageFont.load_default()
    lines = []
    for i, (tag, sc, e) in enumerate(tiles):
        x, y = (i % cols) * TILE_W, (i // cols) * (TILE_H + LABEL)
        img, src, kind = None, "none", animated(sc)
        if kind:  # one frame, with an estimated narration length
            text = strip_markers(sc["narration"])
            dur = max(2.0, len(text.split()) / 2.7)
            img, res = short_clip(script, sc, dur, proportional_words(text, dur), (cfg["width"], cfg["height"]),
                                  cfg["fps"], still=True)
            src = "3D" if kind == "scene3d" else "2D"
            if "\n" in res:  # failure, or notes ([cue], [safe])
                print(f"  [!] scene {tag}: {res}")
        elif e.get("image"):
            img, src = Path(e["image"]), "local"
        elif e.get("image_query"):
            img = fetch_image(e["image_query"], sources_of(e, sources_of(sc, default)), Path("cache/images"),
                              e.get("image_pick", 0), e.get("image_type", sc.get("image_type", "photo")))
            src = credit_of(img).get("Source", "?").split()[0] if img else "none"
        if img and img.exists():
            im = open_rgb(img)
            scale = max(TILE_W / im.width, TILE_H / im.height)
            im = im.resize((int(im.width * scale) + 1, int(im.height * scale) + 1))
            left, top = (im.width - TILE_W) // 2, (im.height - TILE_H) // 2
            out.paste(im.crop((left, top, left + TILE_W, top + TILE_H)), (x, y + LABEL))
        draw.text((x + 8, y + 6), f"{tag} [{src}]", fill=(255, 194, 61), font=font)
        illu = "[illu] " if e.get("image_type", sc.get("image_type")) == "illustration" else ""
        label = sc[kind] if kind else f"{(illu + (e.get('image_query') or ''))[:28]} #{e.get('image_pick', 0)}"
        draw.text((x + 8, y + 36), label, fill=(230, 230, 230), font=font)
        title = credit_of(img).get("Title", "") if img and not kind else ""
        lines.append(f"  {tag} [{src}] {sc[kind] if kind else e.get('image_query')!r} -> {title[:80]}")
    target = Path("output/tests/preview") / script.parent.name / f"{script.stem}.jpg"
    target.parent.mkdir(parents=True, exist_ok=True)
    out.save(target, quality=85)
    print(f"{target}")
    print("\n".join(lines))


def main(args):
    sys.stdout.reconfigure(encoding="utf-8")
    if not args:
        sys.exit(__doc__)
    cfg = json.loads(Path("config.json").read_text(encoding="utf-8"))
    for a in args:
        p = Path(a)
        for s in (sorted(p.glob("*.json")) if p.is_dir() else [p]):
            sheet(s, cfg)


if __name__ == "__main__":
    main(sys.argv[1:])
