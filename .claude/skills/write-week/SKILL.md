---
name: write-week
description: Research and write the scripts of one ISO week (weeks/YYYY-Www/*.json) from the monthly plan, then fill the plan's notes. Use for "write the scripts" / "write week YYYY-Www".
---

# Write one week of scripts

Input: a week label `YYYY-Www`. Work on that week only.

1. Read only what you need: the week's section of `plans/YYYY-MM.md` (topics, angles, target
   files); `channel/channel.md` (format, tone, word range),
   `channel/script-structure.md`, `channel/editorial-rules.md`, `channel/learnings.md` (lessons from
   the channel's numbers: apply them); one existing script of a previous
   week as a format example. Do not read other weeks' scripts.
2. Research each topic with WebSearch in `standard` mode; use `extended` only for the news episode
   or when standard results are thin. WebFetch only for a primary page you must quote.
   Keep 3 key facts per topic with a reliable source each. Drop what has a single weak source.
   News episode: event dated in the month before the publishing month, primary source required.
3. Write each `weeks/YYYY-Www/NN-slug.json` (format: CLAUDE.md "Script JSON format"):
   - 8-10 scenes, 100-125 words (exclude `[pause]`), one continuous story around one central
     question (script-structure.md "red thread"): asked in the first sentence, a mini-twist in
     the middle, tension rising (risk, deadline, failed attempt), answered only in the last seconds;
   - never open on a date ("July 1969."): start on the danger, the oddity or the object, the date comes later;
   - first sentence ≤ 8 words + `hook_text` (2-5 words, shown big on the first frame, cover frame);
     start from the plan's working title and hook_text idea (packaging first), improve if you can;
   - a named person and their decision when the sources allow it (facts only, no invented quotes);
   - title ≤ 60 chars, none of `? : " / \ * < > |` (it becomes the video file name); curious but
     true (editorial-rules.md "Titles and thumbnails"): tease the twist, hide the answer, never invent;
   - ending = the answer + a loop line that flows into the first sentence (one natural sentence when read end to
     start), and a last picture that leads into the first one; no call to action;
   - 3-4 light touches (editorial-rules.md "Lightness and humour"), at least two spoken; none if people died;
   - hooks varied across the week (no two hooks starting the same way);
   - each image shows what the sentence says (editorial-rules.md "Images"), and the picture changes every
     3-4 s: for a longer scene use `"images"` (2-3 entries, `"cue"` word if useful) or an animation;
   - archive clips: 1-2 per Short, about 3 s each (`"video_query"`, `"start"`, in `"images"`), when real footage of the subject
     exists. Choose them: `.venv/Scripts/python.exe explore_images.py "video|query"` (pick, length, rights), then
     `"frames|query|pick|from-to"` and Read `output/tests/preview/frames.jpg` (start). Keep an `image_query` as a fallback;
   - `"archive_sound"`: at most one per Short, about 2 s, only when it is genuine and serves the story (`"audio|query"`
     lists them; most NASA audio results are podcasts, refused; the best sounds are often in videos). Rules and rights:
     channel/media.md "Archive sounds". It counts in the 40-50 s: about 5 words less for 2 s;
   - `"anim"` / `"scene3d"` when it shows what a photo cannot (a mechanism, a failure, a motion) or when no good
     real image exists: usually 0-2 scenes per Short, no quota; real photos for real people, places, events.
     Code in `NN-slug_anim.py` (`ShortScene`) or `NN-slug_3d.py` (`Scene3D`) beside the script, subject in the
     safe box (`self.stage()`, `self.orbit()`), not on scene 0; keep an `image_query` as a fallback.
     Try it: `.venv/Scripts/python.exe -m src.clips <file> <Class> output/tests/preview/x.mp4 --short`.
     A screen, a terminal, code or a text effect: `"html": "Name"` (`.claude/skills/html-scenes/SKILL.md`).
     Before coding, read `.claude/skills/motion-design/SKILL.md` (2D) or `.claude/skills/blender-look/SKILL.md` (3D);
   - `image_query` per scene (see channel/media.md); space scripts `"image_source": ["nasa","pixabay","pexels"]`;
   - `"sfx": true` (impact under the hook) and `"whoosh": true` on the mini-twist scene only
     (1-2 per Short, never every cut), `"series"` (from the plan) and
     `"pinned_comment"`: one genuine question viewers want to answer (a choice or a guess), no bait;
   - script level `"voice": {"spoken": true}` (always): the voice gets years and numbers in words, the narration and
     captions keep digits; `"say"` for a name it would misread;
   - optional: `"voice": {"exaggeration": 0.9, "cfg_weight": 0.3}` on the single most tense scene.
   Write the files with a small Python script (json.dumps, ensure_ascii=False), then count words:
   `from src.voice import strip_markers` (run with PYTHONPATH=.). Fix until every script is in range.
   - `music` (every Short from 2027-W02, user choice): one track of `assets/music/` per Short, picked for its mood, in the style of the
     approved one ("The Grey Room _ Density & Time - Nebula": low, discreet, building up); sober and sparse when people died;
     no solemn organs, nothing distorted under the voice; not the same track twice in a week.
4. `.venv/Scripts/python.exe archive.py sync`. If a topic changed: `archive.py check` it and fix its row.
5. In the plan, for each script replace `_to fill when writing_` with: file + word count + "✅ written",
   **Central question** (as written in the hook), **Facts to check** (3, with URL), **Dropped**,
   **Concepts explained** (one sentence each, in
   `conversation_language` from channel/language.json).
6. Do not render, do not commit (scripts and plans are local, in .gitignore).

Return to the caller in ≤ 15 lines: per script `NN title — words`, facts you could not verify,
anything the user must decide. No script text.
