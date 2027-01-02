---
name: blender-look
description: Art direction of a 3D shot - realistic machine detail (bevels, panel lines, cut-outs), materials, lighting, camera moves and lenses, smoke, sparks and debris, and matching a real reference photo. Use when designing or improving a Scene3D shot or a machine of src/machines3d.py, or when a 3D object looks like a plain toy box.
---

# Look of a 3D shot

The guides in `references/` are unchanged copies from arjun988/blender-skills (commit 7867ac6, MIT, `LICENSE` in this
folder). This page says what to take from them **in this project**. Code recipes: the `blender-*` skills.

## Project rules that win over the guides
- Shots are `Scene3D` classes (`src/blender_kit.py`), rendered headless by `src/clips.py`. There is no Blender MCP, no
  .blend file, no game export: ignore every step about MCP, LOD, collision, UV export, naming or collections.
- Renderer: EEVEE on Blender 4.5, view transform "Khronos PBR Neutral" (not AgX, not Cycles). Keep both.
- `self.orbit()` frames the subject and attaches the three lights to the camera: start there.
- True to the real machine: proportions and parts checked against a reference photo, no invented detail, no logo.

## Order of work
1. Real photo of the machine, then proportions and silhouette: `references/vehicle-artist/`, `references/reference-image-match.md`.
2. Depth: panel breaks, recesses, bevels: `references/hard-surface/`.
3. Materials, then light, then camera: `references/materials/`, `references/lighting/`, `references/camera-cinematography/`.
4. Effects, only if the narration needs them: `references/vfx-fx/`, `references/physics-sim/`.
5. Render 2-3 stills (`python -m src.clips <file> <Class> output/tests/preview/x.png --stills 0 3 6`), compare with the
   photo (`references/visual-match-checklist.md`), fix the biggest gap first, 3 rounds at most.

## Tested in this project's renderer (2027-01-02)
- **Bevels: the best gain for the effort.** Without them an edge catches no light and the object looks like a toy. Order:
  cuts, then bevel, then weighted normals. Apply the scale first.
  ```python
  cutter.hide_render = True
  b = o.modifiers.new("cut", "BOOLEAN"); b.operation, b.solver, b.object = "DIFFERENCE", "EXACT", cutter
  v = o.modifiers.new("bevel", "BEVEL"); v.width, v.segments, v.limit_method = 0.035, 3, "ANGLE"   # ~1 % of the length
  o.modifiers.new("normals", "WEIGHTED_NORMAL").keep_sharp = True
  ```
- **Full metal (`metal=1.0`) turns dark blue**: it only reflects the dark backdrop. For a light hull use painted metal
  (`metal=0`, `rough` 0.3-0.5); keep full metal for small parts.
- **Edge wear does not work**: ambient occlusion repaints whole faces, and the Bevel and Pointiness nodes are for Cycles.
  For variety, use slightly different greys from panel to panel, or a noise texture.
- **Depth of field works**: `d = self.camera.data.dof; d.use_dof, d.focus_object, d.aperture_fstop = True, empty("focus"), 0.08`.
  0.08 is strong for a 4 m object: raise it until the whole subject is sharp. Never blur what the voice is explaining.
- **Bloom on glowing parts works**: recipe in the `blender-compositing` skill.
- Not tested here: smoke and fire (Mantaflow), rigid bodies. They need a baked cache: try them alone first.
