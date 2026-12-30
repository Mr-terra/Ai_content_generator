# AI Short Generator

A vertical short-video generator (YouTube Shorts, Reels, TikTok) driven by **Claude Code**:
Claude picks the topics, writes and fact-checks the scripts, then the project renders the videos
locally (synthetic voice, images, word-synced subtitles, editing).

The bundled example is an English-language channel about embedded software ("Neuron & Node").
Everything is configurable in `channel/` so you can build your own channel.

## What the pipeline does
1. **Voice**: [Chatterbox](https://github.com/resemble-ai/chatterbox) locally (expressive, MIT), cloning a reference clip
   made with [Kokoro](https://github.com/hexgrad/kokoro); or Kokoro alone (fast, per-word timestamps).
   Micro pauses are added between sentences automatically.
2. **Images**: automatic search and download from the [NASA Image Library](https://images.nasa.gov), Pexels and
   Pixabay, your own images, or 2D/3D animations.
3. **Rendering**: 1080×1920, slow zoom, vignette, subtitles synced word by word with the current
   word highlighted (up to 2 lines), optional music.
4. **Output**: `output/shorts/renders/<week>/<script>/<script>.mp4` + `upload.txt` (title, description, hashtags).

## Requirements
- Windows 10/11 (the Python code is portable, but `setup.ps1` and default paths target Windows).
- **Python 3.10 to 3.12** (Kokoro does not support 3.13).
- **FFmpeg** in the PATH: `winget install Gyan.FFmpeg`.
- Recommended: an NVIDIA GPU. Without one, the voice is generated on CPU (slower).
- [Claude Code](https://claude.com/claude-code) (VS Code or terminal) to write the scripts.

## Installation
```powershell
git clone https://github.com/Mr-terra/Ai_content_generator.git
cd Ai_content_generator
powershell -ExecutionPolicy Bypass -File setup.ps1
```
Or, in Claude Code: **"Install the project"**.

Then render the example (no API key needed):
```powershell
.venv\Scripts\python.exe make_short.py weeks\example\01-pathfinder.json
```
Free Pexels / Pixabay keys (`.env`) give more images; Blender is only needed for 3D scenes.

`setup.ps1` also installs Manim (animations) and the Chatterbox voice engine (`chatterbox-tts` with `--no-deps`, then
`requirements-chatterbox.txt`). The first render downloads its weights (~3 GB) from Hugging Face.
Chatterbox runs best on an NVIDIA GPU; on CPU, set `"tts": "kokoro"` for speed.

## Configure your channel
| File | Edit it to… |
|---|---|
| `channel/language.json` | choose the language Claude talks to you in, and the language of the videos |
| `channel/channel.md` | name, audience, tone, duration and word count |
| `channel/domains.md` | the domains / topics covered |
| `channel/schedule.md` | the number of videos per week, the news episode |
| `channel/script-structure.md` | the narrative skeleton of the scripts |
| `channel/editorial-rules.md` | accuracy rules and preferred sources |
| `channel/media.md` | allowed sources of images, music, voices and their licences |
| `channel/validated-settings.md` | long-video settings that worked (voice, music, 3D), starting point of the next ones |
| `channel/publishing.json` | publishing slot of each episode (day, time, timezone) and platforms, used by `upload_pack.py`; uploads are done by hand with each platform's scheduler |
| `topics/backlog.md` | your pool of themes and topics (created from `topics/backlog.example.md` by `setup.ps1`) |
| `topics/archive.md` | every topic already planned, written or published, so none is used twice (created by `archive.py`) |
| `config.json` | voice engine, voice, speed, resolution, subtitles, music, duration bounds |

`plans/*.md`, `topics/backlog.md`, `topics/archive.md` and the scripts in `weeks/` are your channel's content:
they stay local (`.gitignore`). `plans/example-plan.md`, `topics/*.example.md` and `weeks/example/` show their format.

### `channel/language.json`
```json
{ "conversation_language": "French", "video_language": "English" }
```
The voice must speak `video_language`: `make_short.py` warns if it does not.
Kokoro voices exist for English, Spanish, French, Hindi, Italian, Japanese, Portuguese and Chinese
([voice list](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md)).

### `config.json`
| Key | Purpose |
|---|---|
| `tts` | `"chatterbox"` (default) or `"kokoro"` |
| `chatterbox_voice`, `chatterbox_exaggeration`, `chatterbox_cfg_weight`, `chatterbox_seed` | Chatterbox: reference clip whose timbre is copied (your own voice or a synthetic one only), expressiveness (0.5 = natural, higher = more animated, higher pitch), pacing/adherence to the reference, fixed seed |
| `voice`, `lang_code` | Kokoro voice (`bm_george` = British male) and language (`a` US English, `b` UK English, `e` es, `f` fr, `h` hi, `i` it, `j` ja, `p` pt-br, `z` zh) |
| `speed` | voice speed (1.0 = normal; Kokoro only) |
| `pause_marker` | silence (s) inserted by a `[pause]` marker in a narration, e.g. before the call to action |
| `image_sources` | image sources tried in order (`pexels`, `pixabay`, `nasa`); keys in `.env` (copy `.env.example`) |
| `sentence_pause` | micro pause (s) added automatically between sentences (`. ! ? …` followed by a new sentence); 0 = off. No pause between two very short sentences (under `sentence_pause_min_words`, default 3) so beats like "Then again. And again!" keep their rhythm |
| `width`, `height`, `fps` | video format |
| `zoom` | amplitude of the slow zoom on images |
| `font`, `font_size` | subtitle font (.ttf path) and size |
| `sub_max_lines`, `sub_position`, `sub_uppercase` | subtitle lines (max), vertical position (0-1), uppercase |
| `sub_color`, `sub_highlight`, `sub_box_opacity`, `sub_stroke` | text colour, current-word colour, background box opacity, outline width |
| `music`, `music_db` | default track of the Shorts in `assets/music/` (or `null`; a script's own `"music"` wins) and its level in LU under the voice |
| `min_duration`, `max_duration` | duration bounds reported at render time (seconds) |

## Using it with Claude Code
Open the folder in Claude Code and ask (in your conversation language):
1. **"Plan the month"**: Claude proposes themes, topics and news items, then writes `plans/YYYY-MM.md`.
2. **"Write the scripts"**: Claude researches sources and writes `weeks/YYYY-Www/NN-slug.json`.
3. **"Review"**: critical proofreading (facts, duration, varied hooks).
4. **"Produce the month"**: renders the videos.

Claude never publishes anything itself.

### Retention and growth tools
- **Sound effects** generated by code (`src/sfx.py`: pop, click, beep, ding, impact, whoosh...), no
  licence question. Whooshes stay rare: act changes and twists only (`"whoosh": true`).
- **Archive footage** in long videos (`"video_query"`, NASA library, muted, black bars removed).
- **Voice intensity** per block or scene (`"voice": {"exaggeration": 0.9, "cfg_weight": 0.3}`) for tense moments.
- **Numbers in words for the voice** (`"voice": {"spoken": true}`, `src/spoken.py`): "1981" is read "nineteen
  eighty-one"; captions keep the digits.
- **2D and 3D animations**: Manim (`src/manim_kit.py`, machines in `src/machines.py`) and Blender (`src/blender_kit.py`,
  `src/machines3d.py`), in long videos and in Shorts, synced on the voice, rendered automatically and cached.
  3D needs Blender: `winget install --id BlenderFoundation.Blender.LTS.4.5 --exact` (without it, everything else works).
- **Several pictures per Shorts scene** (`"images"`), so the picture changes every 3-4 s.
- **Pacing check** (`make_long.py ... --steps voice,check`): open question in the first 20 s, never
  2 min without a question or open loop.
- **Shorts extracts** of a long video (`"shorts"` in script.json, step `shorts`): 9:16, hook, captions,
  delivered in `upload/shorts/` with their publishing dates (`"publish"`).
- **Feedback loop**: `analytics.py` reads YouTube Studio CSV exports (downloaded by hand into
  `analytics/`), reports weak hooks, packaging and retention drops; lessons go to `channel/learnings.md`,
  which the planner and writers apply.
- **Skills and agents**: `write-long` (`long-writer`), `review-long` (`long-reviewer`), `check-hooks`
  (`hook-checker`, haiku, every Short), `update-learnings`.

## Using it without Claude
```powershell
.venv\Scripts\python.exe make_short.py weeks\example\01-pathfinder.json  # one script (the example)
.venv\Scripts\python.exe upload_pack.py 2026-12                           # upload pack of a month
.venv\Scripts\python.exe make_short.py weeks\2026-W49 weeks\2026-W50        # whole weeks
.venv\Scripts\python.exe make_short.py weeks\2026-W49 --voice am_michael    # try another Kokoro voice
.venv\Scripts\python.exe make_long.py longform\<slug>                     # long video (16:9, Manim animations)
.venv\Scripts\python.exe make_long.py longform\<slug> --steps voice,check  # pacing report before rendering
.venv\Scripts\python.exe -m src.clips longform\example\scenes3d.py F8Turn out.mp4  # try one 2D/3D scene
.venv\Scripts\python.exe analytics.py                                     # report from YouTube Studio exports
```
Script format: see `CLAUDE.md`, section "Script JSON format".

## Licences and rights
- This project: MIT (`LICENSE`).
- Montserrat font: SIL Open Font License (`assets/fonts/OFL.txt`).
- Kokoro-82M weights: Apache-2.0.
- Blender (optional, GPL): a separate program, its renders are yours. 3D machines are drawn by this project's code.
- NASA images: generally not copyrighted, but check each one (credits in `cache/images/*.txt`).
- Music: use the YouTube Audio Library or music you own the rights to. No music is shipped.
- Cloned voices: only your own voice, or one you have written permission to use.

## Structure
```
channel/      channel settings (language, identity, domains, schedule, rules, media)
topics/       topic pool (backlog.md), archive of used topics (archive.md)
plans/        monthly plans
weeks/        JSON scripts, one ISO week per folder (local); weeks/example/ is committed
src/          voice (voice.py, tts_chatterbox.py, timing.py, spoken.py), images and NASA footage (images.py), subtitles (subtitles.py), rendering (render.py), sound effects (sfx.py), 2D/3D animated clips (clips.py, manim_kit.py, machines.py, blender_kit.py, machines3d.py)
make_short.py entry point (Shorts)
make_long.py  long videos: voice, pacing check, Manim animations (src/manim_kit.py), photos and footage, sound effects, chapters, captions .srt, 3 thumbnails (src/thumbnail.py), upload folder, Shorts extracts
analytics.py  report from YouTube Studio CSV exports (analytics/, local) -> channel/learnings.md
longform/     long video scripts + scenes.py + scenes3d.py (local); longform/example/ is committed
archive.py    topic archive: check duplicates, add, sync, mark published
upload_pack.py monthly upload pack: one folder per slot, video named after its title + UPLOAD.md checklist with texts to paste
plan_month.py planning facts for a month (ISO weeks, backlog, closings used); used by the plan-month skill
.claude/skills/  Claude Code skills: plan-month, write-week, review-week, check-hooks, check-images, produce-week, write-long, review-long, update-learnings
.claude/agents/  subagents running them (planner, script-writer, script-reviewer, long-writer, long-reviewer: sonnet; image-checker, producer, hook-checker: haiku)
explore_images.py candidate images (picks 0-5) for queries, to fix a scene's image
config.json   technical settings
setup.ps1     installation
```
