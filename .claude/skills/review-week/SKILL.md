---
name: review-week
description: Critic review of a week's riskiest scripts (the Sunday news episode and the advanced episode) with direct fixes. Use for "review" / "relecture" of a week.
---

# Review one week

Input: `YYYY-Www`. Review only two scripts: the news episode (`*-sunday-*.json`) and the episode
marked "(advanced)" in the plan (unless the user names other scripts). For the others, only run the
mechanical checks below (word count, title characters, closings) without rewriting. Read those scripts, the week's plan section, "Closings used", and
`channel/script-structure.md`. Check each script:
- one coherent story (mystery → stakes → mechanism → resolution → punchline), each scene answering the previous one;
- every factual claim backed by the plan's "Facts to check" or the script's sources; dates exact
  (news: inside the target month); no claim the plan lists as "Dropped";
- 130-170 words (exclude `[pause]`), 7 scenes, title ≤ 60 chars without `? : " / \ * < > |`;
- hooks not starting the same way within the week; closings unique in the month, `[pause]` before each call to action;
- technical terms explained in the narration in plain words;
- title sparks curiosity and every promise it makes is paid off in the script (editorial-rules.md).
Fix the JSON directly (keep word counts in range), update the plan if a fact or closing changed.
Return ≤ 10 lines: what you changed and why, and anything needing the user's decision.
