"""Usage:
  python make_short.py weeks/example/01-pathfinder.json
  python make_short.py weeks/2026-W49 weeks/2026-W50   (all scripts in each folder)
  python make_short.py weeks/2027-W02 --remix           (new sound only: music, effects; the picture is kept)

Archive footage (scene or "images" entry: "video_query" or "video", "start", "focus") is shown muted; a scene's
"archive_sound" plays after its narration, the scene being lengthened (format: CLAUDE.md "Script JSON format").
"""
import argparse
import json
import tempfile
import time
from pathlib import Path

import numpy as np
import soundfile as sf

from src.clips import animated, footage, short_clip
from src.images import credit_of, fetch_audio, fetch_image, fetch_video
from src.render import HOOK_TIME, archive_piece, remix, render
from src.spoken import raw_digits
from src.voice import SR, strip_markers, synth, with_overrides


ARCHIVE_SR = 48000


def sound_file(spec):
    """Source file of an "archive_sound": local, NASA audio, or the sound track of a NASA video."""
    local = spec.get("audio") or spec.get("video")
    if local:
        if not Path(local).exists():
            raise FileNotFoundError(local)
        return Path(local)
    if spec.get("audio_query"):
        return fetch_audio(spec["audio_query"], Path("cache/audio"), spec.get("audio_pick", 0))
    if spec.get("video_query"):
        return fetch_video(spec["video_query"], Path("cache/videos"), spec.get("video_pick", 0))
    raise ValueError('"audio_query", "audio", "video_query" or "video" missing')


def archive_sound(spec, label):
    """(samples, credit line) of a scene's "archive_sound", (None, None) with a warning if it cannot be used."""
    want = float(spec.get("duration", 2.0))
    try:
        path = sound_file(spec)
        with tempfile.TemporaryDirectory() as tmp:
            x = archive_piece(path, spec.get("start", 0.0), want, spec.get("db", 0), tmp)
        if x is None:
            raise RuntimeError(f"nothing to hear at {spec.get('start', 0.0)} s (silence, or after the end)")
    except Exception as err:
        print(f"  [!] {label}: archive sound skipped ({err})")
        return None, None
    if len(x) / ARCHIVE_SR < want - 0.05:
        print(f"  [!] {label}: the archive sound lasts only {len(x) / ARCHIVE_SR:.1f} s after its start")
    c = credit_of(path)
    print(f"  {label}: archive sound {len(x) / ARCHIVE_SR:.1f} s ({c.get('Title', path.name)[:50]})")
    return x, credit_line(f"{label} sound", c, path)


def credit_line(label, c, path):
    return (f"{label}: {c.get('Source', 'local file')} — {c.get('Author', '-')} — "
            f"{c.get('Page', path)} — {c.get('Title', '')}")


def make(script_path: Path, cfg):
    data = json.loads(script_path.read_text(encoding="utf-8-sig"))
    work = Path("output/shorts/renders") / script_path.parent.name / script_path.stem
    work.mkdir(parents=True, exist_ok=True)
    print(f"\n>> {data['title']}")

    def sources_of(obj, default):
        s = obj.get("image_source", default)
        return [s] if isinstance(s, str) else list(s)

    script_sources = sources_of(data, cfg.get("image_sources", ["pexels", "pixabay", "nasa"]))
    scenes, audio, credits, sounds, at = [], [], [], [], 0.0  # sounds: (second, samples)
    vcfg = with_overrides(cfg, data.get("voice"))  # whole script, then each scene's own "voice"
    if raw := raw_digits([s["narration"] for s in data["scenes"]], vcfg):
        print(f"  [!] digits read as they are ({', '.join(raw)}): add \"voice\": {{\"spoken\": true}} to the script")
    for i, sc in enumerate(data["scenes"]):
        wav = work / f"scene_{i:02d}.wav"
        dur, words = synth(sc["narration"], with_overrides(vcfg, sc.get("voice")), wav)
        audio.append(sf.read(wav, dtype="float32")[0])

        spec, extra = sc.get("archive_sound"), 0.0
        if spec:  # after the narration: the voice stays silent while the picture carries on
            x, line = archive_sound(spec, f"Scene {i}")
            if x is not None:
                silence = np.zeros(round(len(x) / ARCHIVE_SR * SR), dtype=np.float32)
                audio.append(silence)
                extra = len(silence) / SR
                sounds.append((at + dur, x))
                credits.append(line)
        dur += extra
        at += dur

        clip, imgs = None, []
        if animated(sc):  # 2D/3D animation instead of an image (src/clips.py)
            hook = HOOK_TIME if i == 0 and data.get("hook_text") else 0.0
            if hook:
                print("  [!] Scene 0 is animated under the hook text: the subject must arrive after it")
            t0 = time.time()
            clip, res = short_clip(script_path, sc, dur, words, (cfg["width"], cfg["height"]), cfg["fps"], hook)
            print(f"  Scene {i}: animation {res} [{time.time() - t0:.0f} s]")
            if clip is None:
                print(f"  [!] Scene {i}: animation failed, image used instead")
            elif clip.with_suffix(".credit.txt").exists():
                credits += [f"Scene {i}: {l}" for l in
                            clip.with_suffix(".credit.txt").read_text(encoding="utf-8").splitlines() if l]

        for e in [] if clip else sc.get("images") or [sc]:  # "images": 2-3 pictures one after the other
            img = footage(e, f"Scene {i}")
            if img:
                c = credit_of(img["path"])
                credits.append(credit_line(f"Scene {i}", c, img["path"]))
                print(f"  Scene {i}: clip {c.get('Title', img['path'].name)[:50]} from {img['start']:.1f} s")
                imgs.append((img, e.get("cue") if e is not sc else None))
                continue
            img = Path(e["image"]) if e.get("image") else None
            if img is None and e.get("image_query"):
                try:
                    img = fetch_image(e["image_query"], sources_of(e, sources_of(sc, script_sources)),
                                      Path("cache/images"), e.get("image_pick", 0),
                                      e.get("image_type", sc.get("image_type", "photo")))
                except Exception as err:
                    print(f"  [!] Scene {i}: image not found ({err})")
            if img is None:
                print(f"  [!] Scene {i}: no image, dark background used")
            else:
                c = credit_of(img)
                credits.append(credit_line(f"Scene {i}", c, img))
                if c:
                    print(f"  Scene {i}: image {c.get('Source')} ({c.get('Title', '')[:50]})")
            imgs.append((img, e.get("cue") if e is not sc else None))
        scenes.append({"text": strip_markers(sc["narration"]), "duration": dur, "images": imgs, "words": words,
                       "whoosh": sc.get("whoosh", False), "clip": clip, "sound": extra,
                       "caption": spec.get("caption") if extra else None})
        print(f"  Scene {i}: {dur:.1f} s")

    total = sum(s["duration"] for s in scenes)
    lo, hi = cfg.get("min_duration", 0), cfg.get("max_duration", 60)
    if total > hi:
        print(f"  [!] Duration {total:.1f} s: over {hi} s, shorten the script")
    elif total < lo:
        print(f"  [!] Duration {total:.1f} s: under {lo} s, the script may be too thin")

    narration = work / "narration.wav"
    sf.write(narration, np.concatenate(audio), SR)
    archive = work / "archive.wav"  # read by audio_mix, also for --remix
    archive.unlink(missing_ok=True)
    archive.with_suffix(".json").unlink(missing_ok=True)
    if sounds:
        track = np.zeros((round(total * ARCHIVE_SR), 2), dtype=np.float32)
        for t, x in sounds:
            a = round(t * ARCHIVE_SR)
            track[a:a + len(x)] += x[:len(track) - a]
        sf.write(archive, track, ARCHIVE_SR, subtype="FLOAT")
        archive.with_suffix(".json").write_text(json.dumps(archive_specs(data)), encoding="utf-8")
    out = work / f"{script_path.stem}.mp4"
    render(scenes, narration, out, cfg, hook_text=data.get("hook_text"), sfx=data.get("sfx", False),
           music=data.get("music"))

    (work / "credits.txt").write_text("\n".join(credits) + "\n", encoding="utf-8")
    line = image_credit_line(credits)
    (work / "upload.txt").write_text(
        f"TITLE:\n{data['title']}\n\nDESCRIPTION:\n{data['description']}"
        + (f"\n{line}" if line else "")
        + f"\n\n{' '.join(data['hashtags'])}\n", encoding="utf-8")
    print(f"  [OK] {out} ({total:.1f} s)")


def archive_specs(data):
    return [sc.get("archive_sound") for sc in data["scenes"]]


def image_credit_line(credits):
    """"Images: Pexels (A, B), NASA" for the description (not required by the licences, but good practice)."""
    by_source = {}
    for c in credits:
        parts = c.split(" — ")
        src = parts[0].split(": ", 1)[1]
        author = parts[1] if len(parts) > 1 else "-"
        if src == "local file":
            continue
        names = by_source.setdefault(src, [])
        if src in ("Pexels", "Pixabay") and author not in ("-", "None") and author not in names:
            names.append(author)
    if not by_source:
        return ""
    label = "Images and sounds: " if any(" sound: " in c.split(" — ")[0] for c in credits) else "Images: "
    return label + ", ".join(f"{s} ({', '.join(n)})" if n else s for s, n in by_source.items())


# Video language (channel/language.json) -> Kokoro lang_code(s); "" = Kokoro has no such voice
LANGS = {
    "english": "ab", "spanish": "e", "french": "f", "hindi": "h", "italian": "i", "japanese": "j",
    "portuguese": "p", "chinese": "z", "german": "", "korean": "", "russian": "",
}


def check_language(cfg):
    """Warn when the configured voice does not speak the video language."""
    f = Path("channel/language.json")
    if not f.exists():
        return
    lang = json.loads(f.read_text(encoding="utf-8-sig")).get("video_language", "").strip().lower()
    if lang not in LANGS:
        print(f"[!] video_language '{lang}' unknown to the checker, make sure the voice speaks it")
        return
    kokoro_codes = LANGS[lang]
    if cfg.get("tts", "kokoro") == "kokoro" and cfg["lang_code"] not in kokoro_codes:
        hint = f"use lang_code one of '{kokoro_codes}'" if kokoro_codes else "Kokoro has no voice for this language"
        print(f"[!] Video language is {lang} but Kokoro lang_code is '{cfg['lang_code']}': {hint}")
    if cfg.get("tts") == "chatterbox" and lang != "english":
        print(f'[!] Video language is {lang} but the Chatterbox engine here is English only: use tts "kokoro"')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("targets", nargs="+", help=".json files or week folders")
    ap.add_argument("--voice", help="override the voice from config.json (for testing)")
    ap.add_argument("--config", default="config.json", help="use another config file (for testing)")
    ap.add_argument("--remix", action="store_true",
                    help="redo only the sound of Shorts already rendered (after a change of \"music\")")
    args = ap.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8-sig"))
    if args.voice:
        cfg["voice"] = args.voice

    check_language(cfg)

    scripts = []
    for t in map(Path, args.targets):
        scripts += sorted(t.glob("*.json")) if t.is_dir() else [t]
    for s in scripts:
        if args.remix:
            data = json.loads(s.read_text(encoding="utf-8-sig"))
            video = Path("output/shorts/renders") / s.parent.name / s.stem / f"{s.stem}.mp4"
            done = video.with_name("archive.json")
            if any(archive_specs(data)) and not (
                    done.exists() and json.loads(done.read_text(encoding="utf-8")) == archive_specs(data)):
                print("  [!] archive_sound changed or not in this render: --remix keeps the old one, render again")
            remix(video, data.get("music"), cfg, data.get("sfx", False))
            print(f"  [OK] {video} (sound only)")
        else:
            make(s, cfg)


if __name__ == "__main__":
    main()