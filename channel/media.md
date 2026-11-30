# Images, music, voices and licences

> Settings file: where visuals and sound come from.
> **Rule: nothing whose licence could block monetized production goes into the project.**

## Images
- Allowed sources, downloaded automatically from `image_query` (`src/images.py`):
  - **Pexels** (Pexels License: commercial use, no attribution required) — default first choice;
  - **Pixabay** (Pixabay Content License: commercial use) — fallback;
  - **NASA Image Library** (generally not copyrighted) — first choice for space topics.
  Keys: `PEXELS_API_KEY`, `PIXABAY_API_KEY` in `.env` (see `.env.example`, never committed).
  Also allowed: your own images, given by their path in `image`.
- Refused: Wikimedia Commons and ESA images (often CC BY-SA, share-alike), Unsplash (API requires
  hotlinking), press photos, film/series/game clips, brand logos.
- Pexels and Pixabay: no logos or brands in focus; no identifiable person presented as endorsing the
  channel or as a real person of the story. The credits line ("Images: Pexels (...)") is added to
  the description automatically (`upload.txt`, `UPLOAD.md`), the full list in `credits.txt`.
- Source order: scene `"image_source"` > script `"image_source"` > `config.json` `image_sources`.
  Space scripts: `"image_source": ["nasa", "pexels", "pixabay"]`. Others: default (Pexels first).
- Avoid NASA images with embedded text (posters, captions) and red/cyan 3-D anaglyphs.
- `image_query`: 2 to 5 concrete English words. NASA: exact names ("Sojourner rover Mars");
  Pexels/Pixabay: visual, moody descriptions ("hospital monitor dark", "circuit board macro").
- `image_pick` (optional): 1, 2... to take the 2nd, 3rd... result of the source used.

## Music
- Only the YouTube Audio Library, files placed in `assets/music/`
  and referenced in `config.json` (`music`).
- Essential for Shorts longer than 60 s: music claimed by Content ID gets them blocked.

## Voices
- Chatterbox (current engine, Resemble AI): MIT code and MIT weights, commercial use allowed.
  It copies the timbre of `assets/voices/narrator.wav`, a clip generated with Kokoro (blend of
  bm_lewis and bm_fable, Apache-2.0), so no real person's voice is used. Its audio carries an
  inaudible Perth watermark (marks the audio as AI-generated; no effect on monetization).
  Optional multilingual extras are not installed (pykakasi is GPL).
- Kokoro: Apache-2.0 weights, preset voices, commercial use allowed.
- Voicebox: only engines whose weights allow commercial use are accepted by
  `src/tts_voicebox.py` (Kokoro, Qwen3-TTS family, LuxTTS, Chatterbox).
  OmniVoice (CC-BY-NC) and TADA (Llama community licence) are refused.
- Voice cloning: only from your own voice, or a voice you have written permission to use.
  The model's open licence covers the software, not the identity of the person whose voice is cloned.

## Fonts
- Montserrat (SIL Open Font License, `assets/fonts/OFL.txt`): free to use and redistribute.
