# SPDX-License-Identifier: MIT
# Light rigs. Every rig sizes and aims itself from the target's bounding box, so it works on a ring or a building.
import bpy
import math
import os
from mathutils import Vector
from ..core import recipe, ShotError, col, link, look_at, world_nodes, world_color, node_of, new_mesh_object, new_material, assign, setin, try_enum, ease, set_interp, GOLD, GOLD_HI, IVORY, INK


def area(ctx, name, loc, target, size, power, color="#FFFFFF", size_y=None, spread=None):
    L = bpy.data.lights.new(name, "AREA")
    L.shape = "RECTANGLE" if size_y else "SQUARE"
    L.size = size
    if size_y:
        L.size_y = size_y
    L.energy = power
    L.color = col(color)[:3]
    if spread is not None:
        try:
            L.spread = math.radians(spread)
        except Exception:
            pass
    ob = link(bpy.data.objects.new(name, L))
    ob.location = loc
    look_at(ob, target)
    ctx.facts["lights"] += 1
    ctx.objects[name] = ob
    unlink_from(ctx, ob)
    return ob


def unlink_from(ctx, light_ob):
    """A black mirror floor should show the subject, not a white blob for every lamp: lamps skip the objects in ctx.no_lamp."""
    skip = getattr(ctx, "no_lamp", [])
    if not skip:
        return
    try:
        coll = bpy.data.collections.new(light_ob.name + "_skip")
        light_ob.light_linking.receiver_collection = coll
        for o in skip:
            coll.objects.link(o)
        for co in coll.collection_objects:
            co.light_linking.link_state = "EXCLUDE"
    except Exception:
        pass


def polar(c, dist, az, el):
    """A point `dist` from c. az 0 = towards the default camera side (-Y), 90 = +X (camera right). el = height angle."""
    a, e = math.radians(az), math.radians(el)
    return Vector((c.x + dist * math.cos(e) * math.sin(a), c.y - dist * math.cos(e) * math.cos(a), c.z + dist * math.sin(e)))


@recipe("light/three-point", "Key, fill and rim: the standard rig that makes any object read clearly.",
        {"target": [None, "id to light (default: the subjects)"], "power": [1.0, "overall brightness multiplier"],
         "key_side": ["left", "left or right"], "key_color": ["#FFF1DE", "key light colour"], "rim_color": ["#FFFFFF", "rim light colour"],
         "fill": [0.25, "fill brightness relative to the key"]})
def three_point(ctx, oid, target, power, key_side, key_color, rim_color, fill):
    c, r = ctx.center_radius(target)
    s = -1 if key_side == "left" else 1
    d = max(r * 3.2, 1.0)
    P = power * 75 * d * d
    area(ctx, oid + "_key", polar(c, d, 42 * s, 38), c, r * 1.6, P, key_color)
    area(ctx, oid + "_fill", polar(c, d * 1.1, -55 * s, 12), c, r * 3.0, P * fill, "#DDE6FF")
    area(ctx, oid + "_rim", polar(c, d * 1.05, 150 * s, 40), c, r * 1.2, P * 1.3, rim_color)
    return None


@recipe("light/softbox-top", "One big soft light overhead plus white cards on both sides: the clean product-photo look.",
        {"target": [None, "id to light"], "power": [1.0, "brightness multiplier"], "color": ["#FFFFFF", "light colour"],
         "cards": [True, "white bounce cards left and right"]})
def softbox_top(ctx, oid, target, power, color, cards):
    c, r = ctx.center_radius(target)
    d = max(r * 2.6, 0.8)
    P = power * 55 * d * d
    area(ctx, oid + "_top", c + Vector((0, -r * 0.3, d)), c, r * 4.0, P, color, size_y=r * 2.6)
    area(ctx, oid + "_front", polar(c, d * 1.3, 0, 8), c, r * 2.5, P * 0.12, color)
    if cards:
        for s in (-1, 1):
            card = new_mesh_object(f"{oid}_card{s}", [(0, -r * 2, 0), (0, r * 2, 0), (0, r * 2, r * 3.4), (0, -r * 2, r * 3.4)], [(0, 1, 2, 3)])
            card.location = (c.x + s * r * 2.4, c.y, max(0.0, c.z - r * 1.2))
            card.rotation_euler = (0, 0, math.radians(-12 * s))
            mat, nt, bsdf, out = new_material(card.name + "_mat")
            setin(bsdf, "Base Color", col("#F2F2F2"))
            setin(bsdf, "Roughness", 0.9)
            assign(card, mat)
            try:
                card.visible_camera = False
            except Exception:
                pass
    return None


@recipe("light/rim-gold", "A dark scene cut out by two edge lights from behind, one gold and one cool white, with a whisper of fill.",
        {"target": [None, "id to light"], "power": [1.0, "brightness multiplier"], "gold": [GOLD_HI, "warm rim colour"],
         "cool": ["#CFE0FF", "cool rim colour"], "fill": [0.05, "front fill relative to the rims"]})
def rim_gold(ctx, oid, target, power, gold, cool, fill):
    c, r = ctx.center_radius(target)
    d = max(r * 3.0, 1.0)
    P = power * 260 * d * d
    area(ctx, oid + "_gold", polar(c, d, 138, 28), c, r * 0.9, P, gold, size_y=r * 3.0)
    area(ctx, oid + "_cool", polar(c, d, -142, 34), c, r * 0.9, P * 0.7, cool, size_y=r * 3.0)
    area(ctx, oid + "_fill", polar(c, d * 1.2, 10, 20), c, r * 4.0, P * fill, "#FFFFFF")
    return None


@recipe("light/window-strips", "Tall thin strip lights that draw long clean reflections down glossy and metal surfaces.",
        {"target": [None, "id to light"], "power": [1.0, "brightness multiplier"], "count": [3, "how many strips"],
         "color": ["#FFFFFF", "strip colour"], "side": ["both", "left, right or both"], "visible": [False, "strips show up in the camera"]})
def window_strips(ctx, oid, target, power, count, color, side, visible):
    c, r = ctx.center_radius(target)
    d = max(r * 2.8, 1.0)
    P = power * 120 * d * d / max(1, count)
    sides = [-1, 1] if side == "both" else ([-1] if side == "left" else [1])
    for s in sides:
        for i in range(count):
            az = s * (38 + i * 22)
            ob = area(ctx, f"{oid}_{'L' if s < 0 else 'R'}{i}", polar(c, d, az, 12), c, r * 0.28, P, color, size_y=r * 4.2)
            try:
                ob.visible_camera = bool(visible)
            except Exception:
                pass
    area(ctx, oid + "_top", c + Vector((0, 0, d * 1.2)), c, r * 2.0, P * 0.6, color)
    return None


@recipe("light/sun-sky", "A real sky with a sun you place by height and compass angle. Low sun = golden hour.",
        {"elevation": [7.0, "sun height in degrees; 4 to 8 = golden hour, 40+ = midday"], "azimuth": [205.0, "compass angle of the sun in degrees"],
         "strength": [0.35, "sky brightness"], "sun_power": [3.0, "extra sun lamp strength for crisp shadows; 0 = sky only"]},
        wraps="Cycles sky texture")
def sun_sky(ctx, oid, elevation, azimuth, strength, sun_power):
    w, nt, out = world_nodes()
    for n in list(nt.nodes):
        if n != out:
            nt.nodes.remove(n)
    sky = nt.nodes.new("ShaderNodeTexSky")
    try_enum(sky, "sky_type", ["MULTIPLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"])
    el, az = math.radians(elevation), math.radians(azimuth)
    try:
        sky.sun_elevation = el
        sky.sun_rotation = (math.pi / 2 - az) % (2 * math.pi)
    except Exception:
        pass
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs[1].default_value = strength
    nt.links.new(sky.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs["Surface"])
    if sun_power > 0:
        L = bpy.data.lights.new(oid + "_sun", "SUN")
        L.energy = sun_power
        L.angle = math.radians(1.2)
        warm = max(0.0, min(1.0, (25 - elevation) / 25))
        L.color = (1.0, 1.0 - 0.32 * warm, 1.0 - 0.62 * warm)
        ob = link(bpy.data.objects.new(oid + "_sun", L))
        # the sky node's rotation is measured from +Y towards +X seen from above
        rot = (math.pi / 2 - az) % (2 * math.pi)
        d = Vector((math.sin(rot) * math.cos(el), math.cos(rot) * math.cos(el), math.sin(el)))
        ob.location = d * 30
        look_at(ob, (0, 0, 0))
        ctx.objects[oid + "_sun"] = ob
    ctx.facts["lights"] += 1
    return None


@recipe("light/hdri", "Light the scene with a 360° photo (HDRI). Reflections become a real place.",
        {"file": ["", "path to a .hdr or .exr file (CC0 ones: Poly Haven)"], "strength": [1.0, "brightness"], "rotate": [0.0, "turn the photo, degrees"],
         "visible": [False, "show the photo as the background; false keeps the background colour"], "background": [INK, "background colour when the photo is hidden"]},
        wraps="Cycles environment texture · Poly Haven HDRIs (CC0)")
def hdri(ctx, oid, file, strength, rotate, visible, background):
    p = ctx.path(file)
    if not file or not os.path.exists(p):
        raise ShotError(f'light/hdri needs "file": a .hdr or .exr on this computer. "{file}" was not found. Run "assets hdri" to list the ones in your library.')
    w, nt, out = world_nodes()
    for n in list(nt.nodes):
        if n != out:
            nt.nodes.remove(n)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(rotate))
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(p, check_existing=True)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs[1].default_value = strength
    nt.links.new(tc.outputs["Generated"], mp.inputs[0])
    nt.links.new(mp.outputs[0], env.inputs[0])
    nt.links.new(env.outputs[0], bg.inputs[0])
    if visible:
        nt.links.new(bg.outputs[0], out.inputs["Surface"])
    else:
        lp = nt.nodes.new("ShaderNodeLightPath")
        bg2 = nt.nodes.new("ShaderNodeBackground")
        bg2.inputs[0].default_value = col(background)
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
        nt.links.new(bg.outputs[0], mix.inputs[1])
        nt.links.new(bg2.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
    ctx.facts["lights"] += 1
    ctx.facts.setdefault("assets", []).append({"file": os.path.basename(p), "use": "hdri"})
    return None


@recipe("light/gobo", "A spotlight shining through slats, so striped window-blind shadows fall across the subject and the wall.",
        {"target": [None, "id to light"], "power": [1.0, "brightness multiplier"], "color": ["#FFD9A8", "light colour"],
         "slats": [9, "number of slats"], "angle": [18.0, "tilt of the stripes in degrees"], "side": ["left", "left or right"]})
def gobo(ctx, oid, target, power, color, slats, angle, side):
    c, r = ctx.center_radius(target)
    s = -1 if side == "left" else 1
    d = max(r * 4.0, 1.5)
    pos = polar(c, d, 48 * s, 32)
    L = bpy.data.lights.new(oid, "SPOT")
    L.energy = power * 2400 * d * d / 4
    L.color = col(color)[:3]
    L.spot_size = math.radians(42)
    L.spot_blend = 0.25
    L.shadow_soft_size = r * 0.02
    ob = link(bpy.data.objects.new(oid, L))
    ob.location = pos
    look_at(ob, c)
    unlink_from(ctx, ob)
    # slats: thin boxes a little in front of the lamp, parented so they follow it
    gd = d * 0.22
    span = gd * math.tan(math.radians(24)) * 2
    verts, faces = [], []
    for i in range(slats):
        y = -span / 2 + span * (i + 0.5) / slats
        h = span / slats * 0.5
        b = len(verts)
        verts += [(-span, y - h / 2, -gd), (span, y - h / 2, -gd), (span, y + h / 2, -gd), (-span, y + h / 2, -gd)]
        faces.append((b, b + 1, b + 2, b + 3))
    g = new_mesh_object(oid + "_slats", verts, faces)
    g.parent = ob
    g.rotation_euler = (0, 0, math.radians(angle))
    try:
        g.visible_camera = False
    except Exception:
        pass
    area(ctx, oid + "_fill", polar(c, d, -40 * s, 15), c, r * 3, power * 12 * d * d, "#BFD0FF")
    ctx.facts["lights"] += 1
    ctx.objects[oid] = ob
    return None


@recipe("light/sweep", "A bright strip of light that glides across the subject once, so a gold or chrome surface flashes from one side to the other (the classic logo shine).",
        {"target": [None, "id to light"], "power": [1.0, "brightness multiplier"], "color": ["#FFE6BF", "light colour"],
         "start": ["20%", "when the sweep starts (seconds or %)"], "end": ["80%", "when it ends"], "width": [0.12, "strip width relative to the subject"],
         "height": [35.0, "how high above the subject it passes, in degrees"]})
def sweep(ctx, oid, target, power, color, start, end, width, height):
    c, r = ctx.center_radius(target)
    d = max(r * 2.4, 1.0)
    P = power * 400 * d * d
    ob = area(ctx, oid, polar(c, d, -70, height), c, r * width * 2, P, color, size_y=r * 4.0)
    f0, f1 = int(round(ctx.frame(start))), int(round(ctx.frame(end)))
    n = max(1, f1 - f0)
    # key along the circular arc so the lamp stays at constant distance d and never cuts across wide subjects
    set_interp("LINEAR")
    for f in range(f0, f1 + 1):
        u = ease((f - f0) / n, "inout")
        az = -70.0 + 140.0 * u
        ob.location = polar(c, d, az, height)
        ob.rotation_euler = (c - ob.location).to_track_quat("-Z", "Y").to_euler()
        ob.keyframe_insert("location", frame=f)
        ob.keyframe_insert("rotation_euler", frame=f)
    set_interp("BEZIER")
    try:
        ob.visible_camera = False
    except Exception:
        pass
    return None
