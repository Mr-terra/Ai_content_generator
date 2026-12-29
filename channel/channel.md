# Channel — identity and format

> Settings file. Edit it to adapt the generator to your own channel.
> Claude re-reads it before every workflow.

## Name
Neuron & Node

## Languages
Set in `channel/language.json`:
- `conversation_language`: the language Claude uses to talk to you.
- `video_language`: the language of scripts, titles, descriptions and the voice-over.
  The voice in `config.json` must speak it (`make_short.py` warns otherwise).

## User profile
- Level in the field: beginner.
- When Claude introduces a technical concept in a script, it also explains it in one sentence,
  in the conversation language, in the monthly plan.

## Platforms
YouTube Shorts first, then TikTok, Instagram Reels, Facebook.

## Audience
General public curious about tech. At most one more advanced video per week.

## Tone
British documentary narration, dark and cinematic. Dramatized but accurate.
Tell a true story with suspense, then explain the technology.

## Format
- Vertical 9:16.
- Target duration: **40 to 50 seconds** (also enforced in `config.json`: `min_duration`, `max_duration`).
  Shorts published up to 2027-W01 used 55-75 s and stay as they are.
- Length: **100 to 125 words** for the current voice and speed in `config.json`
  (Chatterbox, narrator.wav reference, exaggeration 0.5, sentence pauses 0.12 s,
  ≈ 2.5 words/s). If you change the voice or the speed,
  recompute: words ≈ duration × rate measured on a render.
- 8 to 10 short scenes per script (≈ 5 s each), one idea per scene; the renderer adds a
  punch-in zoom every 2 s, so the picture changes at least every 2 s.
- Long videos (16:9, 8-12 min): see `script-structure.md` "Long video".
