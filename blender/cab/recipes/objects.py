# SPDX-License-Identifier: MIT
# Subjects made from numbers (no downloaded models): primitives, a lookdev ball, a product bottle.
import bpy
import bmesh
import math
from mathutils import Vector, Matrix
from ..core import recipe, ShotError, col, new_mesh_object, smooth, bevel, subsurf, new_material, assign, setin, link


def _from_bmesh(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    return link(ob)


def _torus_knot(p=2, q=3, R=0.5, r=0.2, tube=0.085, n=360, m=20):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        rr = R + r * math.cos(q * t)
        pts.append(Vector((rr * math.cos(p * t), rr * math.sin(p * t), r * math.sin(q * t))))
    verts, faces = [], []
    # parallel-transport frame so the tube does not twist
    T0 = (pts[1] - pts[0]).normalized()
    N = T0.orthogonal().normalized()
    for i in range(n):
        T = (pts[(i + 1) % n] - pts[i - 1]).normalized()
        N = (N - T * N.dot(T)).normalized()
        B = T.cross(N)
        for j in range(m):
            a = 2 * math.pi * j / m
            verts.append(pts[i] + (N * math.cos(a) + B * math.sin(a)) * tube)
    for i in range(n):
        for j in range(m):
            a, b = i * m + j, i * m + (j + 1) % m
            c, d = ((i + 1) % n) * m + (j + 1) % m, ((i + 1) % n) * m + j
            faces.append((a, b, c, d))
    return verts, faces


def make_primitive(name, shape, size):
    bm = bmesh.new()
    s = size
    if shape == "sphere":
        bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=s / 2)
    elif shape == "ico":
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=s / 2)
    elif shape in ("cube", "rounded-cube"):
        bmesh.ops.create_cube(bm, size=s)
    elif shape == "monolith":
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(s * 0.46, s * 0.12, s), verts=bm.verts)
    elif shape == "cylinder":
        bmesh.ops.create_cone(bm, cap_ends=True, segments=96, radius1=s * 0.32, radius2=s * 0.32, depth=s)
    elif shape == "cone":
        bmesh.ops.create_cone(bm, cap_ends=True, segments=96, radius1=s * 0.4, radius2=0.0, depth=s)
    elif shape == "torus":
        bm.free()
        v, f = _torus_knot(1, 0, s * 0.36, 0.0, s * 0.14, 96, 32)
        return new_mesh_object(name, v, f)
    elif shape == "knot":
        bm.free()
        v, f = _torus_knot(2, 3, s * 0.30, s * 0.12, s * 0.07)
        return new_mesh_object(name, v, f)
    elif shape == "monkey":
        bmesh.ops.create_monkey(bm)
        bmesh.ops.scale(bm, vec=(s / 2, s / 2, s / 2), verts=bm.verts)
    elif shape == "plane":
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=s / 2)
    else:
        bm.free()
        raise ShotError(f'Shape "{shape}" is not known. Shapes: sphere, ico, cube, rounded-cube, monolith, cylinder, cone, torus, knot, monkey, plane.')
    return _from_bmesh(name, bm)


def ground(ob, z=0.0):
    """Lift the object so its lowest point sits on z."""
    bpy.context.view_layer.update()
    lo = min((ob.matrix_world @ Vector(c)).z for c in ob.bound_box)
    ob.location.z += z - lo


@recipe("object/primitive", "A clean basic shape to light and shoot: sphere, cube, monolith, torus, knot and more.",
        {"shape": ["knot", "sphere, ico, cube, rounded-cube, monolith, cylinder, cone, torus, knot, monkey, plane"],
         "size": [1.0, "largest side in metres"], "at": [[0, 0, 0], "position; z = 0 puts it on the floor unless float is set"],
         "float": [0.0, "metres above the floor"], "rotate": [[0, 0, 0], "degrees"], "detail": [2, "smoothing levels for the monkey head; 0 = the raw low-poly head"],
         "subject": [True, "the camera frames it and the checks watch it"]})
def primitive(ctx, oid, shape, size, at, float, rotate, detail, subject):
    ob = make_primitive(oid, shape, size)
    if shape == "rounded-cube":
        bevel(ob, size * 0.08, 8)
    elif shape in ("cube", "monolith", "cylinder", "cone"):
        bevel(ob, size * 0.012, 3)
    if shape == "monkey" and detail > 0:
        subsurf(ob, int(detail))
    if shape not in ("ico", "plane") and not (shape == "monkey" and detail <= 0):
        smooth(ob, 40)
    ob.rotation_euler = [math.radians(a) for a in rotate]
    ob.location = (at[0], at[1], 0)
    ground(ob, at[2] + float)
    return ctx.add(oid, ob, subject=subject)


@recipe("object/shader-ball", "The classic material test object: a ball on a small base with a cut ring, so reflections and edges both show.",
        {"size": [1.0, "height in metres"], "at": [[0, 0, 0], "position on the floor"], "subject": [True, "the camera frames it"]})
def shader_ball(ctx, oid, size, at, subject):
    bm = bmesh.new()
    r = size * 0.36
    bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=r, matrix=Matrix.Translation((0, 0, size - r)))
    base = bmesh.ops.create_cone(bm, cap_ends=True, segments=96, radius1=r * 0.95, radius2=r * 0.7, depth=size * 0.2,
                                 matrix=Matrix.Translation((0, 0, size * 0.1)))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=96, radius1=r * 0.42, radius2=r * 0.5, depth=size * 0.12,
                          matrix=Matrix.Translation((0, 0, size * 0.25)))
    ob = _from_bmesh(oid, bm)
    # the cut ring: a thin torus subtracted around the equator
    v, f = _torus_knot(1, 0, r, 0.0, r * 0.055, 96, 16)
    cut = new_mesh_object(oid + "_cut", v, f)
    cut.location = (0, 0, size - r)
    m = ob.modifiers.new("cab_cut", "BOOLEAN")
    m.object = cut
    m.operation = "DIFFERENCE"
    try:
        m.solver = "EXACT"
    except Exception:
        pass
    cut.hide_render = True
    cut.hide_viewport = True
    cut.parent = ob
    bevel(ob, size * 0.004, 2)
    smooth(ob, 40)
    ob.location = at
    return ctx.add(oid, ob, subject=subject)


@recipe("object/product-bottle", "A product bottle turned on a lathe from a profile curve: glass or metal body, separate cap, label band.",
        {"height": [0.24, "metres"], "body": ["#0B0B0C", "body colour"], "cap": ["#D6892A", "cap colour (metal)"],
         "label": ["CONNECT AI LAB", "text on the label band; empty = no label"], "label_color": ["#EBE2D2", "label text colour"],
         "at": [[0, 0, 0], "position on the floor"], "subject": [True, "the camera frames it"]})
def product_bottle(ctx, oid, height, body, cap, label, label_color, at, subject):
    H = height
    R = H * 0.2

    def lathe(name, profile, seg=96):
        verts, faces = [], []
        for (r, z) in profile:
            for i in range(seg):
                a = 2 * math.pi * i / seg
                verts.append((r * math.cos(a), r * math.sin(a), z))
        for k in range(len(profile) - 1):
            for i in range(seg):
                a, b = k * seg + i, k * seg + (i + 1) % seg
                faces.append((a, b, b + seg, a + seg))
        faces.append(tuple(range(seg - 1, -1, -1)))
        faces.append(tuple(range((len(profile) - 1) * seg, len(profile) * seg)))
        o = new_mesh_object(name, verts, faces)
        smooth(o, 50)
        return o

    prof = [(R * 0.92, 0.0), (R, H * 0.02), (R, H * 0.56)]
    for i in range(1, 13):  # shoulder
        t = i / 12
        prof.append((R - (R - R * 0.34) * (t * t * (3 - 2 * t)), H * (0.56 + 0.18 * t)))
    prof += [(R * 0.34, H * 0.80)]
    body_ob = lathe(oid, prof)
    bevel(body_ob, H * 0.004, 3)
    mat, nt, bsdf, out = new_material(oid + "_body")
    setin(bsdf, "Base Color", col(body))
    setin(bsdf, "Roughness", 0.18)
    setin(bsdf, "Coat Weight", 1.0)
    setin(bsdf, "Coat Roughness", 0.04)
    assign(body_ob, mat)
    cap_ob = lathe(oid + "_cap", [(R * 0.4, H * 0.79), (R * 0.4, H * 0.985), (R * 0.36, H)])
    bevel(cap_ob, H * 0.006, 3)
    cm, nt2, b2, o2 = new_material(oid + "_cap")
    setin(b2, "Base Color", col(cap))
    setin(b2, "Metallic", 1.0)
    setin(b2, "Roughness", 0.22)
    assign(cap_ob, cm)
    cap_ob.parent = body_ob
    if label:
        from .text import make_text, text_to_mesh
        t = make_text(ctx, oid + "_label", label, H * 0.05, H * 0.004, 0.0, 1.2, None)
        t.rotation_euler = (math.radians(90), 0, 0)
        tob = text_to_mesh(t)
        me = tob.data
        mw = tob.matrix_world.copy()
        xs = [(mw @ v.co).x for v in me.vertices]
        cx = (min(xs) + max(xs)) / 2
        zs = [(mw @ v.co).z for v in me.vertices]
        cz = (min(zs) + max(zs)) / 2
        for v in me.vertices:
            w = mw @ v.co
            ang = (w.x - cx) / R
            rad = R * 1.002 - w.y  # the letters' own thickness goes outward
            v.co = (rad * math.sin(ang), -rad * math.cos(ang), H * 0.3 + (w.z - cz))
        tob.matrix_world.identity()
        me.update()
        tob.parent = body_ob
        lm, nt3, b3, o3 = new_material(oid + "_labelmat")
        setin(b3, "Base Color", col(label_color))
        setin(b3, "Roughness", 0.4)
        assign(tob, lm)
        ctx.objects[oid + "_label"] = tob
        ctx.brand.append(oid + "_label")
    body_ob.location = at
    return ctx.add(oid, body_ob, subject=subject)
