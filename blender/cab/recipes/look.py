# SPDX-License-Identifier: MIT
# The look of the final picture: colour transform, lens blur, motion blur, air.
import bpy
import math
from ..core import recipe, ShotError, col, set_color, new_mesh_object, new_material, assign, node_of


@recipe("look/color", "How scene light becomes screen colour. AgX is the safe default; Filmic with high contrast keeps skies from washing out; Standard is flat and exact.",
        {"view": ["AgX", "AgX, Filmic or Standard"], "look": ["Medium High Contrast", "contrast preset: None, Medium Contrast, Medium High Contrast, High Contrast, Very High Contrast, Punchy"],
         "exposure": [0.0, "brighter or darker in stops; +1 = twice as bright"], "gamma": [1.0, "midtone lift; leave at 1 unless you know why"]},
        wraps="Blender colour management (OpenColorIO)")
def color(ctx, oid, view, look, exposure, gamma):
    if ctx.live:
        ctx.notes.append("look/color was skipped: an open scene keeps its own colour settings.")
        return None
    v, l = set_color(view, look, exposure, gamma)
    ctx.facts["color"] = {"view": v, "look": l, "exposure": exposure}
    if v != view:
        ctx.notes.append(f'This Blender has no "{view}" view transform, so "{v}" was used.')
    return None


@recipe("look/depth-of-field", "Real lens blur: one thing sharp, the rest soft. Works on the camera the shot already has.",
        {"focus": [None, "id of the object to keep sharp; default = what the camera looks at"], "fstop": [1.8, "lower = more blur; 1.4 very soft, 8 almost all sharp"],
         "blades": [0, "aperture blades for the shape of blurred lights; 0 = round"]})
def depth_of_field(ctx, oid, focus, fstop, blades):
    cam = bpy.context.scene.camera
    if cam is None:
        raise ShotError("look/depth-of-field must come after a camera step.")
    d = cam.data.dof
    d.use_dof = True
    d.aperture_fstop = fstop
    d.aperture_blades = int(blades)
    if focus:
        d.focus_object = ctx.get(focus)
    elif d.focus_object is None:
        aim = next((c.target for c in cam.constraints if c.type == "TRACK_TO"), None)
        if aim is not None:
            d.focus_object = aim
    ctx.facts["fstop"] = fstop
    return None


@recipe("look/motion-blur", "Fast things smear the way a real shutter records them.",
        {"shutter": [0.5, "0.5 = the film standard (180°); higher = more smear"]})
def motion_blur(ctx, oid, shutter):
    sc = bpy.context.scene
    sc.render.use_motion_blur = True
    try:
        sc.render.motion_blur_shutter = shutter
    except Exception:
        pass
    ctx.facts["motion_blur"] = shutter
    return None


@recipe("look/haze", "Thin air that light can be seen in: beams from a spotlight, depth in a big room.",
        {"density": [0.06, "0.02 faint, 0.15 thick"], "color": ["#FFFFFF", "haze colour"], "size": [14.0, "side of the box of air in metres"],
         "forward": [0.55, "how strongly light scatters forward, 0 to 0.9; higher = brighter beams towards the camera"]},
        wraps="Cycles volume scattering")
def haze(ctx, oid, density, color, size, forward):
    s = size / 2
    ob = new_mesh_object(oid, [(-s, -s, -0.01), (s, -s, -0.01), (s, s, -0.01), (-s, s, -0.01), (-s, -s, size), (s, -s, size), (s, s, size), (-s, s, size)],
                         [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    mat, nt, bsdf, out = new_material(oid + "_mat")
    nt.nodes.remove(bsdf)
    vs = nt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Color"].default_value = col(color)
    vs.inputs["Density"].default_value = density
    vs.inputs["Anisotropy"].default_value = forward
    nt.links.new(vs.outputs[0], out.inputs["Volume"])
    assign(ob, mat)
    try:
        bpy.context.scene.cycles.volume_bounces = 1
        bpy.context.scene.cycles.volume_step_rate = 1.0
    except Exception:
        pass
    ctx.facts["volume"] = True
    ctx.objects[oid] = ob
    return None
