# SPDX-License-Identifier: MIT
# Camera match: 3D that sits inside your own video. The camera stands at the world origin looking along +Y with Z up,
# so "2 metres in front of the lens" is simply y = 2. The person in the video is never re-rendered: the render goes
# on a transparent layer and the person matte puts the real pixels back on top.
import bpy
import math
import os
import numpy as np
from mathutils import Vector, Matrix
from ..core import recipe, ShotError, col, link, world_nodes, try_enum
from .light import area


def _cam(ctx):
    cam = bpy.context.scene.camera
    if cam is None or not cam.get("cab_plate"):
        raise ShotError("This step needs the matched camera. Put {\"use\": \"plate/camera\"} before it.")
    return cam


def focal_px(cam, W, H):
    return cam.data.lens / cam.data.sensor_width * max(W, H)


def unproject(ctx, px, depth):
    """Pixel (u, v from the top-left of the video) + distance from the lens in metres -> a point in the scene."""
    cam = _cam(ctx)
    W, H = ctx.size
    f = focal_px(cam, W, H)
    local = Vector(((px[0] - W / 2) / f * depth, -(px[1] - H / 2) / f * depth, -depth))
    return cam.matrix_world @ local


@recipe("plate/camera", "A camera that matches the one that shot your video: same lens, same tilt, same focus. Everything rendered through it lines up with the footage.",
        {"lens": [50.0, "focal length of the real lens in mm (full-frame equivalent)"], "sensor": [36.0, "sensor width in mm; 36 = full frame"],
         "tilt": [0.0, "how many degrees the real camera looked down (negative = up)"], "roll": [0.0, "degrees the horizon is tilted"],
         "focus": [1.5, "distance from the lens to what is sharp in the video (usually you), in metres"],
         "fstop": [0.0, "the real aperture; 0 = no lens blur. With it, 3D things far behind you blur like the real room"],
         "height": [1.2, "how high the real camera stood above the floor in metres (for floor shadows)"]},
        wraps="Blender camera · pinhole camera model")
def plate_camera(ctx, oid, lens, sensor, tilt, roll, focus, fstop, height):
    cam = bpy.data.cameras.new(oid)
    cam.lens = lens
    cam.sensor_width = sensor
    cam.sensor_fit = "AUTO"
    cam.clip_start = 0.02
    cam.clip_end = 500
    ob = link(bpy.data.objects.new(oid, cam))
    ob.location = (0, 0, 0)
    ob.rotation_euler = (math.radians(90 - tilt), 0, 0)
    if roll:
        ob.rotation_euler.rotate_axis("Z", math.radians(roll))
    if fstop and fstop > 0:
        cam.dof.use_dof = True
        cam.dof.focus_distance = focus
        cam.dof.aperture_fstop = fstop
        ctx.facts["fstop"] = fstop
    ob["cab_plate"] = 1
    sc = bpy.context.scene
    sc.camera = ob
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = "RGBA"
    ctx.camera = ob
    ctx.objects[oid] = ob
    ctx.facts.update({"transparent": True, "lens": lens, "plate_camera": {"lens": lens, "sensor": sensor, "tilt": tilt, "focus": focus, "fstop": fstop, "height": height}})
    ctx.plate_floor_z = -height
    bpy.context.view_layer.update()
    return None


@recipe("plate/place", "Put an object where you point in the video: a pixel and a distance from the lens. Size it in real metres.",
        {"what": [None, "id of the object to place"], "px": [[960, 540], "pixel in the video (x from the left, y from the top) where its centre goes"],
         "depth": [2.0, "distance from the lens in metres. Your own distance is plate/camera focus; larger = behind you"],
         "height": [None, "make it this tall in metres; empty = keep its size"], "size": [None, "or: make its largest side this long in metres"], "rotate": [0.0, "turn around the vertical axis, degrees; 0 = facing the camera"],
         "anchor": ["center", "center = the pixel is its middle, bottom = the pixel is where it stands"],
         "spin": [0.0, "turns around the vertical axis over the shot; 0 = still"],
         "sway": [0.0, "or: swing gently left and right by this many degrees"]})
def place(ctx, oid, what, px, depth, height, size, rotate, anchor, spin, sway):
    if not what:
        raise ShotError('plate/place needs "what": the id of the object to place.')
    ob = ctx.get(what)
    bpy.context.view_layer.update()
    lo, hi = ctx.bounds(what)
    if height or size:
        s = (height / max(hi.z - lo.z, 1e-6)) if height else (size / max(max(hi - lo), 1e-6))
        ob.scale = (ob.scale[0] * s, ob.scale[1] * s, ob.scale[2] * s)
        bpy.context.view_layer.update()
        lo, hi = ctx.bounds(what)
    if rotate:
        ob.rotation_euler.rotate(Matrix.Rotation(math.radians(rotate), 3, "Z"))
        bpy.context.view_layer.update()
        lo, hi = ctx.bounds(what)
    p = unproject(ctx, px, depth)
    c = (lo + hi) / 2
    ref = c if anchor == "center" else Vector((c.x, c.y, lo.z))
    ob.location = Vector(ob.location) + (p - ref)
    bpy.context.view_layer.update()
    if spin or sway:
        from ..core import set_interp, empty
        lo, hi = ctx.bounds(what)
        piv = empty(what + "_spin", ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, (lo.z + hi.z) / 2))
        bpy.context.view_layer.update()
        mw = ob.matrix_world.copy()
        ob.parent = piv
        ob.matrix_world = mw
        set_interp("LINEAR")
        if spin:
            piv.keyframe_insert("rotation_euler", frame=ctx.f0)
            piv.rotation_euler = (0, 0, 2 * math.pi * spin)
            piv.keyframe_insert("rotation_euler", frame=ctx.f1 + 1)
        else:
            n = max(1, ctx.f1 - ctx.f0)
            for f in range(ctx.f0, ctx.f1 + 1):
                piv.rotation_euler = (0, 0, math.radians(sway) * math.sin(2 * math.pi * (f - ctx.f0) / n))
                piv.keyframe_insert("rotation_euler", frame=f)
        set_interp("BEZIER")
        bpy.context.scene.frame_set(ctx.f0)
    ctx.facts.setdefault("placed", []).append({"id": what, "px": list(px), "depth": depth, "height_m": round((ctx.bounds(what)[1] - ctx.bounds(what)[0]).z, 3)})
    if what not in ctx.subjects:
        ctx.subjects.append(what)
    return None


def _load_rgb(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)[:, :, :3]  # row 0 = bottom of the picture


def env_from_frame(ctx, frame_path, cam, out_w=384, ambient=0.3, boost=1.0):
    """One video frame -> a rough 360° picture of the room, so reflections and light colour come from the real place.
    Inside the frame the picture is exact (blurred a little); outside it the edge colours carry on and dim; behind the camera is a dim mirror."""
    rgb = _load_rgb(frame_path)
    h, w, _ = rgb.shape
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    # shrink by averaging blocks: cheap blur
    k = max(1, w // 240)
    hh, ww = h // k, w // k
    small = lin[:hh * k, :ww * k].reshape(hh, k, ww, k, 3).mean(axis=(1, 3))
    f = focal_px(cam, w, h) / k
    H, W = out_w // 2, out_w
    u = (np.arange(W) + 0.5) / W
    v = (np.arange(H) + 0.5) / H
    phi = (0.5 - u) * 2 * np.pi
    theta = (v - 0.5) * np.pi
    ph, th = np.meshgrid(phi, theta)
    d = np.stack([np.cos(th) * np.cos(ph), np.cos(th) * np.sin(ph), np.sin(th)], axis=-1)
    R = np.array(cam.matrix_world.to_3x3().inverted())
    dc = d @ R.T
    behind = dc[..., 2] > -1e-3
    z = np.where(behind, -np.maximum(np.abs(dc[..., 2]), 0.05), dc[..., 2])
    x = ww / 2 + f * (dc[..., 0] / -z)
    y = hh / 2 + f * (dc[..., 1] / -z)  # rows go up from the bottom
    over = np.maximum(np.maximum(-x, x - (ww - 1)), np.maximum(-y, y - (hh - 1)))
    over = np.maximum(over, 0) / max(ww, hh)
    xi = np.clip(x, 0, ww - 1).astype(np.int32)
    yi = np.clip(y, 0, hh - 1).astype(np.int32)
    env = small[yi, xi]
    fade = np.clip(1.0 - over * 0.9, ambient, 1.0)
    fade = np.where(behind, ambient, fade)
    env = env * fade[..., None] * boost
    img = bpy.data.images.new("cab_room_env", W, H, alpha=False, float_buffer=True)
    try:
        img.colorspace_settings.name = "Linear Rec.709"
    except Exception:
        try_enum(img.colorspace_settings, "name", ["Linear", "Non-Color"])
    rgba = np.concatenate([env, np.ones((H, W, 1))], axis=-1).astype(np.float32)
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    mean = lin.reshape(-1, 3).mean(axis=0)
    return img, [float(c) for c in mean]


@recipe("plate/room-light", "Light the 3D with your own room: one frame of the video becomes the surroundings, so reflections and colour belong to the place. Add the lamps you can see.",
        {"frame": [None, "path to one frame of the video (png or jpg); default = the first plate frame"], "strength": [1.0, "brightness of the room light"],
         "lamps": [[], "real lights seen in the video: [{\"px\": [x, y], \"depth\": metres, \"color\": \"#FFB36B\", \"power\": watts, \"size\": metres}]"],
         "ambient": [0.3, "how bright the unseen part of the room is, compared to the seen part"]},
        wraps="Cycles environment lighting from a video frame (numpy)")
def room_light(ctx, oid, frame, strength, lamps, ambient):
    cam = _cam(ctx)
    fp = ctx.path(frame) if frame else (ctx.spec.get("plate") or {}).get("first_frame")
    if not fp or not os.path.exists(fp):
        raise ShotError('plate/room-light needs a frame of your video. Give "frame": a png or jpg, or render through the "plate" command, which extracts the frames first.')
    img, mean = env_from_frame(ctx, fp, cam, ambient=ambient)
    w, nt, out = world_nodes()
    for n in list(nt.nodes):
        if n != out:
            nt.nodes.remove(n)
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = img
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs[1].default_value = strength
    nt.links.new(env.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs["Surface"])
    ctx.facts["lights"] += 1
    ctx.facts["room_mean_linear"] = [round(c, 4) for c in mean]
    for i, L in enumerate(lamps or []):
        p = unproject(ctx, L.get("px", [0, 0]), float(L.get("depth", 2.0)))
        aim = unproject(ctx, [ctx.size[0] / 2, ctx.size[1] / 2], cam.data.dof.focus_distance if cam.data.dof.use_dof else 1.5)
        area(ctx, f"{oid}_lamp{i}", p, aim, float(L.get("size", 0.3)), float(L.get("power", 60)), L.get("color", "#FFFFFF"))
    return None
