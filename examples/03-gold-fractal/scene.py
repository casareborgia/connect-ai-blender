# SPDX-License-Identifier: MIT
# A gold Menger sponge: a cube with its middle cut out again and again, so the holes go on forever.
# Our own code, inspired by Blender's CC0 demo file "Repeat Zone Raymarch Fractal" (blender.org demo files).
# It is real geometry (8,000 cubes at level 3), so it takes light, casts shadows and can be filmed from inside.
import math

import bpy
import bmesh
from mathutils import Vector

from cab import make as M


def _cells(level):
    cells = [(0, 0, 0, 1.0)]
    for _ in range(level):
        nxt = []
        for (x, y, z, s) in cells:
            t = s / 3.0
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    for k in (-1, 0, 1):
                        if (i == 0) + (j == 0) + (k == 0) >= 2:
                            continue   # the centre and the middle of each face are cut out
                        nxt.append((x + i * t, y + j * t, z + k * t, t))
        cells = nxt
    return cells


def build(ctx, level=3, size=2.0, spin=25.0, color="#E9B25A"):
    import numpy as np
    cells = np.array(_cells(int(level)), dtype=np.float32)          # (n, 4): centre x, y, z and edge
    n = len(cells)
    corner = np.array([[x, y, z] for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)], dtype=np.float32)
    verts = (cells[:, None, :3] + corner[None] * cells[:, None, 3:4]) * size          # (n, 8, 3)
    quads = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]], dtype=np.int32)
    faces = (quads[None] + (np.arange(n, dtype=np.int32) * 8)[:, None, None]).reshape(-1, 4)
    me = bpy.data.meshes.new("fractal")
    me.vertices.add(n * 8)
    me.vertices.foreach_set("co", verts.reshape(-1))
    me.loops.add(len(faces) * 4)
    me.loops.foreach_set("vertex_index", faces.reshape(-1))
    me.polygons.add(len(faces))
    me.polygons.foreach_set("loop_start", np.arange(0, len(faces) * 4, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.validate()
    ob = bpy.data.objects.new("fractal", me)
    bpy.context.scene.collection.objects.link(ob)
    gold = M.mat("fractal_gold", color, rough=0.22, metal=1.0)
    ob.data.materials.append(gold)
    md = ob.modifiers.new("bevel", "BEVEL")      # soft edges catch thin lines of light
    md.width = size / 3 ** int(level) * 0.06
    md.segments = 2
    md.limit_method = "ANGLE"
    ob.location = (0, 0, size / 2 + 0.02)
    ob.rotation_euler = (0, 0, math.radians(20))
    # a slow turn over the whole shot
    ob.keyframe_insert("rotation_euler", index=2, frame=ctx.f0)
    ob.rotation_euler.z = math.radians(20 + spin)
    ob.keyframe_insert("rotation_euler", index=2, frame=ctx.f1)
    # light: a warm lamp INSIDE the sponge (its beams come out of every hole, the haze shows them), a hard key from
    # above, and big soft lights the gold can mirror (polished metal is only as bright as what it reflects)
    c = (0, 0, size / 2 + 0.02)
    M.point("core", c, 2600, "#FFC46E", radius=0.05)
    M.spot("key", (2.5, 4.5, 6.0), c, 9000, "#FFD08A", angle=26, blend=0.1, radius=0.02)
    for L in (M.area("rim", (-4.5, 3.5, 2.5), c, 900, "#9FB8FF", size=1.5),
              M.area("front", (1.5, -5.0, 3.0), c, 900, "#FFE6BF", size=3.0),
              M.area("top", (0, 0, 6.5), c, 700, "#FFF1D6", size=4.0)):
        L.visible_camera = False
        L.visible_volume_scatter = False
        if L.name == "rim":
            L.visible_glossy = False     # its square would show in the shiny floor
        if L.name in ("front", "top"):
            # light linking: only the gold sees these lights, so their squares never show in the floor (the tall
            # 9:16 frame sees more floor than 16:9); Blender 4.0+, older Blenders skip it
            try:
                only = bpy.data.collections.get("gold_only") or bpy.data.collections.new("gold_only")
                if ob.name not in only.objects:
                    only.objects.link(ob)
                L.light_linking.receiver_collection = only
            except (AttributeError, TypeError):
                pass
    floor = M.mat("fractal_floor", "#060606", rough=0.25, coat=0.6)
    M.box("floor", (40, 40, 0.02), (0, 0, -0.01), floor)
    M.world("#030303", 1.0, light_color="#1C130A", light_strength=1.0)
    ctx.facts["lights"] += 5
    return {"fractal": ob}
