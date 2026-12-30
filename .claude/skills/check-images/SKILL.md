---
name: check-images
description: Check and fix the images of one week's scripts with contact sheets before rendering. Use before producing a week.
---

# Check the images of one week

Input: `YYYY-Www`. Rules (from channel/media.md and editorial-rules.md): each image shows what its sentence says,
no symbolic stand-in that shows another object; no text cut off inside an image; no brand logos or
brand names in focus (e.g. Siemens, Kawasaki, ABB, Cisco, car brands, Rolex), no text-heavy
posters, diagrams with captions or mission patches, no anaglyphs, no identifiable person shown as a
real protagonist of the story unless it is them (NASA archive photos of the real people are fine).

1. `.venv/Scripts/python.exe preview_images.py weeks/YYYY-Www` then Read each
   `output/tests/preview/YYYY-Www/<script>.jpg`.
   One tile per picture: `3a`, `3b` = entries of `"images"`; `[2D]`/`[3D]` = one frame of an animation (check that
   the subject is complete and above the middle of the frame; report a problem, do not edit the .py files).
   `[clip]` = archive footage, a frame from the middle of the part used (estimated timing). Bad tile (title card, logo, wrong
   shot, subject cut off): `explore_images.py "frames|query|pick"` and Read `output/tests/preview/frames.jpg`, then change `start`,
   `focus` (0 left - 1 right) or `video_pick`. Fix `[!]` lines about a clip that is too short. `[sound]` lines: report a
   problem, do not change the sound.
   A scene with one still image and more than ~10 words lasts over 4 s: add a second picture with `"images"`.
2. For each bad tile, find a replacement:
   `.venv/Scripts/python.exe explore_images.py "nasa|query" "pixabay|query"` and Read
   `output/tests/preview/explore.jpg` (row = query, number = image_pick). NASA for space subjects
   (exact names), Pixabay for generic visuals ("circuit board", "server room", "electrical cabinet").
3. Edit the scene (or its `images` entry): `image_query`, `image_pick` (omit for 0), optional scene `image_source`
   ("nasa" or "pixabay"). Never touch narration, titles or config.json.
4. Re-run step 1 for the changed scripts until every tile is acceptable.
Return ≤ 8 lines: scenes changed (script, scene, old → new) and any scene with no good image.
