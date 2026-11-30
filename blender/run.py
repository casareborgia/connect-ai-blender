# SPDX-License-Identifier: MIT
# connect-ai-blender · entry point inside Blender:
#   blender -b --factory-startup -P run.py -- render shot.json --out DIR [--scale 0.5] [--samples 32] [--frames 1-24] [--still 12] [--blend]
#   blender -b --factory-startup -P run.py -- export shot.json --out DIR [--blend] [--no-glb]
#   blender -b --factory-startup -P run.py -- catalog --out catalog.json
#   blender -b --factory-startup -P run.py -- comp --plate DIR --cg DIR --out DIR [--matte DIR] [--face x,y,w,h]
#   blender -b --factory-startup -P run.py -- stats --dir DIR
# Every result line the CLI reads starts with CAB_. Problems the user can fix come back as one sentence (CAB_ERROR).
import json
import os
import sys
sys.dont_write_bytecode = True   # no __pycache__ next to the kit or your scene.py (it would carry your folder path)
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bpy  # noqa: E402
import cab  # noqa: E402
from cab import core, frames  # noqa: E402


def args_after_dashes():
    a = sys.argv
    return a[a.index("--") + 1:] if "--" in a else []


def opt(a, name, default=None):
    k = "--" + name
    if k in a:
        i = a.index(k)
        if i + 1 < len(a) and not a[i + 1].startswith("--"):
            return a[i + 1]
        return True
    return default


def parse_frames(s, f0, f1):
    if not s:
        return None
    out = []
    for part in str(s).split(","):
        if "-" in part:
            a, b = part.split("-", 1)
            out += list(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return [f for f in out if f0 <= f <= f1]


def cmd_render(a):
    shot_path = os.path.abspath(a[1])
    with open(shot_path, encoding="utf-8") as f:
        spec = json.load(f)
    spec["_dir"] = os.path.abspath(opt(a, "dir")) if opt(a, "dir") else os.path.dirname(shot_path)
    out = os.path.abspath(opt(a, "out", os.path.join(spec["_dir"], "out")))
    over = {}
    if opt(a, "scale"):
        over["scale"] = float(opt(a, "scale"))
    if opt(a, "samples"):
        over["samples"] = int(opt(a, "samples"))
    if opt(a, "engine"):
        over["engine"] = opt(a, "engine")
    if opt(a, "device"):
        over["device"] = opt(a, "device")
    if opt(a, "first-frame"):
        spec.setdefault("plate", {})["first_frame"] = os.path.abspath(opt(a, "first-frame"))
    t0 = time.time()
    ctx = core.build(spec, render_overrides=over)
    build_s = round(time.time() - t0, 2)
    frs = parse_frames(opt(a, "frames"), ctx.f0, ctx.f1)
    if opt(a, "frames") and not frs:
        raise cab.ShotError(f'--frames {opt(a, "frames")} picks no frame of this shot. It has frames {ctx.f0} to {ctx.f1}.')
    if opt(a, "still"):
        st = opt(a, "still")
        frs = [ctx.f0 + (ctx.f1 - ctx.f0) // 2] if st is True or st == "mid" else [max(ctx.f0, min(ctx.f1, int(st)))]
    if opt(a, "every"):
        n = int(opt(a, "every"))
        base = frs or list(range(ctx.f0, ctx.f1 + 1))
        frs = sorted(set(base[::n] + [base[-1]]))
    fdir = os.path.join(out, "frames")
    ctx.facts["screen"] = core.screen_facts(ctx)
    ctx.facts["ground"] = core.ground_facts(ctx)
    ctx.facts["build_s"] = build_s
    ctx.facts["notes"] = ctx.notes
    ctx.facts["subjects"] = ctx.subjects
    ctx.facts["ends_matter"] = ctx.bounds_frame is not None   # things fall or rise into place: judge the framing on the last frame
    ctx.facts["brand"] = ctx.brand
    ctx.facts["blender"] = bpy.app.version_string
    ctx.facts["name"] = spec.get("name", os.path.splitext(os.path.basename(shot_path))[0])
    if opt(a, "blend"):
        os.makedirs(out, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "scene.blend"), compress=True)
    if not opt(a, "build-only"):
        # frames asked for by number are always rendered again (that is how a bad frame is repaired); a plain run resumes
        asked = bool(opt(a, "frames") or opt(a, "still"))
        core.render_frames(ctx, fdir, frs, resume=not opt(a, "no-resume") and not (asked and not opt(a, "keep")), log=lambda s: print(s, flush=True))
        ctx.facts["frame_stats"] = frames.stats_dir(fdir)
        paths = frames.list_frames(fdir)
        ctx.facts["sheet"] = frames.sheet(frames.pick(paths, 6 if len(paths) >= 6 else len(paths)), os.path.join(out, "sheet.jpg"), cols=3) if paths else None
    core.write_json(os.path.join(out, "facts.json"), ctx.facts)
    print("CAB_DONE " + json.dumps({"out": out, "frames": len(ctx.facts.get("render_times", [])), "seconds": ctx.facts.get("render_total_s", 0)}), flush=True)


def cmd_export(a):
    shot_path = os.path.abspath(a[1])
    with open(shot_path, encoding="utf-8") as f:
        spec = json.load(f)
    spec["_dir"] = os.path.abspath(opt(a, "dir")) if opt(a, "dir") else os.path.dirname(shot_path)
    out = os.path.abspath(opt(a, "out", os.path.join(spec["_dir"], "out")))
    os.makedirs(out, exist_ok=True)
    ctx = core.build(spec)
    name = spec.get("name", "scene")
    files, notes = [], list(ctx.notes)
    if opt(a, "blend"):
        p = os.path.join(out, name + ".blend")
        bpy.ops.wm.save_as_mainfile(filepath=p, compress=True)
        files.append(p)
    if not opt(a, "no-glb"):
        p = os.path.join(out, name + ".glb")
        try:
            bpy.ops.export_scene.gltf(filepath=p, export_format="GLB", export_apply=True, export_animations=True, export_cameras=True, export_lights=False)
            files.append(p)
            notes.append("glTF carries shapes, simple materials, the camera and keyframed moves. Procedural shader nodes (marble, concrete, brushed lines), lights and physics caches do not travel: relight in the viewer.")
        except Exception as e:
            notes.append(f"The glTF exporter is not available in this Blender ({e}).")
    print("CAB_DONE " + json.dumps({"files": files, "notes": notes}), flush=True)


def cmd_catalog(a):
    items = cab.catalog_dump()
    out = opt(a, "out")
    if out:
        core.write_json(os.path.abspath(out), {"version": cab.__version__, "blender": bpy.app.version_string, "items": items})
    print("CAB_DONE " + json.dumps({"recipes": len(items)}), flush=True)


def cmd_comp(a):
    face = opt(a, "face")
    face = [float(v) for v in face.split(",")] if face else None
    rep = frames.comp(os.path.abspath(opt(a, "plate")), os.path.abspath(opt(a, "cg")), os.path.abspath(opt(a, "out")),
                      matte_dir=os.path.abspath(opt(a, "matte")) if opt(a, "matte") else None, face=face,
                      grain=float(opt(a, "grain", 0.012)), cg_gain=float(opt(a, "gain", 1.0)), cg_lift=float(opt(a, "lift", 0.0)),
                      log=lambda s: print(s, flush=True))
    paths = frames.list_frames(os.path.abspath(opt(a, "out")))
    if opt(a, "sheet"):
        frames.sheet(frames.pick(paths, 6), os.path.abspath(opt(a, "sheet")), cols=3)
    if opt(a, "report"):
        core.write_json(os.path.abspath(opt(a, "report")), rep)
    print("CAB_DONE " + json.dumps(rep), flush=True)


def cmd_stats(a):
    st = frames.stats_dir(os.path.abspath(opt(a, "dir")))
    if opt(a, "out"):
        core.write_json(os.path.abspath(opt(a, "out")), st)
    print("CAB_DONE " + json.dumps({"frames": len(st)}), flush=True)


def cmd_sheet(a):
    paths = frames.list_frames(os.path.abspath(opt(a, "dir")))
    n = int(opt(a, "n", 6))
    frames.sheet(frames.pick(paths, n), os.path.abspath(opt(a, "out")), cols=int(opt(a, "cols", 3)))
    print("CAB_DONE " + json.dumps({"frames": len(paths)}), flush=True)


def main():
    a = args_after_dashes()
    cmds = {"render": cmd_render, "export": cmd_export, "catalog": cmd_catalog, "comp": cmd_comp, "stats": cmd_stats, "sheet": cmd_sheet}
    if not a or a[0] not in cmds:
        print("CAB_ERROR " + (f"Unknown command {a[0]}." if a else "No command.") + " Use render, export, catalog, comp, stats or sheet.", flush=True)
        sys.exit(2)
    try:
        cmds[a[0]](a)
    except cab.ShotError as e:
        print("CAB_ERROR " + str(e), flush=True)
        sys.exit(3)
    except Exception as e:
        traceback.print_exc()
        print("CAB_ERROR Blender stopped with " + type(e).__name__ + ": " + str(e), flush=True)
        sys.exit(5 if isinstance(e, RuntimeError) else 4)


main()
