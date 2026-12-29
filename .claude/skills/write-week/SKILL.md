---
name: write-week
description: Research and write the scripts of one ISO week (weeks/YYYY-Www/*.json) from the monthly plan, then fill the plan's notes. Use for "write the scripts" / "write week YYYY-Www".
---

# Write one week of scripts

Input: a week label `YYYY-Www`. Work on that week only.

1. Read only what you need: the week's section of `plans/YYYY-MM.md` (topics, angles, target
   files) and its "Closings used" table; `channel/channel.md` (format, tone, word range),
   `channel/script-structure.md`, `channel/editorial-rules.md`; one existing script of a previous
   week as a format example. Do not read other weeks' scripts.
2. Research each topic with WebSearch in `standard` mode; use `extended` only for the news episode
   or when standard results are thin. WebFetch only for a primary page you must quote.
   Keep 3 key facts per topic with a reliable source each. Drop what has a single weak source.
   News episode: event dated in the month before the publishing month, primary source required.
3. Write each `weeks/YYYY-Www/NN-slug.json` (format: CLAUDE.md "Script JSON format"):
   - 7 scenes, 130-170 words (exclude `[pause]`), one continuous story (script-structure.md);
   - title ≤ 60 chars, none of `? : " / \ * < > |` (it becomes the video file name); curious but
     true (editorial-rules.md "Titles and thumbnails"): tease the twist, hide the answer, never invent;
   - closing = final line + `[pause]` + a call to action not already in "Closings used";
   - hooks and closings varied across the week (no two hooks starting the same way);
   - `image_query` per scene (see channel/media.md); space scripts `"image_source": ["nasa","pixabay","pexels"]`.
   Write the files with a small Python script (json.dumps, ensure_ascii=False), then count words:
   `from src.voice import strip_markers` (run with PYTHONPATH=.). Fix until every script is in range.
4. `.venv/Scripts/python.exe archive.py sync`. If a topic changed: `archive.py check` it and fix its row.
5. In the plan, for each script replace `_to fill when writing_` with: file + word count + "✅ written",
   **Facts to check** (3, with URL), **Dropped**, **Concepts explained** (one sentence each, in
   `conversation_language` from channel/language.json). Append the closings to "Closings used".
6. Do not render, do not commit (scripts and plans are local, in .gitignore).

Return to the caller in ≤ 15 lines: per script `NN title — words`, facts you could not verify,
anything the user must decide. No script text.
