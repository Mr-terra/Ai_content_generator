---
name: write-long
description: Research, write and build a long video (16:9, 8-10 min) in longform/<slug>/ - script.json with chapters, music, sound effects, footage, Shorts extracts, and scenes.py (Manim) - then smoke-test it. Use for "write a long video about X" / "new long video".
---

# Write a long video

Input: a topic (and a slug, kebab-case). Talk to the user in `conversation_language`
(channel/language.json); everything in the video is in `video_language`.
Reference implementation: `longform/shuttle-five-computers/` (if present locally) and `longform/example/`.

## 1. Read
`channel/channel.md`, `channel/editorial-rules.md`, `channel/script-structure.md` ("Long video" and
"red thread"), `channel/media.md`, `channel/validated-settings.md` (start from these settings), `channel/learnings.md`, `src/manim_kit.py`, `src/machines.py`, `src/blender_kit.py` (helpers), CLAUDE.md
"Long videos". Check `topics/archive.md` (`archive.py check`) so the topic is not a duplicate.

## 2. Packaging first (before writing)
- Central question (the red thread), held until the climax.
- 5 title candidates (≤ 60 chars, curious but true, Windows-safe characters), pick 1; 3 thumbnail
  concepts (`thumbnails` in script.json, src/thumbnail.py: 3 different images, 1-3 words each).
- The first 5 s must show what the title and thumbnail promise.
- Present title + thumbnails + central question + outline (chapters, one line each) to the user and
  **wait for validation** before writing the narration.

## 3. Research
WebSearch `standard` (extended only for recent events). Primary sources (NASA, reports, IEEE,
the engineers' own papers). 2 sources per key fact; drop what has one weak source. Look for a
named person and the decision they faced.

## 4. script.json (format: make_long.py docstring)
- 1350-1500 words, 6-9 chapters, blocks of 10-30 s. Chapter 1 has no card (hook on frame 1).
- Hook (≤ 15 s) ending on the open question (`"loop": true`), setup + roadmap by 0:45, an open
  loop or question at least every 2 min, breathing passages, climax, outro bridge to another video
  of the channel (`end_screen`), right half free during the last 6 s.
- 3-5 light jokes (editorial-rules.md "Lightness and humour"), each with a visual gag in scenes.py.
- Visuals: mostly `{"anim": "Name"}`; 2-3 archive clips `{"video_query": ..., "start": s, "caption": ...}`
  on real key moments (find the shot: `src.images.search_videos(q)`, then a contact sheet of the
  file with ffmpeg `fps=1/3,tile`); few photos, only relevant ones, with a caption.
- At least one named engineer, astronaut or operator shown in a real archive photo.
- Captions match the shot on screen: if the footage changes subject, split the block or start the clip later.
- 2-3 shots of 5-10 s in 3D, `{"scene3d": "Name"}`, at the hook, the peak and wherever the narration presents a real
  machine (the user expects it there). The 2D diagrams stay: they explain, 3D only shows. Both in one block:
  `{"scene3d": "A", "until": "the first digital", "anim": "B", "caption": "..."}` (the diagram takes over on those words).
- `music`: 2-3 tracks max from `assets/music/` (one per act, change on a chapter card, fade 4-5 s,
  timbre-coherent, no solemn organs, no distorted track under the voice); `music_db` -14.
- `voice` `{"exaggeration": 0.9, "cfg_weight": 0.3}` on the 1-3 most tense blocks only (user choice).
- Script level `"voice": {"spoken": true}` (always): years, ordinals and numbers reach the voice in words, captions keep
  the digits. Tense delivery blurs numbers: after the voice step, check each year of a tense block, above all in b01
  (cut the year out and transcribe it alone: whisper silently corrects it inside a sentence); if unsure, change the
  block's `seed` and tell the user which second to listen to.
- Whooshes: automatic on chapter cards where a music cue starts; add `"whoosh": true` only on the
  block of a twist or big turn (≥ 60 s apart). Never on every cut.
- `pinned_comment` (a genuine question), `series`, `end_screen`, `hashtags`, `tags`, `sources`.
- `shorts`: 2-3 self-contained extracts of 30-60 s (`from`/`to` blocks, `cut_start` to skip a
  "which brings us back" opening), each with title, `hook_text`, description, hashtags.

## 5. scenes.py
One `TimedScene` per anim block, built with `src/manim_kit.py` helpers. `self.cue("word")` on the
narration; something new every 3-5 s; text inside the safe area (the kit prints `[safe]`);
`self.sfx("pop" | "click" | "beep" | "ding" | "impact" | "boing" | ...)` on appearances, alarms, gags
(about one every 5 s at most, none on serious moments).
More animation (user request, 2026-12-30): when the narration talks about a machine (spacecraft,
aircraft, rover, device), show it as an animated, recognizable drawing that does what the voice says
(launch, turn, open, fail), not as a labelled box or a static photo. Reuse the same drawing through
the video, and keep it true to the real shape (check against reference photos). Ready-made: `src/machines.py`.
Diagrams in context: draw them inside the machine they belong to (script-structure.md). First element
on screen within 0.5 s.

**3D shots** (`scenes3d.py`, only if used): one `Scene3D` per `scene3d` block (`src/blender_kit.py`; machines in
`src/machines3d.py`, or `nasa_model()`; add a new machine there if it can serve again). `self.orbit([...])` frames the
subject by itself, `self.at("word")` gives the time of a word, `self.streaks()` gives speed,
`wire()` + `self.draw()` / `self.dim()` light up a signal path, `orbiter()` is the Shuttle alone (bay closed or open),
`earth()` + `self.space()` put it in orbit. No label or logo in 3D.
For what the kit lacks (bevels and booleans, glass, depth of field, bloom), read the `blender-*` skill concerned
(`.claude/skills/blender-scripting`, `-animation`, `-render-automation`, `-compositing`), its project note first.
Screens, terminals, code, text effects: `{"html": "Name"}`, `.claude/skills/html-scenes/SKILL.md`.
Look of a machine or a shot (detail, materials, light, camera): `.claude/skills/blender-look/SKILL.md`. Rhythm and easing of
the 2D scenes: `.claude/skills/motion-design/SKILL.md`.

## 6. Check, then render
1. `.venv/Scripts/python.exe make_long.py longform/<slug> --steps voice,check`: fix every `[!] pacing`.
2. Smoke-test each scene in low quality (`python -m manim render -ql ... scenes.py Scene`, sequentially)
   and look at their last frames: overlaps, text off-frame, `[cue]`/`[timing]`/`[safe]` lines.
   3D: `python -m src.clips longform/<slug>/scenes3d.py Name output/tests/preview/name.png --stills 0 3 6` and compare the
   shape with a reference photo.
3. Full render: `make_long.py longform/<slug>` (background). Then fix static shots over 5 s and
   check frames every 15 s (contact sheets at full size for the user) and each gag frame.
   Extracts and `SHORTS.md` land in `upload/shorts/`; set `"publish"` (script and `shorts`) to print the dates.
4. `archive.py add` the topic. Do not commit (longform/ is local). Do not publish.

Return ≤ 15 lines: title, duration, chapters, warnings left, what the user must check (music, voice).
