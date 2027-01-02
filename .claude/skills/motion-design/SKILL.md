---
name: motion-design
description: Motion design principles for the 2D Manim animations - easing, speed, rhythm, order of appearance, filling the frame, showing numbers. Use when writing or improving a ShortScene or TimedScene, or when an animation feels flat, mechanical or like a slide.
---

# Motion design for the 2D scenes

`references/` holds unchanged copies from HyperFrames (HeyGen), taken in nexu-io/open-design (commit f7894f7,
Apache-2.0, `LICENSE` in this folder). They were written for web pages (GSAP): keep the principles, not the code.

## Translation to Manim
| Principle | Manim |
|---|---|
| an element enters: fast, then slows down | `rate_func=rate_functions.ease_out_cubic` |
| an element leaves: slow, then fast; shorter than the entrance | `rate_functions.ease_in_cubic`, run_time x 0.6 |
| it moves from A to B | `smooth` (default) |
| comic touch | `ease_out_back`, `ease_out_bounce`; gags only |
| heavy machine / light object | 0.8-2 s / 0.15-0.3 s |
| several elements | `LaggedStart`, most important first, 0.5 s in all |

- Do not give every element the same entrance, speed and easing: vary them within a scene.
- Build, breathe, resolve: do not show everything at the start; during the pause keep one slow movement.
- A number never stands alone: give it a shape that shows its size (bar, gauge, distance). `references/data-in-motion.md`.

## Project rules that win over the references
- Timing follows the voice (`self.cue("word")`), never a fixed rhythm. Something new every 3-5 s (long), 3-4 s (Shorts).
- The first scene shows its subject from the first frame: ignore "don't start at t=0" there.
- Channel palette and fonts (`src/manim_kit.py`), one idea at a time, subject large in the safe area: no decorative layer
  or "second focal point" that competes with the explanation.
