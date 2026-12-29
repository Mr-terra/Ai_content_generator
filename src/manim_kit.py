"""Manim kit for long videos: channel look, reusable parts, scenes timed on the narration.

Manim Community Edition (MIT). A video's `scenes.py` does `from src.manim_kit import *` and defines
one TimedScene per animated block. make_long.py renders each scene with the env vars:
  LF_TIMING : JSON file {"duration": s, "words": [[word, start, end], ...]} of the block's voice
  LF_TEXT   : free text for generic scenes (ChapterCard: "3|Four computers, one vote")
  LF_PORTRAIT: "1" for a 9:16 render (Shorts: use ShortScene), LF_HOOK: seconds the hook text is shown
  LF_SFX    : JSON file where the scene writes its sound effects [[time, name, db], ...]
Inside build(), `self.sfx("pop")` places a sound effect (src/sfx.py) at the current time, so it
lands exactly on the animation that follows; make_long.py mixes them into the final video.
Inside build(), `self.cue("word")` waits until that word is spoken (next match after the last cue),
so animations land on the narration. The scene is padded to the voice duration automatically.
"""
import json
import os
import re
from pathlib import Path

import manimpango
from manim import *  # noqa: F401,F403

ROOT = Path(__file__).resolve().parents[1]
manimpango.register_font(str(ROOT / "assets/fonts/Montserrat-ExtraBold.ttf"))
manimpango.register_font(str(ROOT / "assets/fonts/Anton-Regular.ttf"))
FONT, FONT_BIG = "Montserrat", "Anton"

# Neuron & Node palette
BG, PANEL = "#0C111C", "#162033"
GOLD, CYAN, WHITE_, GREY_, RED_, GREEN_ = "#FFC23D", "#5AC8E6", "#F0F0F0", "#5A6270", "#FF5A5A", "#5AE68C"
config.background_color = BG
if os.environ.get("LF_PORTRAIT"):
    config.frame_height, config.frame_width = 16.0, 9.0


def T(text, size=32, color=WHITE_, font=FONT):
    return Text(text, font=font, font_size=size, color=color)


def big(text, size=96, color=WHITE_):
    return Text(text, font=FONT_BIG, font_size=size, color=color)


def panel(w, h, color=CYAN, stroke=4, fill=PANEL, radius=0.15):
    return RoundedRectangle(width=w, height=h, corner_radius=radius, stroke_color=color,
                            stroke_width=stroke, fill_color=fill, fill_opacity=1)


def computer(name, sub=None, color=CYAN, w=2.2, h=1.7):
    """Rounded box with a name and an optional 1-2 line subtitle ("PRIMARY|SOFTWARE")."""
    box = panel(w, h, color)
    title = T(name, 28).move_to(box.get_center() + (UP * 0.38 if sub else ORIGIN))
    parts = VGroup(box, title)
    if sub:
        lines = VGroup(*[T(s, 17, color) for s in sub.split("|")]).arrange(DOWN, buff=0.08)
        parts.add(lines.move_to(box.get_center() + DOWN * 0.3))
    return parts


def badge(text, color=CYAN, r=0.34, size=22):
    c = Circle(radius=r, stroke_color=color, stroke_width=3, fill_color=BG, fill_opacity=1)
    return VGroup(c, T(text, size, color).move_to(c))


def header(text, color=GOLD, size=40):
    return T(text, size, color).to_edge(UP, buff=0.85)


def arrow(a, b, color=CYAN, buff=0.12, width=4):
    return Arrow(a, b, buff=buff, stroke_width=width, color=color, max_tip_length_to_length_ratio=0.12)


def _norm(w):
    return re.sub(r"[^\w]", "", w.lower())


class TimedScene(MovingCameraScene):
    """Scene padded to the narration length, with cue() to sync on spoken words.

    The narration length is `voice_len`: Manim overwrites `self.duration` with each animation's run time."""

    def setup(self):
        self.voice_len, self.words, self._i = 8.0, [], 0
        f = os.environ.get("LF_TIMING")
        if f and Path(f).exists():
            d = json.loads(Path(f).read_text(encoding="utf-8"))
            self.voice_len, self.words = d["duration"], d["words"]
        self.text = os.environ.get("LF_TEXT", "")
        self.sounds = []

    def sfx(self, name, db=0.0, delay=0.0):
        """Sound effect `name` (src/sfx.py SOUNDS) at the current time (+ delay seconds)."""
        self.sounds.append([round(self.time + delay, 3), name, db])

    def word_time(self, word):
        """Start time of the next occurrence of `word` (after the previous cue), or None."""
        key = _norm(word)
        for i in range(self._i, len(self.words)):
            if _norm(self.words[i][0]).startswith(key):
                self._i = i + 1
                return self.words[i][1]
        print(f"[cue] word not found: {word!r}")
        return None

    def cue(self, word, lead=0.15):
        """Wait until `word` is spoken (minus `lead` seconds so the motion starts just before)."""
        t = self.word_time(word)
        if t is not None and t - lead - self.time > 0.02:
            self.wait(t - lead - self.time)

    def left(self):
        return max(0.0, self.voice_len - self.time)

    MARGIN = 1.06  # camera starts 6 % wider than the layout: a safe margin on every edge
    DRIFT = 0.025  # slow pull-back over the scene: never a frozen frame, and never crops anything
    SAFE_X, SAFE_Y = 6.9, 3.55  # layout coordinates that stay comfortably inside the picture

    def play(self, *args, **kwargs):
        super().play(*args, **kwargs)
        self._check_safe()

    def _check_safe(self):
        """Print "[safe]" once per text that leaves the safe area (text too close to an edge)."""
        seen = self.__dict__.setdefault("_unsafe", set())
        for m in self.mobjects:
            for sub in m.get_family():
                if isinstance(sub, Text) and sub.text not in seen and sub.get_fill_opacity() > 0.05:
                    if (sub.get_right()[0] > self.SAFE_X or sub.get_left()[0] < -self.SAFE_X
                            or sub.get_top()[1] > self.SAFE_Y or sub.get_bottom()[1] < -self.SAFE_Y):
                        seen.add(sub.text)
                        print(f"[safe] text near the edge: {sub.text[:40]!r}")

    def construct(self):
        import math
        self.camera.frame.scale(self.MARGIN)
        if self.DRIFT:
            k = math.log(1 + self.DRIFT) / max(self.voice_len, 1.0)
            self.camera.frame.add_updater(lambda m, dt: m.scale(math.exp(k * dt)))
        self.build()
        if self.left() > 0.02:
            self.wait(self.left())
        elif self.time > self.voice_len + 0.5:
            print(f"[timing] scene runs {self.time - self.voice_len:.1f} s longer than its narration")
        if os.environ.get("LF_SFX"):
            Path(os.environ["LF_SFX"]).write_text(json.dumps(self.sounds), encoding="utf-8")

    def build(self):
        raise NotImplementedError


class ShortScene(TimedScene):
    """9:16 scene of a Short (frame 9 x 16 units, 120 px per unit). The subtitles are burned in around
    y = -2.2 and the platform's buttons sit at the bottom and on the right: keep the subject inside
    BOX, `stage()` puts it there. The background may fill the whole frame.
    First scene of a Short with a hook text: the hook covers BOX until `self.hook_time` (seconds):
    let the subject arrive after it."""
    MARGIN, DRIFT = 1.0, 0.02
    BOX = (-3.9, 3.5, -0.7, 6.2)  # left, right, bottom, top

    def setup(self):
        super().setup()
        self.hook_time = float(os.environ.get("LF_HOOK") or 0)

    def stage(self, mob, fill=1.0):
        """Scale and move `mob` so it fills BOX (times `fill`), above the subtitles."""
        l, r, b, t = self.BOX
        mob.scale(fill * min((r - l) / mob.width, (t - b) / mob.height))
        return mob.move_to(((l + r) / 2, (b + t) / 2, 0))

    def _check_safe(self):
        seen = self.__dict__.setdefault("_unsafe", set())
        l, r, b, t = self.BOX
        for m in self.mobjects:
            for sub in m.get_family():
                if isinstance(sub, Text) and sub.text not in seen and sub.get_fill_opacity() > 0.05:
                    if sub.get_left()[0] < l or sub.get_right()[0] > r or sub.get_bottom()[1] < b or sub.get_top()[1] > t:
                        seen.add(sub.text)
                        print(f"[safe] text outside the Shorts safe box: {sub.text[:40]!r}")


class ChapterCard(TimedScene):
    """Chapter separator: big number + title (LF_TEXT = "3|Four computers, one vote")."""

    def setup(self):
        super().setup()
        self.voice_len = float(os.environ.get("LF_CARD", "2.5"))

    def build(self):
        num, _, title = self.text.partition("|")
        n = big(f"{int(num):02d}", 150, GOLD)
        line = Line(LEFT * 3, RIGHT * 3, color=GOLD, stroke_width=4)
        t = T(title.upper(), 48)
        t.scale_to_fit_width(min(t.width, 12.0))
        g = VGroup(n, line, t).arrange(DOWN, buff=0.35)
        self.play(FadeIn(n, shift=DOWN * 0.3), Create(line), run_time=0.6)
        self.play(Write(t), run_time=0.7)
        self.wait(max(0.1, self.voice_len - 1.65))
        self.play(FadeOut(g), run_time=0.35)
