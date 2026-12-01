# SPDX-License-Identifier: MIT
# Your own Python inside a shot, and weather that loops.
#   scene/script : run build(ctx, **args) from a .py file next to the shot (the examples use it for scenes that are
#                  more than a few recipes). The file is yours: the kit runs it the way Blender runs any script.
#   look/rain    : falling rain streaks, the same on every render (no particle cache, no random per run)
import importlib.util
import math
import os
import random
import sys

import bpy
from mathutils import Vector

from ..core import recipe, ShotError, col, new_material, setin, assign, link, node_of


@recipe("scene/script", "Run build(ctx, **args) from your own Python file: for a scene that is more than a few recipes (a diorama, a fractal, a set). It returns the ids it made; later steps (lights, cameras, looks) use them.",
        {"file": ["scene.py", "the .py file, next to shot.json"],
         "args": [{}, "values passed to build() (text, colours, sizes)"],
         "subject": ["", "id of the object the camera and the checks care about (else what build() returns first)"]},
        family="scene")
def scene_script(ctx, oid, file, args, subject):
    p = ctx.path(file)
    if not p or not os.path.isfile(p):
        raise ShotError(f'scene/script: "{file}" is not there. Put the .py file next to shot.json.')
    d = os.path.dirname(p)
    if d not in sys.path:
        sys.path.insert(0, d)
    name = "cab_scene_" + os.path.splitext(os.path.basename(p))[0].replace("-", "_")
    spec = importlib.util.spec_from_file_location(name, p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod          # registered first, as a normal import does (dataclasses and typing look it up)
    try:
        spec.loader.exec_module(mod)
    except Exception:
        sys.modules.pop(name, None)
        raise
    if not hasattr(mod, "build"):
        raise ShotError(f'scene/script: {os.path.basename(p)} has no build(ctx, **args) function.')
    made = mod.build(ctx, **(args or {})) or {}
    if isinstance(made, bpy.types.Object):
        made = {oid: made}
    first = None
    for k, ob in made.items():
        if isinstance(ob, bpy.types.Object):
            ctx.add(k, ob, subject=False)
            first = first or k
    main = subject or first
    if main and main in ctx.objects and main not in ctx.subjects:
        ctx.subjects.append(main)
    for k, ob in made.items():
        if k == "_lights":
            ctx.facts["lights"] += int(ob)
    return ctx.objects.get(main)


@recipe("look/rain", "Rain: thin bright streaks falling through a box around the subject, looping, the same on every render. Motion blur makes them streak more.",
        {"target": [None, "what the rain falls around (default: all subjects)"],
         "count": [1800, "number of drops"],
         "speed": [7.0, "metres per second"],
         "length": [0.16, "streak length in metres"],
         "color": ["#CFE0FF", "streak colour (lit by the scene, plus a little glow)"],
         "glow": [0.6, "how much the streaks shine by themselves"],
         "margin": [0.15, "how far past the subject the rain box reaches (fraction of its size)"],
         "seed": [7, "a different seed = different drops"]})
def look_rain(ctx, oid, target, count, speed, length, color, glow, margin, seed):
    lo, hi = ctx.bounds(target)
    size = hi - lo
    lo = lo - Vector((size.x, size.y, 0)) * margin
    hi = hi + size * margin
    hi.z += size.z * 0.3
    floor = lo.z
    H = max(hi.z - floor, 0.5)
    rng = random.Random(seed)
    # one vertex per drop; Geometry Nodes moves each one down with the scene clock and wraps it at the floor,
    # so the rain never leaves its box (nothing falls past the edge of a diorama) and every render is the same
    verts = [(rng.uniform(lo.x, hi.x), rng.uniform(lo.y, hi.y), rng.uniform(floor, floor + H)) for _ in range(max(1, int(count)))]
    me = bpy.data.meshes.new(oid)
    me.from_pydata(verts, [], [])
    ob = link(bpy.data.objects.new(oid, me))
    m, _nt, bsdf, _out = new_material(oid + "_mat")
    setin(bsdf, "Base Color", col(color))
    setin(bsdf, "Roughness", 0.1)
    setin(bsdf, "Alpha", 0.5)
    setin(bsdf, "Emission Color", col(color))
    setin(bsdf, "Emission Strength", float(glow))
    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        pass
    ob.data.materials.append(m)
    ob.visible_shadow = False
    tree = bpy.data.node_groups.new(oid + "_rain", "GeometryNodeTree")
    tree.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    tree.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = tree.nodes
    L = tree.links.new
    gin, gout = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    pts = N.new("GeometryNodeMeshToPoints")
    pos = N.new("GeometryNodeInputPosition")
    sep = N.new("ShaderNodeSeparateXYZ")
    t = N.new("GeometryNodeInputSceneTime")
    fall = N.new("ShaderNodeMath"); fall.operation = "MULTIPLY"; fall.inputs[1].default_value = float(speed)
    rel = N.new("ShaderNodeMath"); rel.operation = "SUBTRACT"
    rel0 = N.new("ShaderNodeMath"); rel0.operation = "SUBTRACT"; rel0.inputs[1].default_value = floor
    mod = N.new("ShaderNodeMath"); mod.operation = "FLOORED_MODULO"; mod.inputs[1].default_value = H
    back = N.new("ShaderNodeMath"); back.operation = "ADD"; back.inputs[1].default_value = floor
    comb = N.new("ShaderNodeCombineXYZ")
    setp = N.new("GeometryNodeSetPosition")
    cube = N.new("GeometryNodeMeshCube")
    cube.inputs["Size"].default_value = (length * 0.022, length * 0.022, length)
    inst = N.new("GeometryNodeInstanceOnPoints")
    real = N.new("GeometryNodeRealizeInstances")
    setm = N.new("GeometryNodeSetMaterial"); setm.inputs["Material"].default_value = m
    L(gin.outputs[0], pts.inputs["Mesh"])
    L(pos.outputs["Position"], sep.inputs[0])
    L(t.outputs["Seconds"], fall.inputs[0])
    L(sep.outputs["Z"], rel0.inputs[0])
    L(rel0.outputs[0], rel.inputs[0]); L(fall.outputs[0], rel.inputs[1])
    L(rel.outputs[0], mod.inputs[0]); L(mod.outputs[0], back.inputs[0])
    L(sep.outputs["X"], comb.inputs["X"]); L(sep.outputs["Y"], comb.inputs["Y"]); L(back.outputs[0], comb.inputs["Z"])
    L(pts.outputs["Points"], setp.inputs["Geometry"]); L(comb.outputs[0], setp.inputs["Position"])
    L(setp.outputs[0], inst.inputs["Points"]); L(cube.outputs["Mesh"], inst.inputs["Instance"])
    L(inst.outputs[0], real.inputs[0]); L(real.outputs[0], setm.inputs["Geometry"]); L(setm.outputs[0], gout.inputs[0])
    md = ob.modifiers.new("rain", "NODES")
    md.node_group = tree
    ctx.add(oid, ob)
    return ob


def _fcurves(action):
    """F-curves of an action on Blender 4.x (action.fcurves) and 5.x (layered actions)."""
    if hasattr(action, "fcurves") and len(getattr(action, "fcurves", [])):
        return list(action.fcurves)
    out = []
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for bag in getattr(strip, "channelbags", []):
                out += list(bag.fcurves)
    return out
