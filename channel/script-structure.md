# Script structure

> Settings file: the narrative skeleton of each episode type.
> Timings are indicative and follow the target duration in `channel.md`.

## Principle: a coherent story first
Each script is a dramatized story with one continuous thread
(mystery → stakes → mechanism → named culprit → resolution → punchline).
Each scene answers the question left by the previous one. Short sentences,
suspense before the technical reveal. An accurate but flat script must be rewritten.

**The red thread (fil rouge)**: one central question, asked in the hook and answered only at
the end (who or what caused it, did it work, what saved them). Everything in between moves
toward that answer and raises the tension (a deadline, a risk, a failed attempt). Shorts: one
question, one mini-twist in the middle. Long videos: one question for the whole video, a
recurring "character" (a machine, a team, a bug) and smaller questions opened and closed
along the way.

## Themed episode (Short, 40-50 s, from 2027-W02)
1. **Hook (0-2 s)**: the first sentence is 8 words max and opens the central question
   with the problem, the threat or the paradox. **Never open on a date** (nor "In 1969..."): the date
   comes in the second sentence or later ("Seconds from the Moon, the computer starts failing.").
   Never "Did you know", never a greeting.
   `hook_text` (2-5 words, big and centred on the first frame) doubles it on screen and
   is also the cover frame (the Short's thumbnail).
2. **Tension (2-10 s)**: the stakes in one or two sentences.
3. **Development (10-38 s)**: 1 or 2 real technical terms, explained simply, one idea per scene,
   a mini-twist in the middle. Short sentences, no filler, no transition phrases.
4. **Answer + loop (last 5-8 s)**: the answer to the central question, then a last sentence
   that runs straight into the first sentence of the script, so the replay feels seamless
   (e.g. last: "...and that is exactly why" → first: "NASA never trusted a single computer.").
   The loop is a rule, not a bonus (user's request, 2026-12-30): read the last sentence then the first one aloud, they
   must make one natural sentence or a natural exchange (last: "And now you know..." → first: "Who fixes a telescope
   nobody visits anymore?"). The picture loops too: the last shot leads into the first (same image, or one clip
   cut so that its end is where the Short starts). The music loops by itself (`src/render.py`).
   No call to action, no "subscribe", no "that's it": the follow invitation goes in the pinned
   comment and the description.

**Visual rhythm (Shorts, from 2027-W02)**: the picture changes every 3-4 s (another image, a zoom on
a detail, an animation step), never one still image for a whole 8 s scene.

## Closing (Shorts up to 2027-W01, kept for reference)
- **Two beats, separated by a breath**: first the story's final line, then a `[pause]` marker,
  then the call to action. Example:
  `"The killer? A switch nobody flipped. [pause] More near-disasters from deep space are coming. Stay close."`
  `[pause]` inserts a silence of `pause_marker` seconds (`config.json`); `[pause=1.2]` sets it explicitly.
- **Never the same call to action twice in a month.** Rotate between styles, for example:
  - teaser of the next episode of the theme ("Tomorrow: the rocket that died of a number too big.");
  - callback to the hook ("July 1997. A lesson every engineer still learns.") + follow;
  - question to the viewer ("Would you have found it? Follow for the next case.");
  - promise of the series ("One mission-saving bug a day. This is just the start.");
  - quiet invitation ("If this kind of story is your thing, you know what to do.").
  Avoid stock phrases such as "Follow for more" or "Follow for the next one" as the whole CTA.
- The monthly plan keeps a **"Closings used"** list; check it before writing a new one.

## News special episode
- **Topic**: a news item from the month before the publishing month, with a real impact
  on a covered domain (new standard or regulation, major launch, incident,
  technical breakthrough, major release of a tool or an OS).
- **Sources**: at least 2, including one primary source (official release, agency,
  standards body, technical publication). No rumours or leaks.
- **Date**: check that the event happened in the target month; give the exact date in the description.
- **Structure**: the announcement (0-2 s, 8 words max, what is at risk, not the date) → why it matters (2-10 s) → the technical
  explanation (10-38 s) → what changes next + loop line (last 5-8 s), as in the themed episode.
- **Writing**: fully rephrase, never copy sentences from articles. Factual tone,
  no sensationalism, no opinions on political topics.
- **Images**: never press photos from companies or media. NASA/ESA if relevant,
  otherwise `"image": null` and Pexels keywords in the plan.

## Long video (16:9, 8-12 min)
Every second must justify staying. Pacing to respect (times for ~10 min, scale to the length):
1. **Hook (0:00-0:15)**: no intro, no greeting, no chapter card: the story starts on the first frame.
   Open the central question (the red thread) and keep its answer for later. A strong visual
   change by second 3.
2. **Setup (0:15-0:45)**: the stakes (why it matters) and a quick roadmap of what the viewer will
   see ("In this video, you'll see...").
3. **Core (0:45 to the climax)**:
   - something new on screen every 3-5 s (an animation step, a photo, a text); the renderer
     also adds a slow camera drift, and `make_long.py` reports any static shot over 5 s;
   - an open loop about every 2 minutes: announce something to come ("as you'll see, even a
     majority can be wrong"), and pay it off later;
   - breathing: alternate fast passages with calmer ones for a key concept or an emotion.
   - **music**: 2 or 3 tracks per video at most (frequent changes break immersion), one per act
     (e.g. mystery and explanation → rising tension → resolution). Change only on a chapter card at
     a major turn of the story, with a long crossfade (4-5 s); `start` picks the part of a track that
     fits. Tracks long enough to cover their act without looping.
4. **Climax (last 1.5-2 min before the outro)**: the main answer, the lesson promised by the
   title. Do not drag once it is given.
- **Thumbnail promise**: the first 5 s show the subject and the question of the title and thumbnail.
- **Diagrams in context**: place the schematic inside the machine it belongs to (the computers inside the
  drawn Shuttle, the part that fails and what its failure does), not only labelled boxes on an empty
  background. The explanatory diagrams stay; vary their layout from one chapter to the next.
- **People**: show at least one named engineer, astronaut or operator with a real archive photo.
- **No empty screen**: the first element of a scene appears within 0.5 s.
- **Archive footage**: 2-3 short real clips (3-12 s) on the key real moments (launch, landing,
  control room), NASA video library (`video_query`), captioned, sound muted.
- **Sound effects** (`src/sfx.py`): whooshes rare and strategic, never on every cut: automatic on the
  chapter cards that open a new act (where a music cue starts), plus `"whoosh": true` on the block of
  a twist or big turn (at least 60 s apart); `self.sfx(...)` in scenes on appearances, alarms and gags.
  Shorts: impact under the hook, `"whoosh": true` on the mini-twist scene only (1-2 per Short).
- **Voice**: `"voice": {"exaggeration": 0.9, "cfg_weight": 0.3}` on the 1-3 most tense blocks only
  (after listening to output/tests/voice_test/ samples), calmer default elsewhere.
- **Pacing check**: `make_long.py ... --steps voice,check` (before the long renders) flags a missing
  open question in the first 20 s and any 2 min without a question or open loop (`"loop": true`).
- **Shorts extracts** (`shorts`): 2-3 self-contained moments of 30-60 s (start on a strong line,
  not "which brings us back..."; `cut_start` trims the first seconds), each with its `hook_text`.
5. **Outro bridge (last 10-15 s)**: no "thanks for watching", no long goodbye. Bridge straight to
   another video of the channel (an existing Short or long video on a linked topic: "That story
   is right here"), with the right half of the frame left free for YouTube's end screen (5-20 s).
