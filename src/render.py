import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFont

from src import subtitles
from src.images import open_rgb

PUNCH_EVERY = 2.0  # seconds: alternate a punch-in zoom so the picture changes at least every 2 s
PUNCH = 1.07       # punch-in factor
HOOK_TIME = 2.0    # seconds the hook text stays big in the centre (it is also the cover frame)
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
        img = ImageEnhance.Color(img).enhance(0.7)        # desaturated colors
        img = ImageEnhance.Brightness(img).enhance(0.65)  # darker image
        return img
    # No image: dark blueish gradient
    grad = np.linspace(28, 6, bh, dtype=np.float32)[:, None, None] * np.array([0.6, 0.7, 1.0])
    return Image.fromarray(np.broadcast_to(grad, (bh, bw, 3)).astype(np.uint8))


def _shade_mask(W, H):
    """Vignette + darker bottom so subtitles stay readable."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
    vignette = 1 - np.clip((d - 0.55) / 0.9, 0, 1) * 0.75
    bottom = 1 - np.clip((y / H - 0.5) / 0.5, 0, 1) * 0.45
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


def shorts_sfx(scenes, hook_text):
    """Sound design of a Short: an impact under the hook, and a whoosh only on the scenes marked
    "whoosh": true (the mini-twist; 1-2 per Short at most), never on every cut."""
    events = [(0.0, "impact", 3)] if hook_text else []  # Shorts voice is louder (-14 LUFS)
    events += [(sc["start"], "soft_whoosh", 3) for sc in scenes[1:] if sc.get("whoosh")]
    return events


def render(scenes, narration_wav, out_path, cfg, hook_text=None, sfx=False):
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
        sc["bg"] = _background(sc["image"], W, H, zoom)
        words = sc.get("words") or subtitles.proportional_words(sc["text"], sc["duration"])
        sc["subs"] = subtitles.build(words, sc["start"], sc["start"] + sc["duration"], font, cfg, W, H)

    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
           "-i", str(narration_wav)]
    gain = SHORT_LUFS - _lufs(narration_wav)
    mix, chains = [f"[1:a]volume={gain:.2f}dB,aresample=48000,aformat=channel_layouts=stereo[v]"], ["[v]"]
    if cfg.get("music"):
        cmd += ["-stream_loop", "-1", "-i", cfg["music"]]
        mix.append(f"[{len(chains) + 1}:a]volume={cfg['music_volume']},aresample=48000[m]")
        chains.append("[m]")
    if sfx:
        from src import sfx as fx
        wav = Path(out_path).with_name("sfx.wav")
        fx.write(shorts_sfx(scenes, hook_text), t0, wav)
        cmd += ["-i", str(wav)]
        mix.append(f"[{len(chains) + 1}:a]anull[s]")
        chains.append("[s]")
    mix.append(f"{''.join(chains)}amix=inputs={len(chains)}:duration=first:normalize=0,alimiter=limit=0.89:level=false[a]")
    cmd += ["-filter_complex", ";".join(mix), "-map", "0:v", "-map", "[a]"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", str(out_path)]

    hook = _hook_image(hook_text, W) if hook_text else None
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    si = 0
    for f in range(round(t0 * fps)):
        t = f / fps
        while si < len(scenes) - 1 and t >= scenes[si + 1]["start"]:
            si += 1
        sc = scenes[si]
        p = (t - sc["start"]) / sc["duration"]
        q = p if si % 2 == 0 else 1 - p  # alternate zoom in / zoom out
        bw, bh = sc["bg"].size
        cw, ch = bw - (bw - W) * q, bh - (bh - H) * q
        k = int((t - sc["start"]) / PUNCH_EVERY)
        if k % 2:  # punch-in, slightly off-centre, alternating sides
            cw, ch = cw / PUNCH, ch / PUNCH
        dx = (bw - cw) / 2 * (0.5 if (k // 2) % 2 else -0.5) if k % 2 else 0
        left, top = (bw - cw) / 2 + dx, (bh - ch) / 2
        frame = sc["bg"].resize((W, H), Image.BILINEAR, box=(left, top, left + cw, top + ch))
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
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("FFmpeg failed")