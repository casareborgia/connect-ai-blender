# SPDX-License-Identifier: MIT
# Real 3D letters. Text in the scene is geometry: it takes light, throws shadows and cannot be cropped out.
import bpy
import math
import os
import sys
from mathutils import Vector
from ..core import recipe, ShotError, col, link, new_mesh_object, new_material, assign, setin, bevel, smooth, key, set_interp, ease, GOLD, GOLD_HI, IVORY
from .objects import ground
from .light import area


def needs_cjk(text):
    """'ko' if text contains Hangul, 'cjk' if Kana/Han, else None."""
    has_cjk = False
    for ch in str(text):
        cp = ord(ch)
        if 0xAC00 <= cp <= 0xD7A3 or 0x1100 <= cp <= 0x11FF or 0x3130 <= cp <= 0x318F:
            return "ko"
        if 0x3040 <= cp <= 0x30FF or 0x4E00 <= cp <= 0x9FFF:
            has_cjk = True
    return "cjk" if has_cjk else None


def find_cjk_font(script="ko", serif=False):
    """Best installed system font for Korean / CJK characters (Blender's built-in font and Libre Bodoni have Latin only)."""
    home = os.path.expanduser("~")
    if sys.platform == "darwin":
        user_fonts = [os.path.join(home, "Library", "Fonts"), "/Library/Fonts"]
        if script == "ko":
            names = (
                ["NotoSerifKR-Bold.otf", "NotoSerifKR-Regular.otf", "AppleMyungjo.ttf"]
                if serif
                else ["Pretendard-Bold.otf", "Pretendard-SemiBold.otf", "Pretendard-Regular.otf", "NotoSansKR-Bold.otf", "NotoSansKR-Regular.otf"]
            )
            cands = [os.path.join(d, n) for d in user_fonts for n in names]
            cands += (
                ["/System/Library/Fonts/Supplemental/AppleMyungjo.ttf", "/System/Library/Fonts/AppleSDGothicNeo.ttc", "/System/Library/Fonts/Supplemental/AppleGothic.ttf"]
                if serif
                else ["/System/Library/Fonts/AppleSDGothicNeo.ttc", "/System/Library/Fonts/Supplemental/AppleGothic.ttf", "/System/Library/Fonts/Supplemental/AppleMyungjo.ttf"]
            )
        else:
            cands = [
                "/System/Library/Fonts/Hiragino Sans GB.ttc",
                "/System/Library/Fonts/PingFang.ttc",
                "/System/Library/Fonts/Supplemental/Songti.ttc",
                "/System/Library/Fonts/AppleSDGothicNeo.ttc",
            ]
    elif sys.platform == "win32":
        win = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
        names = (["batang.ttc", "malgunbd.ttf", "malgun.ttf", "gulim.ttc"] if serif else ["malgunbd.ttf", "malgun.ttf", "gulim.ttc", "batang.ttc"]) if script == "ko" else ["msyh.ttc", "meiryo.ttc", "YuGothM.ttc", "simsun.ttc", "malgun.ttf"]
        cands = [os.path.join(win, n) for n in names]
    else:
        cands = [
            "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc" if serif else "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc" if serif else "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/nanum/NanumMyeongjoBold.ttf" if serif else "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
            "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansKR-Regular.ttf",
        ]
    for p in cands:
        if os.path.isfile(p):
            return p
    return None


def make_text(ctx, name, text, size=0.4, depth=0.06, bevel_depth=0.004, tracking=1.0, font=None, align="CENTER"):
    if not str(text).strip():
        raise ShotError("A text recipe got empty text. Give it the words to write.")
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = str(text)
    cu.size = size
    cu.extrude = depth / 2
    cu.bevel_depth = bevel_depth
    cu.bevel_resolution = 3
    cu.align_x = align
    cu.align_y = "BOTTOM_BASELINE" if hasattr(cu, "align_y") else "BOTTOM"
    try:
        cu.align_y = "BOTTOM_BASELINE"
    except Exception:
        pass
    cu.space_character = tracking
    try:
        cu.resolution_u = 8
    except Exception:
        pass
    f = font or ctx.spec.get("font") or os.environ.get("CAB_FONT")
    cjk = needs_cjk(text)
    if f and f != "brand":
        p = ctx.path(f)
        if not os.path.exists(p):
            raise ShotError(f'The font file "{f}" was not found. Give a .ttf or .otf path, or leave "font" out to use Blender\'s built-in font.')
        cu.font = bpy.data.fonts.load(p, check_existing=True)
    elif cjk:
        p = find_cjk_font(cjk, serif=(f == "brand"))
        if not p:
            raise ShotError('This text has Korean/CJK characters, which Blender\'s built-in font cannot draw, and no system CJK font was found. Pass "font": "/path/to/font.ttf".')
        cu.font = bpy.data.fonts.load(p, check_existing=True)
        note = f"Used system CJK font {os.path.basename(p)} so Korean/CJK characters render cleanly."
        if note not in ctx.notes:
            ctx.notes.append(note)
    elif f == "brand":
        # "brand" = Libre Bodoni (SIL OFL), the serif that ships with the kit in assets/fonts/
        p = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "assets", "fonts", "LibreBodoni.ttf"))
        if not os.path.exists(p):
            raise ShotError(f'The brand font file "{p}" was not found.')
        cu.font = bpy.data.fonts.load(p, check_existing=True)
    ob = link(bpy.data.objects.new(name, cu))
    return ob


def text_to_mesh(ob):
    """Font object -> mesh object (needed for cutting, physics and per-letter moves)."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    name = ob.name
    mw = ob.matrix_world.copy()
    cu = ob.data
    bpy.data.objects.remove(ob)
    try:
        bpy.data.curves.remove(cu)
    except Exception:
        pass
    mo = link(bpy.data.objects.new(name, me))
    mo.matrix_world = mw
    return mo


TXT = {"text": ["CONNECT AI LAB", "the words"], "size": [0.4, "letter height in metres"], "depth": [0.08, "thickness in metres"],
       "tracking": [1.08, "letter spacing; 1 = normal"], "font": [None, "path to a .ttf/.otf; default = the shot's font or Blender's built-in"],
       "at": [[0, 0, 0], "position; letters stand on the floor at z = 0"], "subject": [True, "the camera frames it"]}


@recipe("text/extruded", "Words as solid bevelled 3D letters standing on the floor.",
        dict(TXT, bevel=[0.004, "edge roundness in metres; catches the light"], mirrored=[True, "false = the words do not show up in mirror floors and other reflections"]))
def extruded(ctx, oid, text, size, depth, tracking, font, at, subject, bevel, mirrored):
    ob = make_text(ctx, oid, text, size, depth, bevel, tracking, font)
    if not mirrored:
        try:
            ob.visible_glossy = False
        except Exception:
            pass
    ob.rotation_euler = (math.radians(90), 0, 0)
    ob.location = (at[0], at[1], 0)
    ground(ob, at[2])
    ctx.brand.append(oid)
    return ctx.add(oid, ob, subject=subject)


@recipe("text/engraved", "Words cut into a slab, like a nameplate or a stone sign. The cut can be filled with a second colour.",
        dict(TXT, size=[0.16, "letter height in metres"], slab=[[1.9, 0.12, 0.55], "slab width, thickness, height in metres"],
             slab_color=["#0A0A0B", "slab colour"], fill=[GOLD, "colour inside the letters; empty = same as the slab"], cut=[0.012, "how deep the letters go"]))
def engraved(ctx, oid, text, size, depth, tracking, font, at, subject, slab, slab_color, fill, cut):
    w, t, h = slab
    s = new_mesh_object(oid, [(-w / 2, -t / 2, 0), (w / 2, -t / 2, 0), (w / 2, t / 2, 0), (-w / 2, t / 2, 0),
                              (-w / 2, -t / 2, h), (w / 2, -t / 2, h), (w / 2, t / 2, h), (-w / 2, t / 2, h)],
                        [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    tx = make_text(ctx, oid + "_cut", text, size, cut * 2, 0.0, tracking, font)
    tx.rotation_euler = (math.radians(90), 0, 0)
    tx.location = (0, -t / 2, h / 2 - size * 0.36)
    cutter = text_to_mesh(tx)
    m = s.modifiers.new("cab_engrave", "BOOLEAN")
    m.object = cutter
    m.operation = "DIFFERENCE"
    try:
        m.solver = "EXACT"
    except Exception:
        pass
    cutter.display_type = "WIRE"
    cutter.hide_render = True
    cutter.hide_viewport = True
    cutter.parent = s
    bevel(s, min(t, h) * 0.03, 3)
    mat, nt, bsdf, out = new_material(oid + "_slab")
    setin(bsdf, "Base Color", col(slab_color))
    setin(bsdf, "Roughness", 0.32)
    setin(bsdf, "Coat Weight", 0.4)
    assign(s, mat)
    if fill:
        tf = make_text(ctx, oid + "_fill", text, size, cut * 0.9, 0.0, tracking, font)
        tf.rotation_euler = (math.radians(90), 0, 0)
        tf.location = (0, -t / 2 + cut * 0.75, h / 2 - size * 0.36)
        fm, nt2, b2, o2 = new_material(oid + "_fillmat")
        setin(b2, "Base Color", col(fill))
        setin(b2, "Metallic", 1.0)
        setin(b2, "Roughness", 0.3)
        assign(tf, fm)
        tf.parent = s
        ctx.objects[oid + "_fill"] = tf
        ctx.brand.append(oid + "_fill")
    else:
        ctx.brand.append(oid)
    s.location = at
    return ctx.add(oid, s, subject=subject)


def letter_layout(ctx, text, size, depth, tracking, font):
    """Where each letter of a word sits when the word is set normally.
    -> ([(char, left edge x, width)], total width), measured from the drawn outlines, so spacing matches the whole word exactly."""
    text = str(text)
    probe = make_text(ctx, "cab_measure", text, size, depth, 0.0, tracking, font, align="LEFT")

    def width(body):
        probe.data.body = body
        bpy.context.view_layer.update()
        return probe.dimensions.x

    total = width(text.rstrip())
    out = []
    for i, ch in enumerate(text):
        if ch.isspace():
            continue
        w = width(ch)
        out.append((ch, width(text[:i + 1]) - w, w))
    cu = probe.data
    bpy.data.objects.remove(probe)
    bpy.data.curves.remove(cu)
    return out, total


def word_letters(ctx, oid, text, size, depth, tracking, font):
    """The whole word set once (so kerning and spacing are the font's own), then cut into one mesh per letter.
    Returns the letter objects left to right, or None if the pieces do not match the letters."""
    import bmesh
    want = sum(1 for ch in str(text) if not ch.isspace())
    whole = make_text(ctx, oid + "_word", text, size, depth, 0.003, tracking, font, align="CENTER")
    whole.rotation_euler = (math.radians(90), 0, 0)
    me_ob = text_to_mesh(whole)
    bpy.context.view_layer.update()
    mw = me_ob.matrix_world.copy()
    bm = bmesh.new()
    bm.from_mesh(me_ob.data)
    bm.transform(mw)
    bm.verts.ensure_lookup_table()
    # loose pieces
    seen, pieces = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, grp = [v], []
        seen.add(v.index)
        while stack:
            a = stack.pop()
            grp.append(a.index)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index)
                    stack.append(b)
        xs = [bm.verts[i].co.x for i in grp]
        pieces.append([min(xs), max(xs), set(grp)])
    pieces.sort(key=lambda p: p[0])
    groups = []
    for p in pieces:   # a piece whose middle lies inside the letter before it belongs to that letter (the dot of i, accents)
        mid = (p[0] + p[1]) / 2
        if groups and groups[-1][0] <= mid <= groups[-1][1]:
            g = groups[-1]
            g[0], g[1] = min(g[0], p[0]), max(g[1], p[1])
            g[2] |= p[2]
        else:
            groups.append(p)
    if len(groups) != want:
        bm.free()
        bpy.data.objects.remove(me_ob)
        return None
    out = []
    for k, (_, _, ids) in enumerate(groups):
        b2 = bm.copy()
        b2.verts.ensure_lookup_table()
        bmesh.ops.delete(b2, geom=[b2.verts[i] for i in range(len(b2.verts)) if i not in ids], context="VERTS")
        me = bpy.data.meshes.new(f"{oid}_{k}")
        b2.to_mesh(me)
        b2.free()
        for poly in me.polygons:
            poly.use_smooth = False
        out.append(link(bpy.data.objects.new(f"{oid}_{k}", me)))
    bm.free()
    bpy.data.objects.remove(me_ob)
    return out


def _letter(ctx, name, ch, size, depth, bevel_depth, tracking, font):
    """One letter as its own object, plus the x of its drawn left edge in its own space."""
    lo = make_text(ctx, name, ch, size, depth, bevel_depth, tracking, font, align="LEFT")
    bpy.context.view_layer.update()
    minx = min(c[0] for c in lo.bound_box)
    return lo, minx


@recipe("text/on-curve", "Words bent around a circle, like the lettering on a coin, a dial or a round sign.",
        dict(TXT, size=[0.14, "letter height in metres"], depth=[0.02, "thickness"], radius=[0.6, "circle radius in metres"], flat=[False, "true = lying on the floor, false = standing like a dial"],
             close=[False, "true = pick the radius so the words go exactly once around"], spin=[0.0, "turns over the shot; 0 = still"]))
def on_curve(ctx, oid, text, size, depth, tracking, font, at, subject, radius, flat, close, spin):
    letters, total = letter_layout(ctx, text, size, depth, tracking, font)
    if close:
        radius = (total + size * 0.6) / (2 * math.pi)
    ctx.facts["dial_radius"] = round(radius, 4)
    ring = link(bpy.data.objects.new(oid, None))
    for k, (ch, x0, w) in enumerate(letters):
        lo, minx = _letter(ctx, f"{oid}_{k}", ch, size, depth, 0.001, tracking, font)
        ang = (x0 + w / 2 - total / 2) / radius   # 0 = top of the dial, positive = clockwise as the camera sees it
        lo.parent = ring
        # the ring's own plane is XY with +Y = top; each letter is centred on its spot, its up pointing outward
        off = -(minx + w / 2)
        lo.location = (radius * math.sin(ang) + off * math.cos(ang), radius * math.cos(ang) - off * math.sin(ang), 0)
        lo.rotation_euler = (0, 0, -ang)
    holder = link(bpy.data.objects.new(oid + "_holder", None))
    ring.parent = holder
    if not flat:
        holder.rotation_euler = (math.radians(90), 0, 0)
        holder.location = (at[0], at[1], at[2] + radius + size * 1.1)
    else:
        holder.location = (at[0], at[1], at[2] + 0.002)
    if spin:
        set_interp("LINEAR")
        ring.keyframe_insert("rotation_euler", frame=ctx.f0)
        ring.rotation_euler = (0, 0, -2 * math.pi * spin)
        ring.keyframe_insert("rotation_euler", frame=ctx.f1 + 1)
        set_interp("BEZIER")
    ctx.brand.append(oid)
    return ctx.add(oid, ring, subject=subject)


@recipe("text/build-reveal", "Letters rise out of the floor one after another until the word stands complete.",
        dict(TXT, stagger=[0.07, "seconds between letters"], rise=[0.5, "seconds each letter takes"], start=[0.2, "seconds before the first letter"]))
def build_reveal(ctx, oid, text, size, depth, tracking, font, at, subject, stagger, rise, start):
    holder = link(bpy.data.objects.new(oid, None))
    parts = word_letters(ctx, oid, text, size, depth, tracking, font)
    if parts is None:   # the outlines did not split into one piece per letter: place letters one by one
        letters, total = letter_layout(ctx, text, size, depth, tracking, font)
        parts = []
        for k, (ch, x0, w) in enumerate(letters):
            lo, minx = _letter(ctx, f"{oid}_{k}", ch, size, depth, 0.003, tracking, font)
            lo.rotation_euler = (math.radians(90), 0, 0)
            lo.location = (x0 - total / 2 - minx, 0, 0)
            parts.append(lo)
    letters = parts
    set_interp("LINEAR")
    for k, lo in enumerate(parts):
        lo.parent = holder
        fa = ctx.f0 + (start + k * stagger) * ctx.fps
        n = max(2, int(rise * ctx.fps))
        for j in range(n + 1):
            u = ease(j / n, "out")
            lo.location.z = -size * 1.15 * (1 - u)
            lo.keyframe_insert("location", index=2, frame=fa + j)
        lo.location.z = -size * 1.15
        lo.keyframe_insert("location", index=2, frame=ctx.f0)
        lo.location.z = 0
    set_interp("BEZIER")
    holder.location = at
    ctx.brand.append(oid)
    ctx.facts["settle_frame"] = int(ctx.f0 + (start + len(letters) * stagger + rise) * ctx.fps)
    ctx.bounds_frame = ctx.f1
    return ctx.add(oid, holder, subject=subject)


@recipe("text/sign-board", "A lit sign: raised letters on a dark panel with a warm light washing up from behind them.",
        dict(TXT, size=[0.2, "letter height in metres"], depth=[0.05, "letter thickness"], panel=["#0B0B0C", "panel colour"],
             letters=[IVORY, "letter colour"], glow=[GOLD_HI, "backlight colour"], glow_power=[1.0, "backlight strength"],
             lit_letters=[0.0, "make the letters themselves shine (0 = off, 2 = a lit shop sign that reads from far away)"], at=[[0, 0, 0.9], "centre of the sign"]))
def sign_board(ctx, oid, text, size, depth, tracking, font, at, subject, panel, letters, glow, glow_power, lit_letters):
    tx = make_text(ctx, oid + "_letters", text, size, depth, 0.002, tracking, font)
    tx.rotation_euler = (math.radians(90), 0, 0)
    bpy.context.view_layer.update()
    w = tx.dimensions.x + size * 1.6
    h = size * 2.6
    t = size * 0.18
    p = new_mesh_object(oid, [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, t, -h / 2), (-w / 2, t, -h / 2),
                              (-w / 2, 0, h / 2), (w / 2, 0, h / 2), (w / 2, t, h / 2), (-w / 2, t, h / 2)],
                        [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    bevel(p, t * 0.2, 3)
    pm, nt, bsdf, out = new_material(oid + "_panel")
    setin(bsdf, "Base Color", col(panel))
    setin(bsdf, "Roughness", 0.5)
    assign(p, pm)
    gap = size * 0.14
    tx.parent = p
    tx.location = (0, -gap - depth / 2, -size * 0.36)
    lm, nt2, b2, o2 = new_material(oid + "_lettermat")
    setin(b2, "Base Color", col(letters))
    setin(b2, "Roughness", 0.35)
    if lit_letters > 0:
        setin(b2, "Emission Color", col(letters))
        setin(b2, "Emission Strength", lit_letters)
    assign(tx, lm)
    p.location = at
    bpy.context.view_layer.update()
    # the halo: a strip light tucked behind the letters, facing the panel
    L = bpy.data.lights.new(oid + "_halo", "AREA")
    L.shape = "RECTANGLE"
    L.size = tx.dimensions.x
    L.size_y = size * 0.8
    L.energy = 70 * glow_power * tx.dimensions.x * size   # by lit area, so a small sign glows like a big one
    L.color = col(glow)[:3]
    lo = link(bpy.data.objects.new(oid + "_halo", L))
    lo.parent = p
    lo.location = (0, -gap * 0.5, 0)
    lo.rotation_euler = (math.radians(-90), 0, 0)
    ctx.facts["lights"] += 1
    ctx.objects[oid + "_letters"] = tx
    ctx.brand.append(oid + "_letters")
    return ctx.add(oid, p, subject=subject)
