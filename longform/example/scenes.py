"""2D scenes of the example (Manim): see src/manim_kit.py and src/machines.py for the helpers."""
from src.manim_kit import *
from src.machines import *


class ShuttleLiftoff(TimedScene):
    """The Shuttle leaves the pad: main engines, boosters, climb, then the sky darkens to stars."""

    def build(self):
        d = self.voice_len
        ground = Rectangle(width=30, height=3, fill_color="#131B2A", fill_opacity=1, stroke_width=0).move_to(DOWN * 4.55)
        line = Line(LEFT * 15, RIGHT * 15, color=GREY_, stroke_width=3).move_to(DOWN * 3.05)
        pad = _pad()
        ship = Shuttle(height=5.2).move_to(DOWN * 2.45, aligned_edge=DOWN)
        cloud = smoke(DOWN * 3.0, width=11, seconds=d * .6)
        self.add(stars(80, 18, 20).shift(UP * 5), pad, ship, ground, line, pad[1], cloud)  # flames go behind the ground
        cloud.suspend_updating()
        self.wait(0.12 * d)
        self.sfx("impact")
        cloud.resume_updating()
        self.play(ship.engines(run_time=0.09 * d))
        self.sfx("riser", -3)
        self.play(ship.ignite(run_time=0.04 * d))
        frame = self.camera.frame
        self.play(ship.animate(rate_func=rate_functions.ease_in_quad).shift(UP * 9.2),
                  frame.animate(rate_func=rate_functions.ease_in_quad).shift(UP * 7.9),
                  run_time=max(1.0, self.left() - 0.02))


def _pad():
    tower = VGroup(*[Line((x, -3.05, 0), (x, 2.3, 0), color=GREY_, stroke_width=4) for x in (2.5, 3.3)],
                   *[Line((2.5, -3.05 + .6 * i, 0), (3.3, -2.45 + .6 * i, 0) if i % 2 else (3.3, -3.05 + .6 * i, 0),
                          color=GREY_, stroke_width=2.5) for i in range(9)],
                   Line((2.9, 2.3, 0), (2.9, 3.0, 0), color=GREY_, stroke_width=3))
    base = panel(3.6, .5, GREY_, 3).move_to(DOWN * 2.8)
    return VGroup(tower, base)
