"""Candidate images, archive clips and archive sounds for a query, to choose them before rendering.

Usage: .venv/Scripts/python.exe explore_images.py "source|query" ["source|query" ...]
       source = nasa, pixabay or pexels. Writes output/tests/preview/explore.jpg: one row per query,
       picks 0-5 (the number to put in "image_pick"). Images are cached like make_short.py does.
       source = video or audio (NASA library): lists the results (number for "video_pick" / "audio_pick", title,
       id, duration, description, rights hints). Read channel/media.md before using a sound.
       "frames|query|pick|from-to" (pick 0 and the whole video by default; a local .mp4 instead of the query works):
       downloads the video and writes output/tests/preview/frames.jpg, 24 frames with their second, to choose "start".
"""
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from src.clips import footage_frame, probe
from src.images import fetch_image, fetch_video, open_rgb, search_media

W, H, LABEL, PICKS = 240, 300, 30, 6


def list_media(media, query):
    print(f"{media}: {query}")
    for i, r in enumerate(search_media(query, media)):
        print(f"  {i} {r['title']}\n      {r['id']} | {r['date']} | {r['duration']}\n      {r['description'][:240]}")
        for hint in r["rights"][:6]:
            print(f"      [rights?] {hint[:200]}")


def frames(query, pick="0", span=""):
    video = Path(query) if Path(query).exists() else fetch_video(query, Path("cache/videos"), int(pick))
    end = probe(video)
    a, b = (float(s) for s in span.split("-")) if span else (0.0, end)
    b, cols, n, w, h = min(b, end), 6, 24, 320, 240
    sheet = Image.new("RGB", (w * cols, h * n // cols), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("assets/fonts/Montserrat-ExtraBold.ttf", 20)
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(n):
            at, x, y = a + (b - a) * i / n, i % cols * w, i // cols * h
            if footage_frame(video, at, Path(tmp) / "f.png"):
                im = open_rgb(Path(tmp) / "f.png")
                im.thumbnail((w - 4, h - 30))
                sheet.paste(im, (x + 2, y + 28))
            d.text((x + 6, y + 2), f"{at:.1f} s", font=font, fill=(255, 194, 61))
    out = Path("output/tests/preview/frames.jpg")
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=85)
    print(f"{out}: {video} ({end:.1f} s)")


def main(args):
    sys.stdout.reconfigure(encoding="utf-8")
    if not args:
        sys.exit(__doc__)
    for a in args:
        kind, _, rest = a.partition("|")
        if kind in ("audio", "video"):
            list_media(kind, rest)
        elif kind == "frames":
            frames(*rest.split("|"))
    args = [a for a in args if a.split("|")[0] not in ("audio", "video", "frames")]
    if not args:
        return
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
