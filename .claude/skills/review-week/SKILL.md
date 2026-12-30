---
name: review-week
description: Critic review of a week's riskiest scripts (the Sunday news episode and the advanced episode) with direct fixes. Use for "review" / "relecture" of a week.
---

# Review one week

Input: `YYYY-Www`. Review only two scripts: the news episode (`*-sunday-*.json`) and the episode
marked "(advanced)" in the plan (unless the user names other scripts). For the others, only run the
mechanical checks below (word count, title characters, hook, picture rhythm, loop) without rewriting. Read those scripts, the week's plan section, and
`channel/script-structure.md`. Check each script:
- one coherent story (mystery → stakes → mechanism → resolution → punchline), each scene answering the previous one;
- every factual claim backed by the plan's "Facts to check" or the script's sources; dates exact
  (news: inside the target month); no claim the plan lists as "Dropped";
- 100-125 words (exclude `[pause]`), 8-10 scenes, title ≤ 60 chars without `? : " / \ * < > |`;
- first sentence ≤ 8 words, `hook_text` present (2-5 words); hooks not starting the same way within the week;
- the hook does not open on a date;
- script level `"voice": {"spoken": true}` present (2027-W02 on); read the spoken form of every year and number:
  `.venv/Scripts/python.exe -m src.spoken "<narration>"` (a wrong reading: `"say"` or words in the narration);
- each image, `images` entry or animation shows what its sentence says; the picture changes every 3-4 s;
  animations (0-2 per Short) show something a photo cannot, and are technically right;
- the last sentence flows into the first one (read them end to start); no call to action;
- one central question asked in the hook and answered at the end, with rising tension;
- technical terms explained in the narration in plain words;
- title sparks curiosity and every promise it makes is paid off in the script (editorial-rules.md).
Fix the JSON directly (keep word counts in range), update the plan if a fact changed.
Return ≤ 10 lines: what you changed and why, and anything needing the user's decision.
