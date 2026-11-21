# SPDX-License-Identifier: MIT
# Looking at rendered frames from disk with numpy (it ships inside Blender): measurements for the self-check,
# contact sheets, and the layering of a render into a video (person pixels are copied, never recomputed).
import bpy
import os
import re
import numpy as np


def list_frames(folder, exts=(".png", ".jpg", ".jpeg")):
    if not os.path.isdir(folder):
        return []
    fs = [f for f in os.listdir(folder) if f.lower().endswith(exts) and re.search(r"\d", f)]
    fs.sort(key=lambda f: int(re.findall(r"\d+", f)[-1]))
    return [os.path.join(folder, f) for f in fs]


def load(path, max_w=None):
    """-> float32 array (H, W, 4), row 0 = TOP of the picture, values as stored (0..1)."""
    img = bpy.data.images.load(path, check_existing=False)
    try:
        if max_w and img.size[0] > max_w:
            img.scale(max_w, max(1, int(round(img.size[1] * max_w / img.size[0]))))
        w, h = img.size
        a = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(a)
    finally:
        bpy.data.images.remove(img)
    return a.reshape(h, w, 4)[::-1]


def save(arr, path, quality=92):
    """arr (H, W, 3 or 4), row 0 = top. PNG keeps the values exactly; JPEG for sheets."""
    h, w, c = arr.shape
    if c == 3:
        arr = np.concatenate([arr, np.ones((h, w, 1), dtype=arr.dtype)], axis=-1)
    img = bpy.data.images.new("cab_save", w, h, alpha=(c == 4))
    try:
        img.pixels.foreach_set(np.ascontiguousarray(arr[::-1], dtype=np.float32).ravel())
        img.filepath_raw = path
        jpg = path.lower().endswith((".jpg", ".jpeg"))
        img.file_format = "JPEG" if jpg else "PNG"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        img.save()
    finally:
        bpy.data.images.remove(img)


def luma(a):
    return a[..., 0] * 0.2126 + a[..., 1] * 0.7152 + a[..., 2] * 0.0722


def frame_stats(path):
    a = load(path, max_w=480)
    y = luma(a)
    alpha = a[..., 3]
    vis = alpha > 0.02
    has_alpha = bool((alpha < 0.999).any())
    yy = y[vis] if has_alpha and vis.any() else y
    h, w = y.shape
    ys, xs = np.nonzero(vis if has_alpha else (y > 0.02))
    box = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if len(xs) else None
    return {
        "file": os.path.basename(path),
        "mean": round(float(yy.mean()) if yy.size else 0.0, 4),
        "std": round(float(yy.std()) if yy.size else 0.0, 4),
        "max": round(float(yy.max()) if yy.size else 0.0, 4),
        "clipped": round(float((yy > 0.985).mean()) if yy.size else 0.0, 4),
        "dark": round(float((yy < 0.012).mean()) if yy.size else 1.0, 4),
        "coverage": round(float(vis.mean()), 4) if has_alpha else 1.0,
        "has_alpha": has_alpha,
        "nan": bool(np.isnan(a).any()),
        "box": [round(box[0] / w, 4), round(box[1] / h, 4), round(box[2] / w, 4), round(box[3] / h, 4)] if box else None,
        "size": [w, h],
    }


def stats_dir(folder):
    out = []
    for p in list_frames(folder):
        try:
            out.append(frame_stats(p))
        except Exception as e:
            out.append({"file": os.path.basename(p), "error": str(e)})
    return out


def sheet(paths, out, cols=3, cell_w=640, bg=(0.02, 0.02, 0.022)):
    """Evenly picked frames side by side in one JPEG."""
    if not paths:
        return None
    tiles = [load(p, max_w=cell_w)[..., :4] for p in paths]
    h, w = tiles[0].shape[:2]
    rows = (len(tiles) + cols - 1) // cols
    gap = 6
    S = np.ones((rows * h + (rows + 1) * gap, cols * w + (cols + 1) * gap, 3), dtype=np.float32) * np.array(bg, dtype=np.float32)
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        t = t[:h, :w]
        rgb = t[..., :3] * t[..., 3:4] + (1 - t[..., 3:4]) * _checker(t.shape[0], t.shape[1])
        y0, x0 = gap + r * (h + gap), gap + c * (w + gap)
        S[y0:y0 + rgb.shape[0], x0:x0 + rgb.shape[1]] = rgb
    save(S, out)
    return out


def _checker(h, w, n=16):
    yy, xx = np.mgrid[0:h, 0:w]
    c = (((yy // n) + (xx // n)) % 2).astype(np.float32) * 0.05 + 0.08
    return np.stack([c, c, c], axis=-1)


def pick(paths, n):
    if len(paths) <= n:
        return paths
    idx = [int(round(i * (len(paths) - 1) / (n - 1))) for i in range(n)]
    return [paths[i] for i in idx]


def _resize(a, w, h):
    """nearest/bilinear resize for mattes with numpy only."""
    H, W = a.shape[:2]
    if (W, H) == (w, h):
        return a
    ys = (np.arange(h) + 0.5) * H / h - 0.5
    xs = (np.arange(w) + 0.5) * W / w - 0.5
    y0 = np.clip(np.floor(ys).astype(int), 0, H - 1)
    x0 = np.clip(np.floor(xs).astype(int), 0, W - 1)
    y1 = np.clip(y0 + 1, 0, H - 1)
    x1 = np.clip(x0 + 1, 0, W - 1)
    fy = np.clip(ys - y0, 0, 1)[:, None]
    fx = np.clip(xs - x0, 0, 1)[None, :]
    return (a[y0][:, x0] * (1 - fy) * (1 - fx) + a[y0][:, x1] * (1 - fy) * fx + a[y1][:, x0] * fy * (1 - fx) + a[y1][:, x1] * fy * fx)


def by_number(folder):
    """{frame number: path} from the last number in each file name."""
    return {int(re.findall(r"\d+", os.path.basename(p))[-1]): p for p in list_frames(folder)}


def comp(plate_dir, cg_dir, out_dir, matte_dir=None, face=None, grain=0.012, cg_gain=1.0, cg_lift=0.0, seed=1, log=print):
    """Layer a transparent render into the video.
       result = plate, with the render laid over it, with the person laid back over that.
       Person = every pixel the matte calls more person than not (matte >= 0.5). There the output pixel IS the plate pixel:
       copied, never computed. Only the outer fringe of the matte (0 to 0.5) is a soft mix, so the edge does not stair-step.
       Every number in the report is measured on the PNG that was written, read back from disk."""
    plates, cgs = by_number(plate_dir), by_number(cg_dir)
    mattes = by_number(matte_dir) if matte_dir else {}
    if not plates:
        raise RuntimeError("no video frames to layer onto: the plate folder is empty")
    missing = [k for k in sorted(plates) if k not in cgs]
    if missing:
        raise RuntimeError(f"the render has no frame {missing[0]} ({len(missing)} missing of {len(plates)}). Render the missing frames first; frames are never shifted to fill a gap.")
    m_off = 0
    if mattes:  # matte files may count from 0 while frames count from 1
        m_off = min(mattes) - min(plates)
    os.makedirs(out_dir, exist_ok=True)
    rng = np.random.default_rng(seed)
    rep = {"frames": len(plates), "plate_frames": len(plates), "cg_frames": len(cgs), "matte_frames": len(mattes), "matte_missing_frames": 0, "face": face,
           "face_overlap_px_max": 0, "face_overlap_frames": 0, "face_behind_px_max": 0, "person_changed_px_max": 0, "person_px_min": None,
           "cg_visible_min": 1.0, "cg_visible_max": 0.0, "cg_hidden_frames": 0, "cg_behind_person_share_max": 0.0}
    for n, k in enumerate(sorted(plates)):
        P = load(plates[k])
        H, W = P.shape[:2]
        C = load(cgs[k])
        if C.shape[:2] != (H, W):
            C = _resize(C, W, H)
        a = C[..., 3:4]
        rgb = C[..., :3] * cg_gain + cg_lift * a
        if grain > 0:
            rgb = rgb + rng.normal(0.0, grain, size=(H, W, 1)).astype(np.float32) * (a > 0.01)
        out = P[..., :3] * (1 - a) + np.clip(rgb, 0, 1) * a
        person = np.zeros((H, W), dtype=bool)
        m = np.zeros((H, W, 1), dtype=np.float32)
        if mattes:
            mp = mattes.get(k + m_off)
            if mp is None:
                rep["matte_missing_frames"] += 1
            else:
                M = load(mp)
                # a matte is either a grey picture (white = person) or a white picture whose alpha is the matte: both work
                mm = M[..., 0] * M[..., 3]
                if mm.shape != (H, W):
                    mm = _resize(mm, W, H)
                m = np.clip(mm * 2.0, 0, 1)[..., None].astype(np.float32)   # >= 0.5 becomes fully person
                person = m[..., 0] >= 1.0
                out = P[..., :3] * m + out * (1 - m)
                out[person] = P[..., :3][person]
        op = os.path.join(out_dir, f"c_{k:05d}.png")
        save(out, op)
        # ---- measure what was actually written
        back = load(op)[..., :3]
        changed = int((np.abs(np.round(back * 255) - np.round(P[..., :3] * 255)).max(axis=-1)[person] > 0).sum()) if person.any() else 0
        rep["person_changed_px_max"] = max(rep["person_changed_px_max"], changed)
        pc = int(person.sum())
        rep["person_px_min"] = pc if rep["person_px_min"] is None else min(rep["person_px_min"], pc)
        contrib = a[..., 0] * (1 - m[..., 0])           # how much of the render reaches the final pixel
        vis = contrib > 0.01
        drawn = a[..., 0] > 0.01
        if drawn.any():
            rep["cg_behind_person_share_max"] = max(rep["cg_behind_person_share_max"], round(float((drawn & person).sum()) / float(drawn.sum()), 4))
        share = float(vis.mean())
        rep["cg_visible_min"] = min(rep["cg_visible_min"], round(share, 5))
        rep["cg_visible_max"] = max(rep["cg_visible_max"], round(share, 5))
        if share < 0.0005:
            rep["cg_hidden_frames"] += 1
        if face:
            x, y, w, h = [int(round(v)) for v in face]
            x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
            # ERROR: render that can be SEEN inside the face box. Advice: render that passes behind the face (hidden by the matte).
            fo = int(vis[y0:y1, x0:x1].sum())
            rep["face_overlap_px_max"] = max(rep["face_overlap_px_max"], fo)
            if fo:
                rep["face_overlap_frames"] += 1
            rep["face_behind_px_max"] = max(rep["face_behind_px_max"], int(drawn[y0:y1, x0:x1].sum()) - fo)
        if n % 24 == 0:
            log(f"CAB comp {n + 1}/{len(plates)}")
    return rep
