"""Blender kit: 3D shots in the channel look (runs inside Blender, never in the project's Python).

A video's 3D file (`longform/<slug>/scenes3d.py`, or `NN-slug_3d.py` beside a Short's script) does
`from src.blender_kit import *` and defines one Scene3D per shot:

    class F8Turn(Scene3D):
        def build(self):
            jet = f8_crusader()                                # src/machines3d.py
            self.key(jet, "rotation_euler", 0, (0, 0, 0))      # keyframes in seconds
            self.key(jet, "rotation_euler", self.duration, (0, 0, 3))
            self.orbit([jet], start=-50, end=20, height=15)    # camera, framed automatically
            self.sfx("impact", self.at("turns"))               # sound on a spoken word

The shot lasts exactly as long as its narration. src/clips.py starts Blender (headless).
Frame: X right, Y away from the default camera, Z up, metres. Angles in degrees for orbit().
"""
import json
import math
import re
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
# Neuron & Node palette (same as src/manim_kit.py) + the electric yellow of the titles
BG, NAVY, PANEL = "#0C111C", "#1D3A6E", "#162033"
CYAN, YELLOW, WHITE_, GREY_, RED_, GREEN_ = "#5AC8E6", "#FFE600", "#F0F0F0", "#5A6270", "#FF5A5A", "#5AE68C"


def rgba(hex_, a=1.0):
    """sRGB hex -> linear RGBA (what Blender expects)."""
    c = [int(hex_.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (a,)


# ---------- materials ----------
def mat(color, rough=0.45, metal=0.0, glow=0.0, name=None):
    """Material from a hex colour; glow > 0 makes it emit light (flames, screens, lines)."""
    m = bpy.data.materials.new(name or f"mat{color}")
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = rgba(color)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if glow:
        p.inputs["Emission Color"].default_value = rgba(color)
        p.inputs["Emission Strength"].default_value = glow
    m.diffuse_color = rgba(color)
    return m


def paint(obj, material):
    obj.data.materials.clear()
    obj.data.materials.append(material)
    return obj


# ---------- geometry ----------
def add_mesh(name, verts, faces, material=None, smooth=True, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(38))
    if material:
        paint(o, material)
    o.parent = parent
    return o


def _interp(xs, ys, x):
    """Smooth (Catmull-Rom) interpolation of a table of sections."""
    i = max(0, min(len(xs) - 2, next((k for k in range(len(xs) - 1) if x <= xs[k + 1]), len(xs) - 2)))
    h = xs[i + 1] - xs[i]
    t = (x - xs[i]) / h

    def slope(k):
        a, b = max(0, k - 1), min(len(xs) - 1, k + 1)
        return (ys[b] - ys[a]) / (xs[b] - xs[a])
    m0, m1 = slope(i) * h, slope(i + 1) * h
    return ((2 * t**3 - 3 * t**2 + 1) * ys[i] + (t**3 - 2 * t**2 + t) * m0
            + (-2 * t**3 + 3 * t**2) * ys[i + 1] + (t**3 - t**2) * m1)


def body(name, sections, material=None, power=2.2, rings=90, sides=56, caps=True, parent=None):
    """Fuselage along X lofted through sections [(x, half_width, z_bottom, z_top), ...].
    power 2 = ellipse, higher = squarer."""
    xs = [s[0] for s in sections]
    cols = [[s[k] for s in sections] for k in (1, 2, 3)]
    verts, faces = [], []
    for r in range(rings):
        x = xs[0] + (xs[-1] - xs[0]) * r / (rings - 1)
        hw, zb, zt = (_interp(xs, c, x) for c in cols)
        zc, hh = (zb + zt) / 2, (zt - zb) / 2
        for s in range(sides):
            a = 2 * math.pi * s / sides
            c, d = math.cos(a), math.sin(a)
            verts.append((x, max(hw, 0.004) * math.copysign(abs(c) ** (2 / power), c),
                          zc + hh * math.copysign(abs(d) ** (2 / power), d)))
    for r in range(rings - 1):
        for s in range(sides):
            a, b = r * sides + s, r * sides + (s + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    if caps:
        faces += [tuple(range(sides)), tuple(range((rings - 1) * sides, rings * sides))]
    return add_mesh(name, verts, faces, material, parent=parent)


def surface(name, outline, thickness=0.06, material=None, parent=None):
    """Wing, fin or stabilizer lofted through [(le, te), ...]: leading and trailing edge points
    (x, y, z) at each station, root first; thickness is relative to the chord."""
    prof = [(0, 0), (.02, .32), (.08, .62), (.2, .9), (.35, 1), (.6, .78), (.85, .32), (1, .03)]
    ring = [(c, h) for c, h in prof] + [(c, -h) for c, h in reversed(prof[1:])]
    le0, te0 = map(Vector, outline[0])
    le1 = Vector(outline[-1][0])
    n = (te0 - le0).cross(le1 - le0).normalized()
    verts, faces, k = [], [], len(ring)
    for le, te in outline:
        le, te = Vector(le), Vector(te)
        t = (te - le).length * thickness / 2
        verts += [le.lerp(te, c) + n * h * t for c, h in ring]
    for r in range(len(outline) - 1):
        for s in range(k):
            a, b = r * k + s, r * k + (s + 1) % k
            faces.append((a, b, b + k, a + k))
    faces += [tuple(range(k)), tuple(range((len(outline) - 1) * k, len(outline) * k))]
    return add_mesh(name, verts, faces, material, parent=parent)


def tube(name, points, material=None, sides=48, caps=False, parent=None):
    """Surface of revolution around X: points [(x, radius), ...] (nozzles, tanks, boosters)."""
    verts, faces = [], []
    for x, r in points:
        verts += [(x, r * math.cos(2 * math.pi * s / sides), r * math.sin(2 * math.pi * s / sides))
                  for s in range(sides)]
    for i in range(len(points) - 1):
        for s in range(sides):
            a, b = i * sides + s, i * sides + (s + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    if caps:
        faces += [tuple(range(sides)), tuple(range((len(points) - 1) * sides, len(points) * sides))]
    return add_mesh(name, verts, faces, material, parent=parent)


def text3d(text, size, material, matrix, parent=None, wrap_on=None, font="assets/fonts/Montserrat-ExtraBold.ttf"):
    """Lettering as a mesh, placed by a matrix; wrap_on = object whose surface it follows."""
    cu = bpy.data.curves.new("text", "FONT")
    cu.body, cu.size, cu.font = text, size, bpy.data.fonts.load(str(ROOT / font), check_existing=True)
    cu.align_x = cu.align_y = "CENTER"
    tmp = bpy.data.objects.new("text", cu)
    bpy.context.scene.collection.objects.link(tmp)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    me.transform(matrix)
    o = bpy.data.objects.new(f"text {text}", me)
    bpy.context.scene.collection.objects.link(o)
    paint(o, material)
    o.parent = parent
    if wrap_on:
        import bmesh
        bm = bmesh.new()  # enough points to follow the curve
        bm.from_mesh(me)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > size / 6], cuts=3)
        bm.to_mesh(me)
        bm.free()
        w = o.modifiers.new("wrap", "SHRINKWRAP")
        w.target, w.offset, w.wrap_method = wrap_on, 0.012, "NEAREST_SURFACEPOINT"
    return o


def wire(points, color=CYAN, radius=0.05, glow=4.0, parent=None):
    """Glowing line through points [(x, y, z), ...] (cables, signals, trajectories), its own material:
    self.dim(line, t, color=..., glow=...) changes it during the shot, self.draw(line, t0, t1) traces it."""
    cu = bpy.data.curves.new("wire", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", radius, 3
    sp = cu.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for p, q in zip(sp.points, points):
        p.co = (*q, 1)
    o = bpy.data.objects.new("wire", cu)
    bpy.context.scene.collection.objects.link(o)
    cu.materials.append(mat(color, glow=glow))
    o.parent = parent
    return o


def earth(radius=900.0, seed=3):
    """The Earth under a spacecraft: blue sphere with procedural clouds and a bright limb.
    Place it below the subject (location z about -radius - 60)."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=radius)
    o = bpy.context.object
    o.name = "earth"
    o.data.shade_smooth()
    m = mat("#0B3A78", .55, name="earth")
    nt, link = m.node_tree, m.node_tree.links.new
    p = nt.nodes["Principled BSDF"]
    n = nt.nodes.new
    co, clouds, ramp, mix = n("ShaderNodeTexCoord"), n("ShaderNodeTexNoise"), n("ShaderNodeValToRGB"), n("ShaderNodeMix")
    clouds.noise_dimensions, clouds.inputs["W"].default_value = "4D", seed
    clouds.inputs["Scale"].default_value, clouds.inputs["Detail"].default_value = 16 / radius, 12
    clouds.inputs["Roughness"].default_value, clouds.inputs["Distortion"].default_value = .62, .9
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .50, .72
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value, mix.inputs["B"].default_value = rgba("#0B3A78"), rgba("#DCE8F4")
    link(co.outputs["Object"], clouds.inputs["Vector"])
    link(clouds.outputs["Fac"], ramp.inputs[0])
    link(ramp.outputs[0], mix.inputs["Factor"])
    link(mix.outputs["Result"], p.inputs["Base Color"])
    # atmosphere: blue glow growing towards the edge of the disc
    lw, pw = n("ShaderNodeLayerWeight"), n("ShaderNodeMath")
    pw.operation, pw.inputs[1].default_value = "POWER", 5
    link(lw.outputs["Facing"], pw.inputs[0])
    link(pw.outputs[0], p.inputs["Emission Strength"])
    p.inputs["Emission Color"].default_value = rgba("#7CC4FF")
    return paint(o, m)


def empty(name="group", parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    return o


def nasa_model(path, length=None):
    """Model of the NASA 3D Resources repository (github.com/nasa/NASA-3D-Resources), e.g.
    "3D Models/Space Shuttle (A)/Space Shuttle (A).glb". Downloaded once into cache/models/, centred,
    scaled so its longest side is `length` metres. Terms: channel/media.md "3D models"."""
    import urllib.parse
    import urllib.request
    f = ROOT / "cache/models" / re.sub(r"[^\w.]+", "_", path)
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        url = "https://raw.githubusercontent.com/nasa/NASA-3D-Resources/master/" + urllib.parse.quote(path)
        part = f.with_suffix(".part")
        urllib.request.urlretrieve(url, part)
        part.rename(f)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(f))
    new = [o for o in bpy.data.objects if o not in before]
    for o in [o for o in new if o.type in ("CAMERA", "LIGHT")]:
        new.remove(o)
        bpy.data.objects.remove(o)
    top = empty(Path(path).stem)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in new if o.type == "MESH" for c in o.bound_box]
    lo, hi = (Vector([fn(p[i] for p in pts) for i in range(3)]) for fn in (min, max))
    k = length / max(hi - lo) if length else 1.0
    inner = empty("centre", top)
    inner.matrix_local = Matrix.Scale(k, 4) @ Matrix.Translation(-(lo + hi) / 2)
    for o in new:
        if o.parent is None:
            o.parent = inner
    Scene3D.credits.append(f"NASA 3D Resources — NASA — https://github.com/nasa/NASA-3D-Resources ({path})")
    return top


def _norm(w):
    return re.sub(r"[^\w]", "", w.lower())


class Scene3D:
    """One 3D shot. Set in build(): objects, keyframes (seconds), one orbit() or your own camera."""
    credits = []
    # part of the picture (0-1 from the left/bottom) the subject must stay in
    SAFE = (0.05, 0.95, 0.07, 0.93)
    SAFE_SHORT = (0.06, 0.90, 0.455, 0.885)  # 9:16: above the subtitles, under the platform's top bar

    def __init__(self, W, H, fps, timing=None, text="", hook=0.0):
        self.W, self.H, self.fps, self.text = W, H, fps, text
        self.portrait = H > W
        self.hook_time = hook  # Shorts, first scene: the hook text covers the subject area until then
        d = json.loads(Path(timing).read_text(encoding="utf-8")) if timing else {}
        self.duration, self.words, self._i = d.get("duration", 8.0), d.get("words", []), 0
        self.sounds = []
        self.safe = self.SAFE_SHORT if self.portrait else self.SAFE
        self._reset()

    # ---------- timing ----------
    def at(self, word, default=None):
        """Second at which `word` is spoken (next match after the previous call)."""
        for i in range(self._i, len(self.words)):
            if _norm(self.words[i][0]).startswith(_norm(word)):
                self._i = i + 1
                return self.words[i][1]
        print(f"[cue] word not found: {word!r}")
        return self.duration / 2 if default is None else default

    def frame(self, t):
        return 1 + t * self.fps

    def key(self, obj, prop, t, value, ease="BEZIER"):
        """Keyframe `prop` of an object (or material input, light...) at second t."""
        setattr(obj, prop, value)
        obj.keyframe_insert(prop, frame=self.frame(t))
        ad = obj.animation_data
        for fc in ad.action.fcurves:
            if fc.data_path == prop:
                fc.keyframe_points[-1].interpolation = ease

    def dim(self, line, t, color=None, glow=None, fade=0.25):
        """Change the colour and/or the glow of a wire() (or any mat(..., glow=)) object at second t."""
        ob = line.data.materials[0].node_tree.nodes["Principled BSDF"].inputs
        for name, v in (("Base Color", color and rgba(color)), ("Emission Color", color and rgba(color)),
                        ("Emission Strength", glow)):
            if v is not None:
                for sec, val in ((t, ob[name].default_value if name == "Emission Strength" else tuple(ob[name].default_value)),
                                 (t + fade, v)):
                    ob[name].default_value = val
                    ob[name].keyframe_insert("default_value", frame=self.frame(sec))

    def on_top(self, path, lift=0.08, step=0.2):
        """Points of a path [(x, y), ...] laid on the objects already in the scene, seen from above
        (for a wire() running along a machine). Call it before moving them."""
        bpy.context.view_layer.update()
        deps, out = bpy.context.evaluated_depsgraph_get(), []
        for a, b in zip(path, path[1:]):
            a, b = Vector((*a, 0)), Vector((*b, 0))
            n = max(1, round((b - a).length / step))
            for i in range(n + 1):
                p = a.lerp(b, i / n)
                hit, at, *_ = self.scene.ray_cast(deps, (p.x, p.y, 500), (0, 0, -1))
                if hit:
                    out.append((at.x, at.y, at.z + lift))
        return out

    def draw(self, line, t0, t1):
        """Trace a wire() from its first point to its last between seconds t0 and t1."""
        self.key(line.data, "bevel_factor_end", t0, 0.0, "LINEAR")
        self.key(line.data, "bevel_factor_end", t1, 1.0)

    def space(self, stars=700, seed=2):
        """Black sky with stars instead of the studio backdrop."""
        import random
        ramp = next(n for n in self.scene.world.node_tree.nodes if n.type == "VALTORGB").color_ramp
        ramp.elements[0].color, ramp.elements[1].color = rgba("#070B14"), rgba("#04060B")
        rnd, verts, faces = random.Random(seed), [], []
        for _ in range(stars):
            d = Vector([rnd.gauss(0, 1) for _ in range(3)]).normalized()
            u = d.orthogonal().normalized()
            w, r = d.cross(u), rnd.uniform(1.2, 3.2)
            verts += [d * 3000 + a * r for a in (u, w, -u, -w)]
            faces.append(tuple(range(len(verts) - 4, len(verts))))
        return add_mesh("stars", verts, faces, mat("#DDE8FF", glow=2.0), smooth=False)

    def sfx(self, name, t=0.0, db=0.0):
        """Sound effect (src/sfx.py) at second t of the shot."""
        self.sounds.append([round(t, 3), name, db])

    # ---------- studio ----------
    def _reset(self):
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        s = self.scene = bpy.context.scene
        s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = self.W, self.H, 100
        s.render.fps = self.fps
        s.frame_start, s.frame_end = 1, max(1, round(self.duration * self.fps))
        s.render.engine = "BLENDER_EEVEE_NEXT"
        s.eevee.taa_render_samples = 32
        s.eevee.use_raytracing = True
        s.render.use_motion_blur = False
        s.view_settings.view_transform = "Khronos PBR Neutral"
        s.render.image_settings.file_format = "PNG"
        s.render.image_settings.compression = 10
        self._world()
        # key light (warm white), cyan rim, soft fill: attached to the camera by orbit()
        self.lights = [self._light("key", 3.1, "#FFF6E6", 12), self._light("rim", 5.0, CYAN, 6),
                       self._light("fill", 1.1, "#9FB8E0", 40)]
        cam = bpy.data.cameras.new("cam")
        cam.sensor_fit, cam.lens, cam.clip_end = "AUTO", 50, 5000
        self.camera = bpy.data.objects.new("cam", cam)
        s.collection.objects.link(self.camera)
        s.camera = self.camera
        if self.portrait:  # the camera target lands in the middle of the free area, not of the frame
            cam.shift_y = -((self.safe[2] + self.safe[3]) / 2 - 0.5)

    def _light(self, name, power, color, angle):
        li = bpy.data.lights.new(name, "SUN")
        li.energy, li.color, li.angle = power, rgba(color)[:3], math.radians(angle)
        o = bpy.data.objects.new(name, li)
        self.scene.collection.objects.link(o)
        return o

    def _world(self):
        """Dark navy backdrop, a little lighter behind the subject; soft blue ambient light."""
        w = self.scene.world or bpy.data.worlds.new("world")
        self.scene.world = w
        w.use_nodes = True
        nt = w.node_tree
        nt.nodes.clear()
        n = nt.nodes.new
        co, sub, ln, ramp = (n("ShaderNodeTexCoord"), n("ShaderNodeVectorMath"), n("ShaderNodeVectorMath"),
                             n("ShaderNodeValToRGB"))
        sub.operation, ln.operation = "SUBTRACT", "LENGTH"
        sub.inputs[1].default_value = (0.5, (self.safe[2] + self.safe[3]) / 2, 0)
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = rgba("#24344F"), rgba(BG)
        ramp.color_ramp.elements[1].position = 0.75
        ramp.color_ramp.interpolation = "EASE"
        seen, amb, mix, path, out = (n("ShaderNodeBackground"), n("ShaderNodeBackground"), n("ShaderNodeMixShader"),
                                     n("ShaderNodeLightPath"), n("ShaderNodeOutputWorld"))
        amb.inputs[0].default_value, amb.inputs[1].default_value = rgba("#4A6A9C"), 0.55
        link = nt.links.new
        link(co.outputs["Window"], sub.inputs[0])
        link(sub.outputs[0], ln.inputs[0])
        link(ln.outputs["Value"], ramp.inputs[0])
        link(ramp.outputs[0], seen.inputs[0])
        link(path.outputs["Is Camera Ray"], mix.inputs[0])
        link(amb.outputs[0], mix.inputs[1])
        link(seen.outputs[0], mix.inputs[2])
        link(mix.outputs[0], out.inputs[0])

    # ---------- camera ----------
    def _points(self, objs):
        out = []
        for o in objs:
            for c in [o, *o.children_recursive]:
                if c.type == "MESH":
                    out += [c.matrix_world @ Vector(p) for p in c.bound_box]
        return out

    def _bounds(self, objs):
        """(left, right, bottom, top) of the objects in the picture, 0-1."""
        v = [world_to_camera_view(self.scene, self.camera, p) for p in self._points(objs)]
        return min(p.x for p in v), max(p.x for p in v), min(p.y for p in v), max(p.y for p in v)

    def orbit(self, subject, start=-50, end=30, height=15, height_end=None, fill=1.0, push=1.0, target=None):
        """Camera turning around the subject (list of objects) from angle `start` to `end` (degrees,
        0 = looking along +Y), `height` degrees above it. The distance is computed so the subject
        stays inside the safe area during the whole shot; `fill` < 1 leaves more room, `push` < 1
        moves closer over the shot (then check the end)."""
        pivot = empty("pivot")
        h1 = height if height_end is None else height_end
        mid = Vector(target) if target else None
        if mid is None:
            self.scene.frame_set(1)
            pts = self._points(subject)
            mid = Vector([(min(p[i] for p in pts) + max(p[i] for p in pts)) / 2 for i in range(3)])
        pivot.location = mid
        self.camera.parent = pivot
        self.camera.rotation_euler = (math.pi / 2, 0, 0)
        for o, rot in zip(self.lights, ((52, 0, -38), (-62, 0, 28), (75, 0, 60))):
            o.parent = pivot
            o.rotation_euler = [math.radians(a) for a in rot]
        linear = "LINEAR"
        self.key(pivot, "rotation_euler", 0, (-math.radians(height), 0, math.radians(start)), linear)
        self.key(pivot, "rotation_euler", self.duration, (-math.radians(h1), 0, math.radians(end)), linear)
        pivot.rotation_mode = "XYZ"
        frames = [1 + round(i * (self.scene.frame_end - 1) / 16) for i in range(17)]
        dist, lim = 60.0, self.safe
        cx, cy = 0.5, (lim[2] + lim[3]) / 2
        for _ in range(6):
            self.camera.location = (0, -dist, 0)
            need = 0.0
            for f in frames:
                self.scene.frame_set(f)
                l, r, b, t = self._bounds(subject)
                need = max(need, (cx - l) / (cx - lim[0]), (r - cx) / (lim[1] - cx),
                           (cy - b) / (cy - lim[2]), (t - cy) / (lim[3] - cy))
            dist *= need / fill
        self.key(self.camera, "location", 0, (0, -dist, 0), linear)
        self.key(self.camera, "location", self.duration, (0, -dist * push, 0), linear)
        return pivot

    def streaks(self, count=60, box=(70, 34, 30), speed=(40, 0, 0), clear=5.5, color=CYAN, seed=1):
        """Thin light lines rushing past (sense of speed), looping inside a box around the
        origin; none passes within `clear` metres above or below it (nothing crosses the subject)."""
        import random
        rnd, m = random.Random(seed), mat(color, glow=1.2)
        for i in range(count):
            p = Vector([rnd.uniform(-b / 2, b / 2) for b in box])
            p.z = math.copysign(clear + abs(p.z) * (1 - 2 * clear / box[2]), p.z)
            ln = rnd.uniform(1.2, 3.5)
            o = tube(f"streak{i}", [(-ln / 2, 0.004), (0, 0.022), (ln / 2, 0.004)], m, sides=6)
            o.rotation_euler = Vector(speed).to_track_quat("X", "Z").to_euler()
            v = Vector(speed) * rnd.uniform(0.7, 1.3)
            t, step = 0.0, 1 / self.fps
            axis = max(range(3), key=lambda a: abs(v[a]))
            while t <= self.duration + step:
                far = (math.copysign(box[axis] / 2, v[axis]) - p[axis]) / v[axis]
                self.key(o, "location", t, p, "LINEAR")
                self.key(o, "location", t + far, p + v * far, "CONSTANT")
                t += far + step
                p = p + v * far
                p[axis] = -math.copysign(box[axis] / 2, v[axis])

    def check_safe(self, objs, label="subject"):
        """Print "[safe]" if the objects leave the safe area during the shot."""
        for i in range(9):
            t = i * self.duration / 8
            self.scene.frame_set(round(min(self.frame(t), self.scene.frame_end)))
            l, r, b, u = self._bounds(objs)
            s = self.safe
            if l < s[0] - .01 or r > s[1] + .01 or b < s[2] - .01 or u > s[3] + .01:
                print(f"[safe] {label} leaves the safe area at {t:.1f} s")
                return

    def build(self):
        raise NotImplementedError


from src.machines3d import *  # noqa: E402,F401,F403  (ready-made machines)
