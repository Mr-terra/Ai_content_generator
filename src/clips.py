"""Animated clips shared by the long videos and the Shorts: 2D (Manim) and 3D (Blender).

  manim_clip(file, "Scene", out, ...)    one TimedScene (src/manim_kit.py)   -> out.mp4
  blender_clip(file, "Scene", out, ...)  one Scene3D (src/blender_kit.py)    -> out.mp4
Both follow the narration (timing json {"duration", "words"}), write the sound effects of the scene to
out.sfx.json and return a one-line report ("Scene: ok" + notes, or "Scene: FAILED" + error).

Try a scene without a video (default 8 s, or --timing voice.json):
  python -m src.clips longform/<slug>/scenes3d.py F8Turn output/tests/preview/f8.mp4 [--dur 8] [--short]
  python -m src.clips longform/<slug>/scenes3d.py F8Turn output/tests/preview/f8.png --stills 0 4 7.9   (3D only)
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NO_BLENDER = ("Blender not found: 3D scenes (\"scene3d\") need it. Install it with\n"
              "    winget install --id BlenderFoundation.Blender.LTS.4.5 --exact\n"
              "  or set the environment variable BLENDER_EXE to the path of blender.exe")


def blender_exe():
    """blender.exe: BLENDER_EXE, then the PATH, then the newest standard install (None if missing)."""
    env = os.environ.get("BLENDER_EXE")
    if env:
        return env if Path(env).exists() else None
    if shutil.which("blender"):
        return shutil.which("blender")
    found = []
    for var in ("ProgramFiles", "ProgramW6432", "LOCALAPPDATA"):
        base = os.environ.get(var)
        if base:
            for sub in ("Blender Foundation", "Programs/Blender Foundation"):
                found += (Path(base) / sub).glob("Blender */blender.exe")
    version = lambda p: [int(x) for x in re.findall(r"\d+", p.parent.name)]
    return str(max(found, key=version)) if found else None


def has_scene(file, scene):
    return Path(file).exists() and re.search(rf"^class {re.escape(scene)}\b", Path(file).read_text(encoding="utf-8"),
                                             re.M) is not None


def manim_clip(scene_file, scene, out, env_extra, media, size=(1920, 1080), fps=30):
    sidecar = out.with_suffix(".sfx.json")
    sidecar.unlink(missing_ok=True)
    env = dict(os.environ, PYTHONPATH=str(ROOT), LF_SFX=str(sidecar), **env_extra)
    cmd = [sys.executable, "-m", "manim", "render", "--resolution", f"{size[0]},{size[1]}", "--frame_rate", str(fps),
           "--media_dir", str(media), "--disable_caching", "-v", "WARNING", "-o", out.stem, str(scene_file), scene]
    r = subprocess.run(cmd, env=env, capture_output=True, text=True, cwd=ROOT)
    found = list(Path(media).rglob(f"{out.stem}.mp4"))
    if r.returncode or not found:
        return f"{scene}: FAILED\n{r.stderr[-1500:]}"
    shutil.move(str(found[0]), out)
    notes = [l for l in (r.stdout + r.stderr).splitlines() if l.startswith(("[cue]", "[timing]", "[safe]"))]
    return f"{scene}: ok" + ("".join(f"\n    {n}" for n in notes))


def blender_clip(scene_file, scene, out, timing=None, size=(1920, 1080), fps=30, hook=0.0, stills=None, engine=None):
    exe = blender_exe()
    if not exe:
        return f"{scene}: FAILED\n  {NO_BLENDER}"
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    side, credit = out.with_suffix(".sfx.json"), out.with_suffix(".credit.txt")
    t0 = time.time()
    with tempfile.TemporaryDirectory(prefix="blender_") as tmp:
        tmp = Path(tmp)
        job = {"file": str(Path(scene_file).resolve()), "scene": scene, "w": size[0], "h": size[1], "fps": fps,
               "timing": str(Path(timing).resolve()) if timing else None, "hook": hook, "frames": str(tmp),
               "result": str(tmp / "result.json"), "stills": stills, "engine": engine}
        (tmp / "job.json").write_text(json.dumps(job), encoding="utf-8")
        try:
            r = subprocess.run([exe, "-b", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1",
                                "-P", str(ROOT / "src/blender_run.py"), "--", str(tmp / "job.json")],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=ROOT, timeout=3600)
        except subprocess.TimeoutExpired:
            return f"{scene}: FAILED\n  Blender still running after 1 h, stopped"
        if r.returncode or not (tmp / "result.json").exists():
            return f"{scene}: FAILED\n{(r.stderr[-1500:] or r.stdout[-1500:])}"
        notes = [l for l in r.stdout.splitlines() if l.startswith(("[cue]", "[timing]", "[safe]"))]
        if stills:
            for f in sorted(tmp.glob("still_*.png")):
                shutil.move(str(f), out.with_name(f"{out.stem}_{f.stem[6:]}.png"))
        else:
            # same encoding as the other clips (make_long.py concatenates them)
            e = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", str(tmp / "f_%04d.png"),
                                "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", str(out)],
                               capture_output=True, text=True)
            if e.returncode:
                return f"{scene}: FAILED\n{e.stderr[-800:]}"
            res = json.loads((tmp / "result.json").read_text(encoding="utf-8"))
            side.write_text(json.dumps(res["sounds"]), encoding="utf-8")
            credit.unlink(missing_ok=True)
            if res["credits"]:
                credit.write_text("\n".join(res["credits"]), encoding="utf-8")
    return f"{scene}: ok (3D, {time.time() - t0:.0f} s)" + "".join(f"\n    {n}" for n in notes)


# ---------- Shorts ----------
def animated(sc):
    """"anim", "scene3d" or None: the kind of animation a Short's scene asks for."""
    return next((k for k in ("scene3d", "anim") if sc.get(k)), None)


def short_file(script_path, kind):
    """Animation code of a Short, beside its script: NN-slug_3d.py (Blender) or NN-slug_anim.py (Manim)."""
    return script_path.with_name(script_path.stem + ("_3d.py" if kind == "scene3d" else "_anim.py"))


def short_clip(script_path, sc, duration, words, size, fps, hook=0.0, still=False):
    """9:16 clip of an animated scene, as long as its narration, cached in cache/anim/ by content (words,
    code, shared helpers, size). still=True: one quick PNG frame for preview_images.py.
    Returns (path or None, report)."""
    kind = animated(sc)
    code = short_file(Path(script_path), kind)
    if not has_scene(code, sc[kind]):
        return None, f"{sc[kind]}: FAILED\n  class not found in {code}"
    shared = ("blender_kit.py", "machines3d.py") if kind == "scene3d" else ("manim_kit.py", "machines.py")
    timing = json.dumps({"duration": duration, "words": [list(w) for w in words]})
    h = hashlib.sha1(json.dumps([kind, sc[kind], timing, size, fps, hook, still]).encode())
    for f in (code, *(ROOT / "src" / s for s in shared)):
        h.update(f.read_bytes())
    out = ROOT / "cache/anim" / f"{h.hexdigest()[:16]}{'.png' if still else '.mp4'}"
    if out.exists():
        return out, f"{sc[kind]}: ok (cached)"
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "timing.json").write_text(timing, encoding="utf-8")
        at = round(duration * 0.6, 2)
        if kind == "scene3d" and still:
            res = blender_clip(code, sc[kind], tmp / "s.png", tmp / "timing.json", size, fps, hook, stills=[at])
            shots = list(tmp.glob("s_*.png"))
            if shots:
                shutil.move(str(shots[0]), out)
        elif kind == "scene3d":
            res = blender_clip(code, sc[kind], out, tmp / "timing.json", size, fps, hook)
        else:
            clip = tmp / "s.mp4" if still else out
            env = {"LF_TIMING": str(tmp / "timing.json"), "LF_PORTRAIT": "1", "LF_HOOK": str(hook)}
            res = manim_clip(code.resolve(), sc[kind], clip, env, tmp / "media", (540, 960) if still else size,
                             10 if still else fps)
            if still and clip.exists():
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(at), "-i", str(clip), "-frames:v", "1",
                                str(out)], check=True)
    return (out if out.exists() else None), res


def _main():
    import argparse
    ap = argparse.ArgumentParser(description="Render one animated scene to try it")
    ap.add_argument("file")
    ap.add_argument("scene")
    ap.add_argument("out")
    ap.add_argument("--dur", type=float, default=8.0)
    ap.add_argument("--timing", help='voice json {"duration", "words"}')
    ap.add_argument("--short", action="store_true", help="9:16 (Shorts)")
    ap.add_argument("--stills", nargs="*", type=float, help="3D: only these seconds, as PNG")
    ap.add_argument("--engine", choices=["eevee", "cycles"])
    a = ap.parse_args()
    out, size = Path(a.out).resolve(), (1080, 1920) if a.short else (1920, 1080)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        timing = a.timing
        if not timing:
            timing = Path(tmp) / "t.json"
            timing.write_text(json.dumps({"duration": a.dur, "words": []}), encoding="utf-8")
        text = Path(a.file).read_text(encoding="utf-8")
        t0 = time.time()
        if "blender_kit" in text:
            res = blender_clip(a.file, a.scene, out, timing, size, stills=a.stills, engine=a.engine)
        else:
            res = manim_clip(Path(a.file).resolve(), a.scene, out, {"LF_TIMING": str(Path(timing).resolve()), "LF_PORTRAIT": "1" if a.short else ""},
                             Path(tmp) / "m", size)
    print(f"{res} [{time.time() - t0:.0f} s]")
    sys.exit("FAILED" in res)


if __name__ == "__main__":
    _main()
