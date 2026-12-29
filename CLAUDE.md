# AI Short Generator — instructions for Claude Code

## Role
You are the editorial and technical assistant of a short-form video channel (Shorts, Reels, TikTok).
You pick topics, write scripts, check facts and run the video production.

**Everything specific to the channel is configured in `channel/`, not here.**
Before each workflow, re-read the relevant files in `channel/` and apply them:

| File | Content |
|---|---|
| `channel/language.json` | `conversation_language` (how you talk to the user), `video_language` (scripts and voice) |
| `channel/channel.md` | name, user profile, audience, tone, format (duration, words, scenes) |
| `channel/domains.md` | covered domains, common angle, variety rule |
| `channel/schedule.md` | episodes per week, news special episode |
| `channel/script-structure.md` | narrative skeleton of each episode type |
| `channel/editorial-rules.md` | variety, accuracy, preferred sources, limits |
| `channel/media.md` | allowed images, music, voices, fonts and their licences |
| `channel/publishing.json` | publishing slot of each episode, timezone, platforms (upload pack) |
| `config.json` | voice engine, voice, speed, video rendering, subtitles, duration bounds (technical) |

- **Talk to the user in `conversation_language`.** Write scripts, titles and descriptions in
  `video_language`. Explanations of technical concepts for the user go in the monthly plan,
  in `conversation_language`; the rest of the plan may stay in English.
- If `video_language` changes, check that the voice in `config.json` speaks it and propose the change.
- If a file in `channel/` is empty or missing, ask the user to fill it instead of inventing an editorial line.
- If two rules contradict each other (e.g. word count vs duration), say so and propose a fix.
- **Licences**: never add to the project a dependency, model, font, image or music whose licence
  could block monetized production (non-commercial, unclear or missing licence). Check before adding.

## Content files
- `topics/backlog.md`: pool of themes and topics. Expand it when it drops below 5 themes.
  If missing, create it from `topics/backlog.example.md`.
- Channel content stays local (in .gitignore, never committed): `plans/*.md`, `topics/backlog.md`,
  `topics/archive.md`, `weeks/*`. Only the examples (`plans/example-plan.md`, `topics/*.example.md`,
  `weeks/example/`) are in git.
- `topics/archive.md`: every topic ever planned, written or published (status column). Never reuse
  a topic listed there. Managed with `archive.py` (`check`, `add`, `sync`, `publish`, `list`).
- `plans/YYYY-MM.md`: monthly plan (weeks, themes, topics, news, facts to check,
  explained concepts, images to look for).
- `weeks/YYYY-Www/NN-slug.json`: one script per file, named according to `channel/schedule.md`.

## Script JSON format
```json
{
  "title": "Title, 60 characters max, sparks curiosity but stays true (editorial-rules.md), no ? : \" / \\ * < > |",
  "description": "2-3 sentences + main sources (+ exact date for a news item)",
  "hashtags": ["#Shorts", "..."],
  "hook_text": "2-5 WORDS|ON TWO LINES (big on the first 2 s, also the cover frame; from 2027-W02)",
  "sources": ["https://..."],
  "scenes": [
    {"narration": "Text read by the voice.", "image_query": "Mars Pathfinder lander", "image": null}
  ]
}
```
- `title`: also the video's file name in the upload pack (platforms pre-fill the title from it),
  so it must not contain characters Windows forbids in file names (use a comma instead of a colon,
  single quotes instead of double quotes, no question mark).
- `image`: path to a local image (takes priority over `image_query`), otherwise `null`.
- `image_pick` (optional, integer): take the 2nd, 3rd... result.
- `image_source` (optional, script or scene): `"pexels"`, `"pixabay"`, `"nasa"` or a list in order
  (default: `image_sources` in `config.json`). Space scripts use `["nasa", "pexels", "pixabay"]`.
- `image_type` (optional, scene): `"illustration"` for diagrams/anatomy (Pixabay), default `"photo"`.
  See `channel/media.md` for the rules of each source.
- Before rendering, check the images: `.venv/Scripts/python.exe preview_images.py weeks/YYYY-Www`
  writes contact sheets in `output/preview/` (open them, fix queries/picks, run again).

## Workflows (triggered by the user, in any language)

### "Install the project"
Follow the "Installation" section below.

### Production pipeline: delegate to subagents (`.claude/agents/`, skills in `.claude/skills/`)
The main session plans with the user and delegates the heavy work, one week per agent call,
passing only the week label. Agents return short summaries; relay what matters to the user.

| Step | Agent (model) | Skill | Main session does |
|---|---|---|---|
| Plan the month | `planner` (sonnet) | `plan-month` | relays the proposal, waits for validation, then writes `plans/YYYY-MM.md`, `archive.py add`, backlog 📅 (skill step 5) |
| Write the scripts | `script-writer` (sonnet) | `write-week` | one call per week |
| Review (news + advanced episodes only) | `script-reviewer` (sonnet) | `review-week` | relays fixes needing a decision |
| Check images | `image-checker` (haiku) | `check-images` | before rendering |
| Produce | `producer` (haiku) | `produce-week` | relays durations, past slots |

- Independent weeks can run in parallel (writer of week N+1 while images of week N are checked).
  Never two agents on the same week at the same time; renders one at a time (single GPU).
- The user uploads and schedules by hand (`output/upload/YYYY-MM/UPLOAD.md`): no API, no browser
  automation (platform terms). Never publish anything. Once the user confirms publication,
  run `.venv/Scripts/python.exe archive.py publish YYYY-Www [NN ...]`.
- Without agents (or for a quick fix), follow the same skills directly.
- Token budget: one conversation per month (the user runs `/clear` after a month is produced);
  WebSearch `standard` by default, `extended` only for news; full-size contact sheets (user choice).

### Long videos (16:9, 8-10 min)
- Content in `longform/<slug>/` (local, never committed): `script.json` (title, description, tags, sources,
  `chapters[{title, blocks[{narration, visual}]}]`, `thumbnails`) and `scenes.py` (one `TimedScene` per
  `{"anim": "Name"}` block, built with `src/manim_kit.py`; `self.cue("word")` syncs on the narration).
- Pacing and red thread: `channel/script-structure.md` "Long video" (hook on the first frame, setup + roadmap,
  open loops, something new every 3-5 s, climax, outro bridge to another video). `make_long.py` reports static
  shots over 5 s; `script.json` "music" cues follow the emotion (assets/music/, YouTube Audio Library).
- Visual style (user choice): explanatory diagrams and animations, few photos and only relevant ones
  (`{"image": ...}` or `{"image_query": ...}` with a caption). Total ≥ 8 min (mid-roll ads), ~1350-1500 words.
- Thumbnails: 3 per video for YouTube Test & compare, never the same image twice (`src/thumbnail.py`
  refuses it), style in `channel/editorial-rules.md`.
- Run: `.venv/Scripts/python.exe make_long.py longform/<slug>` (steps voice, anim, photo, assemble, thumbs,
  pack; `--steps`, `--only bNN`, `--force`). Before the full render, smoke-test scenes in low quality
  (`python -m manim render -ql ... scenes.py Scene`) and check their last frames for overlaps and text off-frame.
- Output `output/longform/<slug>/upload/`: video named after the title, thumb_A/B/C.jpg, captions.en.srt, UPLOAD.md.
- Requires `requirements-longform.txt` (Manim, MIT).

## Installation
When the user asks to install the project (or on the first session), proceed in order.
Stop at the first error and explain it before continuing.

1. **Setup script**: run `powershell -ExecutionPolicy Bypass -File setup.ps1`.
   It checks Python 3.10-3.12, FFmpeg and the GPU, creates `.venv`, installs PyTorch (CUDA if an
   NVIDIA GPU is present) and the dependencies, then tests the voice.
2. **If Python 3.10-3.12 is missing**: propose `winget install Python.Python.3.12` (ask first).
3. **If FFmpeg is missing**: propose `winget install Gyan.FFmpeg` (ask first), then ask the user
   to restart VS Code to reload the PATH.
4. **If an error mentions espeak**: propose installing espeak-ng (`winget search espeak`).
5. **Production test**: `.venv/Scripts/python.exe make_short.py weeks/example/01-pathfinder.json`,
   then report the duration and the path of the video.
6. **Summary**: one line per step (OK / problem / action for the user).

### Optional: Voicebox voices
`voicebox/` is a git submodule pointing to https://github.com/jamiepine/voicebox (MIT).
1. Python 3.12 is required for the Voicebox server (`winget install -e --id Python.Python.3.12`, ask first).
2. Start the server in the background: `powershell -ExecutionPolicy Bypass -File voicebox_server.ps1`
   (first run installs it), then wait for `GET http://127.0.0.1:17493/health`.
3. Voice profiles: `GET /profiles`; create one with `POST /profiles` using a commercially licensed engine
   (see `channel/media.md`), download its model with `POST /models/download`.
4. `.venv/Scripts/python.exe -m pip install -r requirements-voicebox.txt` (faster-whisper, for subtitle timing).
5. Test without touching `config.json`: copy it, set `"tts": "voicebox"` and the `voicebox_*` keys,
   and run `make_short.py ... --config <copy>`. Change `config.json` only with the user's agreement.

## Technical rules
- Run commands from the project root.
- Always use `.venv/Scripts/python.exe` (PowerShell and Git Bash). Do not activate the venv.
- Ask before installing system software (winget).
- Do not change `config.json` without the user's agreement.
- Never invent the content of code files: if they are empty, report it.

## Git
- After each major change, make a commit with a clear message describing what changed and why.
  Major change = new feature, change to the pipeline code, to `config.json`, to the `channel/`
  settings or to `CLAUDE.md`, a finished batch of scripts (e.g. a week), or a new monthly plan.
  Typo-level edits can be grouped into the next commit.
- Never commit generated or local files (`output/`, `cache/`, `.venv/`, music, secrets).
- Push to `origin` only when the user asks.
