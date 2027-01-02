---
name: html-scenes
description: Write an "html" scene (HyperFrames - HTML, CSS, GSAP) for a Short or a long video - retro screens, terminals, code being typed or corrected, glitches, big kinetic text, interfaces, maps, split-flap boards, camcorder look. Use when a scene shows a screen, code, text or an interface, or needs an effect Manim does badly.
---

# HTML scenes (HyperFrames)

`{"html": "Name"}` in a Short's scene or in a long video's `visual`; code in `NN-slug_html/Name.html` beside the script, or
`longform/<slug>/html/Name.html`. Reference: `longform/example/html/CrashScreen.html`. Helpers: `src/html/kit.js`, `kit.css`.

## Which tool
| The scene shows | Use |
|---|---|
| a mechanism, a diagram, an orbit, a machine drawn in 2D | Manim (`anim`) |
| a real machine in volume | Blender (`scene3d`) |
| a screen, a terminal, code, an interface, big text, a glitch, a map | `html` |
| a real person, place or event | archive photo or clip |

At most 1-2 html scenes per Short: the effect serves the story, it is not decoration.

## Write one
A fragment (no `<html>`): `<style>`, markup, `<script>`. Ready to use: `tl` (GSAP timeline, seconds), `cue("word")`,
`sfx("pop", t, db)`, `D`, `W`, `H`, `PORTRAIT`, `HOOK`, `rnd()`, CSS colours `var(--cyan)`..., classes `.stage` (free area, above
the subtitles), `.big` (Anton), `.mono` (JetBrains Mono).
- Lay out the final state in CSS, then animate towards it with `tl.from` / `tl.fromTo`.
- Everything on `tl`, nothing on real time: no `setTimeout`, CSS animation, `Math.random`, `Date` or network request.
- Repeats are finite, and the last tween ends before `D` (`[timing]` note otherwise).
- Readable on a phone: text of 42 px or more in 9:16. Something visible from the first frame; an effect on a spoken word.
- A screen we invent stays plausible and generic: never present it as a real NASA log. No brand, logo or real person's post.
- Rhythm and easing: `motion-design` skill.

## Try it
```
.venv/Scripts/python.exe -m src.html_clips <Name.html> output/tests/preview/x.png --short --dur 7 --stills 0 3 6
.venv/Scripts/python.exe -m src.html_clips <Name.html> output/tests/preview/x.mp4 --short --dur 7
```
Look at the stills at full size. Notes: `[cue]` word not found, `[safe]` text outside the free area (add `data-free` to the
element when it is on purpose), `[timing]` animation too long. Render time: 2-3 s per second of video.

## Catalog of ready-made blocks (Apache-2.0)
`.venv/Scripts/python.exe -m src.html_clips --add split-flap-board <scene folder>` copies a block into `compositions/`. Useful for
this channel: `split-flap-board`, `oscilloscope-trace`, `code-typing`, `code-diff`, `camcorder-hud`, `world-map`, `exploded-stack`,
`spiral-galaxy`, `weight-wave`. Use it as it is (16:9, own colours), with its size, duration and texts:
```html
<div style="position:absolute;inset:0" data-composition-id="split-flap-board" data-composition-src="compositions/split-flap-board.html"
     data-start="0" data-duration="3.5" data-track-index="1" data-width="1920" data-height="1080"
     data-variable-values='{"boardText":"SIGNAL LOST"}'></div>
```
or copy the idea of its code into your own scene, which is better for 9:16, our colours and the word timing. A block shows in the
mp4, not in `--stills`; it may load GSAP from the internet. Check what a block brings (photos, sounds, brands) before using
it: `channel/media.md` applies. Avoid the social network, chat and phone mockups.
