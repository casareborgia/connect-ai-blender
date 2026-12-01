# SPDX-License-Identifier: MIT
# connect-ai-blender · core: one shot spec -> one Blender scene.
# Runs inside Blender's own Python (bpy). Nothing here is copied from Blender or from an add-on.
import bpy
import json
import math
import os
import time
from mathutils import Vector, Matrix, Euler

RECIPES = {}
GOLD = "#D6892A"
GOLD_HI = "#F2B45A"
IVORY = "#EBE2D2"
INK = "#050506"


class ShotError(Exception):
    """A problem the user (or the agent) can fix in the shot file. The message is a full sentence."""


def recipe(kind, about, params=None, wraps="Blender Python API (bpy)", family=None):
    """Register one recipe. params = {name: [default, "what it does"]}."""
    def deco(fn):
        RECIPES[kind] = {
            "kind": kind, "fn": fn, "about": about, "wraps": wraps,
            "family": family or kind.split("/")[0],
            "params": {k: {"default": v[0], "about": v[1]} for k, v in (params or {}).items()},
        }
        return fn
    return deco


class Ctx:
    """What the recipes share while one shot is being built."""

    def __init__(self, spec, live=False):
        self.spec = spec
        self.live = live
        r = spec.get("render", {})
        self.fps = float(r.get("fps", 24))
        if abs(self.fps - round(self.fps)) < 1e-6:
            self.fps = int(round(self.fps))
        self.seconds = float(r.get("seconds", 3))
        self.f0 = 1
        self.f1 = max(1, int(round(self.fps * self.seconds)))
        self.size = tuple(r.get("size", [1920, 1080]))
        self.objects = {}      # id -> object
        self.subjects = []     # ids the camera and the checks care about
        self.brand = []        # ids of in-scene brand text
        self.notes = []        # sentences for the report
        self.facts = {"lights": 0, "recipes": []}
        self.camera = None
        self.bounds_frame = None  # physics and reveals set this so cameras frame where things end up
        self.dir = spec.get("_dir", os.getcwd())

    # --- lookups -------------------------------------------------------
    def get(self, ref):
        if ref is None:
            return None
        if isinstance(ref, bpy.types.Object):
            return ref
        if ref in self.objects:
            return self.objects[ref]
        if ref in bpy.data.objects:
            return bpy.data.objects[ref]
        raise ShotError(f'No object has the id "{ref}". Ids so far: {", ".join(self.objects) or "none"}.')

    def add(self, oid, ob, subject=False):
        self.objects[oid] = ob
        ob["cab_id"] = oid
        if subject and oid not in self.subjects:
            self.subjects.append(oid)
        return ob

    def path(self, p):
        if not p:
            return p
        p = os.path.expanduser(p)
        return p if os.path.isabs(p) else os.path.normpath(os.path.join(self.dir, p))

    def frame(self, t):
        """seconds or a 0..1 fraction ("50%") -> frame number."""
        if isinstance(t, str) and t.endswith("%"):
            return self.f0 + (self.f1 - self.f0) * float(t[:-1]) / 100.0
        return self.f0 + float(t) * self.fps

    # --- geometry of a target -----------------------------------------
    def target_ids(self, target):
        if target is None:
            return list(self.subjects) or list(self.objects)
        if isinstance(target, (list, tuple)) and target and isinstance(target[0], str):
            return list(target)
        if isinstance(target, str):
            return [target]
        return []

    def bounds(self, target=None):
        """World bounding box (min, max) of a target: an id, a list of ids, a point [x,y,z] or None = all subjects."""
        if isinstance(target, (list, tuple)) and len(target) == 3 and not isinstance(target[0], str):
            v = Vector(target)
            return v.copy(), v.copy()
        ids = self.target_ids(target)
        pts = []
        sc = bpy.context.scene
        back = None
        if self.bounds_frame is not None and sc.frame_current != self.bounds_frame:
            back = sc.frame_current
            sc.frame_set(int(self.bounds_frame))
        dg = bpy.context.evaluated_depsgraph_get()
        for i in ids:
            ob = self.get(i)
            for o in [ob] + list(ob.children_recursive):
                if o.type not in {"MESH", "CURVE", "FONT", "SURFACE", "META"} or o.hide_render:
                    continue
                oe = o.evaluated_get(dg)
                pts += world_corners(oe)
        if back is not None:
            sc.frame_set(back)
        if not pts:
            return Vector((-0.5, -0.5, 0)), Vector((0.5, 0.5, 1))
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        return lo, hi

    def center_radius(self, target=None):
        lo, hi = self.bounds(target)
        c = (lo + hi) / 2
        r = max((hi - lo).length / 2, 0.05)
        return c, r


def world_points(oe, exact=False, cap=400000):
    """World-space points that bound an evaluated object. Curves and text are measured from their real surface: their
    bounding box is not reliable once modifiers turn them into a mesh. exact=True does the same for meshes (true lowest point)."""
    if oe.type != "MESH" or exact:
        try:
            me = oe.to_mesh()
            n = len(me.vertices)
            if 0 < n <= cap:
                import numpy as np
                co = np.empty(n * 3, dtype=np.float32)
                me.vertices.foreach_get("co", co)
                co = co.reshape(n, 3)
                M = np.array(oe.matrix_world)
                w = co @ M[:3, :3].T + M[:3, 3]
                oe.to_mesh_clear()
                return w
            oe.to_mesh_clear()
        except Exception:
            pass
    return None


def world_corners(oe):
    w = world_points(oe)
    if w is not None:
        lo, hi = w.min(axis=0), w.max(axis=0)
        return [Vector((float(x), float(y), float(z))) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    return [oe.matrix_world @ Vector(c) for c in oe.bound_box]


# ---------------------------------------------------------------- colours
def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def col(h, alpha=1.0):
    """'#RRGGBB', '#RGB', or [r,g,b] (sRGB 0..1) -> linear RGBA for shader inputs."""
    if isinstance(h, (list, tuple)):
        r, g, b = h[:3]
    else:
        h = str(h).strip().lstrip("#")
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        if len(h) != 6:
            raise ShotError(f'Colour "{h}" is not a 6-digit hex like #D6892A.')
        try:
            r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
        except ValueError:
            raise ShotError(f'Colour "#{h}" is not a valid hex colour like #D6892A.')
    return (srgb_to_lin(r), srgb_to_lin(g), srgb_to_lin(b), alpha)


# ---------------------------------------------------------------- scene helpers
def link(ob, coll=None):
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def new_mesh_object(name, verts, faces, edges=()):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [tuple(e) for e in edges], [tuple(f) for f in faces])
    me.update()
    ob = bpy.data.objects.new(name, me)
    return link(ob)


def smooth(ob, angle=35.0):
    me = ob.data
    try:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(angle))
    except Exception:
        for p in me.polygons:
            p.use_smooth = True


def bevel(ob, width=0.01, segments=3):
    m = ob.modifiers.new("cab_bevel", "BEVEL")
    m.width = width
    m.segments = segments
    try:
        m.limit_method = "ANGLE"
        m.harden_normals = True
    except Exception:
        pass
    return m


def subsurf(ob, levels=2):
    m = ob.modifiers.new("cab_subsurf", "SUBSURF")
    m.levels = levels
    m.render_levels = levels
    return m


def look_at(ob, point, roll=0.0):
    d = Vector(point) - ob.location
    if d.length < 1e-9:
        return
    q = d.to_track_quat("-Z", "Y")
    ob.rotation_euler = q.to_euler()
    if roll:
        ob.rotation_euler.rotate_axis("Z", math.radians(roll))


def set_interp(kind="BEZIER"):
    try:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = kind
    except Exception:
        pass


def key(idblock, path, frame, value=None, index=-1):
    if value is not None:
        cur = idblock.path_resolve(path)
        if hasattr(cur, "__len__") and not hasattr(value, "__len__"):
            cur[index] = value
        else:
            try:
                setattr_path(idblock, path, value)
            except Exception:
                pass
    idblock.keyframe_insert(data_path=path, frame=frame, index=index)


def setattr_path(idblock, path, value):
    if "." in path:
        head, tail = path.rsplit(".", 1)
        setattr(idblock.path_resolve(head), tail, value)
    else:
        setattr(idblock, path, value)


def ease(t, kind="inout"):
    t = min(1.0, max(0.0, t))
    if kind == "linear":
        return t
    if kind == "out":
        return 1 - (1 - t) ** 3
    if kind == "in":
        return t ** 3
    return t * t * (3 - 2 * t) if kind == "smooth" else (4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2)


def empty(name, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.location = loc
    return link(e)


# ---------------------------------------------------------------- shader nodes (always by type, never by name)
def node_of(tree, type_):
    return next((n for n in tree.nodes if n.type == type_), None)


def setin(node, name, value):
    """Set a node input if this Blender version has it. Returns True when set."""
    s = node.inputs.get(name)
    if s is None:
        return False
    try:
        s.default_value = value
    except Exception:
        try:
            s.default_value = value[:3]
        except Exception:
            return False
    return True


def new_material(name):
    mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = mat.node_tree
    bsdf = node_of(nt, "BSDF_PRINCIPLED")
    out = node_of(nt, "OUTPUT_MATERIAL")
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if out is None:
        out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not out.inputs["Surface"].is_linked:
        nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    return mat, nt, bsdf, out


def assign(ob, mat, slot_all=True):
    for o in [ob] + list(ob.children_recursive):
        if not hasattr(o.data, "materials"):
            continue
        if slot_all:
            o.data.materials.clear()
        o.data.materials.append(mat)


def world_nodes():
    sc = bpy.context.scene
    if sc.world is None:
        sc.world = bpy.data.worlds.new("cab_world")
    w = sc.world
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    out = node_of(nt, "OUTPUT_WORLD") or nt.nodes.new("ShaderNodeOutputWorld")
    return w, nt, out


LIVE = False  # true while building into someone's open scene: leave their world and render settings alone


def world_color(hexcol=INK, strength=1.0):
    if LIVE:
        return None
    w, nt, out = world_nodes()
    for n in list(nt.nodes):
        if n != out:
            nt.nodes.remove(n)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = col(hexcol)
    bg.inputs[1].default_value = strength
    nt.links.new(bg.outputs[0], out.inputs["Surface"])
    return bg


def try_enum(obj, attr, choices):
    """Assign the first value this Blender accepts. Returns the value used or None."""
    for c in choices:
        try:
            setattr(obj, attr, c)
            return c
        except TypeError:
            continue
        except Exception:
            continue
    return None


# ---------------------------------------------------------------- render setup
def gpu_setup(scene):
    """Cycles on the GPU only (a CPU+GPU mix is slower on Apple Silicon). Returns what was chosen."""
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
    except Exception:
        return "cpu (no cycles preferences)"
    chosen = None
    for dt in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = dt
        except Exception:
            continue
        try:
            prefs.refresh_devices()
        except Exception:
            try:
                prefs.get_devices()
            except Exception:
                pass
        gpus = [d for d in prefs.devices if d.type != "CPU"]
        if gpus:
            for d in prefs.devices:
                d.use = d.type != "CPU"
            chosen = f"{dt}: " + ", ".join(d.name for d in gpus)
            if dt == "METAL":
                # CAB_METALRT=off turns Apple hardware ray tracing off (a way round GPU faults seen on some Macs)
                want = os.environ.get("CAB_METALRT", "").upper()
                if want in ("ON", "OFF", "AUTO"):
                    try:
                        prefs.metalrt = want
                    except Exception:
                        pass
                if hasattr(prefs, "metalrt"):
                    chosen += f" (MetalRT {prefs.metalrt})"
            break
    if chosen:
        scene.cycles.device = "GPU"
        return chosen
    try:
        prefs.compute_device_type = "NONE"
    except Exception:
        pass
    scene.cycles.device = "CPU"
    return "cpu (no GPU device found)"


def setup_render(ctx, overrides=None):
    sc = bpy.context.scene
    r = dict(ctx.spec.get("render", {}))
    r.update(overrides or {})
    engine = str(r.get("engine", "cycles")).lower()
    if engine.startswith("eevee"):
        if try_enum(sc.render, "engine", ["BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"]) is None:
            raise ShotError("This Blender has no EEVEE engine; use \"engine\": \"cycles\".")
        ctx.facts["device"] = "eevee"
        try:
            sc.eevee.taa_render_samples = int(r.get("samples", 64))
        except Exception:
            pass
    else:
        try:
            sc.render.engine = "CYCLES"
        except TypeError:
            raise ShotError("Cycles is not enabled in this Blender. Enable the Cycles add-on or use \"engine\": \"eevee\".")
        ctx.facts["device"] = gpu_setup(sc) if r.get("device", "gpu") != "cpu" else "cpu (asked)"
        cy = sc.cycles
        cy.samples = int(r.get("samples", 96))
        cy.use_adaptive_sampling = True
        cy.adaptive_threshold = float(r.get("noise", 0.02))
        cy.use_denoising = bool(r.get("denoise", True))
        try:
            cy.denoiser = "OPENIMAGEDENOISE"
        except Exception:
            pass
        try:
            cy.denoising_use_gpu = True   # keep the denoiser off the CPU: on a busy computer it is the slow part
            ctx.facts["denoise_gpu"] = bool(cy.denoising_use_gpu)
        except Exception:
            pass
        cy.max_bounces = int(r.get("bounces", 8))
        if "light_tree" in r:
            try:
                cy.use_light_tree = bool(r["light_tree"])
            except Exception:
                pass
        try:
            cy.caustics_reflective = False
            cy.caustics_refractive = False
            cy.sample_clamp_indirect = 8.0
        except Exception:
            pass
    scale = float(r.get("scale", 1.0))
    pct = max(1, int(round(100 * scale)))
    sc.render.resolution_x = int(ctx.size[0])
    sc.render.resolution_y = int(ctx.size[1])
    sc.render.resolution_percentage = pct
    sc.render.fps = max(1, int(round(ctx.fps)))
    sc.render.fps_base = sc.render.fps / float(ctx.fps)   # 29.97 stays 29.97, not 29
    sc.frame_start, sc.frame_end = ctx.f0, ctx.f1
    sc.render.film_transparent = bool(r.get("transparent", False))
    try:
        sc.render.use_persistent_data = True
    except Exception:
        pass
    sc.render.use_motion_blur = bool(r.get("motion_blur", False))
    try:
        sc.render.motion_blur_shutter = float(r.get("shutter", 0.5))
    except Exception:
        pass
    img = sc.render.image_settings
    try:
        img.media_type = "IMAGE"
    except Exception:
        pass
    img.file_format = "PNG"
    img.color_mode = "RGBA" if sc.render.film_transparent else "RGB"
    img.color_depth = "8"
    try:
        img.compression = 15
    except Exception:
        pass
    # colour: default AgX with a contrast look; a look/color step can change it later
    if "cab_color_set" not in sc:
        set_color(view=r.get("view", "AgX"), look=r.get("look", "Medium High Contrast"), exposure=r.get("exposure", 0.0))
    ctx.facts.update({"engine": sc.render.engine, "samples": int(r.get("samples", 96)),
                      "size": [int(ctx.size[0] * pct // 100), int(ctx.size[1] * pct // 100)], "fps": ctx.fps,
                      "frames": [ctx.f0, ctx.f1], "transparent": sc.render.film_transparent})
    return sc


def set_color(view="AgX", look="Medium High Contrast", exposure=0.0, gamma=1.0):
    sc = bpy.context.scene
    vs = sc.view_settings
    used_view = try_enum(vs, "view_transform", [view, "AgX", "Filmic", "Standard"])
    used_look = None
    if look and look != "None":
        used_look = try_enum(vs, "look", [look, f"{used_view} - {look}", f"AgX - {look}", f"Filmic - {look}", "None"])
    else:
        try_enum(vs, "look", ["None"])
    vs.exposure = float(exposure)
    vs.gamma = float(gamma)
    sc["cab_color_set"] = 1
    return used_view, used_look


# ---------------------------------------------------------------- build
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    return sc


def build(spec, live=False, render_overrides=None):
    """Build the scene a shot describes. live=True adds to the open scene instead of starting empty."""
    from . import recipes  # noqa: F401  (registers everything)
    global LIVE
    prev_live = LIVE
    LIVE = bool(live)
    try:
        if not live:
            reset_scene()
        ctx = Ctx(spec, live=live)
        if live:
            # an open scene keeps its own render settings, colour management and world background
            sc0 = bpy.context.scene
            ctx.facts.update({"size": [sc0.render.resolution_x, sc0.render.resolution_y], "fps": ctx.fps, "frames": [ctx.f0, ctx.f1], "transparent": sc0.render.film_transparent})
            ctx.size = (sc0.render.resolution_x, sc0.render.resolution_y)
        else:
            setup_render(ctx, render_overrides)
            world_color(INK, 1.0)
        steps = spec.get("steps")
        if not isinstance(steps, list) or not steps:
            raise ShotError('The shot has no "steps" list. Add at least a subject, a light and a camera.')
        for n, step in enumerate(steps, 1):
            use = step.get("use")
            if use not in RECIPES:
                near = [k for k in RECIPES if k.split("/")[-1] in str(use) or str(use).split("/")[-1] in k][:4]
                raise ShotError(f'Step {n} uses "{use}", which is not in the catalog.' + (f' Did you mean {", ".join(near)}?' if near else ' Run "catalog" to see every recipe.'))
            meta = RECIPES[use]
            args = {k: v["default"] for k, v in meta["params"].items()}
            unknown = [k for k in step if k not in args and k not in ("use", "id", "material", "why")]
            if unknown:
                ctx.notes.append(f'Step {n} ({use}) has fields it does not use: {", ".join(unknown)}. Its fields are: {", ".join(args) or "none"}.')
            args.update({k: v for k, v in step.items() if k in args})
            oid = step.get("id") or f'{use.split("/")[-1]}{n}'
            try:
                out = meta["fn"](ctx, oid, **args)
            except ShotError:
                raise
            except Exception as e:  # a recipe bug or a Blender API change: say where
                raise ShotError(f"Step {n} ({use}) failed inside Blender: {type(e).__name__}: {e}") from e
            if step.get("material") and out is not None:
                apply_material(ctx, step["material"], [oid])
            ctx.facts["recipes"].append(use)
            bpy.context.view_layer.update()
        sc = bpy.context.scene
        if sc.camera is None and not live:
            raise ShotError("The shot has no camera step. Add one, for example {\"use\": \"camera/still\"}.")
        if ctx.facts["lights"] == 0:
            ctx.notes.append("The shot has no light step, so only the world colour lights it. Add for example {\"use\": \"light/three-point\"}.")
        return ctx
    finally:
        LIVE = prev_live


def apply_material(ctx, m, ids):
    spec = {"use": m} if isinstance(m, str) else dict(m)
    use = spec.pop("use", None)
    if use not in RECIPES or not use.startswith("material/"):
        raise ShotError(f'"{use}" is not a material recipe. Material recipes start with material/.')
    meta = RECIPES[use]
    args = {k: v["default"] for k, v in meta["params"].items()}
    args.update({k: v for k, v in spec.items() if k in args})
    args["to"] = ids
    meta["fn"](ctx, f'{use.split("/")[-1]}_{ids[0]}', **args)
    if use not in ctx.facts["recipes"]:
        ctx.facts["recipes"].append(use)


# ---------------------------------------------------------------- facts the checks need
def screen_facts(ctx, frames=None):
    """Where the subjects and brand texts land on screen, per sampled frame (pixels, top-left origin)."""
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene
    if sc.camera is None:
        return []
    W, H = ctx.facts["size"]
    frames = frames or sorted({ctx.f0, (ctx.f0 + ctx.f1) // 2, ctx.f1})
    out = []
    cur = sc.frame_current
    for f in frames:
        sc.frame_set(int(f))
        dg = bpy.context.evaluated_depsgraph_get()
        cam = sc.camera
        row = {"frame": int(f), "subjects": {}, "brand": {}}
        for group, ids in (("subjects", ctx.subjects), ("brand", ctx.brand)):
            for i in ids:
                ob = ctx.objects.get(i)
                if ob is None:
                    continue
                xs, ys, zs = [], [], []
                for o in [ob] + list(ob.children_recursive):
                    if o.type not in {"MESH", "CURVE", "FONT", "SURFACE", "META"} or o.hide_render:
                        continue
                    oe = o.evaluated_get(dg)
                    for c in oe.bound_box:
                        v = world_to_camera_view(sc, cam, oe.matrix_world @ Vector(c))
                        xs.append(v.x * W)
                        ys.append((1 - v.y) * H)
                        zs.append(v.z)
                if xs:
                    row[group][i] = {"box": [round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1)],
                                     "behind": min(zs) <= 0}
        out.append(row)
    sc.frame_set(cur)
    return out


def ground_facts(ctx):
    """Lowest point of each subject on the last frame, in metres above the floor (z = 0). Negative = sunk into the floor.
    Measured on the real surface, not the bounding box (a tilted box's corners reach lower than the object does)."""
    if ctx.camera is not None and ctx.camera.get("cab_plate"):
        return {}
    sc = bpy.context.scene
    cur = sc.frame_current
    sc.frame_set(ctx.f1)
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for i in ctx.subjects:
        ob = ctx.objects.get(i)
        if ob is None:
            continue
        zs = []
        for o in [ob] + list(ob.children_recursive):
            if o.type not in {"MESH", "CURVE", "FONT", "SURFACE", "META"} or o.hide_render:
                continue
            oe = o.evaluated_get(dg)
            w = world_points(oe, exact=True)
            zs.append(float(w[:, 2].min()) if w is not None else min((oe.matrix_world @ Vector(c)).z for c in oe.bound_box))
        if zs:
            out[i] = round(min(zs), 4)
    sc.frame_set(cur)
    return out


def render_frames(ctx, out_dir, frames=None, resume=True, log=print):
    """Render frame by frame so each frame is timed, can be resumed, and is checked from disk afterwards."""
    sc = bpy.context.scene
    os.makedirs(out_dir, exist_ok=True)
    frames = frames or list(range(ctx.f0, ctx.f1 + 1))
    times = []
    t_all = time.time()
    for f in frames:
        fp = os.path.join(out_dir, f"f_{f:05d}.png")
        if resume and os.path.exists(fp) and os.path.getsize(fp) > 1000:
            times.append({"frame": f, "s": 0.0, "skipped": True})
            continue
        sc.frame_set(f)
        # write into a side folder and move it in when done: a frame cut off by a crash is never taken for a finished one
        part = os.path.join(out_dir, ".part", f"f_{f:05d}.png")
        os.makedirs(os.path.dirname(part), exist_ok=True)
        sc.render.filepath = part
        t = time.time()
        bpy.ops.render.render(write_still=True)
        os.replace(part, fp)
        dt = time.time() - t
        times.append({"frame": f, "s": round(dt, 2)})
        log(f"CAB frame {f}/{frames[-1]} {dt:.1f}s")
    ctx.facts["render_times"] = times
    ctx.facts["render_total_s"] = round(time.time() - t_all, 1)
    return times


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def catalog_dump():
    from . import recipes  # noqa: F401
    items = []
    for k in sorted(RECIPES):
        m = RECIPES[k]
        items.append({"kind": k, "family": m["family"], "about": m["about"], "wraps": m["wraps"], "params": m["params"]})
    return items
