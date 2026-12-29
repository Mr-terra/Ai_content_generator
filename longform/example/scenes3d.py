"""3D shots of the example (Blender): see src/blender_kit.py for the helpers."""
from src.blender_kit import *


class F8Turn(Scene3D):
    """The F-8 fly-by-wire testbed banks into a turn while the camera goes around it."""

    def build(self):
        jet = f8_crusader()
        r, d = math.radians, self.duration
        self.key(jet, "rotation_euler", 0, (r(-12), r(-3), r(4)))
        self.key(jet, "rotation_euler", d * 0.35, (r(14), r(-6), r(0)))
        self.key(jet, "rotation_euler", d, (r(40), r(-9), r(-10)))
        self.streaks()
        self.orbit([jet], start=-38, end=52, height=8, height_end=24)
        self.check_safe([jet])
