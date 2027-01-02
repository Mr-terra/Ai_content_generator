"""Contact sheets of the images a week's scripts will use, to check them before rendering.

Usage: .venv/Scripts/python.exe preview_images.py weeks/YYYY-Www [weeks/... or script.json ...]

For each script: downloads (or reuses from cache) the image of every scene, exactly as
make_short.py would pick it, and writes output/tests/preview/<week>/<script>.jpg: one tile per picture
(scenes with "images" have several: 3a, 3b...; animated scenes show one frame, marked [2D], [3D] or [html])
(archive clips: a frame from the middle of the part used, marked [clip]; archive sounds: one line of text)
with its number, source and query. Check for off-topic images, logos, brands, text and people
presented as the story's real protagonists (channel/media.md), then fix the scene's
image_query / image_pick / image_source and run again.
"""
import json
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from make_short import sound_file
from src.clips import animated, footage, footage_filter, footage_frame, probe, short_clip
from src.images import credit_of, fetch_image, open_rgb
from src.render import _picture_starts
from src.subtitles import proportional_words
from src.voice import strip_markers

TILE_W, TILE_H, LABEL = 360, 640, 70


def sources_of(obj, default):
    s = obj.get("image_source", default)
    return [s] if isinstance(s, str) else list(s)


def spoken_time(sc):
    """Estimated narration length."""
    return max(2.0, len(strip_markers(sc["narration"]).split()) / 2.7)


def clip_frame(clip, sc, e):
    """Frame in the middle of the part of an archive clip shown by picture e of a scene (estimated timing)."""
    pics, voice = sc.get("images") or [sc], spoken_time(sc)
    dur = voice + (sc.get("archive_sound") or {}).get("duration", 2.0) * bool(sc.get("archive_sound"))
    cuts = _picture_starts([(None, p.get("cue")) for p in pics],
                           proportional_words(strip_markers(sc["narration"]), voice), dur) + [dur]
    k = next(n for n, p in enumerate(pics) if p is e)
    length, end = cuts[k + 1] - cuts[k], probe(clip["path"])
    if clip["start"] + length > end:
        print(f"  [!] clip {clip['path'].name}: about {length:.1f} s needed, {end - clip['start']:.1f} s left after start")
    vf = footage_filter(clip["path"], clip["start"], length, (TILE_W, TILE_H), clip["focus"])
    with tempfile.TemporaryDirectory() as tmp:
        for at in (min(clip["start"] + length / 2, end - 0.2), clip["start"]):
            if footage_frame(clip["path"], at, Path(tmp) / "f.png", vf):
                return open_rgb(Path(tmp) / "f.png")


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
        clip = None if kind else footage(e, f"scene {tag}")
        if kind:  # one frame, with an estimated narration length
            text = strip_markers(sc["narration"])
            dur = spoken_time(sc)
            img, res = short_clip(script, sc, dur, proportional_words(text, dur), (cfg["width"], cfg["height"]),
                                  cfg["fps"], still=True)
            src = {"scene3d": "3D", "html": "html"}.get(kind, "2D")
            if "\n" in res:  # failure, or notes ([cue], [safe])
                print(f"  [!] scene {tag}: {res}")
        elif clip:
            img, src = clip["path"], "clip"
            if frame := clip_frame(clip, sc, e):
                out.paste(frame, (x, y + LABEL))
        elif e.get("image"):
            img, src = Path(e["image"]), "local"
        elif e.get("image_query"):
            img = fetch_image(e["image_query"], sources_of(e, sources_of(sc, default)), Path("cache/images"),
                              e.get("image_pick", 0), e.get("image_type", sc.get("image_type", "photo")))
            src = credit_of(img).get("Source", "?").split()[0] if img else "none"
        if img and img.exists() and not clip:
            im = open_rgb(img)
            scale = max(TILE_W / im.width, TILE_H / im.height)
            im = im.resize((int(im.width * scale) + 1, int(im.height * scale) + 1))
            left, top = (im.width - TILE_W) // 2, (im.height - TILE_H) // 2
            out.paste(im.crop((left, top, left + TILE_W, top + TILE_H)), (x, y + LABEL))
        draw.text((x + 8, y + 6), f"{tag} [{src}]", fill=(255, 194, 61), font=font)
        illu = "[illu] " if e.get("image_type", sc.get("image_type")) == "illustration" else ""
        label = sc[kind] if kind else f"{(illu + (e.get('image_query') or ''))[:28]} #{e.get('image_pick', 0)}"
        if clip:
            label = f"{(e.get('video_query') or clip['path'].name)[:20]} @{clip['start']:g}s"
        draw.text((x + 8, y + 36), label, fill=(230, 230, 230), font=font)
        title = credit_of(img).get("Title", "") if img and not kind else ""
        lines.append(f"  {tag} [{src}] {sc[kind] if kind else label if clip else e.get('image_query')!r} -> {title[:80]}")
    for i, sc in enumerate(data["scenes"]):
        if spec := sc.get("archive_sound"):
            try:
                f = sound_file(spec)
                if spec.get("start", 0) + spec.get("duration", 2.0) > probe(f):
                    print(f"  [!] scene {i}: the archive sound goes past the end of {f.name}")
                lines.append(f"  {i} [sound] {spec.get('start', 0)} s + {spec.get('duration', 2.0)} s of "
                             f"{f.name} ({probe(f):.0f} s) -> {credit_of(f).get('Title', 'local file')[:80]}")
            except Exception as err:
                lines.append(f"  [!] {i} [sound] not usable: {err}")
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
