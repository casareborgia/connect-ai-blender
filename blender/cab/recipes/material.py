# SPDX-License-Identifier: MIT
# Materials built from shader nodes. Use them as a step ({"use": "material/glass", "to": "ball"})
# or inline on any object step ("material": "material/glass").
import bpy
import math
import os
from ..core import recipe, ShotError, col, new_material, assign, setin, GOLD, GOLD_HI, IVORY


def _targets(ctx, to):
    ids = [to] if isinstance(to, str) else list(to or [])
    if not ids:
        raise ShotError('A material step needs "to": the id (or list of ids) to paint.')
    return [ctx.get(i) for i in ids]


def _apply(ctx, to, mat):
    for ob in _targets(ctx, to):
        assign(ob, mat)
    return None


def _bump(nt, bsdf, height_socket, strength=0.2, distance=0.01):
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = distance
    nt.links.new(height_socket, b.inputs["Height"])
    nt.links.new(b.outputs[0], bsdf.inputs["Normal"])
    return b


def _objcoord(nt, scale):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale if isinstance(scale, (list, tuple)) else (scale, scale, scale)
    nt.links.new(tc.outputs["Object"], mp.inputs[0])
    return mp.outputs[0]


TO = {"to": [None, "id or list of ids to paint"]}


@recipe("material/brushed-gold", "Deep orange gold with fine brushing lines: the CONNECT AI LAB brand metal.",
        dict(TO, color=[GOLD, "gold colour"], roughness=[0.26, "0.1 polished, 0.5 satin"], brush=[0.5, "strength of the brushing lines, 0 = polished"]))
def brushed_gold(ctx, oid, to, color, roughness, brush):
    mat, nt, bsdf, out = new_material(oid)
    setin(bsdf, "Base Color", col(color))
    setin(bsdf, "Metallic", 1.0)
    setin(bsdf, "Roughness", roughness)
    if brush > 0:
        setin(bsdf, "Anisotropic", min(1.0, 0.6 * brush + 0.2))
        v = _objcoord(nt, (1.5, 1.5, 260.0))
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 40.0
        nz.inputs["Detail"].default_value = 6.0
        nt.links.new(v, nz.inputs["Vector"])
        _bump(nt, bsdf, nz.outputs[0], 0.06 * brush, 0.002)
    return _apply(ctx, to, mat)


@recipe("material/satin-black", "Soft black with a clear coat: reads as expensive plastic or lacquer, never as a hole in the picture.",
        dict(TO, color=["#070708", "base colour"], roughness=[0.42, "base roughness"], coat=[0.6, "clear coat amount"]))
def satin_black(ctx, oid, to, color, roughness, coat):
    mat, nt, bsdf, out = new_material(oid)
    setin(bsdf, "Base Color", col(color))
    setin(bsdf, "Roughness", roughness)
    setin(bsdf, "Coat Weight", coat)
    setin(bsdf, "Coat Roughness", 0.08)
    return _apply(ctx, to, mat)


@recipe("material/glass", "Clear or tinted glass with real refraction.",
        dict(TO, color=["#FFFFFF", "tint"], roughness=[0.0, "0 clear, 0.3 frosted"], ior=[1.45, "bending strength; glass 1.45, water 1.33, diamond 2.4"]))
def glass(ctx, oid, to, color, roughness, ior):
    mat, nt, bsdf, out = new_material(oid)
    setin(bsdf, "Base Color", col(color))
    setin(bsdf, "Roughness", roughness)
    setin(bsdf, "IOR", ior)
    setin(bsdf, "Transmission Weight", 1.0)
    return _apply(ctx, to, mat)


@recipe("material/ceramic", "Glazed ivory ceramic: soft body colour under a hard shiny glaze.",
        dict(TO, color=[IVORY, "glaze colour"], roughness=[0.5, "body roughness"]))
def ceramic(ctx, oid, to, color, roughness):
    mat, nt, bsdf, out = new_material(oid)
    setin(bsdf, "Base Color", col(color))
    setin(bsdf, "Roughness", roughness)
    setin(bsdf, "Subsurface Weight", 0.15)
    setin(bsdf, "Subsurface Radius", (0.02, 0.012, 0.008))
    setin(bsdf, "Coat Weight", 1.0)
    setin(bsdf, "Coat Roughness", 0.03)
    return _apply(ctx, to, mat)


@recipe("material/marble", "Marble drawn by noise: a base stone colour with veins running through the whole block.",
        dict(TO, color=["#0C0C0E", "stone colour"], vein=[GOLD_HI, "vein colour"], scale=[2.2, "vein size; higher = finer"], roughness=[0.14, "polish"],
             vein_metal=[1.0, "1 = gold/metal veins, 0 = stone veins"]))
def marble(ctx, oid, to, color, vein, scale, roughness, vein_metal):
    mat, nt, bsdf, out = new_material(oid)
    v = _objcoord(nt, scale)
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 1.6
    n1.inputs["Detail"].default_value = 8.0
    n1.inputs["Roughness"].default_value = 0.62
    try:
        n1.inputs["Distortion"].default_value = 1.3
    except Exception:
        pass
    nt.links.new(v, n1.inputs["Vector"])
    # thin veins = where the noise crosses 0.5
    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "SUBTRACT"
    m1.inputs[1].default_value = 0.5
    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "ABSOLUTE"
    m3 = nt.nodes.new("ShaderNodeMapRange")
    m3.inputs["From Min"].default_value = 0.0
    m3.inputs["From Max"].default_value = 0.035
    m3.inputs["To Min"].default_value = 1.0
    m3.inputs["To Max"].default_value = 0.0
    nt.links.new(n1.outputs[0], m1.inputs[0])
    nt.links.new(m1.outputs[0], m2.inputs[0])
    nt.links.new(m2.outputs[0], m3.inputs["Value"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = col(color)
    mix.inputs["B"].default_value = col(vein)
    nt.links.new(m3.outputs["Result"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    if vein_metal > 0:
        vm = nt.nodes.new("ShaderNodeMath")
        vm.operation = "MULTIPLY"
        vm.inputs[1].default_value = float(vein_metal)
        nt.links.new(m3.outputs["Result"], vm.inputs[0])
        nt.links.new(vm.outputs[0], bsdf.inputs["Metallic"])
    setin(bsdf, "Roughness", roughness)
    setin(bsdf, "Coat Weight", 0.5)
    setin(bsdf, "Coat Roughness", 0.05)
    return _apply(ctx, to, mat)


@recipe("material/concrete", "Cast concrete: grey, a little uneven, with small pits.",
        dict(TO, color=["#5E5C58", "colour"], scale=[6.0, "grain size; higher = finer"], bump=[0.5, "depth of the surface relief"]))
def concrete(ctx, oid, to, color, scale, bump):
    mat, nt, bsdf, out = new_material(oid)
    v = _objcoord(nt, scale)
    big = nt.nodes.new("ShaderNodeTexNoise")
    big.inputs["Scale"].default_value = 1.2
    big.inputs["Detail"].default_value = 10.0
    fine = nt.nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 42.0
    fine.inputs["Detail"].default_value = 4.0
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 28.0
    for n in (big, fine, vor):
        nt.links.new(v, n.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    c = col(color)
    mix.inputs["A"].default_value = (c[0] * 0.72, c[1] * 0.72, c[2] * 0.72, 1)
    mix.inputs["B"].default_value = (min(1, c[0] * 1.25), min(1, c[1] * 1.25), min(1, c[2] * 1.25), 1)
    nt.links.new(big.outputs[0], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    setin(bsdf, "Roughness", 0.82)
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    pit = nt.nodes.new("ShaderNodeMapRange")
    pit.inputs["From Min"].default_value = 0.0
    pit.inputs["From Max"].default_value = 0.08
    nt.links.new(vor.outputs["Distance"], pit.inputs["Value"])
    nt.links.new(fine.outputs[0], add.inputs[0])
    nt.links.new(pit.outputs["Result"], add.inputs[1])
    _bump(nt, bsdf, add.outputs[0], 0.35 * bump, 0.01)
    return _apply(ctx, to, mat)


@recipe("material/car-paint", "Metallic paint under a thick clear coat, with tiny flakes that sparkle as the light moves.",
        dict(TO, color=["#7A1410", "paint colour"], flakes=[0.5, "flake strength"], roughness=[0.35, "base roughness under the coat"]))
def car_paint(ctx, oid, to, color, flakes, roughness):
    mat, nt, bsdf, out = new_material(oid)
    setin(bsdf, "Base Color", col(color))
    setin(bsdf, "Metallic", 0.85)
    setin(bsdf, "Roughness", roughness)
    setin(bsdf, "Coat Weight", 1.0)
    setin(bsdf, "Coat Roughness", 0.03)
    if flakes > 0:
        v = _objcoord(nt, 900.0)
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 1.0
        nt.links.new(v, vor.inputs["Vector"])
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = 0.12 * flakes
        b.inputs["Distance"].default_value = 0.001
        nt.links.new(vor.outputs["Color"], b.inputs["Height"])
        nt.links.new(b.outputs[0], bsdf.inputs["Normal"])
    return _apply(ctx, to, mat)


@recipe("material/hologram-wire", "The object turns into its own wireframe: thin lit edges, see-through faces. The real-to-data look.",
        dict(TO, color=[GOLD_HI, "line colour"], glow=[4.0, "line brightness"], thickness=[0.004, "line width in metres"], face=[0.04, "how much of the faces stays visible, 0 to 1"]))
def hologram_wire(ctx, oid, to, color, glow, thickness, face):
    mat, nt, bsdf, out = new_material(oid)
    wire = nt.nodes.new("ShaderNodeWireframe")
    wire.use_pixel_size = False
    wire.inputs[0].default_value = thickness
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = col(color)
    em.inputs["Strength"].default_value = glow
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    fem = nt.nodes.new("ShaderNodeEmission")
    fem.inputs["Color"].default_value = col(color)
    fem.inputs["Strength"].default_value = glow * 0.25
    fmix = nt.nodes.new("ShaderNodeMixShader")
    fmix.inputs[0].default_value = face
    nt.links.new(tr.outputs[0], fmix.inputs[1])
    nt.links.new(fem.outputs[0], fmix.inputs[2])
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(wire.outputs[0], mix.inputs[0])
    nt.links.new(fmix.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    for ob in _targets(ctx, to):
        assign(ob, mat)
        try:
            ob.visible_shadow = False
        except Exception:
            pass
    return None


@recipe("material/clay", "Plain matte clay for checking shape and light before any colour goes on.",
        dict(TO, color=["#B8B2A8", "clay colour"]))
def clay(ctx, oid, to, color):
    mat, nt, bsdf, out = new_material(oid)
    setin(bsdf, "Base Color", col(color))
    setin(bsdf, "Roughness", 0.75)
    setin(bsdf, "Specular IOR Level", 0.3)
    return _apply(ctx, to, mat)


def find_maps(folder):
    """Find the texture maps of one PBR set in a folder (Poly Haven and most CC0 sites name them like this)."""
    want = {"color": ("diff", "albedo", "basecolor", "base_color", "_col", "color"), "rough": ("rough",), "normal": ("nor_gl", "normal_gl", "normalgl", "nor", "normal"),
            "disp": ("disp", "height"), "metal": ("metal",), "arm": ("_arm",)}
    out = {}
    files = []
    for root, _, fs in os.walk(folder):
        files += [os.path.join(root, f) for f in fs if f.lower().endswith((".png", ".jpg", ".jpeg", ".exr", ".tif", ".tiff", ".webp"))]
    for k, keys in want.items():
        for key in keys:
            hit = [f for f in files if key in os.path.basename(f).lower() and "nor_dx" not in os.path.basename(f).lower()]
            if hit:
                hit.sort(key=lambda f: (not f.lower().endswith((".jpg", ".png")), len(f)))
                out[k] = hit[0]
                break
    return out


@recipe("material/pbr-textures", "A photo-scanned surface from a folder of texture maps (colour, roughness, normal).",
        dict(TO, folder=["", "folder with the maps of one material (CC0 ones: Poly Haven, ambientCG)"], scale=[1.0, "tiling; 2 = twice as many repeats"],
             bump=[1.0, "normal map strength"]),
        wraps="Principled BSDF + image textures · Poly Haven / ambientCG texture sets (CC0)")
def pbr_textures(ctx, oid, to, folder, scale, bump):
    p = ctx.path(folder)
    if not folder or not os.path.isdir(p):
        raise ShotError(f'material/pbr-textures needs "folder": a folder with texture maps. "{folder}" was not found. Run "assets material" to list the ones in your library.')
    maps = find_maps(p)
    if "color" not in maps:
        raise ShotError(f'No colour map (a file with "diff", "albedo" or "color" in its name) was found in {folder}.')
    mat, nt, bsdf, out = new_material(oid)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs["Object"], mp.inputs[0])

    def tex(path, data=False):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(path, check_existing=True)
        n.projection = "BOX"
        n.projection_blend = 0.25
        if data:
            try:
                n.image.colorspace_settings.name = "Non-Color"
            except Exception:
                pass
        nt.links.new(mp.outputs[0], n.inputs[0])
        return n

    nt.links.new(tex(maps["color"]).outputs[0], bsdf.inputs["Base Color"])
    if "rough" in maps:
        nt.links.new(tex(maps["rough"], True).outputs[0], bsdf.inputs["Roughness"])
    elif "arm" in maps:
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(tex(maps["arm"], True).outputs[0], sep.inputs[0])
        nt.links.new(sep.outputs[1], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs[2], bsdf.inputs["Metallic"])
    if "metal" in maps:
        nt.links.new(tex(maps["metal"], True).outputs[0], bsdf.inputs["Metallic"])
    if "normal" in maps:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = bump
        nt.links.new(tex(maps["normal"], True).outputs[0], nm.inputs["Color"])
        nt.links.new(nm.outputs[0], bsdf.inputs["Normal"])
    ctx.facts.setdefault("assets", []).append({"file": os.path.basename(p), "use": "textures", "maps": sorted(maps)})
    return _apply(ctx, to, mat)
