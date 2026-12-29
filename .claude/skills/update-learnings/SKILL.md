---
name: update-learnings
description: Turn YouTube Studio exports (analytics/) into lessons in channel/learnings.md that the planner and writers apply. Use when the user has dropped new analytics exports, or for "what works on the channel" / "update the learnings".
---

# Update the learnings

1. If `analytics/` has no CSV, tell the user how to export (analytics.py docstring: YouTube Studio >
   Analytics > Advanced mode > Content > Export; one retention export per long video into
   `analytics/retention/<slug>.csv`). Never use the YouTube API or a browser.
2. Run `.venv/Scripts/python.exe analytics.py` and read the newest `analytics/report-*.md`.
3. Compare the best and worst videos: hook type (date, number, object, person, question),
   hook_text, title pattern, theme/domain, length, loop ending, jokes, footage, publishing day.
   Retention drops of long videos: open the named blocks in `longform/<slug>/script.json` and say
   what happens there (long explanation, no visual change, a joke that falls flat...).
4. Update `channel/learnings.md`: keep it under ~40 lines, newest evidence first. Each lesson =
   one line + the evidence (videos, numbers, date). Separate "confirmed" (3+ videos) from
   "to test". Remove lessons the new data contradicts. Small samples (< 500 views) are hints only.
5. Summarise to the user in `conversation_language` (≤ 10 lines): what works, what to change,
   what to test next month. Commit `channel/learnings.md` ("Learnings: <month>"). Do not push.
