# SPDX-License-Identifier: MIT
# Camera moves. Each one frames the target by itself (fill = how much of the frame the subject takes) and keeps aiming at it.
import bpy
import math
from mathutils import Vector
from ..core import recipe, ShotError, link, empty, key, set_interp, ease
from .light import polar

SENSOR = 36.0


def fovs(ctx, lens):
    W, H = ctx.size
    if W >= H:
        return 2 * math.atan(SENSOR / 2 / lens), 2 * math.atan(SENSOR / 2 * H / W / lens)
    return 2 * math.atan(SENSOR / 2 * W / H / lens), 2 * math.atan(SENSOR / 2 / lens)


def fit_distance(ctx, target, lens, fill=0.7, az=0.0, orbiting=False):
    """How far the camera must be so the target takes `fill` of the frame."""
    lo, hi = ctx.bounds(target)
    size = hi - lo
    hf, vf = fovs(ctx, lens)
    fill = max(0.05, min(4.0, fill))
    if orbiting:
        w = math.hypot(size.x, size.y)
        depth = w
    else:
        a = math.radians(az)
        w = abs(size.x * math.cos(a)) + abs(size.y * math.sin(a))
        depth = abs(size.x * math.sin(a)) + abs(size.y * math.cos(a))
    h = size.z
    d = max((w / 2) / math.tan(hf / 2), (h / 2) / math.tan(vf / 2)) / fill + depth / 2
    return max(d, 0.05)


def make_camera(ctx, oid, lens, target, fstop=0.0, focus=None):
    cam = bpy.data.cameras.new(oid)
    cam.lens = lens
    cam.sensor_width = SENSOR
    cam.clip_start = 0.01
    cam.clip_end = 2000
    ob = link(bpy.data.objects.new(oid, cam))
    c, r = ctx.center_radius(target)
    aim = empty(oid + "_aim", c)
    con = ob.constraints.new("TRACK_TO")
    con.target = aim
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    if fstop and fstop > 0:
        cam.dof.use_dof = True
        cam.dof.aperture_fstop = fstop
        cam.dof.focus_object = ctx.get(focus) if isinstance(focus, str) else aim
        ctx.facts["fstop"] = fstop
    if not ctx.live or bpy.context.scene.camera is None:
        bpy.context.scene.camera = ob   # in an open scene the user's own active camera stays active
    ctx.camera = ob
    ctx.objects[oid] = ob
    ctx.objects[oid + "_aim"] = aim
    ctx.facts["lens"] = lens
    return ob, aim, c, r


BASE = {"target": [None, "id (or list of ids, or a point) to frame; default = the subjects"],
        "lens": [50.0, "focal length in mm (36 mm sensor): 24 wide, 50 normal, 85 portrait"],
        "fill": [0.62, "how much of the frame the subject takes, 0.1 to 1"],
        "az": [20.0, "camera angle around the subject, degrees; 0 = front, 90 = from the right"],
        "el": [12.0, "camera height angle, degrees; 0 = level, 90 = top down"],
        "fstop": [0.0, "aperture for depth of field; 0 = everything sharp, 1.4 = very soft background"]}


def P(**more):
    d = dict(BASE)
    d.update(more)
    return d


@recipe("camera/still", "A camera that does not move, framed on the subject.", P())
def still(ctx, oid, target, lens, fill, az, el, fstop):
    ob, aim, c, r = make_camera(ctx, oid, lens, target, fstop)
    ob.location = polar(c, fit_distance(ctx, target, lens, fill, az), az, el)
    return None


@recipe("camera/turntable", "The subject turns once in front of a fixed camera and ends where it began, so the clip loops.",
        P(turns=[1.0, "full turns over the shot"], spin=["subject", "subject = the object turns, camera = the camera circles it"]))
def turntable(ctx, oid, target, lens, fill, az, el, fstop, turns, spin):
    ob, aim, c, r = make_camera(ctx, oid, lens, target, fstop)
    d = fit_distance(ctx, target, lens, fill, az, orbiting=True)
    set_interp("LINEAR")
    if spin == "camera":
        piv = empty(oid + "_pivot", c)
        ob.parent = piv
        ob.location = polar(Vector((0, 0, 0)), d, az, el)
        piv.rotation_euler = (0, 0, 0)
        piv.keyframe_insert("rotation_euler", frame=ctx.f0)
        piv.rotation_euler = (0, 0, 2 * math.pi * turns)
        piv.keyframe_insert("rotation_euler", frame=ctx.f1 + 1)
    else:
        ob.location = polar(c, d, az, el)
        piv = empty(oid + "_pivot", (c.x, c.y, 0))
        for i in ctx.target_ids(target):
            o = ctx.get(i)
            if o.parent is None:
                mw = o.matrix_world.copy()
                o.parent = piv
                o.matrix_world = mw
        piv.keyframe_insert("rotation_euler", frame=ctx.f0)
        piv.rotation_euler = (0, 0, 2 * math.pi * turns)
        piv.keyframe_insert("rotation_euler", frame=ctx.f1 + 1)
    set_interp("BEZIER")
    ctx.facts["loop"] = True
    return None


def _path(ctx, ob, fn, kind="inout"):
    """Key the camera position every frame from fn(u), u = 0..1 eased."""
    set_interp("LINEAR")
    n = max(1, ctx.f1 - ctx.f0)
    for f in range(ctx.f0, ctx.f1 + 1):
        ob.location = fn(ease((f - ctx.f0) / n, kind))
        ob.keyframe_insert("location", frame=f)
    set_interp("BEZIER")


@recipe("camera/orbit", "The camera swings around the subject by some degrees, easing in and out.",
        P(degrees=[70.0, "how far it swings; negative = the other way"], az=[-35.0, "start angle"]))
def orbit(ctx, oid, target, lens, fill, az, el, fstop, degrees):
    ob, aim, c, r = make_camera(ctx, oid, lens, target, fstop)
    d = fit_distance(ctx, target, lens, fill, az, orbiting=True)
    _path(ctx, ob, lambda u: polar(c, d, az + degrees * u, el))
    return None


@recipe("camera/dolly-in", "A slow push towards the subject. The oldest way to say: this matters.",
        P(start_fill=[0.38, "subject size at the start"], fill=[0.72, "subject size at the end"]))
def dolly_in(ctx, oid, target, lens, fill, az, el, fstop, start_fill):
    ob, aim, c, r = make_camera(ctx, oid, lens, target, fstop)
    d0, d1 = fit_distance(ctx, target, lens, start_fill, az), fit_distance(ctx, target, lens, fill, az)
    _path(ctx, ob, lambda u: polar(c, d0 + (d1 - d0) * u, az, el), "out")
    return None


@recipe("camera/crane-up", "The camera rises from low to high while it keeps looking at the subject.",
        P(el=[4.0, "start height angle"], end_el=[38.0, "end height angle"], swing=[18.0, "degrees it also moves sideways"]))
def crane_up(ctx, oid, target, lens, fill, az, el, fstop, end_el, swing):
    ob, aim, c, r = make_camera(ctx, oid, lens, target, fstop)
    d = fit_distance(ctx, target, lens, fill, az, orbiting=True)
    _path(ctx, ob, lambda u: polar(c, d, az + swing * u, el + (end_el - el) * u))
    return None


@recipe("camera/rack-focus", "Focus pulls from one object to another while the camera stays still.",
        P(focus_from=["", "id that is sharp at the start"], focus_to=["", "id that is sharp at the end"], fstop=[1.4, "lower = stronger blur"],
          lens=[85.0, "long lenses blur more"], at=["35%", "when the pull starts (seconds or %)"], dur=[1.0, "seconds the pull takes"]))
def rack_focus(ctx, oid, target, lens, fill, az, el, fstop, focus_from, focus_to, at, dur):
    if not focus_from or not focus_to:
        raise ShotError("camera/rack-focus needs focus_from and focus_to: the ids of the two objects to pull focus between.")
    ob, aim, c, r = make_camera(ctx, oid, lens, target, max(fstop, 0.5))
    ob.location = polar(c, fit_distance(ctx, target, lens, fill, az), az, el)
    a, _ = ctx.center_radius(focus_from)
    b, _ = ctx.center_radius(focus_to)
    foc = empty(oid + "_focus", a)
    ob.data.dof.focus_object = foc
    f_a = ctx.frame(at)
    f_b = f_a + dur * ctx.fps
    foc.keyframe_insert("location", frame=ctx.f0)
    foc.keyframe_insert("location", frame=f_a)
    foc.location = b
    foc.keyframe_insert("location", frame=f_b)
    return None


@recipe("camera/handheld", "A wide lens walking forward with a little human shake, like a small action camera.",
        P(lens=[20.0, "wide lens"], start_fill=[0.3, "subject size at the start"], fill=[0.55, "subject size at the end"],
          shake=[0.35, "0 = tripod, 1 = strong; keep it low"], el=[6.0, "height angle"]))
def handheld(ctx, oid, target, lens, fill, az, el, fstop, start_fill, shake):
    ob, aim, c, r = make_camera(ctx, oid, lens, target, fstop)
    d0, d1 = fit_distance(ctx, target, lens, start_fill, az), fit_distance(ctx, target, lens, fill, az)
    amp = 0.012 * shake * d0
    steps_per_sec = 2.0  # about two walking steps a second, independent of fps

    def wob(f, seed):
        t = f / ctx.fps
        return (math.sin(t * 2 * math.pi * 1.9 + seed) * 0.6 + math.sin(t * 2 * math.pi * 3.7 + seed * 2.3) * 0.25
                + math.sin(t * 2 * math.pi * 0.43 + seed * 5.1) * 0.9)

    set_interp("LINEAR")
    n = max(1, ctx.f1 - ctx.f0)
    for f in range(ctx.f0, ctx.f1 + 1):
        u = (f - ctx.f0) / n
        t = (f - ctx.f0) / ctx.fps
        p = polar(c, d0 + (d1 - d0) * u, az, el)
        bob = abs(math.sin(math.pi * t * steps_per_sec)) * amp * 1.4
        ob.location = p + Vector((wob(f, 1.0) * amp, wob(f, 2.0) * amp * 0.4, wob(f, 3.0) * amp * 0.6 + bob))
        ob.keyframe_insert("location", frame=f)
        aim.location = c + Vector((wob(f, 4.0), 0, wob(f, 5.0))) * amp * 0.8
        aim.keyframe_insert("location", frame=f)
    set_interp("BEZIER")
    return None


@recipe("camera/dolly-zoom", "The camera pulls back while the lens zooms in, so the subject stays the same size and the room stretches behind it.",
        P(lens=[24.0, "lens at the start"], end_lens=[85.0, "lens at the end"], fill=[0.5, "subject size (stays the same)"]))
def dolly_zoom(ctx, oid, target, lens, fill, az, el, fstop, end_lens):
    ob, aim, c, r = make_camera(ctx, oid, lens, target, fstop)
    set_interp("LINEAR")
    n = max(1, ctx.f1 - ctx.f0)
    for f in range(ctx.f0, ctx.f1 + 1):
        u = ease((f - ctx.f0) / n)
        L = lens + (end_lens - lens) * u
        ob.data.lens = L
        ob.data.keyframe_insert("lens", frame=f)
        ob.location = polar(c, fit_distance(ctx, target, L, fill, az), az, el)
        ob.keyframe_insert("location", frame=f)
    set_interp("BEZIER")
    return None


@recipe("camera/slide-macro", "A close, low sideways slide with a soft background: the product-film detail shot.",
        P(lens=[90.0, "macro-like long lens"], fill=[1.25, "over 1 = closer than the whole object"], fstop=[2.0, "soft background"],
          travel=[0.6, "slide length as a fraction of the subject width"], el=[8.0, "height angle"], az=[0.0, "angle"]))
def slide_macro(ctx, oid, target, lens, fill, az, el, fstop, travel):
    ob, aim, c, r = make_camera(ctx, oid, lens, target, fstop)
    lo, hi = ctx.bounds(target)
    d = fit_distance(ctx, target, lens, fill, az)
    w = (hi.x - lo.x) * travel
    a = math.radians(az)
    side = Vector((math.cos(a), math.sin(a), 0))
    base = polar(c, d, az, el)
    set_interp("LINEAR")
    n = max(1, ctx.f1 - ctx.f0)
    for f in range(ctx.f0, ctx.f1 + 1):
        u = ease((f - ctx.f0) / n, "smooth") - 0.5
        ob.location = base + side * (w * u)
        ob.keyframe_insert("location", frame=f)
        aim.location = c + side * (w * u)
        aim.keyframe_insert("location", frame=f)
    set_interp("BEZIER")
    return None
