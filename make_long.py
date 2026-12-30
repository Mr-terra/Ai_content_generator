"""Long videos (16:9, ~8-10 min): voice + Manim animations + a few photos, chapters, captions,
3 thumbnails and an upload folder.

Usage:
  python make_long.py longform/<slug>                     (all steps)
  python make_long.py longform/<slug> --steps anim,assemble
  python make_long.py longform/<slug> --steps anim --only b07 b08 --force
  python make_long.py <copy of the folder> --work <dir>   (corrected version built apart, delivered files untouched)

Inputs in longform/<slug>/ (channel content, stays local):
  script.json : title, description, tags, sources, chapters[{title, blocks[{narration, visual}]}],
                thumbnails (src/thumbnail.py). visual = {"anim": "SceneName"} (class in scenes.py)
                or a photo {"image": path | "image_query": q, "image_source": ..., "caption": ..., "fit": "contain"}
                or a 3D shot {"scene3d": "SceneName"} (Blender, class in scenes3d.py, 5-10 s, 2-3 per video)
                or both {"scene3d": A, "until": "the first digital", "anim": B, "caption": ...}: the 3D shot opens the
                block, then the diagram takes over on those words (B is timed on the whole block; its first
                cues are hidden, what they drew is there)
                or archive footage {"video": path | "video_query": q (NASA), "video_pick": n, "start": s, "caption": ...}
                Optional block keys: "voice" {"exaggeration", "cfg_weight"} (delivery of that block),
                "whoosh": true (a whoosh on the cut into this block: the twist, a big turn; rare),
                "loop": true (the block opens a question, see the pacing check),
                "sfx": [{"cue": "word" | "at": seconds, "sound": "beep", "db": 0}] (src/sfx.py).
                Optional script keys: "music" cues, "music_db", "sfx_auto" (default true: whoosh on the
                chapter cards where a music cue starts, i.e. act changes), "sfx_db", "pinned_comment", "series", "end_screen",
                "shorts" [{"from": "b20", "to": "b21", "title", "hook_text", "description", "hashtags"}].
                Optional "publish" (script and each of its "shorts"): date printed in UPLOAD.md / SHORTS.md.
  scenes.py   : one TimedScene per "anim" (src/manim_kit.py); self.sfx("pop") adds a sound effect
  scenes3d.py : one Scene3D per "scene3d" (src/blender_kit.py), only if the video has 3D shots
Steps: voice -> check (pacing, before the long renders) -> anim (Manim, chapter cards) -> photo (photos
       and footage) -> assemble (video, sound effects, captions .srt, chapters, pacing check) -> thumbs
       -> pack (output/longform/<slug>/upload/: "<title>.mp4", thumbnails, captions, UPLOAD.md)
       -> shorts (9:16 extracts of the best moments, output/longform/<slug>/upload/shorts/)
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from src.clips import NO_BLENDER, blender_clip, blender_exe, has_scene, manim_clip

ROOT = Path(__file__).resolve().parent
W, H, FPS = 1920, 1080, 30
STEPS = ["voice", "check", "anim", "photo", "assemble", "thumbs", "pack", "shorts"]
CARD_LEN = 2.5  # chapter card duration (src/manim_kit.py ChapterCard)


def blocks_of(script):
    """[(block_id, chapter_index, block)] with ids b01, b02..."""
    out, n = [], 0
    for ci, ch in enumerate(script["chapters"]):
        for b in ch["blocks"]:
            n += 1
            out.append((f"b{n:02d}", ci, b))
    return out


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                        str(path)], capture_output=True, text=True)
    return float(r.stdout.strip())


# ---------- voice ----------
# Voice files are cached by content (voice/<hash>.wav/.json): editing or inserting a block only
# re-synthesizes the blocks whose text changed. voice/index.json maps block ids to hashes.
VOICE_KEYS = ("tts", "voice", "speed", "chatterbox_voice", "chatterbox_exaggeration", "chatterbox_cfg_weight",
              "chatterbox_seed", "sentence_pause", "pause_marker")


LONG_VOICE = {"sentence_pause": 0.3, "scene_pause": 0.25}


def voice_hash(text, cfg):
    from src.spoken import for_voice
    keys = {k: cfg.get(k) for k in VOICE_KEYS}
    said = for_voice(text, cfg)
    if said:  # only blocks with digits change: voices already made keep their files
        keys["spoken"] = said
    return hashlib.sha1((text + json.dumps(keys, sort_keys=True)).encode()).hexdigest()[:16]


def voice_files(work, bid):
    """(meta.json, wav) of a block, from voice/index.json."""
    idx = json.loads((work / "voice" / "index.json").read_text(encoding="utf-8"))
    return work / "voice" / f"{idx[bid]}.json", work / "voice" / f"{idx[bid]}.wav"


def clip_path(work, bid, block):
    """Clip file named after its content (voice + visual), so renumbered blocks reuse their clips."""
    idx = json.loads((work / "voice" / "index.json").read_text(encoding="utf-8"))
    key = hashlib.sha1((idx[bid] + json.dumps(block["visual"], sort_keys=True)).encode()).hexdigest()[:12]
    return work / "clips" / f"{key}.mp4"


def block_cfg(cfg, script, b):
    """Voice settings of a block: config + script "voice" + block "voice" (src/voice.py with_overrides)."""
    from src.voice import with_overrides
    return with_overrides(with_overrides(cfg, script.get("voice")), b.get("voice"))


def step_voice(script, work, cfg, only, force):
    from src.voice import synth
    vdir = work / "voice"
    vdir.mkdir(parents=True, exist_ok=True)
    index, total = {}, 0.0
    for bid, _, b in blocks_of(script):
        bcfg = block_cfg(cfg, script, b)
        h = voice_hash(b["narration"], bcfg)
        meta, wav = vdir / f"{h}.json", vdir / f"{h}.wav"
        index[bid] = h
        if meta.exists() and wav.exists() and not (force and bid in only):
            total += json.loads(meta.read_text(encoding="utf-8"))["duration"]
            continue
        dur, words = synth(b["narration"], bcfg, wav)
        meta.write_text(json.dumps({"duration": dur, "words": [list(w) for w in words]}, ensure_ascii=False),
                        encoding="utf-8")
        total += dur
        print(f"  voice {bid}: {dur:.1f} s")
    (vdir / "index.json").write_text(json.dumps(index, indent=1), encoding="utf-8")
    print(f"  [OK] voice: {total / 60:.1f} min of narration")


# ---------- animations ----------
FADE_3D = 0.3  # 3D shot -> diagram, seconds


def part(out, name):
    """File of one half of a "scene3d" + "anim" block, beside its clip."""
    return out.with_name(f"{out.stem}_{name}.mp4")


def until_time(meta, phrase):
    """Second at which the words of `phrase` are spoken in a block."""
    want, words = [_norm(w) for w in phrase.split()], json.loads(meta.read_text(encoding="utf-8"))["words"]
    for i in range(1, len(words) - len(want) + 1):
        if [_norm(w[0]) for w in words[i:i + len(want)]] == want:
            return words[i][1]
    raise SystemExit(f'  [!] "until": {phrase!r} not found in the narration')


def _join_3d(out, cut, caption):
    """<out>_3d.mp4 over the start of <out>_2d.mp4, with the sounds of the half that is visible."""
    a, b = part(out, "3d"), part(out, "2d")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(b), "-i", str(a)]
    vf, src = "", "[1:v]"
    cap = _caption(caption)
    if cap is not None:
        cap.save(out.with_suffix(".cap.png"))
        cmd += ["-i", str(out.with_suffix(".cap.png"))]
        vf, src = f"[1:v][2:v]overlay=70:{H - 140}:enable='gte(t,0.4)'[c];", "[c]"
    vf += (f"{src}format=yuva420p,fade=t=out:st={cut:.3f}:d={FADE_3D}:alpha=1[t];"
           "[0:v][t]overlay=eof_action=pass,format=yuv420p[o]")
    subprocess.run(cmd + ["-filter_complex", vf, "-map", "[o]", "-an", "-c:v", "libx264", "-preset", "veryfast",
                          "-crf", "18", "-r", str(FPS), str(out)], check=True)
    sounds = []
    for f, seen in ((a, lambda t: t < cut), (b, lambda t: t >= cut)):
        side = f.with_suffix(".sfx.json")
        if side.exists():
            sounds += [e for e in json.loads(side.read_text(encoding="utf-8")) if seen(e[0])]
    out.with_suffix(".sfx.json").write_text(json.dumps(sounds), encoding="utf-8")
    if a.with_suffix(".credit.txt").exists():
        shutil.copy2(a.with_suffix(".credit.txt"), out.with_suffix(".credit.txt"))


def step_anim(script, folder, work, only, force, jobs):
    clips, media = work / "clips", work / "manim_media"
    clips.mkdir(parents=True, exist_ok=True)
    tasks = []
    for ci, ch in enumerate(script["chapters"]):
        out = clips / f"card{ci + 1:02d}.mp4"
        if ci > 0 and (force or not out.exists()):  # no card at 0:00: the hook starts on the first frame
            if not only:
                tasks.append((ROOT / "src/manim_kit.py", "ChapterCard", out,
                              {"LF_TEXT": f"{ci + 1}|{ch['title']}", "LF_TIMING": ""}))
    for bid, _, b in blocks_of(script):
        if "anim" not in b["visual"] or (only and bid not in only):
            continue
        out, meta = clip_path(work, bid, b), voice_files(work, bid)[0]
        if "scene3d" in b["visual"]:
            out = part(out, "2d")
        newer = out.exists() and out.stat().st_mtime > (folder / "scenes.py").stat().st_mtime
        if force or not newer:
            tasks.append((folder / "scenes.py", b["visual"]["anim"], out, {"LF_TIMING": str(meta)}))
    print(f"  rendering {len(tasks)} animation(s), {jobs} at a time")
    with ThreadPoolExecutor(jobs) as ex:
        for i, res in enumerate(ex.map(lambda t: manim_clip(*t, media / t[2].stem, (W, H), FPS), tasks)):
            print(f"  [{i + 1}/{len(tasks)}] {res}")
    _step_3d(script, folder, work, only, force)


def _step_3d(script, folder, work, only, force):
    """3D shots, one at a time (single GPU). Same cache rules as the animations."""
    src, tasks, joins = folder / "scenes3d.py", [], []
    for bid, _, b in blocks_of(script):
        if "scene3d" not in b["visual"] or (only and bid not in only):
            continue
        v, out, meta = b["visual"], clip_path(work, bid, b), voice_files(work, bid)[0]
        both = "anim" in v
        shot = part(out, "3d") if both else out
        if both:  # the 3D shot only lasts until the diagram takes over
            cut = until_time(meta, v["until"])
            meta = shot.with_suffix(".timing.json")
            words = json.loads(voice_files(work, bid)[0].read_text(encoding="utf-8"))["words"]
            meta.write_text(json.dumps({"duration": cut + FADE_3D, "words": [w for w in words if w[1] < cut]}),
                            encoding="utf-8")
            joins.append((bid, out, cut, v.get("caption")))
        if force or not (shot.exists() and shot.stat().st_mtime > src.stat().st_mtime):
            tasks.append((bid, v["scene3d"], shot, meta))
    if tasks and not blender_exe():
        raise SystemExit(f"  [!] {NO_BLENDER}")
    for i, (bid, scene, out, meta) in enumerate(tasks):
        print(f"  [3D {i + 1}/{len(tasks)}] {bid} "
              + blender_clip(src, scene, out, meta, (W, H), FPS), flush=True)
    for bid, out, cut, caption in joins:
        halves = [part(out, n) for n in ("2d", "3d")]
        if not all(p.exists() for p in halves):
            print(f"  [!] {bid}: a half of the block is missing, not joined")
        elif force or not out.exists() or out.stat().st_mtime < max(p.stat().st_mtime for p in halves):
            _join_3d(out, cut, caption)
            print(f"  {bid}: 3D until {cut:.1f} s, then the diagram")


def check_3d(script, folder, work):
    """Problems of the 3D shots that can be seen before the long renders."""
    shots = [(bid, b["visual"]["scene3d"]) for bid, _, b in blocks_of(script) if "scene3d" in b["visual"]]
    views = {bid: b["visual"] for bid, _, b in blocks_of(script)}
    if not shots:
        return
    if not blender_exe():
        print(f"  [!] {NO_BLENDER}")
    if len(shots) > 3:
        print(f"  [!] {len(shots)} 3D shots: 2-3 per video is enough, diagrams explain better")
    for bid, scene in shots:
        meta, until = voice_files(work, bid)[0], views[bid].get("until")
        dur = until_time(meta, until) if until else json.loads(meta.read_text(encoding="utf-8"))["duration"]
        if not has_scene(folder / "scenes3d.py", scene):
            print(f"  [!] {bid}: class {scene} not found in {folder / 'scenes3d.py'}")
        if dur > 12:
            print(f"  [!] {bid}: 3D shot of {dur:.1f} s (aim for 5-10 s: split the block)")
    print(f"  3D shots: {len(shots)} ({', '.join(f'{b} {s}' for b, s in shots)})")


# ---------- photos and footage ----------
def _caption(caption):
    """Lower-third caption (RGBA image) or None."""
    if not caption:
        return None
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(str(ROOT / "assets/fonts/Montserrat-ExtraBold.ttf"), 30)
    tw = ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(caption.upper(), font=f)
    cap = Image.new("RGBA", (int(tw) + 60, 64), (12, 17, 28, 200))
    dd = ImageDraw.Draw(cap)
    dd.rectangle((0, 0, 8, 64), fill=(255, 194, 61, 255))
    dd.text((30, 14), caption.upper(), font=f, fill=(240, 240, 240, 255))
    return cap


def _black_bars(src, start, duration):
    """'crop=w:h:x:y' removing black bars baked into old footage (4:3 film inside a 16:9 file), or ''."""
    r = subprocess.run(["ffmpeg", "-ss", f"{start:.3f}", "-t", f"{min(duration, 8):.3f}", "-i", str(src),
                        "-vf", "cropdetect=limit=24:round=2:reset=1", "-an", "-f", "null", "-"],
                       capture_output=True, text=True)
    found = [l.rsplit("crop=", 1)[1].split()[0] for l in r.stderr.splitlines() if "crop=" in l]
    if not found:
        return ""
    from collections import Counter
    best = Counter(found).most_common(1)[0][0]  # per-frame detections: the most frequent one
    w, h, _, _ = map(int, best.split(":"))
    sw, sh = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                      "stream=width,height", "-of", "csv=p=0", str(src)],
                                     capture_output=True, text=True).stdout.strip().split(",")[:2])
    return f"crop={best}," if (w < sw * 0.97 or h < sh * 0.97) and w > sw * 0.4 and h > sh * 0.4 else ""


def _video_clip(src, start, duration, caption, out):
    """Archive footage cut to the block length: black bars removed, cover 16:9, soft vignette, caption,
    no sound."""
    avail = probe(src) - start
    if avail < duration:
        print(f"  [!] {Path(src).name}: only {avail:.1f} s after {start} s for a {duration:.1f} s block "
              "(last frame held)")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{start:.3f}", "-i", str(src)]
    vf = (f"[0:v]{_black_bars(src, start, duration)}scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={FPS},"
          f"tpad=stop_mode=clone:stop_duration={duration:.3f},trim=duration={duration:.3f},"
          "vignette=angle=PI/5,fade=t=in:st=0:d=0.25")
    cap = _caption(caption)
    if cap is not None:
        png = out.with_suffix(".cap.png")
        cap.save(png)
        cmd += ["-i", str(png)]
        vf += f"[v];[v][1:v]overlay=70:{H - 140}:enable='gte(t,0.4)'"
    cmd += ["-filter_complex", vf + "[o]", "-map", "[o]", "-an", "-t", f"{duration:.3f}", "-c:v", "libx264",
            "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(out)]
    subprocess.run(cmd, check=True)


def _photo_clip(img_path, duration, caption, fit, out):
    from PIL import Image, ImageDraw, ImageFont
    from src.images import open_rgb
    src = open_rgb(img_path)
    zoom = 1.10
    if fit == "contain":  # diagrams: whole image on a light card, slow push-in
        s = min(1700 / src.width, 880 / src.height)
        card = Image.new("RGB", (round(W * zoom), round(H * zoom)), (12, 17, 28))
        im = src.resize((round(src.width * s * zoom), round(src.height * s * zoom)), Image.LANCZOS)
        card.paste(im, ((card.width - im.width) // 2, (card.height - im.height) // 2 - 20))
        base = card
    else:
        s = max(W * zoom / src.width, H * zoom / src.height)
        im = src.resize((round(src.width * s), round(src.height * s)), Image.LANCZOS)
        l, t = (im.width - round(W * zoom)) // 2, (im.height - round(H * zoom)) // 2
        base = im.crop((l, t, l + round(W * zoom), t + round(H * zoom)))
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
    shade = (1 - np.clip((d - 0.6) / 0.8, 0, 1) * 0.6)[:, :, None]
    cap = _caption(caption)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = max(1, round(duration * FPS))
    bw, bh = base.size
    for i in range(n):
        q = i / n
        cw, ch = bw - (bw - W) * q, bh - (bh - H) * q
        l, t = (bw - cw) / 2, (bh - ch) / 2
        fr = base.resize((W, H), Image.BILINEAR, box=(l, t, l + cw, t + ch))
        arr = np.asarray(fr, dtype=np.float32) * shade * min(1.0, i / (0.3 * FPS))
        fr = Image.fromarray(arr.astype(np.uint8))
        if cap is not None and i > 0.4 * FPS:
            fr.paste(cap, (70, H - 140), cap)
        proc.stdin.write(fr.tobytes())
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError("FFmpeg failed on a photo clip")


def step_photo(script, work, only, force):
    from src.images import credit_of, fetch_image, fetch_video
    clips = work / "clips"
    clips.mkdir(parents=True, exist_ok=True)
    credits = []
    for bid, _, b in blocks_of(script):
        v = b["visual"]
        if "anim" in v and "scene3d" not in v:
            continue
        if "scene3d" in v:  # rendered by step_anim; models from outside leave a credit
            side = clip_path(work, bid, b).with_suffix(".credit.txt")
            if side.exists():
                credits += [f"{bid}: {l}" for l in side.read_text(encoding="utf-8").splitlines() if l]
            continue
        if "video" in v or "video_query" in v:
            src = ROOT / v["video"] if v.get("video") else fetch_video(v["video_query"], ROOT / "cache/videos",
                                                                        v.get("video_pick", 0))
            c = credit_of(Path(src))
            credits.append(f"{bid}: {c.get('Source', 'local')} — {c.get('Author', '-')} — {c.get('Page', src)}")
            out = clip_path(work, bid, b)
            if (only and bid not in only) or (out.exists() and not force):
                continue
            dur = json.loads(voice_files(work, bid)[0].read_text(encoding="utf-8"))["duration"]
            _video_clip(src, v.get("start", 0.0), dur, v.get("caption"), out)
            print(f"  footage {bid}: {Path(src).name} from {v.get('start', 0.0)} s ({dur:.1f} s)")
            continue
        img = ROOT / v["image"] if v.get("image") else None
        if img is None:
            srcs = v.get("image_source", ["nasa", "pixabay", "pexels"])
            img = fetch_image(v["image_query"], [srcs] if isinstance(srcs, str) else srcs,
                              ROOT / "cache/images", v.get("image_pick", 0), v.get("image_type", "photo"))
        c = credit_of(Path(img))
        credits.append(f"{bid}: {c.get('Source', 'local')} — {c.get('Author', '-')} — {c.get('Page', img)}")
        out = clip_path(work, bid, b)
        if (only and bid not in only) or (out.exists() and not force):
            continue
        meta = voice_files(work, bid)[0]
        dur = json.loads(meta.read_text(encoding="utf-8"))["duration"]
        _photo_clip(img, dur, v.get("caption"), v.get("fit"), out)
        print(f"  photo {bid}: {Path(img).name} ({dur:.1f} s)")
    (work / "credits.txt").write_text("\n".join(credits) + "\n", encoding="utf-8")


# ---------- assemble ----------
def _srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def _srt(entries, max_chars=42, max_dur=4.0):
    """entries: [(word, start, end)] on the global timeline -> SRT text, cut on sentences and length."""
    cues, cur = [], []
    for w in entries:
        cur.append(w)
        text = " ".join(x[0] for x in cur)
        if len(text) >= max_chars or w[0][-1:] in ".!?" or cur[-1][2] - cur[0][1] > max_dur:
            cues.append(cur)
            cur = []
    if cur:
        cues.append(cur)
    lines = []
    for i, c in enumerate(cues, 1):
        lines += [str(i), f"{_srt_time(c[0][1])} --> {_srt_time(c[-1][2])}", " ".join(x[0] for x in c), ""]
    return "\n".join(lines)


MUSIC_SR = 48000


def _decode(path):
    """Audio file -> float32 stereo array at MUSIC_SR (FFmpeg)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(MUSIC_SR), "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).reshape(-1, 2)


def _fit(a, n, xf):
    """Loop `a` (crossfading xf samples at each seam) or cut it to n samples."""
    out = a[:n].copy()
    while len(out) < n:
        k = min(xf, len(out), len(a))
        ramp = np.linspace(0, 1, k, dtype=np.float32)[:, None]
        seam = out[-k:] * (1 - ramp) + a[:k] * ramp
        out = np.concatenate([out[:-k], seam, a[k:]])[:n]
    return out


def music_bed(script, marks, total, path):
    """Music bed that follows the emotion of the story, under the narration.
    script["music"] = [{"at": "card1" | "b02", "track": "Artist - Title", "fade": 2.0, "start": 0, "db": 0}, ...]
    Each cue starts at a chapter card (cardN) or a block (bNN) and plays until the next cue, crossfaded over
    `fade` seconds centred on the mark (short = a hit for a tension moment, long = a smooth drift),
    from `start` seconds into the track, looped if too short, levelled to the same RMS (+ `db`).
    The whole bed is then set `music_db` LU under the voice (default -14) in step_assemble.
    Tracks: assets/music/ (YouTube Audio Library only, channel/media.md)."""
    cues = sorted(script.get("music") or [], key=lambda m: marks[m["at"]])
    if not cues:
        return None
    if len({m["track"] for m in cues}) > 3:
        print("  [!] more than 3 music tracks: frequent changes break immersion (script-structure.md)")
    base = -27
    n_tot = int(total * MUSIC_SR)
    bed = np.zeros((n_tot, 2), dtype=np.float32)
    times = [marks[m["at"]] for m in cues] + [total]
    fades = [int(m.get("fade", 2.0) * MUSIC_SR) for m in cues] + [0]
    for i, m in enumerate(cues):
        a = _decode(ROOT / "assets/music" / (m["track"] + ".mp3"))
        a = a[int(m.get("start", 0) * MUSIC_SR):]
        lvl = 10 ** ((base + m.get("db", 0)) / 20)
        a = a * (lvl / (np.sqrt(np.mean(a ** 2)) + 1e-9))
        fin, fout = fades[i], fades[i + 1]
        s0 = max(0, int(times[i] * MUSIC_SR) - fin // 2)
        s1 = min(n_tot, int(times[i + 1] * MUSIC_SR) + fout // 2)
        seg = _fit(a, s1 - s0, int(2.0 * MUSIC_SR))
        env = np.ones(len(seg), dtype=np.float32)
        if i > 0 and fin:
            k = min(fin, len(seg) // 2)
            env[:k] = np.linspace(0, 1, k)
        if i < len(cues) - 1 and fout:
            k = min(fout, len(seg) // 2)
            env[-k:] = np.linspace(1, 0, k)
        bed[s0:s1] += seg * env[:, None]
        print(f"  music {m['at']:>6} {times[i] // 60:.0f}:{times[i] % 60:04.1f}  {m['track']}"
              f"{'  (looped)' if len(a) < s1 - s0 else ''}")
    fi, fo = int(1.5 * MUSIC_SR), int(4.0 * MUSIC_SR)
    bed[:fi] *= np.linspace(0, 1, fi)[:, None]
    bed[-fo:] *= np.linspace(1, 0, fo)[:, None]
    import soundfile as sf
    sf.write(path, np.clip(bed, -1, 1), MUSIC_SR)
    return path


def static_holds(video, min_len=5.0):
    """[(start, end)] of shots where nothing moves for more than min_len seconds (FFmpeg freezedetect)."""
    r = subprocess.run(["ffmpeg", "-i", str(video), "-vf", f"freezedetect=n=0.001:d={min_len},metadata=print:file=-",
                        "-an", "-f", "null", "-"], capture_output=True, text=True)
    vals = [float(l.split("=")[1]) for l in r.stdout.splitlines() if "freeze_start" in l or "freeze_end" in l]
    if len(vals) % 2:
        vals.append(probe(video))
    return list(zip(vals[::2], vals[1::2]))


VOICE_LUFS = -16   # narration loudness; YouTube plays back around -14 LUFS


def _lufs(path, start=0.0, duration=None):
    """Integrated loudness (LUFS) of a file, or of a part of it, measured by FFmpeg's ebur128 filter."""
    part = ["-ss", f"{start:.3f}", "-t", f"{duration:.3f}"] if duration else []
    r = subprocess.run(["ffmpeg", "-nostats", *part, "-i", str(path), "-vn", "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    return float(r.stderr.rsplit("I:", 1)[1].split("LUFS")[0])


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def pacing_report(script, marks, words, total):
    """Retention checks on the timeline (channel/script-structure.md "Long video"):
    an open question in the first 20 s, never more than 2 min without a question or an open loop
    (a block with "?" or "loop": true), total of 8 min or more (mid-roll ads)."""
    loops = []
    for bid, _, b in blocks_of(script):
        q = [w for w in words if w[3] == bid and w[0].rstrip("\"'”’)").endswith("?")]
        if q:
            loops.append((q[-1][2], bid))
        elif b.get("loop"):
            loops.append((marks[bid][1], bid))
    fmt = lambda s: f"{int(s // 60)}:{s % 60:04.1f}"
    warn = []
    if not loops or loops[0][0] > 20:
        warn.append("no open question in the first 20 s"
                    + (f" (first one at {fmt(loops[0][0])}, {loops[0][1]})" if loops else ""))
    points = loops + [(max(total - 60, loops[-1][0] if loops else 0), "outro")]
    longest = 0.0
    for (t0, b0), (t1, b1) in zip(points, points[1:]):
        longest = max(longest, t1 - t0)
        if t1 - t0 > 120:
            warn.append(f"{t1 - t0:.0f} s without a question or open loop between {fmt(t0)} ({b0}) and "
                        f"{fmt(t1)} ({b1}): add one (\"loop\": true marks a block that opens one)")
    if total < 480:
        warn.append(f"total {total / 60:.1f} min: under 8 min, no mid-roll ads")
    for w in warn:
        print(f"  [!] pacing: {w}")
    print(f"  [{'OK' if not warn else '!'}] pacing: {len(loops)} questions/open loops, longest gap "
          f"{longest:.0f} s, total {total / 60:.1f} min")
    return warn


def step_check(script, work, folder, cfg):
    """Pacing check on the voice alone (before the long renders): clips last as long as their voice."""
    marks, words, t = {}, [], 0.0
    for ci, _ in enumerate(script["chapters"]):
        if ci > 0:
            t += CARD_LEN
        for bid, cj, b in blocks_of(script):
            if cj == ci:
                meta = json.loads(voice_files(work, bid)[0].read_text(encoding="utf-8"))
                words += [(w, s + t, e + t, bid) for w, s, e in meta["words"]]
                marks[bid] = (t, t + meta["duration"])
                t += meta["duration"]
    pacing_report(script, marks, words, t)
    from src.spoken import raw_digits
    raw = [f"{bid} {w}" for bid, _, b in blocks_of(script) for w in raw_digits([b["narration"]], block_cfg(cfg, script, b))]
    if raw:
        print(f"  [!] digits read as they are: {', '.join(raw)} (script \"voice\": {{\"spoken\": true}})")
    check_3d(script, folder, work)


def sfx_events(script, pieces, marks, words):
    """Sound effects on the final timeline: whooshes used strategically (never on every cut: on the
    chapter cards that open a new act, i.e. where a music cue starts, and on blocks marked
    "whoosh": true), the ones placed by the Manim scenes (self.sfx), and the block "sfx" lists."""
    events, auto = [], script.get("sfx_auto", True)
    acts = {m["at"] for m in script.get("music") or [] if m["at"].startswith("card")}
    blocks = {bid: b for bid, _, b in blocks_of(script)}
    whooshes = []
    for clip, wav, meta, chapter, key in pieces:
        start = marks[key][0]
        if auto and (key in acts or blocks.get(key, {}).get("whoosh")) and start > 0:
            whooshes.append(start)
            events.append((start, "whoosh", -1))
        side = clip.with_suffix(".sfx.json")
        if side.exists():
            events += [(start + t, name, db) for t, name, db in json.loads(side.read_text(encoding="utf-8"))]
    print(f"  whooshes: {len(whooshes)} (act changes and blocks marked \"whoosh\")")
    for a, b in zip(whooshes, whooshes[1:]):
        if b - a < 60:
            print(f"  [!] whooshes {b - a:.0f} s apart at {int(a // 60)}:{a % 60:04.1f} and "
                  f"{int(b // 60)}:{b % 60:04.1f}: keep them rare (at least 60 s)")
    for bid, _, b in blocks_of(script):
        bw = [w for w in words if w[3] == bid]
        for s in b.get("sfx", []):
            if "cue" in s:
                hit = next((w for w in bw if _norm(w[0]).startswith(_norm(s["cue"]))), None)
                if hit is None:
                    print(f"  [!] sfx {bid}: word {s['cue']!r} not found")
                    continue
                t = hit[1]
            else:
                t = marks[bid][0] + s.get("at", 0.0)
            events.append((t, s["sound"], s.get("db", 0)))
    off = script.get("sfx_db", 0)
    return [(t, n, db + off) for t, n, db in events]


def step_assemble(script, work, slug):
    import soundfile as sf
    from src.voice import SR
    clips = work / "clips"
    pieces = []  # (clip, wav or None, block meta or None)
    for ci, ch in enumerate(script["chapters"]):
        if ci > 0:
            pieces.append((clips / f"card{ci + 1:02d}.mp4", None, None, ch["title"], f"card{ci + 1}"))
        for bid, cj, b in blocks_of(script):
            if cj == ci:
                mf, wav = voice_files(work, bid)
                title = ch["title"] if ci == 0 and not pieces else None  # chapter 1 starts at 0:00 on the hook
                pieces.append((clip_path(work, bid, b), wav, json.loads(mf.read_text(encoding="utf-8")), title, bid))
    missing = [str(p[0].name) for p in pieces if not p[0].exists()]  # noqa
    if missing:
        raise SystemExit(f"  [!] missing clips: {', '.join(missing)} (run the anim/photo steps)")
    audio, words, chapters, marks, t = [], [], [], {}, 0.0
    for clip, wav, meta, chapter, key in pieces:
        d = probe(clip)
        start = t
        if chapter:
            chapters.append((t, chapter))
        n = int(round(d * SR))
        if wav:
            a = sf.read(wav, dtype="float32")[0]
            if len(a) > n + SR * 0.2:
                print(f"  [!] {clip.name}: video {d:.1f} s shorter than voice {len(a) / SR:.1f} s")
                n = len(a)  # keep the words: the clip must be re-rendered
            # exactly the clip's length: clips hold whole frames, and the leftover milliseconds (silence
            # at the end of the voice) would add up to a visible picture/sound offset over 30 clips
            a = np.pad(a, (0, max(0, n - len(a))))[:n]
            words += [(w, s + t, e + t, key) for w, s, e in meta["words"]]
            d = len(a) / SR
        else:
            a = np.zeros(n, dtype=np.float32)
        audio.append(a)
        t += d
        marks[key] = (start, t)
    sf.write(work / "narration_full.wav", np.concatenate(audio), SR)
    lst = work / "concat.txt"
    lst.write_text("".join(f"file '{p[0].as_posix()}'\n" for p in pieces), encoding="utf-8")
    out = work / f"{slug}.mp4"
    starts = {k: v[0] for k, v in marks.items()}
    music = music_bed(script, starts, t, work / "music_bed.wav")
    from src import sfx
    events = sfx_events(script, pieces, marks, words)
    fx = sfx.write(events, t, work / "sfx.wav") if events else None
    if events:
        print(f"  sound effects: {len(events)}")
    vgain = VOICE_LUFS - _lufs(work / "narration_full.wav")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
           "-i", str(work / "narration_full.wav")]
    graph = [f"[1:a]volume={vgain:.2f}dB,aresample={MUSIC_SR},aformat=channel_layouts=stereo"
             + (",asplit=2[v][sc]" if music else "[v]")]
    mix, n_in = ["[v]"], 2
    if music:
        # bed `music_db` LU under the voice, ducked a few more dB while the voice speaks,
        # back up in pauses and on chapter cards
        mgain = VOICE_LUFS + script.get("music_db", -14) - _lufs(music)
        cmd += ["-i", str(music)]
        graph += [f"[{n_in}:a]volume={mgain:.2f}dB,equalizer=f=2500:t=q:w=1.0:g=-5,equalizer=f=1000:t=q:w=1.0:g=-2[mb]",
                  "[mb][sc]sidechaincompress=threshold=0.02:ratio=4:attack=40:release=700[m]"]
        mix.append("[m]")
        n_in += 1
    if fx:
        cmd += ["-i", str(fx)]
        graph.append(f"[{n_in}:a]anull[fx]")
        mix.append("[fx]")
    graph.append(f"{''.join(mix)}amix=inputs={len(mix)}:duration=first:normalize=0,alimiter=limit=0.89:level=false[a]")
    cmd += ["-filter_complex", ";".join(graph), "-map", "0:v", "-map", "[a]"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "192k", "-shortest", str(out)]
    subprocess.run(cmd, check=True)
    holds = static_holds(out)
    if holds:
        print("  [!] static shots over 5 s (pacing rule: something new every 3-5 s): "
              + ", ".join(f"{a // 60:.0f}:{a % 60:04.1f} ({b - a:.1f} s)" for a, b in holds))
    pacing_report(script, marks, words, t)
    (work / "timeline.json").write_text(json.dumps({"total": t, "marks": marks, "words": words}), encoding="utf-8")
    (work / "captions.en.srt").write_text(_srt([w[:3] for w in words]), encoding="utf-8")
    stamps = "\n".join(f"{int(s // 60)}:{int(s % 60):02d} {title}" for s, title in chapters)
    (work / "chapters.txt").write_text(stamps + "\n", encoding="utf-8")
    print(f"  [OK] {out} ({t / 60:.1f} min)\n{stamps}")


# ---------- pack ----------
def step_pack(script, work, folder):
    from upload_pack import file_title
    up = work / "upload"
    up.mkdir(exist_ok=True)
    for old in up.glob("*.mp4"):
        old.unlink()
    fname, changed = file_title(script["title"])
    shutil.copy2(work / f"{folder.name}.mp4", up / f"{fname}.mp4")
    shutil.copy2(work / "captions.en.srt", up / "captions.en.srt")
    for th in sorted((work / "thumbs").glob("thumb_*.jpg")):
        shutil.copy2(th, up / th.name)
    chapters = (work / "chapters.txt").read_text(encoding="utf-8").strip()
    credits = (work / "credits.txt").read_text(encoding="utf-8") if (work / "credits.txt").exists() else ""
    images = "Images: NASA" if "NASA" in credits else ""
    desc = "\n\n".join(x for x in [script["description"], "Chapters:\n" + chapters,
                                   "Sources:\n" + "\n".join(script["sources"]), images,
                                   " ".join(script.get("hashtags", []))] if x)
    md = [f"# {script['title']}", "",
          "Long video (16:9). Upload by hand on YouTube Studio (no API, no automation).", ""]
    if script.get("publish"):
        md += [f"**Publish: {script['publish']}**", ""]
    if changed:
        md += ["⚠️ The file name uses look-alike characters (Windows): paste the real title below.", ""]
    md += ["## Title", "", script["title"], "", "## Description", "", "```", desc, "```", "",
           "## Tags", "", ", ".join(script.get("tags", [])), ""]
    if script.get("pinned_comment"):
        md += ["## Pinned comment", "", "Post it as the channel right after publishing, then pin it "
               "(a question viewers want to answer: comments help the video get recommended).", "",
               "```", script["pinned_comment"], "```", ""]
    if script.get("series"):
        md += ["## Series", "", f"Playlist: **{script['series']}** (create it once, add every video of the series:"
               " viewers who finish one get the next).", ""]
    if script.get("end_screen"):
        md += ["## End screen", "", f"Video element on the right half: {script['end_screen']}.", ""]
    md += ["## Checklist", "",
           "- [ ] Upload the video (the title pre-fills from the file name).",
           "- [ ] Thumbnail: upload thumb_A.jpg, then Test & compare with thumb_B.jpg and thumb_C.jpg.",
           "- [ ] Subtitles: upload captions.en.srt (English, with timing).",
           "- [ ] Paste the description (chapters included) and the tags.",
           "- [ ] Altered or synthetic content: answer as the platform asks for an AI voice-over.",
           "- [ ] Link related Shorts to this video (Short > Related video) once it is public"
           + (" (extracts in shorts/, SHORTS.md)." if script.get("shorts") else "."),
           "- [ ] Pinned comment posted and pinned." if script.get("pinned_comment") else None,
           f"- [ ] Added to the playlist \"{script['series']}\"." if script.get("series") else None,
           "- [ ] End screen: subscribe + the video named above." if script.get("end_screen") else None,
           f"- [ ] Schedule it: {script['publish']}." if script.get("publish") else
           "- [ ] Pick the date and time (channel/publishing.json: 21:00 Europe/Paris)."]
    (up / "UPLOAD.md").write_text("\n".join(l for l in md if l is not None) + "\n", encoding="utf-8")
    print(f"  [OK] upload folder: {up}")


# ---------- Shorts extracts ----------
SW, SH, FG_Y = 1080, 1920, 440  # 9:16 frame, top of the 16:9 picture inside it
SHORT_LUFS = -14.0  # extracts are louder than the long mix: platforms never turn quiet Shorts up
FG_CROP = 0.92  # the Manim layouts keep a safe margin: trim it so the picture is bigger on a phone


def extract_sheets(script, out_dir):
    """One text file per extract, same name as its video: what to paste on each platform."""
    from upload_pack import file_title, paste_sheet
    pub = json.loads((ROOT / "channel" / "publishing.json").read_text(encoding="utf-8"))
    for old in out_dir.glob("*.txt"):
        old.unlink()
    for n, it in enumerate(script.get("shorts") or [], 1):
        d = {"title": it["title"], "hashtags": it.get("hashtags", ["#Shorts"]),
             "description": (it.get("description", "") + f"\n\nFull story: {script['title']}").strip()}
        paste_sheet(out_dir / f"{n:02d}-{file_title(it['title'])[0]}.txt", d, it.get("publish", "-"), pub["platforms"],
                    [f"YouTube settings: {pub.get('youtube_settings', '-')}",
                     f"YouTube, Related video: {script['title']}"])


def step_shorts(script, work, slug, cfg):
    """9:16 extracts of the best moments (script "shorts"): the 16:9 picture full width on a blurred copy
    of itself, the hook big on the first 2 s then as a header, word-synced captions, the final mix
    (voice, music, sound effects). Linked to the long video with YouTube's "Related video"."""
    from PIL import Image, ImageFont
    from src import subtitles
    from src.render import HOOK_TIME, _hook_image
    from upload_pack import file_title
    items = script.get("shorts") or []
    if not items:
        print('  no "shorts" in script.json: nothing to extract')
        return
    tl = json.loads((work / "timeline.json").read_text(encoding="utf-8"))
    video, out_dir = work / f"{slug}.mp4", work / "upload" / "shorts"  # everything to post in one folder
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.mp4"):
        old.unlink()
    font = ImageFont.truetype(str(ROOT / cfg["font"]), cfg["font_size"])
    md = [f"# Shorts extracted from \"{script['title']}\"", "",
          "Upload them as Shorts (by hand), then in YouTube Studio set **Related video** = the long video,",
          "so viewers can jump to the full story. Space them out (one every few days after the long video).", ""]
    for n, it in enumerate(items, 1):
        a = tl["marks"][it["from"]][0] + it.get("cut_start", 0.0)
        b = tl["marks"][it.get("to", it["from"])][1] - it.get("cut_end", 0.0)
        dur = b - a
        if not 15 <= dur <= 60:
            print(f"  [!] short {n}: {dur:.1f} s (aim for 30-60 s; cut_start/cut_end or other blocks)")
        words = [(w, s - a, e - a) for w, s, e, _ in tl["words"] if s >= a - 0.02 and e <= b + 0.1]
        subs = subtitles.build(words, 0.0, dur, font, cfg, SW, SH)
        hook = _hook_image(it["hook_text"], SW) if it.get("hook_text") else None
        head = hook.resize((hook.width // 2, hook.height // 2), Image.LANCZOS) if hook else None
        gain = SHORT_LUFS - _lufs(video, a, dur)
        fname, _ = file_title(it["title"])
        out = out_dir / f"{n:02d}-{fname}.mp4"
        dec = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{dur:.3f}", "-i", str(video), "-filter_complex",
             f"[0:v]split[x][y];[x]scale={SW}:{SH}:force_original_aspect_ratio=increase,crop={SW}:{SH},"
             f"boxblur=40:3,eq=brightness=-0.06[bg];[y]crop=iw*{FG_CROP}:ih*{FG_CROP},scale={SW}:-2[fg];"
             f"[bg][fg]overlay=0:{FG_Y}",
             "-r", str(FPS), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        enc = subprocess.Popen(
            ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{SW}x{SH}", "-r", str(FPS),
             "-i", "-", "-ss", f"{a:.3f}", "-t", f"{dur:.3f}", "-i", str(video), "-map", "0:v", "-map", "1:a",
             "-af", f"volume={gain:.2f}dB,alimiter=limit=0.87:level=false,afade=t=in:d=0.05,afade=t=out:st={max(0, dur - 0.4):.3f}:d=0.4",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "192k", "-shortest", str(out)], stdin=subprocess.PIPE)
        size, f = SW * SH * 3, 0
        while True:
            raw = dec.stdout.read(size)
            if len(raw) < size:
                break
            t = f / FPS
            frame = Image.frombytes("RGB", (SW, SH), raw)
            if hook is not None and t < HOOK_TIME:
                frame.paste(hook, ((SW - hook.width) // 2, int(SH * 0.36) - hook.height // 2), hook)
            elif head is not None:
                frame.paste(head, ((SW - head.width) // 2, FG_Y - head.height - 40), head)
            for s0, s1, img, y in subs:
                if s0 <= t < s1:
                    frame.paste(img, (0, y), img)
                    break
            enc.stdin.write(frame.tobytes())
            f += 1
        enc.stdin.close()
        dec.wait()
        if enc.wait():
            raise RuntimeError(f"FFmpeg failed on short {n}")
        print(f"  short {n}: {out.name} ({dur:.1f} s, {it['from']}-{it.get('to', it['from'])})")
        md += ["---", "", f"## {n:02d} — {it['title']}", "", f"File: `{out.name}` · {dur:.0f} s", "",
               *([f"**Publish: {it['publish']}**", ""] if it.get("publish") else []),
               "Description:", "```", (it.get("description", "") + f"\n\nFull story: {script['title']}").strip(),
               "```", "Hashtags: " + " ".join(it.get("hashtags", ["#Shorts"])), "",
               "- [ ] Uploaded as a Short · [ ] Related video = the long video · [ ] TikTok · [ ] Reels", ""]
    (out_dir / "SHORTS.md").write_text("\n".join(md), encoding="utf-8")
    extract_sheets(script, out_dir)
    print(f"  [OK] {len(items)} short(s) in {out_dir}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", help="longform/<slug>")
    ap.add_argument("--steps", default=",".join(STEPS))
    ap.add_argument("--only", nargs="*", default=[], help="block ids (b01 b02...)")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--work", help="build folder (default: output/longform/<slug>)")
    ap.add_argument("--jobs", type=int, default=3, help="Manim renders in parallel (CPU)")
    args = ap.parse_args()

    folder = Path(args.folder)
    script = json.loads((folder / "script.json").read_text(encoding="utf-8-sig"))
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8-sig"))
    short_cfg = dict(cfg)
    cfg.update(LONG_VOICE)  # long videos keep a calmer delivery than the Shorts
    work = Path(args.work).resolve() if args.work else ROOT / "output" / "longform" / folder.name
    work.mkdir(parents=True, exist_ok=True)
    steps = args.steps.split(",")
    words = sum(len(b["narration"].replace("[pause]", " ").split()) for _, _, b in blocks_of(script))
    print(f">> {script['title']} ({words} words, {len(blocks_of(script))} blocks)")
    if "voice" in steps:
        step_voice(script, work, cfg, args.only, args.force)
    if "check" in steps:
        step_check(script, work, folder, cfg)
    if "anim" in steps:
        step_anim(script, folder, work, args.only, args.force, args.jobs)
    if "photo" in steps:
        step_photo(script, work, args.only, args.force)
    if "assemble" in steps:
        step_assemble(script, work, folder.name)
    if "thumbs" in steps:
        if script.get("thumbnails"):
            from src.thumbnail import make_thumbnails
            print("  thumbnails:", ", ".join(p.name for p in make_thumbnails(script["thumbnails"], work / "thumbs")))
        else:
            print('  [!] no "thumbnails" in script.json: step skipped')
    if "pack" in steps:
        step_pack(script, work, folder)
    if "shorts" in steps and (script.get("shorts") or "shorts" in args.steps):
        step_shorts(script, work, folder.name, short_cfg)


if __name__ == "__main__":
    main()
