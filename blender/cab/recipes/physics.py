# SPDX-License-Identifier: MIT
# Physics. Rigid bodies are simulated once and written down as plain keyframes, so every render of the shot is the same
# and single frames can be re-rendered in any order.
import bpy
import math
import random
from mathutils import Vector, Euler
from ..core import recipe, ShotError, col, link, new_mesh_object, new_material, assign, setin, bevel, smooth, set_interp, GOLD, GOLD_HI, IVORY
from .objects import make_primitive
from .text import make_text, text_to_mesh


def _mat(name, hexcol, rough=0.35, metal=0.0):
    mat, nt, bsdf, out = new_material(name)
    setin(bsdf, "Base Color", col(hexcol))
    setin(bsdf, "Roughness", rough)
    setin(bsdf, "Metallic", metal)
    return mat


def _origin_to_center(ob):
    me = ob.data
    c = sum((v.co for v in me.vertices), Vector()) / max(1, len(me.vertices))
    for v in me.vertices:
        v.co -= c
    ob.location = ob.matrix_world @ c if ob.parent is None else ob.location + c
    me.update()


def _rb_world(ctx, substeps=20, iters=30):
    sc = bpy.context.scene
    if sc.rigidbody_world is None:
        bpy.ops.rigidbody.world_add()
    w = sc.rigidbody_world
    if w.collection is None:
        w.collection = bpy.data.collections.new("cab_rigid")
    try:
        w.substeps_per_frame = substeps
    except Exception:
        try:
            w.steps_per_second = substeps * ctx.fps
        except Exception:
            pass
    w.solver_iterations = iters
    w.point_cache.frame_start = ctx.f0
    w.point_cache.frame_end = ctx.f1 + 1
    return w


def _rb(w, ob, kind="ACTIVE", shape="CONVEX_HULL", mass=1.0, friction=0.6, bounce=0.1):
    if ob.name not in w.collection.objects:
        w.collection.objects.link(ob)
    rb = ob.rigid_body
    if rb is None:
        bpy.context.view_layer.objects.active = ob
        bpy.ops.rigidbody.object_add()
        rb = ob.rigid_body
    rb.type = kind
    rb.collision_shape = shape
    rb.mass = mass
    rb.friction = friction
    rb.restitution = bounce
    rb.use_margin = True
    rb.collision_margin = 0.001
    return rb


def _floor(ctx, w, oid, z=0.0):
    f = new_mesh_object(oid + "_floor", [(-50, -50, z), (50, -50, z), (50, 50, z), (-50, 50, z)], [(0, 1, 2, 3)])
    f.hide_render = True
    _rb(w, f, "PASSIVE", "BOX", friction=0.8)
    return f


def _bake_to_keys(ctx, w, movers, extra_static=()):
    """Step the simulation frame by frame, write each body's place as keyframes, then remove the simulation."""
    sc = bpy.context.scene
    rec = {o.name: [] for o in movers}
    for f in range(ctx.f0, ctx.f1 + 2):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for o in movers:
            m = o.evaluated_get(dg).matrix_world
            rec[o.name].append((f, m.to_translation().copy(), m.to_euler("XYZ")))
    coll = w.collection
    for o in list(coll.objects):
        coll.objects.unlink(o)
    try:
        bpy.ops.rigidbody.world_remove()
    except Exception:
        pass
    sc.frame_set(ctx.f0)
    set_interp("LINEAR")
    for o in movers:
        o.rotation_mode = "XYZ"
        prev = None
        for f, loc, eul in rec[o.name]:
            if prev is not None:
                eul.make_compatible(prev)
            prev = eul.copy()
            o.location = loc
            o.rotation_euler = eul
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
    set_interp("BEZIER")
    sc.frame_set(ctx.f0)
    last = [rec[o.name][-1][1] for o in movers]
    prev_ = [rec[o.name][-3][1] for o in movers] if len(rec[movers[0].name]) > 3 else last
    moving = sum(1 for a, b in zip(last, prev_) if (a - b).length > 0.002)
    return moving


@recipe("physics/rigid-drop", "Pieces fall from above, hit the floor and each other, and come to rest. Use shapes, or drop the letters of a word.",
        {"letters": ["", "a word to drop letter by letter; empty = drop shapes"], "count": [40, "number of shapes (when letters is empty)"],
         "shapes": [["rounded-cube", "sphere", "torus"], "which shapes to mix"], "size": [0.22, "piece size (or letter height) in metres"],
         "height": [2.2, "drop height in metres"], "spread": [0.7, "how wide the pieces start"], "onto": [None, "id (or list) of objects the pieces land on, besides the floor"],
         "seed": [7, "change it for another fall"], "colors": [[GOLD, "#0B0B0C", IVORY], "piece colours, used in turn"], "font": [None, "font file for letters"],
         "bounce": [0.15, "0 = dead, 0.8 = rubber"], "subject": [True, "the camera frames where the pieces end up"]},
        wraps="Blender rigid body simulation (Bullet), baked to keyframes")
def rigid_drop(ctx, oid, letters, count, shapes, size, height, spread, onto, seed, colors, font, bounce, subject):
    rnd = random.Random(seed)
    w = _rb_world(ctx)
    _floor(ctx, w, oid)
    for o in ([onto] if isinstance(onto, str) else (onto or [])):
        _rb(w, ctx.get(o), "PASSIVE", "MESH", friction=0.7)
    holder = link(bpy.data.objects.new(oid, None))
    mats = [_mat(f"{oid}_m{i}", c, 0.3, 1.0 if c.upper() in (GOLD.upper(), GOLD_HI.upper()) else 0.0) for i, c in enumerate(colors)]
    movers = []
    if letters:
        chars = [c for c in letters if not c.isspace()]
        if not chars:
            raise ShotError('physics/rigid-drop got blank "letters". Give visible characters or leave "letters" empty.')
        for k, ch in enumerate(chars):
            t = make_text(ctx, f"{oid}_{k}", ch, size, size * 0.32, size * 0.012, 1.0, font)
            m = text_to_mesh(t)
            _origin_to_center(m)
            x = (k - (len(chars) - 1) / 2) * size * 0.34
            m.location = (x + rnd.uniform(-0.03, 0.03), rnd.uniform(-spread, spread) * 0.15, height + k * size * 0.75 + rnd.uniform(0, 0.1))
            m.rotation_euler = (math.radians(90) + rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), rnd.uniform(-0.6, 0.6))
            assign(m, mats[k % len(mats)])
            movers.append(m)
    else:
        count = int(count)
        if count < 1 or not shapes:
            raise ShotError('physics/rigid-drop needs "count" >= 1 and a non-empty "shapes" list.')
        for k in range(count):
            shape = shapes[k % len(shapes)]
            m = make_primitive(f"{oid}_{k}", shape, size * rnd.uniform(0.7, 1.25))
            if shape == "rounded-cube":
                bevel(m, size * 0.07, 4)
            if shape not in ("ico",):
                smooth(m, 40)
            a, r = rnd.uniform(0, 2 * math.pi), spread * math.sqrt(rnd.random())
            m.location = (r * math.cos(a), r * math.sin(a), height + k * size * 0.42)
            m.rotation_euler = (rnd.uniform(0, 6.28), rnd.uniform(0, 6.28), rnd.uniform(0, 6.28))
            assign(m, mats[k % len(mats)])
            movers.append(m)
    bpy.context.view_layer.update()
    for m in movers:
        _rb(w, m, "ACTIVE", "CONVEX_HULL", mass=1.0, friction=0.55, bounce=bounce)
    moving = _bake_to_keys(ctx, w, movers)
    for m in movers:
        m.parent = holder
        m.matrix_parent_inverse.identity()
    ctx.facts["physics"] = {"pieces": len(movers), "still_moving_at_end": moving}
    if moving:
        ctx.notes.append(f"{moving} of {len(movers)} pieces are still moving on the last frame. Make the shot longer or lower \"height\" if they should rest.")
    # the camera should frame where things land, not the sky they fall from
    sc = bpy.context.scene
    sc.frame_set(ctx.f1)
    bpy.context.view_layer.update()
    sc.frame_set(ctx.f0)
    ctx.bounds_frame = ctx.f1
    ctx.add(oid, holder, subject=subject)
    return holder


@recipe("physics/dominoes", "A line of dominoes along a curve; the first one tips and the wave runs to the end.",
        {"count": [34, "number of dominoes"], "size": [[0.24, 0.05, 0.5], "width, thickness, height of one domino in metres"], "gap": [0.26, "distance between dominoes in metres"],
         "curve": [1.0, "0 = straight line, 1 = an S-bend, 2 = tighter"], "colors": [["#0B0B0C", GOLD], "domino colours, used in turn"], "start": [0.3, "seconds before the first one tips"],
         "subject": [True, "the camera frames it"]},
        wraps="Blender rigid body simulation (Bullet), baked to keyframes")
def dominoes(ctx, oid, count, size, gap, curve, colors, start, subject):
    count = int(count)
    if count < 2:
        raise ShotError('physics/dominoes needs "count" of at least 2.')
    w = _rb_world(ctx, substeps=30, iters=40)
    _floor(ctx, w, oid)
    wd, th, ht = size
    holder = link(bpy.data.objects.new(oid, None))
    mats = [_mat(f"{oid}_m{i}", c, 0.25, 1.0 if c.upper() == GOLD.upper() else 0.0) for i, c in enumerate(colors)]
    L = gap * (count - 1)
    pts, x, y, ang = [], -L / 2, 0.0, 0.0
    for k in range(count):
        u = k / max(1, count - 1)
        ang = math.sin(u * 2 * math.pi) * 0.9 * curve
        pts.append((x, y, ang))
        x += gap * math.cos(ang)
        y += gap * math.sin(ang)
    cx = sum(p[0] for p in pts) / count
    cy = sum(p[1] for p in pts) / count
    movers = []
    for k, (px, py, a) in enumerate(pts):
        v = [(-th / 2, -wd / 2, -ht / 2), (th / 2, -wd / 2, -ht / 2), (th / 2, wd / 2, -ht / 2), (-th / 2, wd / 2, -ht / 2),
             (-th / 2, -wd / 2, ht / 2), (th / 2, -wd / 2, ht / 2), (th / 2, wd / 2, ht / 2), (-th / 2, wd / 2, ht / 2)]
        d = new_mesh_object(f"{oid}_{k}", v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        bevel(d, th * 0.12, 2)
        d.location = (px - cx, py - cy, ht / 2 + 0.001)
        d.rotation_euler = (0, 0, a)
        assign(d, mats[k % len(mats)])
        movers.append(d)
    bpy.context.view_layer.update()
    for d in movers:
        _rb(w, d, "ACTIVE", "BOX", mass=1.0, friction=0.5, bounce=0.0)
    # the push: the first domino starts upright as an animated body, leans past its tipping point, then is let go
    first = movers[0]
    lean = math.atan(th / ht) * 2.2
    rb = first.rigid_body
    f_start = int(ctx.f0 + start * ctx.fps)
    rb.kinematic = True
    rb.keyframe_insert("kinematic", frame=ctx.f0)
    first.rotation_euler = (0, 0, pts[0][2])
    first.keyframe_insert("rotation_euler", frame=ctx.f0)
    first.keyframe_insert("location", frame=ctx.f0)
    first.keyframe_insert("rotation_euler", frame=f_start)
    first.keyframe_insert("location", frame=f_start)
    e = Euler((0, lean, pts[0][2]), "XYZ")
    first.rotation_euler = e
    first.location = (pts[0][0] - cx + math.sin(lean) * ht / 2 * math.cos(pts[0][2]), pts[0][1] - cy + math.sin(lean) * ht / 2 * math.sin(pts[0][2]),
                      ht / 2 * math.cos(lean) + th / 2 * math.sin(lean) + 0.001)
    f_go = f_start + max(3, int(0.25 * ctx.fps))
    first.keyframe_insert("rotation_euler", frame=f_go)
    first.keyframe_insert("location", frame=f_go)
    rb.keyframe_insert("kinematic", frame=f_go)
    rb.kinematic = False
    rb.keyframe_insert("kinematic", frame=f_go + 1)
    moving = _bake_to_keys(ctx, w, movers)
    for d in movers:
        d.parent = holder
        d.matrix_parent_inverse.identity()
    fallen = 0
    sc = bpy.context.scene
    sc.frame_set(ctx.f1)
    bpy.context.view_layer.update()
    for d in movers:
        up = d.matrix_world.to_3x3() @ Vector((0, 0, 1))
        if up.z < 0.8:
            fallen += 1
    sc.frame_set(ctx.f0)
    ctx.facts["physics"] = {"pieces": count, "fallen_at_end": fallen, "still_moving_at_end": moving}
    if fallen < count:
        ctx.notes.append(f"{fallen} of {count} dominoes are down on the last frame. Make the shot longer (about {count * 0.085 + start + 0.8:.1f} s for this many) or use fewer dominoes.")
    ctx.bounds_frame = ctx.f1
    return ctx.add(oid, holder, subject=subject)


@recipe("physics/cloth-drape", "A sheet of cloth falls over the subject and settles on it, showing the shape underneath. The classic product unveil, in reverse.",
        {"over": [None, "id (or list) of what the cloth lands on"], "size": [2.4, "cloth side length in metres"], "height": [0.35, "how far above the subject it starts, in metres"],
         "color": [GOLD, "cloth colour"], "sheen": [0.8, "velvet-like sheen, 0 to 1"], "resolution": [70, "cloth grid; higher = finer folds, slower"],
         "stiffness": [1.0, "1 = cotton, 0.3 = silk, 3 = canvas"], "subject": [True, "the camera frames it"]},
        wraps="Blender cloth simulation, baked")
def cloth_drape(ctx, oid, over, size, height, color, sheen, resolution, stiffness, subject):
    ids = [over] if isinstance(over, str) else list(over or [])
    if not ids:
        raise ShotError('physics/cloth-drape needs "over": the id of the object the cloth falls on.')
    lo, hi = ctx.bounds(ids)
    for i in ids:
        o = ctx.get(i)
        for t in [o] + list(o.children_recursive):
            if t.type in {"MESH", "CURVE", "FONT"}:
                cm = t.modifiers.new("cab_collision", "COLLISION")
                t.collision.thickness_outer = 0.006
                t.collision.cloth_friction = 12.0
    floor = new_mesh_object(oid + "_floor", [(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [(0, 1, 2, 3)])
    floor.hide_render = True
    floor.modifiers.new("cab_collision", "COLLISION")
    floor.collision.thickness_outer = 0.004
    floor.collision.cloth_friction = 20.0
    n = int(resolution)
    s = size / 2
    verts = [(-s + size * i / n, -s + size * j / n, 0.0) for j in range(n + 1) for i in range(n + 1)]
    faces = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]
    cl = new_mesh_object(oid, verts, faces)
    cl.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, hi.z + height)
    cl.rotation_euler = (0, 0, math.radians(17))
    md = cl.modifiers.new("cab_cloth", "CLOTH")
    st = md.settings
    st.quality = 8
    st.mass = 0.25
    st.tension_stiffness = 12 * stiffness
    st.compression_stiffness = 12 * stiffness
    st.shear_stiffness = 4 * stiffness
    st.bending_stiffness = 0.35 * stiffness
    st.tension_damping = 4
    st.air_damping = 1.2
    md.collision_settings.use_collision = True
    md.collision_settings.distance_min = 0.006
    md.collision_settings.collision_quality = 4
    md.collision_settings.use_self_collision = False
    md.point_cache.frame_start = ctx.f0
    md.point_cache.frame_end = ctx.f1 + 1
    sub = cl.modifiers.new("cab_subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    so = cl.modifiers.new("cab_thick", "SOLIDIFY")
    so.thickness = 0.004
    smooth(cl, 180)
    mat, nt, bsdf, out = new_material(oid + "_mat")
    setin(bsdf, "Base Color", col(color))
    setin(bsdf, "Roughness", 0.5)
    setin(bsdf, "Sheen Weight", sheen * 0.4)
    setin(bsdf, "Sheen Roughness", 0.35)
    assign(cl, mat)
    sc = bpy.context.scene
    baked = False
    try:
        with bpy.context.temp_override(scene=sc, active_object=cl, object=cl, point_cache=md.point_cache):
            bpy.ops.ptcache.bake(bake=True)
        baked = True
    except Exception:
        for f in range(ctx.f0, ctx.f1 + 2):
            sc.frame_set(f)
    sc.frame_set(ctx.f0)
    ctx.facts["physics"] = {"cloth_points": (n + 1) * (n + 1), "baked": baked}
    if not baked:
        ctx.notes.append("The cloth could not be baked, so frames must be rendered in order from the first frame.")
    return ctx.add(oid, cl, subject=subject)
