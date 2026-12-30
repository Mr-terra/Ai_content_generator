"""Animated 2D machines for the Manim scenes (long videos and Shorts): `from src.machines import *`
after `from src.manim_kit import *`. True proportions, channel look, reusable from one video to the next.

    ship = Shuttle(height=5)          # orbiter + external tank + two boosters, on the pad, seen from the top side
    self.add(ship)
    self.play(ship.ignite())          # flames on (they flicker by themselves)
    self.play(ship.animate.shift(UP * 4), run_time=3, rate_func=rate_functions.ease_in_quad)
    self.play(ship.drop_boosters())   # and ship.drop_tank()
Parts: ship.orbiter, ship.tank, ship.boosters, ship.windows (cockpit), ship.bay (payload bay doors).
`Orbiter(height=4)` alone, `smoke(point)` for the cloud on the pad, `stars()` for a sky.
"""
import math
import random

from src.manim_kit import *  # noqa: F401,F403

TILE, SHADE, TANK, TANK_DARK = "#E9EDF2", "#B9C2CF", "#C9743A", "#9C5527"
DARK_TILE = "#1B212C"


def _poly(points, color, stroke=None, width=1.5):
    return Polygon(*[(x, y, 0) for x, y in points], fill_color=color, fill_opacity=1,
                   stroke_color=stroke or color, stroke_width=width)


def _smooth_poly(points, color, stroke=None, width=1.5):
    """Closed shape: a point given as (x, y, "s") is a smooth one, others are corners."""
    m = VMobject(fill_color=color, fill_opacity=1, stroke_color=stroke or color, stroke_width=width)
    p = [np.array([q[0], q[1], 0.0]) for q in points]
    s = [len(q) > 2 for q in points]
    n = len(p)

    def tan(i):
        return (p[(i + 1) % n] - p[i - 1]) / 2 if s[i] else None
    m.start_new_path(p[0])
    for i in range(n):
        j = (i + 1) % n
        d = p[j] - p[i]
        a = p[i] + (tan(i) if s[i] else d) / 3
        b = p[j] - (tan(j) if s[j] else d) / 3
        m.add_cubic_bezier_curve_to(a, b, p[j])
    return m


def _mirror(pts):
    """Right half (from bottom to top) -> whole symmetrical outline."""
    return pts + [(-q[0], *q[1:]) for q in reversed(pts) if abs(q[0]) > 1e-6]


class Flame(VGroup):
    """Exhaust plume hanging from `top`; its length flickers. level (ValueTracker) 0 = off, 1 = full."""

    def __init__(self, top, width, length, colors=("#FFB03A", "#FFE98A", "#FFFFFF"), seed=0):
        super().__init__()
        self.level, self.clock = ValueTracker(0.0), 0.0
        self.w, self.l, self.phase = width, length, seed * 1.7
        self.anchor = Dot(top, radius=0.001, fill_opacity=0, stroke_opacity=0)
        self.layers = VGroup(*[VMobject(fill_color=c, fill_opacity=o, stroke_width=0)
                               for c, o in zip(colors, (0.85, 0.95, 1.0))])
        self.add(self.anchor, self.layers)
        self.unit = None
        self._shape()
        self.add_updater(lambda m, dt: m._tick(dt))

    def _tick(self, dt):
        self.clock += dt
        self._shape()

    def _shape(self):
        lv, t = self.level.get_value(), self.clock * 23 + self.phase
        x, y = self.anchor.get_center()[:2]
        k = self.scale_factor() if self.unit else 1.0
        fl = 1 + 0.07 * math.sin(t) + 0.05 * math.sin(2.7 * t + 1)
        for m, kw, kl in zip(self.layers, (1.0, 0.68, 0.36), (1.0, 0.66, 0.34)):
            w, ln = self.w * kw * k * (0.55 + 0.45 * lv) / 2, self.l * kl * k * lv * fl
            if lv < 0.02:
                m.set_points([])
                continue
            m.set_points_smoothly([np.array(q) for q in (
                (x - w, y, 0), (x - w * 1.12, y - ln * .3, 0), (x - w * .55, y - ln * .75, 0), (x, y - ln, 0),
                (x + w * .55, y - ln * .75, 0), (x + w * 1.12, y - ln * .3, 0), (x + w, y, 0))])
            m.add_line_to(np.array((x - w, y, 0)))

    def scale_factor(self):
        """Size of the parent since the flame was built (the plume follows a scaled ship)."""
        ref, size = self.unit
        return ref.height / size


class Orbiter(VGroup):
    """Shuttle orbiter seen from its top side (37.2 m long, 23.8 m wingspan). Unit: metres, then scaled."""

    def __init__(self, height=4.0, scale=None):
        super().__init__()
        wing = _poly(_mirror([(0, 1.6), (9.6, 2.2), (11.9, 3.6), (11.9, 5.4), (4.6, 14.6), (2.7, 26.5), (0, 28)]),
                     TILE, SHADE)
        edge = VGroup(*[_poly([(s * 11.9, 5.4), (s * 4.6, 14.6), (s * 2.7, 26.5), (s * 2.7, 25), (s * 4.2, 14.2),
                               (s * 11.2, 5.2)], "#7D8796") for s in (1, -1)])
        elevon = VGroup(*[Line((s * 3.2, 3.6, 0), (s * 11.8, 4.2, 0), color=SHADE, stroke_width=2) for s in (1, -1)])
        nozzles = VGroup(*[_poly([(x - .75, 2.2), (x + .75, 2.2), (x + 1.15, -.6), (x - 1.15, -.6)], "#4A5362", "#2B323E")
                           for x in (-1.75, 1.75, 0)])
        fus = _smooth_poly(_mirror([(0, 1.2), (2.7, 1.2), (2.75, 29.0), (2.45, 32.6, "s"), (1.55, 35.6, "s"),
                                    (0, 37.2, "s")]), TILE, SHADE)
        nose = _smooth_poly(_mirror([(0, 35.4, "s"), (1.62, 35.0), (.95, 36.6, "s"), (0, 37.2, "s")]), DARK_TILE)
        pods = VGroup(*[_smooth_poly([(s * .9, 1.0), (s * 3.3, 1.0), (s * 3.3, 5.0, "s"), (s * 2.4, 8.6, "s"),
                                      (s * 1.1, 8.0, "s")], "#DCE2EA", SHADE) for s in (1, -1)])
        self.windows = VGroup(*[_poly([(s * .12, 31.3), (s * .95, 31.0), (s * .85, 32.3), (s * .12, 32.6)], DARK_TILE)
                                for s in (1, -1)],
                              *[_poly([(s * 1.08, 30.9), (s * 1.8, 30.2), (s * 1.6, 31.6), (s * .98, 32.2)], DARK_TILE)
                                for s in (1, -1)])
        self.bay = VGroup(*[_poly([(s * .04, 9.4), (s * 2.25, 9.4), (s * 2.25, 27.8), (s * .04, 27.8)], "#F6F8FA", SHADE)
                            for s in (1, -1)],
                          *[Line((-2.25, y, 0), (2.25, y, 0), color=SHADE, stroke_width=1.2) for y in (14, 18.6, 23.2)])
        fin = _smooth_poly(_mirror([(0, 0.2), (.36, .2), (.3, 8.2, "s"), (0, 10.2)]), "#8C97A6", "#6B7584")
        self.add(nozzles, wing, edge, elevon, fus, nose, pods, self.bay, self.windows, fin)
        self.nozzles = nozzles
        self.scale(scale or height / 37.8, about_point=ORIGIN)


class Shuttle(VGroup):
    """The whole stack at launch (56 m). Built from Orbiter + external tank + two boosters + flames."""

    def __init__(self, height=5.0):
        super().__init__()
        u = height / 56.1
        self.u = u
        tank = _smooth_poly(_mirror([(0, 8.6, "s"), (3.6, 10.0, "s"), (4.2, 12.6), (4.2, 42.0), (3.5, 48.0, "s"),
                                     (1.5, 53.4, "s"), (.25, 55.6), (0, 56.1)]), TANK, TANK_DARK, 2)
        bands = VGroup(*[Line((-4.15, y, 0), (4.15, y, 0), color=TANK_DARK, stroke_width=2) for y in (36.5, 42)])
        shade = _poly([(2.3, 11), (4.15, 12.6), (4.15, 42), (2.3, 42)], TANK_DARK).set_opacity(.35)
        self.tank = VGroup(tank, shade, bands)

        def booster(s):
            x = s * 6.15
            shell = _smooth_poly([(x - 1.85, 3.2), (x + 1.85, 3.2), (x + 1.85, 40.4), (x + .45, 45.0), (x, 45.5, "s"),
                                  (x - .45, 45.0), (x - 1.85, 40.4)], TILE, SHADE)
            skirt = _poly([(x - 1.85, 3.4), (x + 1.85, 3.4), (x + 2.6, 0), (x - 2.6, 0)], SHADE, "#8C97A6")
            rings = VGroup(*[Line((x - 1.8, y, 0), (x + 1.8, y, 0), color=SHADE, stroke_width=2) for y in (13, 22.5, 32, 40.4)])
            return VGroup(skirt, shell, rings)
        self.boosters = VGroup(booster(-1), booster(1))
        for part in (self.tank, self.boosters):
            part.scale(u, about_point=ORIGIN)
        self.orbiter = Orbiter(scale=u).shift(UP * 4.4 * u)
        self.windows, self.bay = self.orbiter.windows, self.orbiter.bay
        self.booster_flames = VGroup(*[Flame((s * 6.15 * u, 0.2 * u, 0), 4.6 * u, 34 * u, seed=i)
                                       for i, s in enumerate((-1, 1))])
        self.engine_flames = VGroup(*[Flame((x * u, 3.9 * u, 0), 1.9 * u, 13 * u, ("#5AC8E6", "#CDEFFA", "#FFFFFF"),
                                            seed=i + 3) for i, x in enumerate((-1.75, 0, 1.75))])
        self.add(self.engine_flames, self.booster_flames, self.tank, self.boosters, self.orbiter)
        ref, size = self.orbiter, self.orbiter.height
        for f in (*self.booster_flames, *self.engine_flames):
            f.unit = (ref, size)
        self.move_to(ORIGIN)

    def engines(self, run_time=0.6, level=1.0):
        """The three main engines light first (6.6 s before the boosters in reality)."""
        return AnimationGroup(*[f.level.animate(run_time=run_time).set_value(level) for f in self.engine_flames])

    def ignite(self, run_time=0.5):
        """Main engines and boosters at full thrust."""
        return AnimationGroup(*[f.level.animate(run_time=run_time).set_value(1.0)
                                for f in (*self.engine_flames, *self.booster_flames)])

    def drop_boosters(self, run_time=1.6):
        d = 12 * self.u
        for f in self.booster_flames:
            f.level.set_value(0)
        a, b = self.boosters
        return AnimationGroup(a.animate(run_time=run_time).shift(LEFT * d + DOWN * 3 * d).rotate(.5).set_opacity(0),
                              b.animate(run_time=run_time).shift(RIGHT * d + DOWN * 3 * d).rotate(-.5).set_opacity(0))

    def drop_tank(self, run_time=1.6):
        for f in self.engine_flames:
            f.level.set_value(0)
        return self.tank.animate(run_time=run_time).shift(DOWN * 40 * self.u).set_opacity(0)


def smoke(point, width=8.0, puffs=54, seconds=5.0, color="#8793A6", seed=2):
    """Cloud rolling away on both sides of `point` (pad at lift-off): add it at ignition."""
    rnd = random.Random(seed)
    g = VGroup()
    for i in range(puffs):
        side = -1 if i % 2 else 1
        c = Circle(radius=1, stroke_width=0, fill_color=interpolate_color(ManimColor(color), ManimColor(WHITE_), rnd.random() * .45),
                   fill_opacity=0)
        c.info = (rnd.uniform(0, .45) * seconds, side * rnd.uniform(.08, 1) * width / 2, rnd.uniform(0, .13) * width,
                  rnd.uniform(.035, .08) * width)
        g.add(c)
    g.t = 0.0
    px, py = point[0], point[1]

    def move(m, dt):
        m.t += dt
        for c in m:
            t0, dx, dy, r = c.info
            q = (m.t - t0) / (seconds * .7)
            if q <= 0:
                continue
            e = 1 - math.exp(-2.6 * q)
            c.set_width(2 * r * (.25 + .95 * e)).move_to((px + dx * e, py + dy * e, 0))
            c.set_fill(opacity=.93 * min(1, q * 8))
    g.add_updater(move)
    return g


def stars(n=70, w=16.0, h=9.0, seed=4):
    rnd = random.Random(seed)
    return VGroup(*[Dot((rnd.uniform(-w / 2, w / 2), rnd.uniform(-h / 2, h / 2), 0), radius=rnd.uniform(.008, .03),
                        color=WHITE_, fill_opacity=rnd.uniform(.2, .8)) for _ in range(n)])


class LunarModule(VGroup):
    """Apollo Lunar Module seen from its left side: front (window, hatch, rendezvous radar) towards +X.
    Parts: .ascent, .descent, .window, .radar (rendezvous radar dish, on top at the front), .landing_radar
    (under the descent stage), .bell, .flame (off: play(lm.thrust())). flip() to face -X."""
    GOLD_FOIL, FOIL_DARK, HULL, HULL_DARK = "#D9A62E", "#9C741C", "#C3CAD4", "#7D8796"

    def __init__(self, height=3.0):
        super().__init__()
        legs = VGroup()
        for s in (1, -1):
            legs.add(Line((s * 1.9, 2.6, 0), (s * 3.9, .35, 0), stroke_width=7, color=self.HULL_DARK),
                     Line((s * 1.9, 1.2, 0), (s * 3.2, 1.15, 0), stroke_width=5, color=self.HULL_DARK),
                     _poly([(s * 3.4, .1), (s * 4.45, .1), (s * 4.2, .38), (s * 3.65, .38)], self.GOLD_FOIL,
                           self.FOIL_DARK))
        self.bell = _poly([(-.45, 1.05), (.45, 1.05), (.85, .25), (-.85, .25)], "#4A5362", "#2B323E")
        self.landing_radar = _poly([(-1.75, .8), (-1.15, .8), (-1.25, 1.05), (-1.65, 1.05)], self.HULL, self.HULL_DARK)
        box = _poly([(-2.2, 1.0), (2.2, 1.0), (2.4, 1.3), (2.4, 2.9), (-2.4, 2.9), (-2.4, 1.3)], self.GOLD_FOIL,
                    self.FOIL_DARK, 3)
        folds = VGroup(*[Line((x, 1.05, 0), (x + .35, 2.85, 0), stroke_width=2, color=self.FOIL_DARK)
                         for x in (-1.8, -.6, .7, 1.6)])
        self.descent = VGroup(box, folds)
        hull = _poly([(-2.0, 2.9), (1.3, 2.9), (2.25, 3.5), (2.25, 4.7), (1.45, 5.55), (-1.1, 5.55), (-2.0, 4.8)],
                     self.HULL, self.HULL_DARK, 3)
        tank = Circle(radius=.72, fill_color="#9AA3B0", fill_opacity=1, stroke_color=self.HULL_DARK,
                      stroke_width=3).move_to((-1.55, 3.85, 0))
        self.window = _poly([(1.2, 4.95), (2.05, 4.45), (1.2, 4.1)], DARK_TILE, self.HULL_DARK, 3)
        hatch = _poly([(1.45, 3.05), (2.05, 3.45), (2.05, 3.95), (1.45, 3.65)], "#8C97A6", self.HULL_DARK)
        seams = VGroup(Line((-.55, 2.95, 0), (-.55, 5.5, 0), stroke_width=2, color=self.HULL_DARK),
                       Line((.65, 2.95, 0), (.65, 5.5, 0), stroke_width=2, color=self.HULL_DARK))
        rcs = VGroup(_poly([(-2.15, 4.35), (-2.55, 4.55), (-2.55, 4.1)], "#4A5362"),
                     _poly([(-2.3, 4.6), (-2.1, 4.95), (-2.5, 4.95)], "#4A5362"))
        self.ascent = VGroup(hull, seams, tank, hatch, self.window, rcs)
        dish = Ellipse(width=.55, height=1.15, fill_color="#E9EDF2", fill_opacity=1, stroke_color=self.HULL_DARK,
                       stroke_width=4).move_to((1.65, 6.35, 0))
        self.radar = VGroup(Line((1.0, 5.55, 0), (1.5, 6.3, 0), stroke_width=7, color=self.HULL_DARK), dish,
                            Line((1.65, 6.35, 0), (2.15, 6.45, 0), stroke_width=4, color=self.HULL_DARK),
                            Dot((2.15, 6.45, 0), radius=.09, color="#E9EDF2"))
        aerial = VGroup(Line((-.9, 5.55, 0), (-1.3, 6.6, 0), stroke_width=4, color=self.HULL_DARK),
                        Dot((-1.3, 6.6, 0), radius=.11, color=self.HULL))
        self.add(legs, self.bell, self.landing_radar, self.descent, self.ascent, self.radar, aerial)
        u = height / 6.8
        self.scale(u, about_point=ORIGIN)
        self.flame = Flame((0, .28 * u, 0), 1.3 * u, 3.6 * u, ("#5A8FE8", "#A9CCFF", "#FFF3DC"), seed=7)
        self.flame.unit = (self.bell, self.bell.width)
        self.add_to_back(self.flame)

    def thrust(self, run_time=0.5, level=1.0):
        return self.flame.level.animate(run_time=run_time).set_value(level)
