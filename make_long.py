"""Long videos (16:9, ~8-10 min): voice + Manim animations + a few photos, chapters, captions,
3 thumbnails and an upload folder.

Usage:
  python make_long.py longform/<slug>                     (all steps)
  python make_long.py longform/<slug> --steps anim,assemble
  python make_long.py longform/<slug> --steps anim --only b07 b08 --force

Inputs in longform/<slug>/ (channel content, stays local):
  script.json : title, description, tags, sources, chapters[{title, blocks[{narration, visual}]}],
                thumbnails (src/thumbnail.py). visual = {"anim": "SceneName"} (class in scenes.py)
                or a photo {"image": path | "image_query": q, "image_source": ..., "caption": ..., "fit": "contain"}
  scenes.py   : one TimedScene per "anim" (src/manim_kit.py)
Steps: voice -> anim (Manim, chapter cards) -> photo -> assemble (video, captions .srt, chapters)
       -> thumbs -> pack (output/longform/<slug>/upload/: "<title>.mp4", thumbnails, captions, UPLOAD.md)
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

ROOT = Path(__file__).resolve().parent
W, H, FPS = 1920, 1080, 30
STEPS = ["voice", "anim", "photo", "assemble", "thumbs", "pack"]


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
    keys = {k: cfg.get(k) for k in VOICE_KEYS}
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


def step_voice(script, work, cfg, only, force):
    from src.voice import synth
    vdir = work / "voice"
    vdir.mkdir(parents=True, exist_ok=True)
    index, total = {}, 0.0
    for bid, _, b in blocks_of(script):
        h = voice_hash(b["narration"], cfg)
        meta, wav = vdir / f"{h}.json", vdir / f"{h}.wav"
        index[bid] = h
        if meta.exists() and wav.exists() and not (force and bid in only):
            total += json.loads(meta.read_text(encoding="utf-8"))["duration"]
            continue
        dur, words = synth(b["narration"], cfg, wav)
        meta.write_text(json.dumps({"duration": dur, "words": [list(w) for w in words]}, ensure_ascii=False),
                        encoding="utf-8")
        total += dur
        print(f"  voice {bid}: {dur:.1f} s")
    (vdir / "index.json").write_text(json.dumps(index, indent=1), encoding="utf-8")
    print(f"  [OK] voice: {total / 60:.1f} min of narration")


# ---------- animations ----------
def _manim(scene_file, scene, out, env_extra, media):
    env = dict(os.environ, PYTHONPATH=str(ROOT), **env_extra)
    cmd = [sys.executable, "-m", "manim", "render", "--resolution", f"{W},{H}", "--frame_rate", str(FPS),
           "--media_dir", str(media), "--disable_caching", "-v", "WARNING", "-o", out.stem, str(scene_file), scene]
    r = subprocess.run(cmd, env=env, capture_output=True, text=True, cwd=ROOT)
    found = list(Path(media).rglob(f"{out.stem}.mp4"))
    if r.returncode or not found:
        return f"{scene}: FAILED\n{r.stderr[-1500:]}"
    shutil.move(str(found[0]), out)
    notes = [l for l in (r.stdout + r.stderr).splitlines() if l.startswith(("[cue]", "[timing]", "[safe]"))]
    return f"{scene}: ok" + ("".join(f"\n    {n}" for n in notes))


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
        newer = out.exists() and out.stat().st_mtime > (folder / "scenes.py").stat().st_mtime
        if force or not newer:
            tasks.append((folder / "scenes.py", b["visual"]["anim"], out, {"LF_TIMING": str(meta)}))
    print(f"  rendering {len(tasks)} animation(s), {jobs} at a time")
    with ThreadPoolExecutor(jobs) as ex:
        for i, res in enumerate(ex.map(lambda t: _manim(*t, media / t[2].stem), tasks)):
            print(f"  [{i + 1}/{len(tasks)}] {res}")


# ---------- photos ----------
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
    cap = None
    if caption:
        f = ImageFont.truetype(str(ROOT / "assets/fonts/Montserrat-ExtraBold.ttf"), 30)
        tw = ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(caption.upper(), font=f)
        cap = Image.new("RGBA", (int(tw) + 60, 64), (12, 17, 28, 200))
        dd = ImageDraw.Draw(cap)
        dd.rectangle((0, 0, 8, 64), fill=(255, 194, 61, 255))
        dd.text((30, 14), caption.upper(), font=f, fill=(240, 240, 240, 255))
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
    from src.images import credit_of, fetch_image
    clips = work / "clips"
    clips.mkdir(parents=True, exist_ok=True)
    credits = []
    for bid, _, b in blocks_of(script):
        v = b["visual"]
        if "anim" in v:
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


def _lufs(path):
    """Integrated loudness (LUFS) measured by FFmpeg's ebur128 filter."""
    r = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    return float(r.stderr.rsplit("I:", 1)[1].split("LUFS")[0])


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
        marks[key] = t
        if chapter:
            chapters.append((t, chapter))
        n = int(round(d * SR))
        if wav:
            a = sf.read(wav, dtype="float32")[0]
            if len(a) > n + SR * 0.2:
                print(f"  [!] {clip.name}: video {d:.1f} s shorter than voice {len(a) / SR:.1f} s")
            a = np.pad(a, (0, max(0, n - len(a))))[:max(n, len(a))]
            words += [(w, s + t, e + t) for w, s, e in meta["words"]]
            d = len(a) / SR
        else:
            a = np.zeros(n, dtype=np.float32)
        audio.append(a)
        t += d
    sf.write(work / "narration_full.wav", np.concatenate(audio), SR)
    lst = work / "concat.txt"
    lst.write_text("".join(f"file '{p[0].as_posix()}'\n" for p in pieces), encoding="utf-8")
    out = work / f"{slug}.mp4"
    music = music_bed(script, marks, t, work / "music_bed.wav")
    vgain = VOICE_LUFS - _lufs(work / "narration_full.wav")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
           "-i", str(work / "narration_full.wav")]
    voice = f"[1:a]volume={vgain:.2f}dB,aresample={MUSIC_SR},aformat=channel_layouts=stereo"
    if music:
        # bed `music_db` LU under the voice, ducked a few more dB while the voice speaks,
        # back up in pauses and on chapter cards
        mgain = VOICE_LUFS + script.get("music_db", -14) - _lufs(music)
        cmd += ["-i", str(music), "-filter_complex",
                f"{voice},asplit=2[v][sc];[2:a]volume={mgain:.2f}dB,equalizer=f=2500:t=q:w=1.0:g=-5,equalizer=f=1000:t=q:w=1.0:g=-2[mb];"
                "[mb][sc]sidechaincompress=threshold=0.02:ratio=4:attack=40:release=700[m];"
                "[v][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]",
                "-map", "0:v", "-map", "[a]"]
    else:
        cmd += ["-filter_complex", f"{voice},alimiter=limit=0.95[a]", "-map", "0:v", "-map", "[a]"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "192k", "-shortest", str(out)]
    subprocess.run(cmd, check=True)
    holds = static_holds(out)
    if holds:
        print("  [!] static shots over 5 s (pacing rule: something new every 3-5 s): "
              + ", ".join(f"{a // 60:.0f}:{a % 60:04.1f} ({b - a:.1f} s)" for a, b in holds))
    (work / "captions.en.srt").write_text(_srt(words), encoding="utf-8")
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
    if changed:
        md += ["⚠️ The file name uses look-alike characters (Windows): paste the real title below.", ""]
    md += ["## Title", "", script["title"], "", "## Description", "", "```", desc, "```", "",
           "## Tags", "", ", ".join(script.get("tags", [])), "",
           "## Checklist", "",
           "- [ ] Upload the video (the title pre-fills from the file name).",
           "- [ ] Thumbnail: upload thumb_A.jpg, then Test & compare with thumb_B.jpg and thumb_C.jpg.",
           "- [ ] Subtitles: upload captions.en.srt (English, with timing).",
           "- [ ] Paste the description (chapters included) and the tags.",
           "- [ ] Altered or synthetic content: answer as the platform asks for an AI voice-over.",
           "- [ ] Link related Shorts to this video (Short > Related video) once it is public.",
           "- [ ] Pick the date and time (channel/publishing.json: 21:00 Europe/Paris)."]
    (up / "UPLOAD.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"  [OK] upload folder: {up}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", help="longform/<slug>")
    ap.add_argument("--steps", default=",".join(STEPS))
    ap.add_argument("--only", nargs="*", default=[], help="block ids (b01 b02...)")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--jobs", type=int, default=3, help="Manim renders in parallel (CPU)")
    args = ap.parse_args()

    folder = Path(args.folder)
    script = json.loads((folder / "script.json").read_text(encoding="utf-8-sig"))
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8-sig"))
    cfg.update(LONG_VOICE)  # long videos keep a calmer delivery than the Shorts
    work = ROOT / "output" / "longform" / folder.name
    work.mkdir(parents=True, exist_ok=True)
    steps = args.steps.split(",")
    words = sum(len(b["narration"].replace("[pause]", " ").split()) for _, _, b in blocks_of(script))
    print(f">> {script['title']} ({words} words, {len(blocks_of(script))} blocks)")
    if "voice" in steps:
        step_voice(script, work, cfg, args.only, args.force)
    if "anim" in steps:
        step_anim(script, folder, work, args.only, args.force, args.jobs)
    if "photo" in steps:
        step_photo(script, work, args.only, args.force)
    if "assemble" in steps:
        step_assemble(script, work, folder.name)
    if "thumbs" in steps:
        from src.thumbnail import make_thumbnails
        print("  thumbnails:", ", ".join(p.name for p in make_thumbnails(script["thumbnails"], work / "thumbs")))
    if "pack" in steps:
        step_pack(script, work, folder)


if __name__ == "__main__":
    main()
