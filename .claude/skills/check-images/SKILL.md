---
name: check-images
description: Check and fix the images of one week's scripts with contact sheets before rendering. Use before producing a week.
---

# Check the images of one week

Input: `YYYY-Www`. Rules (from channel/media.md): images must match the scene; no brand logos or
brand names in focus (e.g. Siemens, Kawasaki, ABB, Cisco, car brands, Rolex), no text-heavy
posters, diagrams with captions or mission patches, no anaglyphs, no identifiable person shown as a
real protagonist of the story unless it is them (NASA archive photos of the real people are fine).

1. `.venv/Scripts/python.exe preview_images.py weeks/YYYY-Www` then Read each
   `output/preview/YYYY-Www/<script>.jpg` (small tiles; add `--large` only if a tile is unreadable).
2. For each bad tile, find a replacement:
   `.venv/Scripts/python.exe explore_images.py "nasa|query" "pixabay|query"` and Read
   `output/preview/explore.jpg` (row = query, number = image_pick). NASA for space subjects
   (exact names), Pixabay for generic visuals ("circuit board", "server room", "electrical cabinet").
3. Edit the scene: `image_query`, `image_pick` (omit for 0), optional scene `image_source`
   ("nasa" or "pixabay"). Never touch narration, titles or config.json.
4. Re-run step 1 for the changed scripts until every tile is acceptable.
Return ≤ 8 lines: scenes changed (script, scene, old → new) and any scene with no good image.
