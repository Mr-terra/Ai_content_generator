---
name: viewer-test
description: Viewer test of every Short of one week - an agent that knows nothing of the subject reads only the narration and says where it is bored or lost. Run after writing, before the images and the render. Use for "viewer test of week YYYY-Www".
---

# Viewer test of one week

Input: `YYYY-Www` (or one script). Run by the main session, for every Short (from 2027-W03).

1. Print the narrations, without titles or file names:
   `.venv/Scripts/python.exe viewer_text.py weeks/YYYY-Www`
2. Call the `viewer-tester` agent with that text only. Give it no title, topic, file path or context: its ignorance is the test.
3. Compare its "Retell" with the central question and answer in the plan: a wrong retelling means the script is unclear,
   even if the agent says it understood.
4. Fix, with the same facts and the word range of `channel/channel.md`: a "Lost" on a word the story needs, a swipe before the
   mini-twist, a question left unanswered, a repeated line. Ignore mere taste. Large rewrites go back to `script-writer`.
5. After a real rewrite, test that Short again with a **new** agent (the first one now knows the story). Two rounds at most.

Tell the user in one line per Short: verdict, what was changed.
