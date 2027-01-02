"""HTML scenes: motion design written as a web page (HTML + CSS + GSAP), rendered by HyperFrames (Apache-2.0).
For what Manim does badly: screens, terminals, code, 3D text, maps, glitches, film looks.

A scene is a fragment `<Name>.html` (style, markup, script) in `NN-slug_html/` beside a Short's script, or in
`longform/<slug>/html/`; the files beside it can be used by relative path. Ready in every scene: src/html/kit.js
(tl, cue, sfx, D, W, H, rnd) and src/html/kit.css (palette, fonts, .stage = free area). Example: longform/example/html/.

  python -m src.html_clips --install                       once (needs npm; everything goes to cache/hyperframes/)
  python -m src.html_clips <Name.html> out.mp4 [--short] [--dur 8 | --timing voice.json]
  python -m src.html_clips <Name.html> out.png --stills 0 3 6 [--short]
  python -m src.html_clips --add <block> <folder>          copy a block of the HyperFrames catalog into a scene folder
"""
import html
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
KIT, HOME = ROOT / "src/html", ROOT / "cache/hyperframes"
NODE = HOME / "node_modules/node-win-x64/bin/node.exe"
CLI = HOME / "node_modules/hyperframes/bin/hyperframes.mjs"
NO_HF = "HyperFrames not installed: \"html\" scenes need it. Run: python -m src.html_clips --install"
# free area (left, top, right, bottom) in pixels; Shorts: same box as ShortScene.BOX
SAFE, SAFE_SHORT = (70, 50, 1850, 1030), (72, 216, 960, 1044)


def _env():
    """No telemetry, no update check, nothing written outside the project's cache."""
    return dict(os.environ, HYPERFRAMES_NO_TELEMETRY="1", DO_NOT_TRACK="1", HYPERFRAMES_NO_UPDATE_CHECK="1",
                HYPERFRAMES_SKIP_SKILLS="1", CI="1", HYPERFRAMES_CACHE_DIR=str(HOME / "browser"),
                HYPERFRAMES_CONFIG_DIR=str(HOME / "config"))


def _hf(*args, timeout=1800, cwd=None):
    return subprocess.run([str(NODE), str(CLI), *map(str, args)], env=_env(), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout, cwd=cwd or HOME)


def chrome():
    return next(iter(sorted((HOME / "browser").rglob("chrome-headless-shell.exe"), reverse=True)), None)


def installed():
    return NODE.exists() and CLI.exists() and chrome() is not None


def install():
    HOME.mkdir(parents=True, exist_ok=True)
    for f in ("package.json", "package-lock.json"):
        shutil.copy2(KIT / f, HOME / f)
    npm = shutil.which("npm")
    if not npm:
        raise SystemExit("npm not found: install Node.js (winget install OpenJS.NodeJS.LTS)")
    subprocess.run([npm, "ci", "--ignore-scripts", "--no-fund", "--no-audit", "--loglevel", "error"], cwd=HOME, check=True)
    r = _hf("browser", "ensure")
    print("HyperFrames ready" if installed() else f"FAILED\n{r.stdout[-800:]}{r.stderr[-800:]}")


def _project(scene, folder, timing, size, hook, at=None, report=False):
    """Folder HyperFrames can render: the scene wrapped with the kit, GSAP, the fonts and the files beside it."""
    w, h = size
    safe = SAFE_SHORT if h > w else SAFE
    kit = {"duration": timing["duration"], "words": timing["words"], "w": w, "h": h, "hook": hook, "safe": safe,
           "at": at, "report": report}
    data = json.dumps(kit).replace("<", "\\u003c")
    sizes = "".join(f"--{n}:{v}px;" for n, v in zip(("w", "h", "sl", "st", "sr", "sb"), (w, h, *safe)))
    page = (f'<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width={w}, height={h}">'
            f"<style>{(KIT / 'kit.css').read_text(encoding='utf-8')}:root{{{sizes}}}</style>"
            f'<script src="gsap.min.js"></script><script>window.__KIT = {data};</script>'
            f"<script>{(KIT / 'kit.js').read_text(encoding='utf-8')}</script></head><body>"
            f'<div id="root" data-composition-id="main" data-start="0" data-duration="{timing["duration"]:.3f}" '
            f'data-width="{w}" data-height="{h}">\n{scene.read_text(encoding="utf-8")}\n</div>'
            "<script>__finish();</script></body></html>")
    if not folder.exists():
        shutil.copytree(scene.parent, folder)
        shutil.copytree(ROOT / "assets/fonts", folder / "fonts", dirs_exist_ok=True)
        shutil.copy2(HOME / "node_modules/gsap/dist/gsap.min.js", folder)
    (folder / "index.html").write_text(page, encoding="utf-8")
    return folder / "index.html"


def _chrome(page, size, *args):
    return subprocess.run([str(chrome()), "--headless", "--allow-file-access-from-files", "--hide-scrollbars",
                           f"--window-size={size[0]},{size[1]}", "--virtual-time-budget=4000", *args, page.as_uri()],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)


def html_clip(scene_file, out, timing=None, size=(1920, 1080), fps=30, hook=0.0, stills=None):
    """One html scene -> out.mp4 + out.sfx.json (or out_<second>.png with stills). One-line report like src/clips.py."""
    scene, out = Path(scene_file).resolve(), Path(out).resolve()
    name = scene.stem
    if not installed():
        return f"{name}: FAILED\n  {NO_HF}"
    if not scene.exists():
        return f"{name}: FAILED\n  {scene} not found"
    out.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    t = json.loads(Path(timing).read_text(encoding="utf-8")) if timing else {"duration": 8.0, "words": []}
    with tempfile.TemporaryDirectory(prefix="html_") as tmp:
        folder = Path(tmp) / "scene"
        page = _project(scene, folder, t, size, hook, report=True)
        m = re.search(r'id="kit-report">(.*?)</script>', _chrome(page, size, "--dump-dom").stdout, re.S)
        if not m:
            return f"{name}: FAILED\n  the scene's script stopped before the end (open it alone to see the error)"
        rep = json.loads(html.unescape(m.group(1)))
        if rep["errors"]:
            return f"{name}: FAILED\n  " + "\n  ".join(rep["errors"])
        notes = "".join(f"\n    {n}" for n in rep["notes"])
        if stills:
            for s in stills:
                page = _project(scene, folder, t, size, hook, at=s)
                _chrome(page, size, f"--screenshot={out.with_name(f'{out.stem}_{s:05.2f}.png')}")
            return f"{name}: ok (html, {time.time() - t0:.0f} s){notes}"
        _project(scene, folder, t, size, hook)
        frames = Path(tmp) / "frames"
        r = _hf("render", folder, "-o", frames, "-f", fps, "--format", "png-sequence", "--quiet")
        shots = sorted(frames.rglob("*.png"))
        want = round(t["duration"] * fps)
        if r.returncode or len(shots) < want - 2:
            return f"{name}: FAILED ({len(shots)}/{want} frames)\n{(r.stdout + r.stderr)[-1500:]}"
        pattern = re.sub(r"\d+(?=\.png$)", lambda d: f"%0{len(d.group())}d", str(shots[0]))
        start = re.search(r"(\d+)\.png$", shots[0].name).group(1)
        # same encoding as the other clips (make_long.py concatenates them)
        e = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-start_number", start, "-i",
                            pattern, "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
                            str(out)], capture_output=True, text=True)
        if e.returncode:
            return f"{name}: FAILED\n{e.stderr[-800:]}"
    out.with_suffix(".sfx.json").write_text(json.dumps(sorted(rep["sounds"])), encoding="utf-8")
    return f"{name}: ok (html, {time.time() - t0:.0f} s){notes}"


def add(block, folder):
    """Copy a catalog block (and its files) into a scene folder."""
    with tempfile.TemporaryDirectory(prefix="html_") as tmp:
        (Path(tmp) / "index.html").write_text("<!doctype html><html><body></body></html>", encoding="utf-8")
        r = _hf("add", block, "--dir", tmp, "--no-clipboard", timeout=120, cwd=tmp)
        (Path(tmp) / "index.html").unlink(missing_ok=True)
        new = [p for p in Path(tmp).rglob("*") if p.is_file() and p.suffix != ".json" or "asset" in str(p)]
        if r.returncode or not new:
            raise SystemExit(f"{block}: FAILED\n{(r.stdout + r.stderr)[-1200:]}")
        shutil.copytree(tmp, folder, dirs_exist_ok=True, ignore=shutil.ignore_patterns("hyperframes.json", "meta.json"))
        print("\n".join(str(p.relative_to(tmp)) for p in new))


def _main():
    import argparse
    ap = argparse.ArgumentParser(description="Render one html scene to try it")
    ap.add_argument("file", nargs="?")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--install", action="store_true")
    ap.add_argument("--add", nargs=2, metavar=("BLOCK", "FOLDER"))
    ap.add_argument("--dur", type=float, default=8.0)
    ap.add_argument("--timing", help='voice json {"duration", "words"}')
    ap.add_argument("--short", action="store_true", help="9:16 (Shorts)")
    ap.add_argument("--stills", nargs="*", type=float)
    a = ap.parse_args()
    if a.install:
        return install()
    if a.add:
        return add(*a.add)
    if not (a.file and a.out):
        ap.error("give the scene and the output")
    with tempfile.TemporaryDirectory() as tmp:
        timing = a.timing or Path(tmp) / "t.json"
        if not a.timing:
            timing.write_text(json.dumps({"duration": a.dur, "words": []}), encoding="utf-8")
        res = html_clip(a.file, a.out, timing, (1080, 1920) if a.short else (1920, 1080), stills=a.stills)
    print(res)
    sys.exit("FAILED" in res)


if __name__ == "__main__":
    _main()
