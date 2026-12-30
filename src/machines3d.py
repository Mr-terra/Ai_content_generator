"""3D machines modelled for the channel (Blender, see src/blender_kit.py). Nose towards -X, metres.

F-8: simplified model made from NASA photos EC73-3478 and ECN-3276 (F-8 Digital Fly-By-Wire) and
the published dimensions (length 16.5 m, span 10.9 m). No NASA logo: only the tail number and the name
painted on the aircraft.
Orbiter: NASA 3D Resources model, repainted (channel/media.md "3D and 2D machines").
"""
import math

import bpy
from mathutils import Matrix, Vector

import src.blender_kit as k


def _livery(name, base, stripes, x0, x1, z0, z1, rough=0.35, px=2048, py=512):
    """Paint projected from the side: stripes [(hex, [(x, z), ...] polygon)] over a base colour."""
    import numpy as np
    img = bpy.data.images.new(name, px, py)
    a = np.empty((py, px, 4), dtype=np.float32)

    def srgb(h):
        return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)] + [1.0]
    a[:] = srgb(base)
    X, Z = np.meshgrid(x0 + (np.arange(px) + .5) * (x1 - x0) / px, z0 + (np.arange(py) + .5) * (z1 - z0) / py)
    for color, poly in stripes:
        inside = np.zeros(X.shape, bool)
        for (ax, az), (bx, bz) in zip(poly, poly[1:] + poly[:1]):
            if az != bz:
                cross = ((az > Z) != (bz > Z)) & (X < (bx - ax) * (Z - az) / (bz - az) + ax)
                inside ^= cross
        a[inside] = srgb(color)
    img.pixels.foreach_set(a.ravel())
    img.pack()
    m = k.mat(base, rough, name=name)
    nt = m.node_tree
    co, sep, comb, tex = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ",
                                                    "ShaderNodeCombineXYZ", "ShaderNodeTexImage"))
    mx, mz = nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMapRange")
    for r, lo, hi in ((mx, x0, x1), (mz, z0, z1)):
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = lo, hi
    tex.image, tex.extension = img, "EXTEND"
    link = nt.links.new
    link(co.outputs["Object"], sep.inputs[0])
    link(sep.outputs["X"], mx.inputs["Value"])
    link(sep.outputs["Z"], mz.inputs["Value"])
    link(mx.outputs[0], comb.inputs[0])
    link(mz.outputs[0], comb.inputs[1])
    link(comb.outputs[0], tex.inputs[0])
    link(tex.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def f8_crusader(number="802", label="DIGITAL FLY-BY-WIRE", stripe=k.NAVY, band="#FFC400", flame=False):
    """Vought F-8 Crusader (NASA's fly-by-wire testbed): high wing, chin intake, one engine, one fin.
    Returns the parent object (origin at the middle of the fuselage): move and rotate that one."""
    top = k.empty("F-8")
    g = k.empty("F-8 parts", top)
    g.location = (-8.4, 0, 0)
    white, metal = k.mat("#ECEEF0", .35), k.mat("#8D8578", .3, 1.0, name="nozzle")
    black, dark = k.mat("#0A0C10", .5, name="black"), k.mat("#020304", .9, name="inside")
    glass = k.mat("#10161F", .06, .3, name="glass")
    line = [("#C9A227", [(1.5, .10), (5.75, -.07), (5.55, -.18), (10.0, -.33), (9.75, -.46), (14.4, -.62), (14.4, -.65),
                         (9.5, -.62), (9.75, -.49), (5.2, -.37), (5.4, -.25), (1.5, -.04)]),
            (stripe, [(1.55, .08), (5.6, -.09), (5.4, -.2), (9.85, -.35), (9.6, -.48), (14.2, -.62),
                      (9.6, -.60), (9.9, -.46), (5.3, -.35), (5.5, -.23), (1.55, -.02)])]
    nose_top = [(1.05, .5), (1.05, .17), (1.8, .31), (2.75, .52), (2.75, 1.3), (1.05, 1.3)]
    skin = _livery("F-8 skin", "#ECEEF0", line + [("#0A0C10", nose_top)], 0, 17, -1.3, 1.5)

    upper = k.body("upper", [(.9, .02, .10, .14), (1.6, .27, -.16, .34), (2.6, .46, -.32, .60), (3.6, .57, -.45, .84),
                             (5, .66, -.6, 1.08), (6, .70, -.7, 1.12), (8, .73, -.8, 1.08), (10.5, .74, -.8, 1.0),
                             (12.5, .74, -.75, .92), (14.5, .70, -.68, .78), (15.0, .68, -.66, .70)],
                   skin, 2.2, parent=g)
    k.body("belly", [(1.62, .44, -.80, -.12), (2.2, .52, -.90, .0), (4, .60, -1.0, .2), (6, .68, -1.06, .3),
                     (9, .72, -1.06, .3), (11, .72, -1.02, .3), (13, .70, -.9, .3), (15.0, .66, -.68, .3)],
           skin, 2.6, parent=g)
    k.body("intake", [(1.612, .38, -.745, -.17), (1.618, .38, -.745, -.17)], dark, 2.6, rings=2, parent=g)
    k.body("canopy", [(2.35, .10, .40, .54), (2.9, .30, .40, .98), (3.5, .37, .40, 1.24), (4.15, .38, .40, 1.31)],
           glass, 2.0, rings=40, parent=g)
    k.body("fairing", [(4.12, .39, .40, 1.32), (4.7, .41, .40, 1.30), (5.6, .36, .40, 1.20), (6.8, .2, .40, 1.05)],
           white, 2.0, rings=40, parent=g)
    k.tube("pitot", [(-.35, .008), (.2, .02), (1.0, .045)], metal, 12, parent=g).location.z = .12
    # tail pipe, open at the back
    k.tube("nozzle", [(14.6, .70), (15.2, .69), (16.0, .62), (16.45, .56), (16.44, .53)],
           metal, parent=g)
    k.tube("liner", [(16.44, .53), (15.8, .53), (15.0, .5)], dark, parent=g)
    k.tube("pipe", [(15.3, .01), (15.3, .52)], dark, parent=g)
    if flame:
        k.tube("flame", [(15.4, .45), (17.2, .4), (19.5, .02)], k.mat("#FF9A3D", glow=6), parent=g)

    for s in (1, -1):
        # high wing: swept, slight anhedral, dogtooth where the folding outer panel starts
        k.surface("wing", [((5.75, 0, 1.0), (10.75, 0, .94)), ((6.35, s * .7, .99), (10.75, s * .7, .92)),
                           ((8.85, s * 3.45, .80), (11.25, s * 3.45, .76))], .055, white, g)
        k.surface("outer wing", [((8.60, s * 3.45, .80), (11.25, s * 3.45, .76)),
                                 ((10.45, s * 5.43, .64), (11.75, s * 5.43, .62))], .05, white, g)
        k.surface("stabilizer", [((13.1, s * .5, -.18), (15.5, s * .5, -.18)),
                                 ((15.55, s * 2.95, -.02), (16.45, s * 2.95, -.02))], .045, white, g)
        k.surface("ventral fin", [((10.6, s * .52, -.80), (13.3, s * .52, -.76)),
                                  ((11.3, s * .98, -1.45), (13.3, s * .98, -1.40))], .03, white, g)

    # one tall fin with its long fillet; band painted from the side
    fin_paint = _livery("F-8 fin", "#ECEEF0",
                        [("#0A0C10", [(10, 2.55), (18, 2.55), (18, 3.17), (10, 3.17)]),
                         (band, [(10, 2.61), (18, 2.61), (18, 3.11), (10, 3.11)])], 9, 17, .5, 4)
    k.surface("fin", [((9.4, 0, .85), (15.1, 0, .7)), ((11.4, 0, 1.12), (15.2, 0, 1.0)), ((12.5, 0, 1.65), (15.4, 0, 1.6)),
                      ((14.55, 0, 3.55), (16.05, 0, 3.55)), ((14.85, 0, 3.7), (16.0, 0, 3.7))], .05, fin_paint, g)
    for s in (1, -1):
        # letters read left to right on each side
        face = Matrix.Rotation(math.pi / 2, 4, "X") if s < 0 else Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
        if number:
            k.text3d(number, .62, black, Matrix.Translation((14.35, s * .105, 2.2)) @ face, g)
        if label:
            k.text3d(label, .27, black, Matrix.Translation((4.55, s * .75, .24)) @ face, g, wrap_on=upper)
    return top


def _clean_paint(images):
    """Textures of NASA's orbiter: colour casts of the photos removed (flags kept), insignia painted out."""
    import numpy as np
    keep = {"wingtop": [(68, 418, 102, 482)], "side-prt": [(230, 38, 262, 60)], "side-stb": [(230, 38, 262, 60)]}
    logo = {"wingtop": [(36, 134, 97, 204, 62)], "side-prt": [(88, 38, 110, 62, -26)], "side-stb": [(86, 38, 108, 62, -26)]}
    for img in images:
        name, (w, h) = img.name.split(".")[0], img.size
        if not w or not h:
            continue
        a = np.empty((h, w, 4), dtype=np.float32)
        img.pixels.foreach_get(a.ravel())
        a = a[::-1].copy()  # rows from the top, like the picture
        for x0, y0, x1, y1, dx in logo.get(name, []):
            a[y0:y1, x0:x1] = a[y0:y1, x0 + dx:x1 + dx]
        grey = a[..., :3] @ np.array([.3, .59, .11], dtype=np.float32)
        out = a.copy()
        out[..., :3] = grey[..., None] * .92 + a[..., :3] * .08
        for x0, y0, x1, y1 in keep.get(name, []):
            out[y0:y1, x0:x1] = a[y0:y1, x0:x1]
        img.pixels.foreach_set(out[::-1].ravel())
        img.pack()


def _sides(me):
    """Give each flank of NASA's orbiter its own lettering: some faces of the file use the texture of the
    other side (mirrored letters) or a plain one."""
    import numpy as np
    slot = {m.name.split(".")[0]: i for i, m in enumerate(me.materials)}
    uv = me.uv_layers.active.data
    for name, sign in (("side prt", 1), ("side stb", -1)):
        faces = [p for p in me.polygons if p.center.z * sign > 60 and p.center.y > -47
                 and abs(p.normal.z) > .7 and p.material_index in (slot["side prt"], slot["side stb"],
                                                                   slot["bay stb doorlatc"])]
        good = [p for p in faces if p.material_index == slot[name]]
        pts = np.array([[*me.vertices[v].co.xy, 1] for p in good for v in p.vertices])
        uvs = np.array([uv[i].uv[:] for p in good for i in p.loop_indices])
        fit = np.linalg.lstsq(pts, uvs, rcond=None)[0]
        for p in faces:
            if p.material_index != slot[name]:
                p.material_index = slot[name]
                for v, i in zip(p.vertices, p.loop_indices):
                    uv[i].uv = np.array([*me.vertices[v].co.xy, 1]) @ fit


def orbiter(bay="closed", spacelab=False):
    """Space Shuttle orbiter alone, 37 m (NASA 3D Resources, "Space Shuttle (D)"): nose towards -X, belly down.
    bay "closed" (reentry, landing) or "open" (in orbit); spacelab puts the laboratory module in it.
    Returns the parent object (origin near the middle): move and rotate that one."""
    path, m = "3D Models/Space Shuttle (D)/Space Shuttle (D)", 37 / 1471
    top, credit = k.empty("orbiter"), len(k.Scene3D.credits)
    # model axes (nose +X, top -Y, right +Z, about 1471 units long) -> kit axes, metres
    frame = k.empty("orbiter frame", top)
    frame.matrix_local = (Matrix.Translation((.75, 0, -1.5)) @ Matrix.Scale(m, 4)
                          @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(-math.pi / 2, 4, "X"))

    def load(part=""):
        old = set(bpy.data.images)
        g = k.nasa_model(f"{path}{part}.glb")
        mesh = next(o for o in g.children_recursive if o.type == "MESH")
        mesh.parent, mesh.matrix_local = frame, Matrix.Identity(4)
        _clean_paint([i for i in bpy.data.images if i not in old])
        return mesh
    _sides(load().data)
    white, radiator = k.mat("#E4E6E7", .55, name="blankets"), k.mat("#C9D2DA", .18, .55, name="radiators")
    for part, side in ((" door-prt", 1), (" door-stb", -1)):
        swing = Matrix.Identity(4)
        if bay == "open":  # doors turn around their hinges, on the edges of the bay
            hinge = Matrix.Translation((0, -18, side * 103))
            swing = hinge @ Matrix.Rotation(math.radians(side * -168), 4, "X") @ hinge.inverted()
        door = load(part)
        door.matrix_local = swing @ Matrix.Rotation(-math.pi / 2, 4, "X")
        for i, mt in enumerate(door.data.materials):  # their textures are missing from the repository
            door.data.materials[i] = radiator if "inside" in mt.name else white
    for y, z in ((-62, 0), (52, 55), (52, -55)):
        load(" eng").matrix_local = Matrix.Translation((-535, y, z))
    for z in (100, -100):
        load(" rcs").matrix_local = Matrix.Translation((-520, -82, z))
    if spacelab:  # pressurized module and its tunnel from the cabin, simplified
        grey = k.mat("#8E959C", .5)
        for name, pts, material, y in (("module", [(-200, 1), (-186, 78), (60, 78), (78, 1)], white, 8),
                                       ("tunnel", [(70, 22), (424, 22)], white, 20)):
            o = k.tube(name, pts, material, parent=frame)
            o.location = (0, y, 0)
        for x in (-160, -110, -60, -10, 40):
            k.tube("ring", [(x - 3, 78), (x - 3, 80.5), (x + 3, 80.5), (x + 3, 78)], grey, parent=frame).location.y = 8
    del k.Scene3D.credits[credit + 1:]  # one line for the model, not one per part
    return top


# ---------- Apollo lunar module, its computer and the Moon ----------
def lunar_module():
    """Apollo Lunar Module (NASA 3D Resources model, true size: 9.4 m over the footpads), gold-foil descent
    stage and two triangular windows added. Feet down (+Z up), hatch and windows towards -Y; origin at the
    middle of the model. Returns (parent, windows): move and rotate the parent; `windows` share one material
    that self.dim() can light up."""
    top = k.nasa_model("3D Models/Apollo Lunar Module/Apollo Lunar Module.glb", 9.4)
    bpy.context.view_layer.update()
    for o in top.children_recursive:
        if o.type != "MESH":
            continue
        for m in o.data.materials:
            p = m.node_tree.nodes.get("Principled BSDF") if m and m.use_nodes else None
            if p and not p.inputs["Base Color"].is_linked:
                r, g, b = p.inputs["Base Color"].default_value[:3]
                if r > .25 and g > .15 and b < .12:  # the yellow paint of the file -> gold foil
                    p.inputs["Metallic"].default_value, p.inputs["Roughness"].default_value = .75, .32
    scene = bpy.context.scene
    deps = bpy.context.evaluated_depsgraph_get()
    glass, windows = k.mat("#0A0F18", .08, name="LM window"), []
    for tri in (((-1.12, 1.95), (-.33, 2.08), (-.40, 1.58)), ((.90, 1.97), (.42, 1.58), (.36, 2.08))):
        pts = []
        for x, z in tri:
            hit, at, *_ = scene.ray_cast(deps, (x, -20, z), (0, 1, 0))
            pts.append(((x, at.y if hit else -1.6, z)))
        y = min(p[1] for p in pts) - .06
        o = k.add_mesh("window", [(p[0], y, p[2]) for p in pts], [(0, 1, 2)], glass, smooth=False, parent=top)
        windows.append(o)
    return top, windows


def dsky(lit=(), verb="06", noun="63", prog="63", registers=("+05560", "-00022", "+49971")):
    """Apollo Display and Keyboard (DSKY), after NASA photo EC96-43408-1. Lies flat: face towards +Z,
    keyboard towards -Y, about 0.2 x 0.2 m. Returns (parent, lamps): lamps["PROG"] is the material of a
    warning lamp (light it with its "Emission Strength"); `lit` = names lit from the start."""
    top = k.empty("DSKY")
    silver, dark = k.mat("#B9BDC4", .28, .85, name="dsky case"), k.mat("#15171B", .55, name="dsky key")
    ink = k.mat("#D8DCE2", .5, name="dsky ink")

    def box(name, x, y, z, sx, sy, sz, material, bevel=.003):
        v = [(x + a * sx / 2, y + b * sy / 2, z + c * sz / 2) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        o = k.add_mesh(name, v, f, material, smooth=False, parent=top)
        if bevel:
            mod = o.modifiers.new("bevel", "BEVEL")
            mod.width, mod.segments = bevel, 3
        return o

    def text(s, x, y, z, size, material):
        return k.text3d(s, size, material, Matrix.Translation((x, y, z)), top)

    box("case", 0, 0, -.035, .205, .215, .07, silver, .008)
    lamps = {}
    names = (("UPLINK ACTY", "NO ATT", "STBY", "KEY REL", "OPR ERR"),
             ("TEMP", "GIMBAL LOCK", "PROG", "RESTART", "TRACKER"))
    box("lamp bezel", -.049, .046, .004, .092, .108, .008, k.mat("#6F747C", .35, .8, name="bezel"))
    for col, column in enumerate(names):
        for row, name in enumerate(column):
            x, y = -.069 + col * .041, .086 - row * .020
            m = k.mat("#B8B6AA", .45, name=f"lamp {name}")
            p = m.node_tree.nodes["Principled BSDF"].inputs
            p["Emission Color"].default_value = k.rgba("#FFB52E")
            p["Emission Strength"].default_value = 3.0 if name in lit else 0.0
            box(name, x, y, .0085, .037, .017, .002, m, .001)
            text(name, x, y, .0099, .0045 if len(name) > 8 else .0058, dark)
            lamps[name] = m
    box("screen", .050, .046, .004, .090, .108, .008, k.mat("#1A211E", .12, name="dsky screen"))
    green, dim = k.mat("#7CFF9A", glow=3.0, name="dsky digits"), k.mat("#5F8F70", glow=.6, name="dsky legends")
    for label, x, y in (("COMP ACTY", .022, .088), ("PROG", .078, .093), ("VERB", .025, .069), ("NOUN", .078, .069)):
        text(label, x, y, .0086, .0062, dim)
    for s, x, y in ((prog, .078, .082), (verb, .025, .057), (noun, .078, .057)):
        text(s, x, y, .0086, .014, green)
    for i, s in enumerate(registers):
        box("rule", .050, .045 - i * .018, .0082, .074, .0012, .0006, green, 0)
        text(s, .050, .036 - i * .018, .0086, .0135, green)  # all three above the screen's bottom (y -0.008)
    keys = [("VERB", -.0855, -.040), ("NOUN", -.0855, -.066)]
    for row, line in enumerate((("+", "7", "8", "9", "CLR", "ENTR"), ("-", "4", "5", "6", "PRO", "RSET"),
                                ("0", "1", "2", "3", "KEY\nREL"))):
        keys += [(s, -.057 + i * .0285, -.027 - row * .026) for i, s in enumerate(line)]
    for s, x, y in keys:
        box(f"key {s}", x, y, .006, .025, .023, .012, dark, .002)
        text(s, x, y, .0123, .0065 if len(s) > 1 else .012, ink)
    return top, lamps


def guidance_computer():
    """The Apollo Guidance Computer's box (sealed, gold-anodised, about 0.6 x 0.3 x 0.15 m), lying flat."""
    top = k.empty("AGC")
    gold, seam = k.mat("#A8894A", .34, .85, name="agc gold"), k.mat("#5A4A28", .4, .8, name="agc seam")

    def slab(name, x, y, z, sx, sy, sz, material, bevel=.006):
        v = [(x + a * sx / 2, y + b * sy / 2, z + c * sz / 2) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        o = k.add_mesh(name, v, f, material, smooth=False, parent=top)
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments = bevel, 3
    slab("body", 0, 0, 0, .60, .30, .13, gold, .012)
    slab("lid seam", 0, 0, .066, .57, .27, .006, seam, .002)
    for i in range(13):
        slab(f"rib {i}", -.252 + i * .042, 0, .076, .012, .25, .018, gold, .003)
    for x in (-.16, .02, .2):
        slab("connector", x, -.163, -.01, .10, .03, .065, seam, .006)
    for x in (-.285, .285):
        for y in (-.13, .13):
            slab("bolt", x, y, .071, .02, .02, .012, k.mat("#C9CED6", .25, .9, name="agc bolt"), .004)
    return top


def moon_surface(size=400.0, n=220, craters=(), boulders=(), seed=5, craterlets=140):
    """A patch of the Moon around the origin (z about 0): rolling grey ground, small craters, plus your own
    craters [(x, y, radius)] and boulders [(x, y, radius)]. Returns the parent object."""
    import random
    from mathutils import noise
    rnd = random.Random(seed)
    holes = list(craters) + [(rnd.uniform(-size / 2, size / 2), rnd.uniform(-size / 2, size / 2),
                              rnd.uniform(.006, .022) * size * rnd.random() + .004 * size) for _ in range(craterlets)]

    def height(x, y):
        z = noise.noise((x * 7 / size, y * 7 / size, seed)) * size * .012
        z += noise.noise((x * 45 / size, y * 45 / size, seed + 3)) * size * .0022
        for cx, cy, r in holes:
            d = math.hypot(x - cx, y - cy) / r
            if d < 1.7:  # bowl with a level lip (no crease, so no jagged shadow edge) and a soft rim
                z += r * (-.22 * (1 - d * d) ** 2 if d < 1 else 0) + r * .09 * math.exp(-((d - 1.05) / .25) ** 2)
        return z
    top = k.empty("moon")
    ground = k.mat("#7C7C7C", .95, name="regolith")  # neutral grey
    # the grid as arrays (same shape as height()): each crater only touches its own window, so a fine mesh stays quick
    import numpy as np
    xs = (np.arange(n) / (n - 1) - .5) * size
    zs = np.array([[noise.noise((x * 7 / size, y * 7 / size, seed)) * size * .012
                    + noise.noise((x * 45 / size, y * 45 / size, seed + 3)) * size * .0022 for x in xs] for y in xs])
    for cx, cy, r in holes:
        i0, i1 = np.searchsorted(xs, (cx - 1.7 * r, cx + 1.7 * r))
        j0, j1 = np.searchsorted(xs, (cy - 1.7 * r, cy + 1.7 * r))
        d = np.hypot(xs[i0:i1][None, :] - cx, xs[j0:j1][:, None] - cy) / r
        bowl = np.where(d < 1, -.22 * (1 - d * d) ** 2, 0)
        zs[j0:j1, i0:i1] += np.where(d < 1.7, r * (bowl + .09 * np.exp(-((d - 1.05) / .25) ** 2)), 0)
    verts = [(float(x), float(y), float(zs[j, i])) for j, y in enumerate(xs) for i, x in enumerate(xs)]
    faces = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1)
             for i in range(n - 1)]
    k.add_mesh("ground", verts, faces, ground, parent=top)
    rock = k.mat("#8E8E8E", .9, name="rock")
    for i, (x, y, r) in enumerate(boulders):
        import bmesh
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
        for v in bm.verts:
            v.co *= 1 + rnd.uniform(-.35, .25)
            v.co.z *= .7
        me = bpy.data.meshes.new(f"boulder {i}")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(f"boulder {i}", me)
        bpy.context.scene.collection.objects.link(o)
        k.paint(o, rock)
        o.location = (x, y, height(x, y) + r * .25)
        o.rotation_euler = (rnd.random(), rnd.random(), rnd.random() * 6)
        o.parent = top
    return top
