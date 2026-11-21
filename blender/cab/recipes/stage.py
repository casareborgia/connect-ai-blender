# SPDX-License-Identifier: MIT
# Stages: what the subject stands on and in front of.
import bpy
import math
from ..core import recipe, col, new_mesh_object, smooth, bevel, new_material, assign, setin, world_color, node_of, GOLD, INK, IVORY


def _plain(name, hexcol, rough=0.5, metal=0.0, coat=0.0):
    mat, nt, bsdf, out = new_material(name)
    setin(bsdf, "Base Color", col(hexcol))
    setin(bsdf, "Roughness", rough)
    setin(bsdf, "Metallic", metal)
    setin(bsdf, "Coat Weight", coat)
    return mat


@recipe("stage/infinity-cove", "A seamless studio sweep: floor that curves up into a back wall, so there is no horizon line.",
        {"color": ["#0B0B0D", "wall and floor colour"], "size": [12.0, "width in metres"], "roughness": [0.55, "0 = mirror, 1 = matte"],
         "world": [INK, "colour of everything outside the sweep"]})
def infinity_cove(ctx, oid, color, size, roughness, world):
    w, d, h, r, n = size, size * 0.75, size * 0.6, size * 0.16, 24
    prof = [(-d * 0.6, 0.0)]
    y0 = d * 0.4 - r
    for i in range(n + 1):
        a = -math.pi / 2 + (math.pi / 2) * i / n
        prof.append((y0 + r * math.cos(a), r + r * math.sin(a)))
    prof.append((d * 0.4, h))
    verts, faces = [], []
    for y, z in prof:
        verts += [(-w / 2, y, z), (w / 2, y, z)]
    for i in range(len(prof) - 1):
        a = i * 2
        faces.append((a, a + 1, a + 3, a + 2))
    ob = new_mesh_object(oid, verts, faces)
    smooth(ob, 80)
    assign(ob, _plain(oid + "_mat", color, roughness))
    world_color(world, 1.0)
    return ctx.add(oid, ob)


@recipe("stage/gloss-floor", "A dark polished floor that mirrors the subject and fades into black.",
        {"color": ["#060607", "floor colour"], "roughness": [0.12, "0 = mirror, higher = softer reflection"], "size": [60.0, "side length in metres"],
         "world": [INK, "background colour"], "catch_lights": [False, "false = a pure black mirror (lamps do not show in it); true = lamps and shadows show on the floor"]})
def gloss_floor(ctx, oid, color, roughness, size, world, catch_lights):
    s = size / 2
    ob = new_mesh_object(oid, [(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [(0, 1, 2, 3)])
    mat, nt, bsdf, out = new_material(oid + "_mat")
    setin(bsdf, "Base Color", col(color))
    setin(bsdf, "Roughness", roughness)
    setin(bsdf, "Specular IOR Level", 0.6)
    setin(bsdf, "Coat Weight", 0.4)
    setin(bsdf, "Coat Roughness", max(0.02, roughness * 0.5))
    assign(ob, mat)
    world_color(world, 1.0)
    if not catch_lights:
        if not hasattr(ctx, "no_lamp"):
            ctx.no_lamp = []
        ctx.no_lamp.append(ob)
    return ctx.add(oid, ob)


@recipe("stage/pedestal", "A round or square plinth under the subject, with a bevelled edge.",
        {"shape": ["round", "round or square"], "radius": [0.6, "metres"], "height": [0.18, "metres"], "color": ["#101012", "colour"],
         "roughness": [0.35, "surface roughness"], "metal": [0.0, "1 = metal"], "at": [[0, 0, 0], "where its base centre sits"]})
def pedestal(ctx, oid, shape, radius, height, color, roughness, metal, at):
    seg = 96 if shape == "round" else 4
    rot = 0 if shape == "round" else math.pi / 4
    rr = radius if shape == "round" else radius * math.sqrt(2)
    verts, faces = [], []
    for z in (0.0, height):
        for i in range(seg):
            a = rot + 2 * math.pi * i / seg
            verts.append((rr * math.cos(a), rr * math.sin(a), z))
    for i in range(seg):
        j = (i + 1) % seg
        faces.append((i, j, seg + j, seg + i))
    faces.append(tuple(range(seg - 1, -1, -1)))
    faces.append(tuple(range(seg, 2 * seg)))
    ob = new_mesh_object(oid, verts, faces)
    ob.location = at
    bevel(ob, min(height, radius) * 0.08, 4)
    smooth(ob, 40)
    assign(ob, _plain(oid + "_mat", color, roughness, metal))
    return ctx.add(oid, ob)


@recipe("stage/gradient-backdrop", "A tall curved wall behind the subject that glows from one colour to another.",
        {"bottom": ["#3A1F08", "colour at the floor"], "top": ["#050506", "colour at the top"], "strength": [1.0, "how bright it glows"],
         "distance": [4.0, "metres behind the origin"], "width": [16.0, "metres"], "height": [8.0, "metres"]})
def gradient_backdrop(ctx, oid, bottom, top, strength, distance, width, height):
    n = 32
    verts, faces = [], []
    for i in range(n + 1):
        a = -0.6 + 1.2 * i / n
        x, y = width / 2 * math.sin(a) / math.sin(0.6), distance + (1 - math.cos(a)) * -width * 0.25
        verts += [(x, y, 0), (x, y, height)]
    for i in range(n):
        a = i * 2
        faces.append((a, a + 2, a + 3, a + 1))
    ob = new_mesh_object(oid, verts, faces)
    smooth(ob, 80)
    mat, nt, bsdf, out = new_material(oid + "_mat")
    em = nt.nodes.new("ShaderNodeEmission")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mp = nt.nodes.new("ShaderNodeMapRange")
    mp.inputs["From Min"].default_value = 0.0
    mp.inputs["From Max"].default_value = height * 0.8
    ramp = nt.nodes.new("ShaderNodeMix")
    ramp.data_type = "RGBA"
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], mp.inputs["Value"])
    nt.links.new(mp.outputs["Result"], ramp.inputs["Factor"])
    ramp.inputs["A"].default_value = col(bottom)
    ramp.inputs["B"].default_value = col(top)
    nt.links.new(ramp.outputs["Result"], em.inputs["Color"])
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    assign(ob, mat)
    try:
        ob.visible_shadow = False
    except Exception:
        pass
    return ctx.add(oid, ob)


@recipe("stage/shadow-catcher", "An invisible floor that only keeps the shadow, for renders that go on top of a photo or a video.",
        {"size": [20.0, "side length in metres"], "at": [[0, 0, 0], "centre"], "normal": ["up", "up (floor) or a rotation in degrees [x,y,z] for a wall or a tilted desk"]},
        wraps="Cycles shadow catcher")
def shadow_catcher(ctx, oid, size, at, normal):
    s = size / 2
    ob = new_mesh_object(oid, [(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [(0, 1, 2, 3)])
    ob.location = at
    if normal != "up":
        ob.rotation_euler = [math.radians(a) for a in normal]
    ob.is_shadow_catcher = True
    assign(ob, _plain(oid + "_mat", "#808080", 0.8))
    bpy.context.scene.render.film_transparent = True
    bpy.context.scene.render.image_settings.color_mode = "RGBA"
    ctx.facts["transparent"] = True
    return ctx.add(oid, ob)
