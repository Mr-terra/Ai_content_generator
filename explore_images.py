"""Candidate images for a query, to pick a better image_query / image_pick before rendering.

Usage: .venv/Scripts/python.exe explore_images.py "source|query" ["source|query" ...]
       source = nasa, pixabay or pexels. Writes output/tests/preview/explore.jpg: one row per query,
       picks 0-5 (the number to put in "image_pick"). Images are cached like make_short.py does.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from src.images import fetch_image, open_rgb

W, H, LABEL, PICKS = 240, 300, 30, 6


def main(args):
    sys.stdout.reconfigure(encoding="utf-8")
    if not args:
        sys.exit(__doc__)
    sheet = Image.new("RGB", (W * PICKS, (H + LABEL) * len(args)), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("assets/fonts/Montserrat-ExtraBold.ttf", 18)
    for r, arg in enumerate(args):
        src, query = arg.split("|", 1)
        y = r * (H + LABEL)
        d.text((4, y + 4), arg, font=font, fill=(255, 194, 61))
        for pick in range(PICKS):
            try:
                path = fetch_image(query, [src], Path("cache/images"), pick)
            except Exception:
                path = None
            if path:
                im = open_rgb(path)
                im.thumbnail((W - 4, H - 4))
                sheet.paste(im, (pick * W + 2, y + LABEL))
            d.text((pick * W + 6, y + LABEL + 2), str(pick), font=font, fill=(255, 0, 0))
    out = Path("output/tests/preview/explore.jpg")
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=80)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1:])
