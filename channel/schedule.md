# Publishing schedule

> Settings file: how many videos, when, and which special episodes.

## Planning unit
The month, split into ISO weeks (`weeks/YYYY-Www/`).

## One week = 7 Shorts (one per day)
- **Episodes 01 to 06 — themed (Monday to Saturday)**: a theme shared by the week, true stories.
  Files `01-<slug>.json` to `06-<slug>.json`.
- **Episode 07 — news special (Sunday)**: a notable news item from the previous month.
  Does not need to follow the week's theme. File `07-sunday-<slug>.json`.
  Detailed rules in `script-structure.md`.

To disable the news episode, delete the "Episode 07" line above (and its slot in `publishing.json`).

## Long videos and their extracts (on top of the daily Shorts)
- **Rhythm**: one long video every two weeks (from 2027-01-09: 9 Jan, 23 Jan, 6 Feb), to be reviewed with
  the numbers after the third one.
- **Long video**: Saturday 18:00, ideally the day a Short on the same subject is out at 21:00
  (set the long video as that Short's "Related video").
- **Extracts** (2-3 Shorts cut from it): the following week, at 18:00 on Tuesday, Thursday and Saturday.
  Put last the one closest to a Short already published. That week's Shorts avoid the same subject.
- **One folder to post from**: the extracts and their `SHORTS.md` are delivered inside the long video's
  upload folder, `output/longform/<slug>/upload/shorts/`, with the publishing dates in the sheets.
- Write these dates in the monthly plan (`plans/YYYY-MM.md`).

History: until 2026-12 (weeks 2026-W49 to 2026-W53), a week had 5 Shorts: episodes 01-04
(Monday-Thursday) and the news special `05-sunday-<slug>.json`. The `-sunday-` in a file name
always selects the Sunday slot.
