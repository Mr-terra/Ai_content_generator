import json
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageEnhance, ImageFont

from src import subtitles
from src.clips import footage_filter, probe
from src.images import open_rgb

PUNCH_EVERY = 2.0  # seconds: alternate a punch-in zoom so the picture changes at least every 2 s
PUNCH = 1.07       # punch-in factor
HOOK_TIME = 2.0    # seconds the hook text stays big in the centre (it is also the cover frame)
# Darkening of the images (user choice "B", from 2027-W02). COLOR, BRIGHTNESS: 1 = untouched;
# VIGNETTE, BOTTOM: strength of the shade, 0 = none
IMG_COLOR = 0.90
IMG_BRIGHTNESS = 0.85
IMG_VIGNETTE = 0.40
IMG_BOTTOM = 0.30
SHORT_LUFS = -14.0  # narration loudness of a Short: platforms turn loud videos down, never quiet ones up
ROOT = Path(__file__).resolve().parents[1]


def _cover(img, w, h):
    s = max(w / img.width, h / img.height)
    img = img.resize((max(w, round(img.width * s)), max(h, round(img.height * s))), Image.LANCZOS)
    left, top = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((left, top, left + w, top + h))


def _background(path, W, H, zoom):
    bw, bh = round(W * zoom), round(H * zoom)
    if path and Path(path).exists():
        img = _cover(open_rgb(path), bw, bh)
        return _grade(img)
    # No image: dark blueish gradient
    grad = np.linspace(28, 6, bh, dtype=np.float32)[:, None, None] * np.array([0.6, 0.7, 1.0])
    return Image.fromarray(np.broadcast_to(grad, (bh, bw, 3)).astype(np.uint8))


def _shade_mask(W, H):
    """Vignette + darker bottom so subtitles stay readable."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
    vignette = 1 - np.clip((d - 0.55) / 0.9, 0, 1) * IMG_VIGNETTE
    bottom = 1 - np.clip((y / H - 0.5) / 0.5, 0, 1) * IMG_BOTTOM
    return (vignette * bottom)[:, :, None]


def _hook_image(text, W):
    """Big centred hook text (Anton, electric yellow, black outline), RGBA."""
    from PIL import ImageDraw
    lines = text.upper().split("|") if "|" in text else [text.upper()]
    size = 190
    while True:
        f = ImageFont.truetype(str(ROOT / "assets/fonts/Anton-Regular.ttf"), size)
        widths = [f.getbbox(l)[2] for l in lines]
        if max(widths) <= W * 0.86 or size <= 90:
            break
        size -= 10
    lh = int(size * 1.12)
    img = Image.new("RGBA", (W, lh * len(lines) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, (l, w) in enumerate(zip(lines, widths)):
        d.text(((W - w) // 2, 10 + i * lh), l, font=f, fill=(255, 230, 0, 255),
               stroke_width=10, stroke_fill=(0, 0, 0, 255))
    return img


def _lufs(path):
    """Integrated loudness (LUFS), FFmpeg ebur128."""
    r = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    return float(r.stderr.rsplit("I:", 1)[1].split("LUFS")[0])


def music_cue(music, cfg):
    """Script "music" ("Artist - Title" or {"track", "start", "db"}) -> dict, None without music.
    Missing: config "music" (default track of every Short). `false` in the script: no music."""
    m = cfg.get("music") if music is None else music
    if not m:
        return None
    m = {"track": m} if isinstance(m, str) else dict(m)
    path = Path(m["track"])
    m["path"] = path if path.suffix else Path("assets/music") / (m["track"] + ".mp3")
    if not m["path"].exists():
        raise FileNotFoundError(f"music track not found: {m['path']}")
    return m


def archive_piece(src, start, duration, db, tmp):
    """Archive sound cut, brought to the loudness of the voice (+ db), faded: stereo array at 48 kHz.
    Shorter than asked if the source ends before; None if there is nothing to hear."""
    cut, out = Path(tmp) / "cut.wav", Path(tmp) / "piece.wav"
    run = lambda *a: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True, capture_output=True)
    run("-ss", f"{start:.3f}", "-t", f"{duration:.3f}", "-i", str(src), "-vn", "-ac", "2", "-ar", "48000",
        "-c:a", "pcm_f32le", str(cut))
    length = sf.info(str(cut)).duration
    level = _lufs(cut) if length >= 0.5 else -70.0
    if not level > -60:  # silence, "nan" included
        return None
    run("-i", str(cut), "-af", f"volume={SHORT_LUFS + db - level:.2f}dB,alimiter=limit=0.8:level=false,"
        f"afade=t=in:d=0.04,afade=t=out:st={length - 0.12:.3f}:d=0.12", "-c:a", "pcm_f32le", str(out))
    return sf.read(out, dtype="float32")[0]


LOOP_FADE = 2.0  # seconds


def _loop_bed(x, n, k):
    """First n samples of the music, made to loop: what follows the end fades out over the first k samples,
    so a replayed Short goes on without a gap or a jump in the music."""
    k = min(k, len(x) - n, n)
    bed = x[:n].copy()
    if k > 0:
        a = np.linspace(0, np.pi / 2, k, dtype=np.float32)[:, None]
        bed[:k] = bed[:k] * np.sin(a) + x[n:n + k] * np.cos(a)
    return bed


def audio_mix(narration_wav, sfx_wav, music, cfg, work):
    """FFmpeg inputs (numbered from 1, input 0 is the picture) and filter graph -> [a].

    Voice at SHORT_LUFS; music `music_db` LU under it (config, plus the script's "db"), carved where
    the voice sits and ducked while it speaks, as in the long videos; sound effects on top.
    <work>/archive.wav (archive sounds in the voice's silences, already levelled) is ducked for like the voice."""
    total = sf.info(str(narration_wav)).duration
    inputs = ["-i", str(narration_wav)]
    voice = f"[1:a]volume={SHORT_LUFS - _lufs(narration_wav):.2f}dB,aresample=48000,aformat=channel_layouts=stereo"
    graph, mix = [voice + (",asplit=2[v][sc]" if music else "[v]")], ["[v]"]
    if music:
        bed = Path(work) / "music.wav"  # the part heard, so that its level is measured on that part
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", str(music["path"]),
                        "-t", f"{total + LOOP_FADE:.3f}", "-ar", "48000", "-ac", "2", "-c:a", "pcm_f32le",
                        "-af", f"atrim=start={music.get('start', 0)},asetpts=PTS-STARTPTS", str(bed)], check=True)
        x, sr = sf.read(bed, dtype="float32")
        sf.write(bed, _loop_bed(x, round(total * sr), round(LOOP_FADE * sr)), sr, subtype="FLOAT")
        gain = SHORT_LUFS + cfg.get("music_db", -14) + music.get("db", 0) - _lufs(bed)
        inputs += ["-i", str(bed)]
        graph += [f"[2:a]volume={gain:.2f}dB,equalizer=f=2500:t=q:w=1.0:g=-5,equalizer=f=1000:t=q:w=1.0:g=-2[mb]",
                  "[mb][sc]sidechaincompress=threshold=0.02:ratio=4:attack=40:release=700[m]"]
        mix.append("[m]")
    if sfx_wav:
        inputs += ["-i", str(sfx_wav)]
        graph.append(f"[{len(mix) + 1}:a]anull[s]")
        mix.append("[s]")
    archive = Path(work) / "archive.wav"
    if archive.exists():
        inputs += ["-i", str(archive)]
        graph[0] = (f"{voice}[nv];[{len(mix) + 1}:a]anull[ar];[nv][ar]amix=inputs=2:duration=first:normalize=0"
                    + (",asplit=2[v][sc]" if music else "[v]"))
    graph.append(f"{''.join(mix)}amix=inputs={len(mix)}:duration=first:normalize=0,alimiter=limit=0.89:level=false[a]")
    return inputs, ";".join(graph)


def remix(video, music, cfg, sfx=False, out=None):
    """New sound (voice + music + effects) on a Short already rendered; the picture is copied as it is."""
    video = Path(video)
    work, out = video.parent, Path(out or video)
    fx = work / "sfx.wav" if sfx else None
    inputs, graph = audio_mix(work / "narration.wav", fx, music_cue(music, cfg), cfg, work)
    tmp = out.with_name(out.stem + "_tmp.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), *inputs, "-filter_complex", graph,
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    str(tmp)], check=True)
    tmp.replace(out)


def shorts_sfx(scenes, hook_text):
    """Sound design of a Short: an impact under the hook, and a whoosh only on the scenes marked
    "whoosh": true (the mini-twist; 1-2 per Short at most), never on every cut."""
    events = [(0.0, "impact", 3)] if hook_text else []  # Shorts voice is louder (-14 LUFS)
    events += [(sc["start"], "soft_whoosh", 3) for sc in scenes[1:] if sc.get("whoosh")]
    for sc in scenes:  # sounds placed by the animated scenes (self.sfx)
        side = Path(sc["clip"]).with_suffix(".sfx.json") if sc.get("clip") else None
        if side and side.exists():
            events += [(sc["start"] + t, name, db + 3) for t, name, db in json.loads(side.read_text(encoding="utf-8"))]
    return events


class _Clip:
    """Frames of an animated scene or of archive footage, in order (the last one is held if the clip is short)."""

    def __init__(self, path, W, H, fps, start=0.0, vf=None):
        self.size, self.n = (W, H), W * H * 3
        self.p = subprocess.Popen(["ffmpeg", "-v", "quiet", "-ss", f"{start:.3f}", "-i", str(path), "-vf",
                                   f"{vf or f'scale={W}:{H}'},fps={fps}", "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.last = None

    def next(self):
        raw = self.p.stdout.read(self.n)
        if len(raw) == self.n:
            self.last = Image.frombytes("RGB", self.size, raw)
        elif self.last is None:
            raise RuntimeError("unreadable clip")
        return self.last.copy()

    def close(self):
        self.p.stdout.close()
        self.p.wait()


def _picture_starts(images, words, duration):
    """Second at which each picture of a scene appears: on its "cue" word, else evenly spread."""
    out, k = [0.0], 0
    norm = lambda w: "".join(c for c in w.lower() if c.isalnum())
    for i, (_, cue) in enumerate(images[1:], 1):
        t = duration * i / len(images)
        if cue:
            hit = next((j for j in range(k, len(words)) if norm(words[j][0]).startswith(norm(cue))), None)
            if hit is None:
                print(f"  [!] images: cue word {cue!r} not found, even split used")
            else:
                t, k = words[hit][1], hit + 1
        out.append(max(t, out[-1] + 0.5))
    if out[-1] > duration - 0.5 and len(out) > 1:
        print("  [!] images: last picture shown less than 0.5 s")
    return out


def _grade(img):
    img = ImageEnhance.Color(img).enhance(IMG_COLOR)        # desaturated colors
    return ImageEnhance.Brightness(img).enhance(IMG_BRIGHTNESS)  # darker image


def _footage(p, sc, n, size):
    """Prepare the archive clip shown as picture n of a scene (dict from src/clips.py footage)."""
    length = (sc["cuts"] + [sc["duration"]])[n + 1] - sc["cuts"][n]
    left = probe(p["path"]) - p["start"]
    if left < length - 0.05:
        print(f"  [!] {p['path'].name}: only {left:.1f} s after {p['start']:.1f} s for {length:.1f} s on screen "
              "(last frame held)")
    return {**p, "vf": footage_filter(p["path"], p["start"], length, size, p["focus"])}


def render(scenes, narration_wav, out_path, cfg, hook_text=None, sfx=False, music=None):
    W, H, fps, zoom = cfg["width"], cfg["height"], cfg["fps"], cfg["zoom"]
    try:
        font = ImageFont.truetype(cfg["font"], cfg["font_size"])
    except OSError:
        print(f"  [!] Font not found: {cfg['font']}, falling back to Arial Bold")
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", cfg["font_size"])
    mask = _shade_mask(W, H)

    # Prepare backgrounds and subtitle timing
    t0 = 0.0
    for sc in scenes:
        sc["start"] = t0
        t0 += sc["duration"]
        voice = sc["duration"] - sc.get("sound", 0.0)  # an archive sound plays after the narration
        words = sc.get("words") or subtitles.proportional_words(sc["text"], voice)
        if not sc.get("clip"):
            sc["cuts"] = _picture_starts(sc["images"], words, sc["duration"])
            sc["bgs"] = [_footage(p, sc, n, (W, H)) if isinstance(p, dict) else _background(p, W, H, zoom)
                         for n, (p, _) in enumerate(sc["images"])]
        sc["subs"] = subtitles.build(words, sc["start"], sc["start"] + voice, font, cfg, W, H)
        if sc.get("caption"):
            sc["subs"] += subtitles.build(subtitles.proportional_words(sc["caption"], sc["sound"]),
                                          sc["start"] + voice, sc["start"] + sc["duration"], font, cfg, W, H)

    wav = None
    if sfx:
        from src import sfx as fx
        wav = Path(out_path).with_name("sfx.wav")
        fx.write(shorts_sfx(scenes, hook_text), t0, wav)
    inputs, graph = audio_mix(narration_wav, wav, music_cue(music, cfg), cfg, Path(out_path).parent)
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
           *inputs, "-filter_complex", graph, "-map", "0:v", "-map", "[a]"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", str(out_path)]

    hook = _hook_image(hook_text, W) if hook_text else None
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    si, clip, shown = 0, None, None  # shown: (scene, picture) of the archive clip being read
    for f in range(round(t0 * fps)):
        t = f / fps
        while si < len(scenes) - 1 and t >= scenes[si + 1]["start"]:
            si += 1
            if clip:
                clip.close()
                clip = None
        sc = scenes[si]
        if sc.get("clip"):  # animation: shown as it is (it has its own motion and safe area)
            clip = clip or _Clip(sc["clip"], W, H, fps)
            frame = clip.next()
        else:
            local, cuts = t - sc["start"], sc["cuts"]
            pic = max(n for n, c in enumerate(cuts) if local >= c - 1e-9)
            if clip and shown != (si, pic):
                clip.close()
                clip = None
            bg = sc["bgs"][pic]
        if not sc.get("clip") and isinstance(bg, dict):  # archive footage: its own motion, no zoom
            clip, shown = clip or _Clip(bg["path"], W, H, fps, bg["start"], bg["vf"]), (si, pic)
            arr = np.asarray(_grade(clip.next()), dtype=np.float32) * mask
            frame = Image.fromarray(arr.astype(np.uint8))
        elif not sc.get("clip"):
            local -= cuts[pic]
            p = local / ((cuts[pic + 1] if pic + 1 < len(cuts) else sc["duration"]) - cuts[pic])
            q = p if (si + pic) % 2 == 0 else 1 - p  # alternate zoom in / zoom out
            bw, bh = bg.size
            cw, ch = bw - (bw - W) * q, bh - (bh - H) * q
            k = int(local / PUNCH_EVERY)
            if k % 2:  # punch-in, slightly off-centre, alternating sides
                cw, ch = cw / PUNCH, ch / PUNCH
            dx = (bw - cw) / 2 * (0.5 if (k // 2) % 2 else -0.5) if k % 2 else 0
            left, top = (bw - cw) / 2 + dx, (bh - ch) / 2
            frame = bg.resize((W, H), Image.BILINEAR, box=(left, top, left + cw, top + ch))
            arr = np.asarray(frame, dtype=np.float32) * mask
            frame = Image.fromarray(arr.astype(np.uint8))
        if hook is not None and t < HOOK_TIME:
            a = 1.0 if t < HOOK_TIME - 0.25 else (HOOK_TIME - t) / 0.25
            s = 1.0 + max(0.0, 0.12 * (1 - t / 0.2))  # small pop on the first frames
            hk = hook if s == 1.0 else hook.resize((round(hook.width * s), round(hook.height * s)))
            if a < 1:
                hk = hk.copy()
                hk.putalpha(hk.getchannel("A").point(lambda v: int(v * a)))
            frame.paste(hk, ((W - hk.width) // 2, int(H * 0.36) - hk.height // 2), hk)
        for a, b, img, y in sc["subs"]:
            if a <= t < b:
                frame.paste(img, (0, y), img)
                break
        proc.stdin.write(frame.tobytes())
    if clip:
        clip.close()
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("FFmpeg failed")