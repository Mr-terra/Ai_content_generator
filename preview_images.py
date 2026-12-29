"""Contact sheets of the images a week's scripts will use, to check them before rendering.

Usage: .venv/Scripts/python.exe preview_images.py [--large] weeks/YYYY-Www [weeks/... or script.json ...]

For each script: downloads (or reuses from cache) the image of every scene, exactly as
make_short.py would pick it, and writes output/preview/<week>/<script>.jpg: one tile per scene
with its number, source and query. Check for off-topic images, logos, brands, text and people
presented as the story's real protagonists (channel/media.md), then fix the scene's
image_query / image_pick / image_source and run again.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from src.images import credit_of, fetch_image, open_rgb

# Small tiles keep the sheet cheap to view (fewer image tokens); --large for 360x640.
TILE_W, TILE_H, LABEL = 240, 427, 56


def sources_of(obj, default):
    s = obj.get("image_source", default)
    return [s] if isinstance(s, str) else list(s)


def sheet(script: Path, cfg):
    data = json.loads(script.read_text(encoding="utf-8-sig"))
    default = sources_of(data, cfg.get("image_sources", ["pixabay", "pexels", "nasa"]))
    n = len(data["scenes"])
    cols = min(n, 4)
    rows = (n + cols - 1) // cols
    out = Image.new("RGB", (cols * TILE_W, rows * (TILE_H + LABEL)), (20, 20, 20))
    draw = ImageDraw.Draw(out)
    try:
        font = ImageFont.truetype("assets/fonts/Montserrat-ExtraBold.ttf", 16)
    except OSError:
        font = ImageFont.load_default()
    lines = []
    for i, sc in enumerate(data["scenes"]):
        x, y = (i % cols) * TILE_W, (i // cols) * (TILE_H + LABEL)
        img, src = None, "none"
        if sc.get("image"):
            img, src = Path(sc["image"]), "local"
        elif sc.get("image_query"):
            img = fetch_image(sc["image_query"], sources_of(sc, default), Path("cache/images"),
                              sc.get("image_pick", 0), sc.get("image_type", "photo"))
            src = credit_of(img).get("Source", "?").split()[0] if img else "none"
        if img and img.exists():
            im = open_rgb(img)
            scale = max(TILE_W / im.width, TILE_H / im.height)
            im = im.resize((int(im.width * scale) + 1, int(im.height * scale) + 1))
            left, top = (im.width - TILE_W) // 2, (im.height - TILE_H) // 2
            out.paste(im.crop((left, top, left + TILE_W, top + TILE_H)), (x, y + LABEL))
        draw.text((x + 8, y + 6), f"{i} [{src}]", fill=(255, 194, 61), font=font)
        label = ("[illu] " if sc.get("image_type") == "illustration" else "") + (sc.get("image_query") or "")
        draw.text((x + 8, y + 30), f"{label[:24]} #{sc.get('image_pick', 0)}", fill=(230, 230, 230), font=font)
        title = credit_of(img).get("Title", "") if img else ""
        lines.append(f"  {i} [{src}] {sc.get('image_query')!r} -> {title[:80]}")
    target = Path("output/preview") / script.parent.name / f"{script.stem}.jpg"
    target.parent.mkdir(parents=True, exist_ok=True)
    out.save(target, quality=85)
    print(f"{target}")
    print("\n".join(lines))


def main(args):
    global TILE_W, TILE_H, LABEL
    sys.stdout.reconfigure(encoding="utf-8")
    if "--large" in args:
        args = [a for a in args if a != "--large"]
        TILE_W, TILE_H, LABEL = 360, 640, 70
    if not args:
        sys.exit(__doc__)
    cfg = json.loads(Path("config.json").read_text(encoding="utf-8"))
    for a in args:
        p = Path(a)
        for s in (sorted(p.glob("*.json")) if p.is_dir() else [p]):
            sheet(s, cfg)


if __name__ == "__main__":
    main(sys.argv[1:])
