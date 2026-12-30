# Validated settings (long videos)

> Settings approved by the user on 2026-12-30 on "Why NASA Didn't Trust Its Own Software"
> (`longform/shuttle-five-computers/`, local). Starting point of every new long video: copy them,
> change only what the topic requires, and tell the user what changed.

| Element | Validated value |
|---|---|
| Length | 8:57, 1485 words, 8 chapters, 27 blocks |
| Voice | Chatterbox, settings of `config.json`; script level `"voice": {"spoken": true}` |
| Tense voice ("C") | `{"exaggeration": 0.9, "cfg_weight": 0.3}` on 3 blocks: the hook and the two blocks of the crisis; try several `seed` values, it often adds or drops words |
| Music | 3 tracks, one per act, changes on chapter cards with a 4-5 s fade; `music_db` -14 |
| Whooshes | 2 in the whole video, at the act changes |
| 3D | 3 shots of 6-10 s, each followed by its diagram in the same block (`scene3d` + `until` + `anim`): the test aircraft when the voice introduces it, the machine losing control, the peak in orbit |
| 2D | explanatory diagrams everywhere else, recognizable machines (orbiter mounted on its tank) |
| Real images | 1 archive photo, 1 adapted NASA diagram, 2 NASA film clips, all captioned |
| Humour | a few light jokes, each with a small visual gag |
| Loudness | long video -16 LUFS, extracts -14 LUFS |
| Extracts | 3 (34-48 s), delivered in `upload/shorts/` |

Approved again on the second video, Apollo 1202 (`longform/apollo-1202-alarm/`, 8:53, 2026-12-30), with the same settings.

Still open for improvement on the next one: more real people, diagrams placed inside the machine,
no empty screen at the start of a scene (`script-structure.md` "Long video").

What the user checks by ear: years and numbers, technical names. A clean transcript does not prove
the pronunciation is right.

## Shorts (from 2027-W02)

- Music on every Short, one track each, same file for all platforms; `music_db` -14, approved on 2027-W02/04 with "Nebula" (2026-12-30).
- Voice pauses (`config.json`, approved 2026-12-30 on 2027-W03/05 Hubble): `sentence_pause` 0.3 (about 0.4 s heard at each full stop,
  also when the picture changes), `comma_pause` 0.2, `word_pause` 0.08. A full stop always lasts longer than a comma.
- Humour (same Short): bold, 3-5 jokes built into the sentences, each with a big visual gag (chat bubbles, error pop-ups,
  WANTED poster from a real NASA photo, timeline).
- Loop: last sentence into the first, one clip cut so that its end is where the Short starts.
