"""Started by src/clips.py inside Blender: render one Scene3D to PNG frames.
blender -b --factory-startup --python-exit-code 1 -P src/blender_run.py -- job.json"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
import bpy  # noqa: E402
from src import blender_kit  # noqa: E402

job = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
spec = importlib.util.spec_from_file_location("scenes3d", job["file"])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
if not hasattr(mod, job["scene"]):
    sys.exit(f"[!] class {job['scene']} not found in {job['file']}")
sc = getattr(mod, job["scene"])(job["w"], job["h"], job["fps"], job["timing"], job.get("text", ""), job.get("hook", 0.0))
sc.build()
r = sc.scene.render
if job.get("engine") == "cycles":  # slower, for comparison or a hero shot
    sc.scene.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"
    p.get_devices()
    for d in p.devices:
        d.use = True
    sc.scene.cycles.device, sc.scene.cycles.samples, sc.scene.cycles.use_denoising = "GPU", 48, True
frames = Path(job["frames"])
if job.get("stills"):
    for t in job["stills"]:
        sc.scene.frame_set(max(1, min(sc.scene.frame_end, round(sc.frame(t)))))
        r.filepath = str(frames / f"still_{t:05.2f}.png")
        bpy.ops.render.render(write_still=True)
else:
    r.filepath = str(frames / "f_")
    bpy.ops.render.render(animation=True)
Path(job["result"]).write_text(json.dumps({"sounds": sc.sounds, "credits": blender_kit.Scene3D.credits}),
                               encoding="utf-8")
