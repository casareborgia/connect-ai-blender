# SPDX-License-Identifier: MIT
# Bring in a model file you already have (glb, gltf, obj, fbx, stl, ply, usd, blend) and make it fit the scene.
import bpy
import math
import os
from mathutils import Vector
from ..core import recipe, ShotError, link


def import_file(path):
    ext = os.path.splitext(path)[1].lower()
    before = set(bpy.data.objects)
    try:
        if ext in (".glb", ".gltf"):
            bpy.ops.import_scene.gltf(filepath=path)
        elif ext == ".obj":
            bpy.ops.wm.obj_import(filepath=path)
        elif ext == ".fbx":
            bpy.ops.import_scene.fbx(filepath=path)
        elif ext == ".stl":
            bpy.ops.wm.stl_import(filepath=path)
        elif ext == ".ply":
            bpy.ops.wm.ply_import(filepath=path)
        elif ext in (".usd", ".usda", ".usdc", ".usdz"):
            bpy.ops.wm.usd_import(filepath=path)
        elif ext == ".blend":
            with bpy.data.libraries.load(path, link=False) as (src, dst):
                dst.objects = list(src.objects)
            for o in dst.objects:
                if o is not None and o.type not in {"CAMERA", "LIGHT"}:
                    link(o)
        else:
            raise ShotError(f'asset/model cannot read "{ext}" files. It reads glb, gltf, obj, fbx, stl, ply, usd and blend.')
    except ShotError:
        raise
    except Exception as e:
        raise ShotError(f"Blender could not import {os.path.basename(path)}: {e}")
    new = [o for o in bpy.data.objects if o not in before]
    # cameras and lights that came inside the file would fight with the shot's own
    for o in list(new):
        if o.type in {"CAMERA", "LIGHT"}:
            new.remove(o)
            bpy.data.objects.remove(o)
    return new


@recipe("asset/model", "Load a 3D model file from your computer, scale it to a real height and stand it on the floor.",
        {"file": ["", "path to the model (glb, gltf, obj, fbx, stl, ply, usd, blend)"], "height": [1.0, "how tall it should be in metres (its largest side if `fit` is size)"],
         "fit": ["height", "height = scale by height, size = scale by the largest side"], "at": [[0, 0, 0], "where it stands"], "rotate": [0.0, "turn around the vertical axis, degrees"],
         "license": ["", "the model's licence, written into the shot's credits file (for example CC0)"], "subject": [True, "the camera frames it"]},
        wraps="Blender importers (glTF, OBJ, FBX, STL, PLY, USD) · CC0 model libraries such as Poly Haven")
def model(ctx, oid, file, height, fit, at, rotate, license, subject):
    p = ctx.path(file)
    if not file or not os.path.exists(p):
        raise ShotError(f'asset/model needs "file": a model on this computer. "{file}" was not found. Run "assets model <word>" to search your library.')
    new = import_file(p)
    meshes = [o for o in new if o.type == "MESH"]
    if not meshes:
        raise ShotError(f"{os.path.basename(p)} has no mesh in it, so there is nothing to show.")
    holder = link(bpy.data.objects.new(oid, None))
    for o in new:
        if o.parent is None:
            o.parent = holder
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector((min(q.x for q in pts), min(q.y for q in pts), min(q.z for q in pts)))
    hi = Vector((max(q.x for q in pts), max(q.y for q in pts), max(q.z for q in pts)))
    size = hi - lo
    ref = size.z if fit == "height" else max(size)
    if ref <= 1e-9:
        raise ShotError(f"{os.path.basename(p)} has zero size.")
    s = height / ref
    holder.scale = (s, s, s)
    c = (lo + hi) / 2
    holder.rotation_euler = (0, 0, math.radians(rotate))
    bpy.context.view_layer.update()
    # after scale and turn: centre it over `at` and put its lowest point on the floor
    pts = [o.matrix_world @ Vector(cn) for o in meshes for cn in o.bound_box]
    lo = Vector((min(q.x for q in pts), min(q.y for q in pts), min(q.z for q in pts)))
    hi = Vector((max(q.x for q in pts), max(q.y for q in pts), max(q.z for q in pts)))
    holder.location = (at[0] - (lo.x + hi.x) / 2, at[1] - (lo.y + hi.y) / 2, at[2] - lo.z)
    polys = sum(len(o.data.polygons) for o in meshes)
    ctx.facts.setdefault("assets", []).append({"file": os.path.basename(p), "use": "model", "license": license or "not stated", "faces": polys})
    if not license:
        ctx.notes.append(f'{os.path.basename(p)} has no "license" written in the shot. Write it (for example "CC0") so the credits file is complete.')
    return ctx.add(oid, holder, subject=subject)
