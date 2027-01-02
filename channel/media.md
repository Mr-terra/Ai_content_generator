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
- Brightness of the Shorts images (user choice "B", from 2027-W02; constants in `src/render.py`): colour 0.90,
  brightness 0.85, vignette 0.40, bottom shade 0.30. The subtitles have their own dark box.
- `image_pick` (optional): 1, 2... to take the 2nd, 3rd... result of the source used.

## Archive footage (long videos, and Shorts from 2027-W03)
- NASA Image and Video Library only (`video_query`, `src/images.py` fetch_video): generally not copyrighted in the
  United States, same guidelines as NASA images. Always shown muted (some NASA videos carry third-party music).
  Shorts: 1-2 clips of about 3 s, only when real footage of the subject exists.
- Look before using it (`explore_images.py "video|query"`, then `"frames|query|pick"`): no title card, no NASA logo filling
  the frame, no animation passed off as real footage, no other owner named in the description or credits.
- Refused: news channels, documentaries, films, YouTube videos of other creators, ESA material (as for images).

## Archive sounds (Shorts, from 2027-W03)
- NASA Image and Video Library only (`archive_sound`: `audio_query`, or the sound track of a NASA `video_query`).
  At most one per Short, about 2 s, genuine, and presented as what it is (an instrument, a sonification, a radio call).
- What NASA says (https://www.nasa.gov/nasa-brand-center/images-and-media/, read 2026-12-30): its images, audio and
  video "generally are not subject to copyright in the United States"; content "used in a factual manner that does
  not imply endorsement may be used without needing explicit permission"; NASA should be acknowledged as the source;
  third parties' protected material stays theirs. For commercial purposes: no endorsement conveyed, and if a
  person is identifiable in "image, audio, video", permission "should be obtained from the person".
  The page has no rule on music. NASA's STI disclaimers (https://sti.nasa.gov/disclaimers/) say that copyrighted music
  or footage inside a recording needs the copyright owner's permission.
- Allowed: sounds recorded by NASA spacecraft and rovers, signals and sonifications made by NASA, launch and
  mission control sound recorded by NASA.
- **Not settled by the page**: whether an ad-supported video counts as "commercial purposes". The user
  decided on 2026-12-30 to use NASA archive voices all the same, always with an exact subtitle (`caption`, word for
  word what is heard, checked against a transcription). Never a cut that makes a person seem to endorse the channel.
- Refused: anything with music in it, news or commercial broadcast commentary, podcasts and interviews, results whose
  description, credits or metadata name another owner or copyright (`[rights?]` lines of `explore_images.py`: a line
  is a reason to read the full page, no line proves nothing), partners' recordings (ESA, CNES, SpaceX...) without
  their own clear licence, any cut that suggests NASA endorses the channel.

## 3D and 2D machines
- Blender (GPL) is only a tool: the pictures it renders belong to us, monetized use included.
- First choice: models drawn by code in `src/machines.py` (2D) and `src/machines3d.py` (3D), made from NASA
  photos and published dimensions. F-8 Crusader: our own model after NASA photos EC73-3478 and ECN-3276 (NASA
  3D Resources has no F-8, and the ones sold or shared elsewhere have other licences: not used).
- NASA 3D Resources (`nasa_model()`, github.com/nasa/NASA-3D-Resources): presented by NASA as free and without
  copyright, under the NASA media usage guidelines: acknowledge NASA (credit added automatically), no
  endorsement implied, no NASA insignia added; check that the model's page names no other owner.
- Shuttle orbiter: `orbiter()` (`src/machines3d.py`), from NASA's "Space Shuttle (D)" model; the insignia of its textures
  is painted out (the flag and "United States" stay).
- Refused: Sketchfab, TurboSquid, CGTrader, MakerWorld and similar, unless the licence is clearly CC0.

## Sound effects
- Generated by code (`src/sfx.py`: whoosh, pop, click, beep, ding, impact, riser...): no sample files,
  no licence. Do not add downloaded sound packs.

## Music
- Only the YouTube Audio Library, files placed in `assets/music/`
  and referenced in each script (`music`) or in `config.json` (`music`, default of every Short).
- YouTube's help pages confirm these tracks are safe on YouTube, but do not say whether they may be used on
  other platforms (checked 2026-12-30). Read the licence shown at download before posting them on TikTok, Instagram or Facebook.
- Essential for Shorts longer than 60 s: music claimed by Content ID gets them blocked.

## Voices
- Chatterbox (current engine, Resemble AI): MIT code and MIT weights, commercial use allowed.
  It copies the timbre of `assets/voices/narrator.wav`, a clip generated with Kokoro (blend of
  bm_lewis and bm_fable, Apache-2.0), so no real person's voice is used. Its audio carries an
  inaudible Perth watermark (marks the audio as AI-generated; no effect on monetization).
  Optional multilingual extras are not installed (pykakasi is GPL).
- Kokoro: Apache-2.0 weights, preset voices, commercial use allowed.
- Voice cloning: only from your own voice, or a voice you have written permission to use.
  The model's open licence covers the software, not the identity of the person whose voice is cloned.

## Fonts
- Montserrat (SIL Open Font License, `assets/fonts/OFL.txt`): free to use and redistribute.
- JetBrains Mono (SIL Open Font License, `assets/fonts/OFL-jetbrains-mono.txt`): code and terminals in html scenes.
