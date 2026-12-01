# SPDX-License-Identifier: MIT
# Geometry Nodes recipes: the node tree is written by code, so one number changes the whole build.
import bpy
import math
import random
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from ..core import recipe, ShotError, col, link, new_mesh_object, new_material, assign, setin, smooth, GOLD, GOLD_HI, IVORY
from .objects import make_primitive


# ---------------------------------------------------------------- tiny node-tree builder
class G:
    def __init__(self, name):
        self.ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
        self.ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        self.ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        self.inp = self.ng.nodes.new("NodeGroupInput")
        self.out = self.ng.nodes.new("NodeGroupOutput")

    def node(self, type_, **props):
        try:
            n = self.ng.nodes.new(type_)
        except Exception as e:
            raise ShotError(f"This Blender has no geometry node {type_} ({e}). The kit is tested on Blender 5.2 LTS.")
        for k, v in props.items():
            try:
                setattr(n, k, v)
            except Exception:
                pass
        return n

    @staticmethod
    def sock(node, name, out=False, nth=0):
        socks = node.outputs if out else node.inputs
        if isinstance(name, int):
            return socks[name]
        names = name if isinstance(name, (list, tuple)) else [name]
        for nm in names:
            hit = [s for s in socks if s.name == nm and s.enabled] or [s for s in socks if s.name == nm]
            if hit:
                return hit[min(nth, len(hit) - 1)]
        raise ShotError(f'Geometry node "{node.bl_idname}" has no {"output" if out else "input"} called {names}. It has: {", ".join(s.name for s in socks)}.')

    def link(self, a, aname, b, bname, an=0, bn=0):
        self.ng.links.new(self.sock(a, aname, True, an), self.sock(b, bname, False, bn))

    def set(self, node, name, value, nth=0):
        s = self.sock(node, name, False, nth)
        try:
            s.default_value = value
        except Exception:
            s.default_value = type(s.default_value)(value) if not hasattr(value, "__len__") else value
        return s

    def math(self, op, a=None, b=None, vector=False):
        n = self.node("ShaderNodeVectorMath" if vector else "ShaderNodeMath", operation=op)
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, tuple) and len(v) == 2 and hasattr(v[0], "outputs"):
                self.ng.links.new(self.sock(v[0], v[1], True), n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n

    def realize(self, node, name):
        """Instances -> real mesh, so the object's size is known (camera framing, checks) and per-copy values reach the shader."""
        r = self.node("GeometryNodeRealizeInstances")
        self.ng.links.new(self.sock(node, name, True), self.sock(r, "Geometry"))
        return r

    def attach(self, ob, name="cab_geo"):
        m = ob.modifiers.new(name, "NODES")
        m.node_group = self.ng
        return m


def _mat(name, hexcol, rough=0.4, metal=0.0):
    mat, nt, bsdf, out = new_material(name)
    setin(bsdf, "Base Color", col(hexcol))
    setin(bsdf, "Roughness", rough)
    setin(bsdf, "Metallic", metal)
    return mat


def _hidden_instance(ctx, name, shape, size):
    ob = make_primitive(name, shape, size)
    if shape not in ("ico", "plane"):
        smooth(ob, 40)
    ob.hide_render = True
    ob.hide_viewport = True
    return ob


@recipe("geo/scatter", "Scatter many copies of one object over a surface, each with its own size and turn.",
        {"on": [None, "id of the surface to scatter on; default = a new round ground of `radius`"], "radius": [2.5, "ground radius when `on` is empty"],
         "instance": [None, "id of the object to copy; default = a small built-in shape"], "shape": ["ico", "built-in shape when `instance` is empty"],
         "size": [0.12, "size of the built-in shape in metres"], "density": [40.0, "copies per square metre before spacing"], "spacing": [0.14, "smallest distance between copies"],
         "scale": [[0.5, 1.4], "random size range"], "seed": [3, "change it for a different layout"], "color": [GOLD, "colour of the copies (built-in shape)"],
         "ground_color": ["#0A0A0B", "colour of the new ground"], "subject": [True, "the camera frames it"]},
        wraps="Geometry Nodes: Distribute Points on Faces + Instance on Points")
def scatter(ctx, oid, on, radius, instance, shape, size, density, spacing, scale, seed, color, ground_color, subject):
    if on:
        surf = ctx.get(on)
    else:
        n = 96
        verts = [(0, 0, 0)] + [(radius * math.cos(2 * math.pi * i / n), radius * math.sin(2 * math.pi * i / n), 0) for i in range(n)]
        surf = new_mesh_object(oid, verts, [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)])
        assign(surf, _mat(oid + "_ground", ground_color, 0.3))
    if instance:
        inst = ctx.get(instance)
    else:
        inst = _hidden_instance(ctx, oid + "_piece", shape, size)
        assign(inst, _mat(oid + "_piecemat", color, 0.3, 1.0))
    g = G(oid + "_scatter")
    dist = g.node("GeometryNodeDistributePointsOnFaces", distribute_method="POISSON")
    g.link(g.inp, "Geometry", dist, "Mesh")
    g.set(dist, "Distance Min", spacing)
    g.set(dist, "Density Max", density)
    g.set(dist, "Seed", seed)
    info = g.node("GeometryNodeObjectInfo", transform_space="RELATIVE")
    info.inputs[0].default_value = inst
    g.set(info, "As Instance", True)
    iop = g.node("GeometryNodeInstanceOnPoints")
    g.link(dist, "Points", iop, "Points")
    g.link(info, "Geometry", iop, "Instance")
    rot = g.node("FunctionNodeRandomValue", data_type="FLOAT_VECTOR")
    g.set(rot, "Min", (0.0, 0.0, 0.0))
    g.set(rot, "Max", (0.5, 0.5, 6.283))
    g.set(rot, "Seed", seed + 1)
    g.link(rot, "Value", iop, "Rotation")
    sc = g.node("FunctionNodeRandomValue", data_type="FLOAT")
    g.set(sc, "Min", float(scale[0]))
    g.set(sc, "Max", float(scale[1]))
    g.set(sc, "Seed", seed + 2)
    g.link(sc, "Value", iop, "Scale")
    # sit on the surface: lift by half the piece size times its scale
    lift = g.math("MULTIPLY", (sc, "Value"), size * 0.35)
    xyz = g.node("ShaderNodeCombineXYZ")
    g.ng.links.new(lift.outputs[0], xyz.inputs[2])
    tr = g.node("GeometryNodeTranslateInstances")
    g.link(iop, "Instances", tr, "Instances")
    g.link(xyz, "Vector", tr, "Translation")
    g.set(tr, "Local Space", False)
    join = g.node("GeometryNodeJoinGeometry")
    g.link(g.inp, "Geometry", join, "Geometry")
    g.link(tr, "Instances", join, "Geometry")
    g.link(join, "Geometry", g.out, "Geometry")
    g.attach(surf)
    if on:
        return None
    return ctx.add(oid, surf, subject=subject)


@recipe("geo/grid-wave", "A field of blocks whose heights ripple outward from the centre like a pulse through data.",
        {"count": [28, "blocks per side"], "size": [3.6, "side length of the field in metres"], "height": [0.5, "tallest block in metres"],
         "speed": [2.4, "ripple speed"], "rings": [2.2, "how many ripples fit across the field"], "color": ["#0E0E10", "block colour"],
         "accent": [GOLD, "colour of the tallest blocks"], "gap": [0.18, "space between blocks, 0 to 0.9"], "subject": [True, "the camera frames it"]},
        wraps="Geometry Nodes: Grid + Instance on Points + Scene Time")
def grid_wave(ctx, oid, count, size, height, speed, rings, color, accent, gap, subject):
    count = int(count)
    if count < 2:
        raise ShotError('geo/grid-wave needs "count" of at least 2.')
    ob = new_mesh_object(oid, [(0, 0, 0)], [])
    g = G(oid + "_wave")
    grid = g.node("GeometryNodeMeshGrid")
    g.set(grid, "Size X", size)
    g.set(grid, "Size Y", size)
    g.set(grid, "Vertices X", count)
    g.set(grid, "Vertices Y", count)
    pts = g.node("GeometryNodeMeshToPoints")
    g.link(grid, "Mesh", pts, "Mesh")
    cell = size / (count - 1) * (1 - gap)
    cube = g.node("GeometryNodeMeshCube")
    g.set(cube, "Size", (cell, cell, 1.0))
    pos = g.node("GeometryNodeInputPosition")
    ln = g.math("LENGTH", (pos, "Position"), vector=True)
    time = g.node("GeometryNodeInputSceneTime")
    k = rings * 2 * math.pi / (size / 2)
    a = g.math("MULTIPLY", (ln, "Value"), k)
    t = g.math("MULTIPLY", (time, "Seconds"), speed)
    ph = g.math("SUBTRACT", (a, 0), (t, 0))
    sn = g.math("SINE", (ph, 0))
    # fade with distance so the pulse dies out at the edge
    fall = g.node("ShaderNodeMapRange")
    g.ng.links.new(ln.outputs["Value"], fall.inputs["Value"])
    fall.inputs["From Min"].default_value = 0.0
    fall.inputs["From Max"].default_value = size * 0.72
    fall.inputs["To Min"].default_value = 1.0
    fall.inputs["To Max"].default_value = 0.12
    h01 = g.math("MULTIPLY_ADD", (sn, 0), 0.5)
    h01.inputs[2].default_value = 0.5
    hh = g.math("MULTIPLY", (h01, 0), (fall, "Result"))
    hz = g.math("MULTIPLY_ADD", (hh, 0), height)
    hz.inputs[2].default_value = height * 0.06
    sxyz = g.node("ShaderNodeCombineXYZ")
    sxyz.inputs[0].default_value = 1.0
    sxyz.inputs[1].default_value = 1.0
    g.ng.links.new(hz.outputs[0], sxyz.inputs[2])
    iop = g.node("GeometryNodeInstanceOnPoints")
    g.link(pts, "Points", iop, "Points")
    g.link(cube, "Mesh", iop, "Instance")
    g.link(sxyz, "Vector", iop, "Scale")
    store = g.node("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="INSTANCE")
    g.link(iop, "Instances", store, "Geometry")
    g.set(store, "Name", "cab_h")
    g.ng.links.new(hh.outputs[0], g.sock(store, "Value"))
    half = g.math("MULTIPLY", (hz, 0), 0.5)
    txyz = g.node("ShaderNodeCombineXYZ")
    g.ng.links.new(half.outputs[0], txyz.inputs[2])
    tr = g.node("GeometryNodeTranslateInstances")
    g.link(store, "Geometry", tr, "Instances")
    g.link(txyz, "Vector", tr, "Translation")
    mat, nt, bsdf, out = new_material(oid + "_mat")
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_type = "GEOMETRY"
    at.attribute_name = "cab_h"
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.55
    ramp.inputs["From Max"].default_value = 0.9
    nt.links.new(at.outputs["Fac"], ramp.inputs["Value"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = col(color)
    mix.inputs["B"].default_value = col(accent)
    nt.links.new(ramp.outputs["Result"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(ramp.outputs["Result"], bsdf.inputs["Metallic"])
    setin(bsdf, "Roughness", 0.3)
    rz = g.realize(tr, "Instances")
    sm = g.node("GeometryNodeSetMaterial")
    g.link(rz, "Geometry", sm, "Geometry")
    g.set(sm, "Material", mat)
    g.link(sm, "Geometry", g.out, "Geometry")
    g.attach(ob)
    ob.data.materials.append(mat)
    return ctx.add(oid, ob, subject=subject)


@recipe("geo/ring-array", "Copies of one object arranged in a ring that slowly turns, like a carousel or a dial of products.",
        {"instance": [None, "id of the object to copy; default = a built-in shape"], "shape": ["monolith", "built-in shape when `instance` is empty"], "size": [0.5, "size of the built-in shape"],
         "count": [12, "copies"], "radius": [1.4, "ring radius in metres"], "turns": [0.25, "turns over the shot; 0 = still"], "color": [GOLD, "colour of the built-in shape"],
         "face_center": [True, "each copy turns to face the middle"], "subject": [True, "the camera frames it"]},
        wraps="Geometry Nodes: Mesh Circle + Instance on Points")
def ring_array(ctx, oid, instance, shape, size, count, radius, turns, color, face_center, subject):
    if instance:
        inst = ctx.get(instance)
    else:
        inst = _hidden_instance(ctx, oid + "_piece", shape, size)
        inst.location.z = 0
        assign(inst, _mat(oid + "_piecemat", color, 0.28, 1.0))
    ob = new_mesh_object(oid, [(0, 0, 0)], [])
    g = G(oid + "_ring")
    circ = g.node("GeometryNodeMeshCircle")
    g.set(circ, "Vertices", count)
    g.set(circ, "Radius", radius)
    info = g.node("GeometryNodeObjectInfo", transform_space="ORIGINAL")
    info.inputs[0].default_value = inst
    g.set(info, "As Instance", True)
    iop = g.node("GeometryNodeInstanceOnPoints")
    g.link(circ, "Mesh", iop, "Points")
    g.link(info, "Geometry", iop, "Instance")
    if face_center:
        pos = g.node("GeometryNodeInputPosition")
        sep = g.node("ShaderNodeSeparateXYZ")
        g.ng.links.new(pos.outputs[0], sep.inputs[0])
        at2 = g.math("ARCTAN2", (sep, "Y"), (sep, "X"))
        add = g.math("ADD", (at2, 0), math.pi / 2)
        rxyz = g.node("ShaderNodeCombineXYZ")
        g.ng.links.new(add.outputs[0], rxyz.inputs[2])
        g.link(rxyz, "Vector", iop, "Rotation")
    rz = g.realize(iop, "Instances")
    g.link(rz, "Geometry", g.out, "Geometry")
    g.attach(ob)
    lift = size / 2 if not instance else 0.0
    ob.location.z = lift
    if turns:
        from ..core import set_interp
        set_interp("LINEAR")
        ob.keyframe_insert("rotation_euler", frame=ctx.f0)
        ob.rotation_euler = (0, 0, 2 * math.pi * turns)
        ob.keyframe_insert("rotation_euler", frame=ctx.f1 + 1)
        set_interp("BEZIER")
    return ctx.add(oid, ob, subject=subject)


@recipe("geo/curve-pipes", "Cables or pipes that grow along smooth paths, as if the scene were wiring itself up.",
        {"count": [9, "number of pipes"], "length": [3.0, "how far they run in metres"], "spread": [1.2, "how far apart they wander"], "radius": [0.022, "pipe thickness in metres"],
         "grow": [1.6, "seconds until fully grown; 0 = already there"], "seed": [5, "change it for other paths"], "color": ["#0C0C0D", "pipe colour"], "accent": [GOLD, "colour of every third pipe"],
         "subject": [True, "the camera frames it"]},
        wraps="Geometry Nodes: Trim Curve + Curve to Mesh")
def curve_pipes(ctx, oid, count, length, spread, radius, grow, seed, color, accent, subject):
    rnd = random.Random(seed)

    def curve_object(name, idxs):
        cu = bpy.data.curves.new(name, "CURVE")
        cu.dimensions = "3D"
        for i in idxs:
            sp = cu.splines.new("BEZIER")
            n = 5
            sp.bezier_points.add(n - 1)
            y0 = (i - (count - 1) / 2) * (spread / count) * 1.3
            z0 = radius
            for k in range(n):
                u = k / (n - 1)
                x = -length / 2 + length * u
                y = y0 + (rnd.uniform(-1, 1) * spread * 0.5 if 0 < k < n - 1 else 0) * math.sin(math.pi * u)
                z = z0 + (abs(rnd.gauss(0, 1)) * spread * 0.22 if 0 < k < n - 1 else 0)
                bp = sp.bezier_points[k]
                bp.co = (x, y, z)
                bp.handle_left_type = bp.handle_right_type = "AUTO"
        return link(bpy.data.objects.new(name, cu))

    holder = link(bpy.data.objects.new(oid, None))
    for which, hexcol, metal in (("a", color, 0.0), ("b", accent, 1.0)):
        idxs = [i for i in range(count) if (i % 3 == 1) == (which == "b")]
        if not idxs:
            continue
        ob = curve_object(f"{oid}_{which}", idxs)
        g = G(f"{oid}_{which}_pipes")
        trim = g.node("GeometryNodeTrimCurve")
        g.link(g.inp, "Geometry", trim, "Curve")
        if grow > 0:
            time = g.node("GeometryNodeInputSceneTime")
            f = g.math("DIVIDE", (time, "Seconds"), grow)
            sm = g.node("ShaderNodeMapRange", interpolation_type="SMOOTHERSTEP")
            g.ng.links.new(f.outputs[0], sm.inputs["Value"])
            g.ng.links.new(sm.outputs["Result"], g.sock(trim, "End"))
        prof = g.node("GeometryNodeCurvePrimitiveCircle")
        g.set(prof, "Radius", radius)
        g.set(prof, "Resolution", 16)
        c2m = g.node("GeometryNodeCurveToMesh")
        g.link(trim, "Curve", c2m, "Curve")
        g.link(prof, "Curve", c2m, "Profile Curve")
        try:
            g.set(c2m, "Fill Caps", True)
        except ShotError:
            pass
        mat = _mat(f"{oid}_{which}_mat", hexcol, 0.3, metal)
        sm2 = g.node("GeometryNodeSetMaterial")
        g.link(c2m, "Mesh", sm2, "Geometry")
        g.set(sm2, "Material", mat)
        g.link(sm2, "Geometry", g.out, "Geometry")
        g.attach(ob)
        ob.data.materials.append(mat)
        ob.parent = holder
    if grow > 0:
        ctx.bounds_frame = ctx.f1
    return ctx.add(oid, holder, subject=subject)


@recipe("geo/terrain", "A landscape pushed up from a flat grid by noise: hills, ridges, a horizon.",
        {"size": [8.0, "side length in metres"], "height": [0.9, "tallest hill in metres"], "scale": [0.55, "feature size; higher = more, smaller hills"], "detail": [8.0, "fine detail"],
         "seed": [0.0, "moves the noise to another place"], "low": ["#0A0A0B", "valley colour"], "high": [GOLD, "ridge colour"], "resolution": [260, "grid points per side"],
         "subject": [True, "the camera frames it"]},
        wraps="Geometry Nodes: Grid + Noise Texture + Set Position")
def terrain(ctx, oid, size, height, scale, detail, seed, low, high, resolution, subject):
    ob = new_mesh_object(oid, [(0, 0, 0)], [])
    g = G(oid + "_terrain")
    grid = g.node("GeometryNodeMeshGrid")
    g.set(grid, "Size X", size)
    g.set(grid, "Size Y", size)
    g.set(grid, "Vertices X", resolution)
    g.set(grid, "Vertices Y", resolution)
    pos = g.node("GeometryNodeInputPosition")
    off = g.math("ADD", (pos, "Position"), (seed * 7.1, seed * 3.3, 0.0), vector=True)
    nz = g.node("ShaderNodeTexNoise")
    g.ng.links.new(off.outputs[0], nz.inputs["Vector"])
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = detail
    nz.inputs["Roughness"].default_value = 0.52
    # push the valleys flat, keep the ridges
    pw = g.math("POWER", (nz, 0), 2.2)
    hz = g.math("MULTIPLY", (pw, 0), height * 2.2)
    xyz = g.node("ShaderNodeCombineXYZ")
    g.ng.links.new(hz.outputs[0], xyz.inputs[2])
    sp = g.node("GeometryNodeSetPosition")
    g.link(grid, "Mesh", sp, "Geometry")
    g.link(xyz, "Vector", sp, "Offset")
    ss = g.node("GeometryNodeSetShadeSmooth")
    g.ng.links.new(g.sock(sp, "Geometry", True), g.sock(ss, ["Geometry", "Mesh"]))
    mat, nt, bsdf, out = new_material(oid + "_mat")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = height * 0.35
    mr.inputs["From Max"].default_value = height * 1.05
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = col(low)
    mix.inputs["B"].default_value = col(high)
    nt.links.new(mr.outputs["Result"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    setin(bsdf, "Roughness", 0.62)
    sm = g.node("GeometryNodeSetMaterial")
    g.ng.links.new(g.sock(ss, ["Geometry", "Mesh"], True), g.sock(sm, "Geometry"))
    g.set(sm, "Material", mat)
    g.link(sm, "Geometry", g.out, "Geometry")
    g.attach(ob)
    ob.data.materials.append(mat)
    return ctx.add(oid, ob, subject=subject)


@recipe("geo/city-blocks", "A miniature city: a grid of towers with random heights, tallest in the middle, a few picked out in an accent colour.",
        {"count": [22, "blocks per side"], "size": [5.0, "side length in metres"], "height": [1.5, "tallest tower in metres"], "seed": [11, "change it for another skyline"],
         "color": ["#0D0D0F", "tower colour"], "accent": [GOLD, "colour of a few towers"], "accent_share": [0.07, "share of accent towers, 0 to 1"],
         "street": [0.3, "street width as a share of one block"], "subject": [True, "the camera frames it"]},
        wraps="Geometry Nodes: Grid + Random Value + Instance on Points")
def city_blocks(ctx, oid, count, size, height, seed, color, accent, accent_share, street, subject):
    count = int(count)
    if count < 2:
        raise ShotError('geo/city-blocks needs "count" of at least 2.')
    ob = new_mesh_object(oid, [(0, 0, 0)], [])
    g = G(oid + "_city")
    grid = g.node("GeometryNodeMeshGrid")
    g.set(grid, "Size X", size)
    g.set(grid, "Size Y", size)
    g.set(grid, "Vertices X", count)
    g.set(grid, "Vertices Y", count)
    pts = g.node("GeometryNodeMeshToPoints")
    g.link(grid, "Mesh", pts, "Mesh")
    cell = size / (count - 1) * (1 - street)
    cube = g.node("GeometryNodeMeshCube")
    g.set(cube, "Size", (cell, cell, 1.0))
    pos = g.node("GeometryNodeInputPosition")
    ln = g.math("LENGTH", (pos, "Position"), vector=True)
    fall = g.node("ShaderNodeMapRange")
    g.ng.links.new(ln.outputs["Value"], fall.inputs["Value"])
    fall.inputs["From Min"].default_value = 0.0
    fall.inputs["From Max"].default_value = size * 0.62
    fall.inputs["To Min"].default_value = 1.0
    fall.inputs["To Max"].default_value = 0.08
    rv = g.node("FunctionNodeRandomValue", data_type="FLOAT")
    g.set(rv, "Min", 0.15)
    g.set(rv, "Max", 1.0)
    g.set(rv, "Seed", seed)
    f2 = g.math("POWER", (fall, "Result"), 1.6)
    h = g.math("MULTIPLY", (rv, "Value"), (f2, 0))
    hz = g.math("MULTIPLY_ADD", (h, 0), height)
    hz.inputs[2].default_value = height * 0.03
    sxyz = g.node("ShaderNodeCombineXYZ")
    sxyz.inputs[0].default_value = 1.0
    sxyz.inputs[1].default_value = 1.0
    g.ng.links.new(hz.outputs[0], sxyz.inputs[2])
    iop = g.node("GeometryNodeInstanceOnPoints")
    g.link(pts, "Points", iop, "Points")
    g.link(cube, "Mesh", iop, "Instance")
    g.link(sxyz, "Vector", iop, "Scale")
    pick = g.node("FunctionNodeRandomValue", data_type="FLOAT")
    g.set(pick, "Seed", seed + 9)
    store = g.node("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="INSTANCE")
    g.link(iop, "Instances", store, "Geometry")
    g.set(store, "Name", "cab_pick")
    g.ng.links.new(g.sock(pick, "Value", True), g.sock(store, "Value"))
    half = g.math("MULTIPLY", (hz, 0), 0.5)
    txyz = g.node("ShaderNodeCombineXYZ")
    g.ng.links.new(half.outputs[0], txyz.inputs[2])
    tr = g.node("GeometryNodeTranslateInstances")
    g.link(store, "Geometry", tr, "Instances")
    g.link(txyz, "Vector", tr, "Translation")
    mat, nt, bsdf, out = new_material(oid + "_mat")
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_type = "GEOMETRY"
    at.attribute_name = "cab_pick"
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 1.0 - accent_share
    nt.links.new(at.outputs["Fac"], gt.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = col(color)
    mix.inputs["B"].default_value = col(accent)
    nt.links.new(gt.outputs[0], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(gt.outputs[0], bsdf.inputs["Metallic"])
    setin(bsdf, "Roughness", 0.32)
    rz = g.realize(tr, "Instances")
    sm = g.node("GeometryNodeSetMaterial")
    g.link(rz, "Geometry", sm, "Geometry")
    g.set(sm, "Material", mat)
    g.link(sm, "Geometry", g.out, "Geometry")
    g.attach(ob)
    ob.data.materials.append(mat)
    return ctx.add(oid, ob, subject=subject)


@recipe("geo/voxelize", "Rebuild any object out of small cubes that pop in from the ground up: the object as data.",
        {"target": [None, "id of the object to rebuild (it is hidden afterwards)"], "voxel": [0.05, "cube size in metres; smaller = more cubes"], "build": [1.6, "seconds the build takes; 0 = already built"],
         "gap": [0.1, "space between cubes, 0 to 0.9"], "color": [GOLD, "cube colour"], "keep": [False, "keep the original object visible too"]},
        wraps="Python inside-test (BVH) + Geometry Nodes: Instance on Points + Scene Time")
def voxelize(ctx, oid, target, voxel, build, gap, color, keep):
    if not target:
        raise ShotError('geo/voxelize needs "target": the id of the object to rebuild from cubes.')
    if voxel <= 0:
        raise ShotError('geo/voxelize needs "voxel" > 0 (cube size in metres).')
    src = ctx.get(target)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    se = src.evaluated_get(dg)
    try:
        me = se.to_mesh()
    except Exception:
        raise ShotError(f'"{target}" has no surface to fill with cubes.')
    mw = se.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    se.to_mesh_clear()
    if not polys:
        raise ShotError(f'"{target}" has no faces, so there is nothing to fill with cubes.')
    tree = BVHTree.FromPolygons(verts, polys)
    lo = Vector((min(v.x for v in verts), min(v.y for v in verts), min(v.z for v in verts)))
    hi = Vector((max(v.x for v in verts), max(v.y for v in verts), max(v.z for v in verts)))
    n = [max(1, int(math.ceil((hi[i] - lo[i]) / voxel))) for i in range(3)]
    if n[0] * n[1] * n[2] > 600000:
        raise ShotError(f'voxel {voxel} m would test {n[0] * n[1] * n[2]:,} cells. Use a larger "voxel" (try {max(hi - lo) / 60:.3f}).')
    pts = []
    d = Vector((0.5773, 0.5773, 0.5774))
    for ix in range(n[0]):
        for iy in range(n[1]):
            for iz in range(n[2]):
                p = Vector((lo.x + (ix + 0.5) * voxel, lo.y + (iy + 0.5) * voxel, lo.z + (iz + 0.5) * voxel))
                # inside = an odd number of surface crossings along a ray
                hits, o = 0, p.copy()
                for _ in range(64):
                    loc, nor, idx, dist = tree.ray_cast(o, d)
                    if loc is None:
                        break
                    hits += 1
                    o = loc + d * 1e-5
                if hits % 2 == 1:
                    pts.append(p)
    if not pts:
        raise ShotError(f'No cube fits inside "{target}" at voxel {voxel} m. Use a smaller "voxel".')
    ob = new_mesh_object(oid, pts, [])
    g = G(oid + "_voxels")
    cube = g.node("GeometryNodeMeshCube")
    s = voxel * (1 - gap)
    g.set(cube, "Size", (s, s, s))
    iop = g.node("GeometryNodeInstanceOnPoints")
    g.link(g.inp, "Geometry", iop, "Points")
    g.link(cube, "Mesh", iop, "Instance")
    if build > 0:
        pos = g.node("GeometryNodeInputPosition")
        sep = g.node("ShaderNodeSeparateXYZ")
        g.ng.links.new(pos.outputs[0], sep.inputs[0])
        time = g.node("GeometryNodeInputSceneTime")
        zr = max(hi.z - lo.z, 1e-3)
        z01 = g.node("ShaderNodeMapRange")
        g.ng.links.new(sep.outputs["Z"], z01.inputs["Value"])
        z01.inputs["From Min"].default_value = lo.z
        z01.inputs["From Max"].default_value = hi.z
        t01 = g.math("DIVIDE", (time, "Seconds"), build)
        front = g.math("MULTIPLY", (t01, 0), 1.25)
        diff = g.math("SUBTRACT", (front, 0), (z01, "Result"))
        sc = g.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        g.ng.links.new(diff.outputs[0], sc.inputs["Value"])
        sc.inputs["From Min"].default_value = 0.0
        sc.inputs["From Max"].default_value = 0.25
        g.ng.links.new(sc.outputs["Result"], g.sock(iop, "Scale"))
    mat = _mat(oid + "_mat", color, 0.3, 1.0)
    rz = g.realize(iop, "Instances")
    sm = g.node("GeometryNodeSetMaterial")
    g.link(rz, "Geometry", sm, "Geometry")
    g.set(sm, "Material", mat)
    g.link(sm, "Geometry", g.out, "Geometry")
    g.attach(ob)
    ob.data.materials.append(mat)
    if not keep:
        src.hide_render = True
        src.hide_viewport = True
    ctx.facts["voxels"] = len(pts)
    if build > 0:
        ctx.bounds_frame = ctx.f1
    if target in ctx.subjects:
        ctx.subjects.remove(target)
    return ctx.add(oid, ob, subject=True)
