---
name: check-hooks
description: Quick check of the hooks, hook_text, titles and loop endings of every Short of one week (weeks/YYYY-Www), with rewrite proposals. Cheap pass for all scripts (the full review only covers news and advanced ones). Use for "check the hooks of week YYYY-Www".
---

# Check the hooks of one week

Input: `YYYY-Www`. Read every `weeks/YYYY-Www/*.json`, `channel/editorial-rules.md` (titles, variety),
the "Themed Short" part of `channel/script-structure.md`, and `channel/learnings.md` if it exists.
Also read the first sentences of the other weeks of the same month (hooks must be unique in a month).

For each script, score 1-5 and say why in one line:
1. **First sentence**: ≤ 8 words, concrete (a danger, a number, an object, a person), never opening on a date ("July 1969."), creates a question
   in the first 2 s; no slow context, no "Did you know", no greeting.
2. **hook_text**: 2-5 words, readable in 1 s, complements (does not repeat) the first sentence and the title.
3. **Title**: curious but true, ≤ 60 chars, no `? : " / \ * < > |`, does not give the answer away.
4. **Tension and loop**: a mini-twist in the middle; the answer comes in the last seconds; the last
   line flows back into the first sentence; no call to action.
5. **Variety**: no two hooks of the week (or month) starting the same way.

Do not edit the files and do not change facts. For every score under 4, propose a rewrite of the
weak element (same facts). Return a table `NN | hook | hook_text | title | loop | proposal` in ≤ 25 lines;
the main session applies the proposals the user (or the script-writer) accepts.
