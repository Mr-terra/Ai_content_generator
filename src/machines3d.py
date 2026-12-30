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
