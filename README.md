# AI Short Generator

Make short vertical videos (YouTube Shorts, Reels, TikTok) and 8-10 minute YouTube videos with
[Claude Code](https://claude.com/claude-code). You approve the ideas; Claude researches and writes the scripts,
then your computer makes the videos: voice, images, animations, subtitles and music.

![Three frames of a Short with highlighted subtitles, a 3D jet and a 2D animated Space Shuttle](docs/preview.jpg)

*Frames from the examples in this repository: a Short on the left, scenes of a long video on the right.*

Nothing is published for you: you get the videos and the texts to paste, and you upload them yourself.

## Install

You need Windows 10 or 11, [Claude Code](https://claude.com/claude-code), Python 3.10 to 3.12 and FFmpeg:

```powershell
winget install Python.Python.3.12
winget install Gyan.FFmpeg
```

Open a new terminal, then:

```powershell
git clone https://github.com/Mr-terra/Ai_content_generator.git
cd Ai_content_generator
powershell -ExecutionPolicy Bypass -File setup.ps1
```

Make the example video to check that everything works (no account or key needed):

```powershell
.venv\Scripts\python.exe make_short.py weeks\example\01-pathfinder.json
```

The first video takes longer: it downloads about 3 GB for the voice. An NVIDIA graphics card is recommended;
without one, it works but the voice is slow.

**Optional**
- More images: put free Pexels and Pixabay keys in the `.env` file.
- 3D scenes: `winget install --id BlenderFoundation.Blender.LTS.4.5 --exact`

## Use it

Open the folder in Claude Code and ask, in your own language:

1. **"Plan the month"**: Claude proposes topics, you choose.
2. **"Write the scripts"**: Claude researches the facts and writes each video.
3. **"Review"**: Claude checks the facts, the length and the opening lines.
4. **"Produce the month"**: your computer makes the videos.

For a long video, ask **"Write a long video about..."**. Claude shows you the title, the thumbnails and the outline first.

## Find your videos

| Folder | What is inside |
|---|---|
| `output/shorts/upload/<month>/<week>/` | the Shorts of the week, with one text file per day: title, description, hashtags |
| `output/longform/<video>/upload/` | the long video, 3 thumbnails, subtitles, texts to paste, and Shorts cut from it |

## Make it your channel

The repository comes set up for "Neuron & Node", a channel in English about embedded software.
To make it yours, start with these files, or ask Claude to change them for you:

| File | What it sets |
|---|---|
| `channel/language.json` | the language Claude speaks to you, and the language of the videos |
| `channel/channel.md` | the name, audience and tone |
| `channel/domains.md` | the subjects covered |
| `channel/publishing.json` | the days, times and platforms |
| `config.json` | the voice, subtitles and music |

All the settings, commands and code are explained in the **[reference](docs/reference.md)**.

## Licences

- This project is under the MIT licence.
- The `blender-*` skills in `.claude/skills/` come from [TerminalSkills/skills](https://github.com/TerminalSkills/skills)
  (Apache-2.0, licence in each folder), with a project note added at the top. `blender-look` uses guides from
  [arjun988/blender-skills](https://github.com/arjun988/blender-skills) (MIT), `motion-design` two pages of
  [HyperFrames](https://github.com/heygen-com/hyperframes) (Apache-2.0).
- **Music**: none is included. Add tracks you have the right to use on every platform where you post.
- **Voices**: clone only your own voice, or one you have written permission to use.
- **Images**: NASA images are generally free of copyright, but check each one. Credits are saved with each video.
- **HTML scenes**: HyperFrames (Apache-2.0) and GSAP (free, commercial use included, own licence) are downloaded by the
  install command, not included here.
- Montserrat, Anton and JetBrains Mono fonts: SIL Open Font License. Kokoro voice model: Apache-2.0. Chatterbox: MIT. Blender: GPL, your
  renders are yours.
