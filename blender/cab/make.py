# SPDX-License-Identifier: MIT
# Small building blocks for scene/script files: boxes, cylinders, materials, lights, 3D text.
# Everything is made from numbers; nothing is downloaded. Colours are '#RRGGBB' (sRGB).
import math
import os
import random

import bpy
import bmesh
from mathutils import Vector

from .core import col, new_material, setin, link

KIT_ASSETS = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "assets"))
BRAND_FONT = os.path.join(KIT_ASSETS, "fonts", "LibreBodoni.ttf")
GOLD = "#D6892A"
GOLD_LIGHT = "#F2B45A"
IVORY = "#EBE2D2"
INK = "#0A0908"

_MATS = {}


def mat(name, color="#808080", rough=0.5, metal=0.0, emit=None, power=0.0, coat=0.0, alpha=1.0, transmission=0.0, ior=1.45, spec=0.5):
    """A Principled material, cached by name."""
    m = _MATS.get(name)
    if m is not None:
        try:
            if bpy.data.materials.get(m.name) is m:
                return m
        except ReferenceError:      # the scene was reset in this Blender: make it again
            pass
    m, nt, b, _ = new_material(name)
    setin(b, "Base Color", col(color))
    setin(b, "Roughness", rough)
    setin(b, "Metallic", metal)
    setin(b, "Coat Weight", coat)
    setin(b, "Specular IOR Level", spec)
    if transmission:
        setin(b, "Transmission Weight", transmission)
        setin(b, "IOR", ior)
    if alpha < 1.0:
        setin(b, "Alpha", alpha)
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    if emit:
        setin(b, "Emission Color", col(emit))
        setin(b, "Emission Strength", power)
    _MATS[name] = m
    return m


def rough_noise(m, lo=0.05, hi=0.45, scale=6.0):
    """Wet look: roughness that varies across the surface (puddles of shine)."""
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 6.0
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.42
    ramp.inputs["From Max"].default_value = 0.62
    ramp.inputs["To Min"].default_value = lo
    ramp.inputs["To Max"].default_value = hi
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Value"])
    nt.links.new(ramp.outputs["Result"], b.inputs["Roughness"])
    return m


def _obj(name, bm, material=None, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = link(bpy.data.objects.new(name, me))
    if material is not None:
        ob.data.materials.append(material)
    return ob


def box(name, size, at, material=None, rot_z=0.0, bevel=0.0):
    """size = (x, y, z) in metres, at = centre."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    ob = _obj(name, bm, material)
    ob.location = Vector(at)
    ob.rotation_euler.z = rot_z
    if bevel:
        md = ob.modifiers.new("bevel", "BEVEL")
        md.width = bevel
        md.segments = 2
        md.limit_method = "ANGLE"
    return ob


def cyl(name, radius, depth, at, material=None, segments=32, axis="Z", radius2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=radius if radius2 is None else radius2, depth=depth)
    ob = _obj(name, bm, material, smooth=True)
    ob.location = Vector(at)
    if axis == "X":
        ob.rotation_euler.y = math.pi / 2
    elif axis == "Y":
        ob.rotation_euler.x = math.pi / 2
    return ob


def sphere(name, radius, at, material=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=radius)
    ob = _obj(name, bm, material, smooth=True)
    ob.location = Vector(at)
    return ob


def disc(name, rx, ry, at, material=None, segments=48):
    """A flat ellipse lying on the ground (a puddle)."""
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=segments, radius=1.0)
    bmesh.ops.scale(bm, vec=(rx, ry, 1), verts=bm.verts)
    ob = _obj(name, bm, material)
    ob.location = Vector(at)
    return ob


def text(name, body, size, at, material=None, depth=0.02, bevel=0.002, align="CENTER", font=None, facing="-Y", tracking=1.0):
    """3D letters standing up, facing the -Y side by default (towards the default camera)."""
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = depth
    cu.bevel_depth = bevel
    cu.bevel_resolution = 2
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.space_character = tracking
    f = font
    if not f:
        from .recipes.text import needs_cjk, find_cjk_font
        cjk = needs_cjk(body)
        f = (find_cjk_font(cjk, serif=True) if cjk else None) or BRAND_FONT
    if f and os.path.isfile(f):
        cu.font = bpy.data.fonts.load(f, check_existing=True)
    ob = link(bpy.data.objects.new(name, cu))
    ob.rotation_euler = (math.pi / 2, 0, {"-Y": 0.0, "+X": math.pi / 2, "-X": -math.pi / 2, "+Y": math.pi}[facing])
    ob.location = Vector(at)
    if material is not None:
        cu.materials.append(material)
    return ob


def area(name, at, aim, power, color="#FFFFFF", size=1.0, size_y=None, glossy=True):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = power
    ld.color = col(color)[:3]
    ld.shape = "RECTANGLE"
    ld.size = size
    ld.size_y = size if size_y is None else size_y
    ob = link(bpy.data.objects.new(name, ld))
    ob.location = Vector(at)
    ob.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    if not glossy:
        ob.visible_glossy = False
    return ob


def point(name, at, power, color="#FFFFFF", radius=0.1, glossy=True):
    ld = bpy.data.lights.new(name, "POINT")
    ld.energy = power
    ld.color = col(color)[:3]
    ld.shadow_soft_size = radius
    ob = link(bpy.data.objects.new(name, ld))
    ob.location = Vector(at)
    if not glossy:
        ob.visible_glossy = False
    return ob


def spot(name, at, aim, power, color="#FFFFFF", angle=60.0, blend=0.5, radius=0.05):
    ld = bpy.data.lights.new(name, "SPOT")
    ld.energy = power
    ld.color = col(color)[:3]
    ld.spot_size = math.radians(angle)
    ld.spot_blend = blend
    ld.shadow_soft_size = radius
    ob = link(bpy.data.objects.new(name, ld))
    ob.location = Vector(at)
    ob.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    return ob


def sun(name, rot_deg, power, color="#FFFFFF", angle=2.0):
    ld = bpy.data.lights.new(name, "SUN")
    ld.energy = power
    ld.color = col(color)[:3]
    ld.angle = math.radians(angle)
    ob = link(bpy.data.objects.new(name, ld))
    ob.rotation_euler = tuple(math.radians(v) for v in rot_deg)
    return ob


def world(color="#050608", strength=1.0, light_color=None, light_strength=None):
    """World colour; with light_color, the camera sees `color` but the scene is lit by `light_color`."""
    w = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = col(color)
    bg.inputs["Strength"].default_value = strength
    if light_color is None:
        nt.links.new(bg.outputs[0], out.inputs["Surface"])
        return w
    lp = nt.nodes.new("ShaderNodeLightPath")
    bl = nt.nodes.new("ShaderNodeBackground")
    bl.inputs["Color"].default_value = col(light_color)
    bl.inputs["Strength"].default_value = strength if light_strength is None else light_strength
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs["Fac"])
    nt.links.new(bl.outputs[0], mx.inputs[1])
    nt.links.new(bg.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return w


def join(name, obs):
    """Join many objects into one (fewer objects = faster scene)."""
    obs = [o for o in obs if o is not None]
    if not obs:
        return None
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    for o in obs:
        for md in list(o.modifiers):
            try:
                bpy.context.view_layer.objects.active = o
                bpy.ops.object.modifier_apply(modifier=md.name)
            except Exception:
                pass
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    obs[0].name = name
    return obs[0]


def rng(seed=1):
    return random.Random(seed)
