---
name: review-long
description: Critic review of a long video (longform/<slug>/script.json + scenes.py) before the full render - retention, accuracy, packaging, humour, sound and Shorts extracts - with direct fixes to the script. Use for "review the long video <slug>".
---

# Review a long video

Input: `longform/<slug>`. Read `script.json`, `scenes.py`, `channel/script-structure.md` ("Long video"),
`channel/editorial-rules.md`, `channel/learnings.md`. If the voice exists, run
`.venv/Scripts/python.exe make_long.py longform/<slug> --steps voice,check` and use its timings.

## Checklist (fix directly when the fix is clear; ask when it changes the story or a fact)
1. **Packaging**: title curious but true, ≤ 60 chars, Windows-safe; 3 thumbnails with 3 different
   images, 1-3 words, text never repeats the title; the first 5 s show what they promise.
2. **Hook**: story on frame 1, the central question opened within 20 s, no greeting.
3. **Setup**: stakes + roadmap by 0:45.
4. **Retention**: open loop or question at least every 2 min (check output), each loop paid off
   later; no block over 30 s without a visual step; breathing after dense passages; climax not
   dragged; outro bridge to a real video of the channel (`end_screen`).
5. **Accuracy**: every figure and date sourced (`sources`); WebSearch any doubtful fact; no invented
   quotes or feelings; humour true and never near accidents or victims.
6. **Lightness**: 3-5 jokes, American deadpan, each backed by a visual gag in scenes.py on the same word.
7. **Sound**: music 2-3 tracks, changes on chapter cards only; sfx not on serious moments, not
   denser than one every ~5 s; whooshes rare (act changes, `"whoosh": true` on a twist, ≥ 60 s apart);
   `voice` {"exaggeration": 0.9, "cfg_weight": 0.3} only on the most tense blocks;
   script level `"voice": {"spoken": true}` present, no `digits read as they are` warning in the check step.
8. **Footage and photos**: real moments only, NASA source; captions, circles and labels match the picture
   and the voice at that moment (date, place, part shown); at least one named person with a real photo.
   **Animation**: diagrams drawn inside their machine, layouts varied; machines animated, true to their shape;
   machines drawn as they really are assembled (the orbiter rides on its tank, never beside it);
   2-3 3D shots of 5-10 s, one where the main machine is presented; the first element of every scene on screen within 0.5 s.
9. **Shorts extracts** (`upload/shorts/`): 2-3, 30-60 s, self-contained first sentence, strong `hook_text`, ends on a
   line that works alone.
10. **Community**: `pinned_comment` is a genuine question (no bait), `series` set.

Return ≤ 20 lines: fixes made (block ids), decisions needed from the user, facts you could not verify.
