---
name: review-week
description: Critic review of one week's scripts (story, facts, dates, word count, varied hooks and closings, explained terms) with direct fixes. Use for "review" / "relecture" of a week.
---

# Review one week

Input: `YYYY-Www`. Read the week's scripts, the week's plan section, "Closings used", and
`channel/script-structure.md`. Check each script:
- one coherent story (mystery → stakes → mechanism → resolution → punchline), each scene answering the previous one;
- every factual claim backed by the plan's "Facts to check" or the script's sources; dates exact
  (news: inside the target month); no claim the plan lists as "Dropped";
- 130-170 words (exclude `[pause]`), 7 scenes, title ≤ 60 chars without `? : " / \ * < > |`;
- hooks not starting the same way within the week; closings unique in the month, `[pause]` before each call to action;
- technical terms explained in the narration in plain words.
Fix the JSON directly (keep word counts in range), update the plan if a fact or closing changed.
Return ≤ 10 lines: what you changed and why, and anything needing the user's decision.
