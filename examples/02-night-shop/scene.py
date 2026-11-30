# SPDX-License-Identifier: MIT
# A rainy-night shop on a black plinth, made from numbers only: wet street with puddles, a lit shop with your sign in
# gold letters, a lamp, a vending machine, a parked car, an apartment above. Our own code, inspired by the
# miniature dioramas of JiaYang-BUAA/blender-code-dioramas (MIT): no code or files copied from it.
import math

from cab import make as M


def build(ctx, sign="CONNECT AI LAB", sub="AI CAFE  ·  OPEN 24 HOURS", blade="AI", seed=3):
    r = M.rng(seed)
    made = {}
    gold = M.mat("gold_emit", M.GOLD, rough=0.25, metal=1.0, emit=M.GOLD_LIGHT, power=7.0)
    gold_trim = M.mat("gold_trim", M.GOLD, rough=0.22, metal=1.0)
    ivory_emit = M.mat("ivory_emit", M.IVORY, rough=0.4, emit=M.IVORY, power=2.2)
    plinth = M.mat("plinth", "#0D0D0F", rough=0.35, coat=0.4)
    asphalt = M.rough_noise(M.mat("asphalt", "#121316", rough=0.2, coat=0.6), lo=0.03, hi=0.42, scale=3.5)
    puddle = M.mat("puddle", "#050607", rough=0.015, coat=1.0)
    paving = M.rough_noise(M.mat("paving", "#3A3B3F", rough=0.3, coat=0.5), lo=0.08, hi=0.5, scale=9)
    curb = M.mat("curb", "#56575B", rough=0.45)
    wall = M.mat("wall", "#1C1C20", rough=0.7)
    wall2 = M.mat("wall2", "#26262B", rough=0.75)
    trim = M.mat("trim", "#08080A", rough=0.4, metal=0.6)
    glass = M.mat("glass", "#BFD3E6", rough=0.02, transmission=1.0, ior=1.45, alpha=1.0)
    interior = M.mat("interior", "#FFE3BE", rough=0.6, emit="#FFD7A0", power=3.2)
    win_warm = M.mat("win_warm", "#FFCF8A", rough=0.5, emit="#FFC274", power=2.4)
    win_dark = M.mat("win_dark", "#0E1118", rough=0.08, coat=1.0)
    lamp_glow = M.mat("lamp_glow", "#FFD9A0", emit="#FFC67A", power=30.0)
    vend = M.mat("vend", "#DDEBFF", emit="#CFE2FF", power=4.0)
    vend_body = M.mat("vend_body", "#7A1E1E", rough=0.35, coat=0.6)
    car_paint = M.mat("car_paint", "#0B0C10", rough=0.18, metal=0.7, coat=1.0)
    tyre = M.mat("tyre", "#0A0A0A", rough=0.8)
    tail = M.mat("tail", "#FF2A1A", emit="#FF2A1A", power=12.0)
    head = M.mat("head", "#FFF3DA", emit="#FFF3DA", power=18.0)
    line = M.mat("line", "#D8D2C4", rough=0.5)
    metal = M.mat("metal", "#3A3C40", rough=0.35, metal=0.9)

    W, D = 7.2, 5.0          # plinth footprint
    # plinth: black stone with a thin gold line under the street, like a display piece
    made["plinth"] = M.box("plinth", (W + 0.3, D + 0.3, 0.6), (0, 0, -0.32), plinth, bevel=0.02)
    M.box("gold_line", (W + 0.32, D + 0.32, 0.025), (0, 0, -0.035), gold_trim)
    M.box("street", (W, 2.3, 0.04), (0, -D / 2 + 1.15, 0.0), asphalt)
    for i in range(7):  # lane dashes
        M.box(f"dash{i}", (0.45, 0.07, 0.006), (-W / 2 + 0.6 + i * 1.0, -1.45, 0.022), line)
    for (x, y, rx, ry) in [(-1.7, -1.0, 0.75, 0.32), (1.4, -1.8, 0.55, 0.25), (2.7, -0.95, 0.4, 0.18), (-2.9, -2.0, 0.45, 0.2)]:
        M.disc(f"puddle{x}", rx, ry, (x, y, 0.024), puddle)
    M.box("sidewalk", (W, 0.9, 0.12), (0, -D / 2 + 2.3 + 0.45, 0.04), paving)
    M.box("curb", (W, 0.1, 0.14), (0, -D / 2 + 2.32, 0.05), curb)
    yb = -D / 2 + 3.2      # building front line
    M.box("lot", (W, D - 3.2, 0.12), (0, yb + (D - 3.2) / 2, 0.04), paving)

    # --- the shop ------------------------------------------------------------------------------------------------
    sx0, sx1, h1 = -2.0, 1.5, 2.9
    sw = sx1 - sx0
    cx = (sx0 + sx1) / 2
    depth = 1.6
    M.box("shop_back", (sw, 0.12, h1), (cx, yb + depth, h1 / 2 + 0.1), wall)
    M.box("shop_side_l", (0.14, depth, h1), (sx0, yb + depth / 2, h1 / 2 + 0.1), wall)
    M.box("shop_side_r", (0.14, depth, h1), (sx1, yb + depth / 2, h1 / 2 + 0.1), wall)
    M.box("shop_floor", (sw, depth, 0.05), (cx, yb + depth / 2, 0.12), M.mat("floor_in", "#C9C2B6", rough=0.25, coat=0.4))
    M.box("shop_ceiling", (sw, depth, 0.1), (cx, yb + depth / 2, h1 + 0.1), wall)
    M.box("interior_glow", (sw - 0.3, 0.02, h1 - 0.5), (cx, yb + depth - 0.08, h1 / 2 + 0.25), interior)
    M.box("ceiling_panel", (sw - 0.5, depth - 0.5, 0.02), (cx, yb + depth / 2, h1 + 0.03), M.mat("panel", "#FFFFFF", emit="#FFF4E2", power=6.0))
    # shelves with goods
    for row in range(3):
        y = yb + 0.55 + row * 0.33
        M.box(f"shelf{row}", (sw - 1.2, 0.22, 0.03), (cx - 0.2, y, 0.95), metal)
        for k in range(14):
            for lvl, z in enumerate((0.35, 0.95, 1.45)):
                if r.random() < 0.15:
                    continue
                c = r.choice(["#C8452F", "#E3B341", "#3E7CB8", "#F2EEE6", "#2F8A5B", "#D6892A", "#8E3B7A"])
                hgt = r.uniform(0.12, 0.26)
                M.box(f"good{row}_{k}_{lvl}", (0.11, 0.12, hgt), (sx0 + 0.75 + k * 0.155, y, z + hgt / 2 + 0.02), M.mat("good" + c, c, rough=0.45, coat=0.3))
        for lvl, z in enumerate((0.35, 1.45)):
            M.box(f"shelf{row}_{lvl}", (sw - 1.2, 0.22, 0.03), (cx - 0.2, y, z), metal)
    M.box("counter", (0.9, 0.45, 0.95), (sx1 - 0.65, yb + 0.45, 0.6), M.mat("counter", "#2A211A", rough=0.4, coat=0.5))
    M.box("counter_top", (0.95, 0.5, 0.04), (sx1 - 0.65, yb + 0.45, 1.09), gold_trim)
    # front: glass, mullions, door
    M.box("glass_front", (sw - 0.1, 0.02, 2.05), (cx, yb + 0.02, 1.2), glass)
    for i in range(5):
        M.box(f"mullion{i}", (0.05, 0.06, 2.1), (sx0 + 0.05 + i * (sw - 0.1) / 4, yb, 1.2), trim)
    M.box("sill", (sw + 0.1, 0.12, 0.12), (cx, yb, 0.16), trim)
    # fascia with the sign
    M.box("fascia", (sw + 0.2, 0.32, 0.62), (cx, yb - 0.08, h1 - 0.2 + 0.1), M.mat("fascia", "#060607", rough=0.3, coat=0.8))
    M.box("fascia_line", (sw + 0.22, 0.34, 0.02), (cx, yb - 0.08, h1 - 0.52 + 0.1), gold_trim)
    made["sign"] = M.text("sign", sign, 0.36, (cx, yb - 0.25, h1 - 0.14 + 0.1), gold, depth=0.03, bevel=0.003, tracking=1.08)
    M.text("sign_sub", sub, 0.085, (cx, yb - 0.25, h1 - 0.42 + 0.1), ivory_emit, depth=0.005, bevel=0.0, tracking=1.3)
    # awning
    aw = M.box("awning", (sw + 0.1, 0.7, 0.04), (cx, yb - 0.4, h1 - 0.62 + 0.1), M.mat("awning", "#111114", rough=0.3, coat=0.6))
    aw.rotation_euler.x = math.radians(-8)
    # blade sign on the corner
    bx = sx0 - 0.02
    M.box("blade", (0.08, 0.42, 1.25), (bx - 0.05, yb - 0.32, h1 + 0.25), M.mat("blade", "#060607", rough=0.3))
    for i, ch in enumerate(blade):
        M.text(f"blade_{i}", ch, 0.32, (bx - 0.1, yb - 0.32, h1 + 0.58 - i * 0.42), gold, depth=0.02, facing="-X")
        M.text(f"blade_b{i}", ch, 0.32, (bx + 0.0, yb - 0.32, h1 + 0.58 - i * 0.42), gold, depth=0.02, facing="+X")
    M.point("blade_light", (bx - 0.4, yb - 0.32, h1 + 0.3), 18, M.GOLD_LIGHT, 0.2, glossy=False)

    # --- apartment above --------------------------------------------------------------------------------------------
    h2 = 2.4
    z2 = h1 + 0.15
    M.box("apt", (sw + 0.1, depth + 0.3, h2), (cx, yb + depth / 2 + 0.15, z2 + h2 / 2), wall2)
    M.box("apt_cornice", (sw + 0.3, depth + 0.5, 0.12), (cx, yb + depth / 2 + 0.15, z2 + h2 + 0.06), trim)
    lit = [1, 0, 1, 0, 0, 1]
    for k in range(3):
        for j in range(2):
            on = lit[k * 2 + j]
            x = sx0 + 0.6 + k * (sw - 1.2) / 2
            z = z2 + 0.55 + j * 1.05
            M.box(f"aptwin{k}{j}", (0.7, 0.04, 0.62), (x, yb - 0.02, z), win_warm if on else win_dark)
            M.box(f"aptwinf{k}{j}", (0.78, 0.06, 0.06), (x, yb - 0.08, z - 0.34), trim)
            if on:
                M.box(f"balc{k}{j}", (0.84, 0.22, 0.03), (x, yb - 0.13, z - 0.33), metal)
                M.box(f"rail{k}{j}", (0.84, 0.02, 0.24), (x, yb - 0.24, z - 0.2), metal)
    for k in range(2):
        M.box(f"ac{k}", (0.5, 0.3, 0.38), (sx0 + 0.35 + k * 2.75, yb - 0.17, z2 + 0.25), M.mat("ac", "#BDBDB8", rough=0.5))
    M.box("tank", (0.6, 0.6, 0.5), (sx1 - 0.6, yb + depth - 0.2, z2 + h2 + 0.37), metal)
    # --- neighbour on the right: a taller dark block with a few lit windows ----------------------------------------
    nx0, nx1 = 1.75, 3.5
    nh = 5.6
    made["tower"] = M.box("nb", (nx1 - nx0, depth + 0.5, nh), ((nx0 + nx1) / 2, yb + depth / 2 + 0.25, nh / 2 + 0.1), M.mat("nb", "#141418", rough=0.6))
    for j in range(4):
        for k in range(2):
            on = r.random() < 0.45
            M.box(f"nbw{j}{k}", (0.5, 0.03, 0.75), (nx0 + 0.5 + k * 0.75, yb - 0.01, 0.9 + j * 1.2), win_warm if on else win_dark)
    # --- street things -------------------------------------------------------------------------------------------------
    lx, ly = -3.0, -0.35
    M.cyl("lamp_pole", 0.045, 3.6, (lx, ly, 1.9), metal)
    arm = M.cyl("lamp_arm", 0.03, 0.9, (lx + 0.42, ly, 3.68), metal, axis="X")
    M.box("lamp_head", (0.34, 0.16, 0.07), (lx + 0.86, ly, 3.64), metal)
    M.box("lamp_lens", (0.3, 0.13, 0.01), (lx + 0.86, ly, 3.6), lamp_glow)
    M.spot("lamp_spot", (lx + 0.86, ly, 3.55), (lx + 1.0, ly - 0.4, 0.0), 420, "#FFC67A", angle=95, blend=0.6, radius=0.12)
    # vending machine
    vx = 1.95
    M.box("vend_body", (0.62, 0.55, 1.7), (vx + 0.35, yb - 0.32, 0.95), vend_body, bevel=0.01)
    M.box("vend_front", (0.52, 0.02, 1.05), (vx + 0.35, yb - 0.6, 1.15), vend)
    M.point("vend_light", (vx + 0.35, yb - 0.95, 1.1), 22, "#CFE2FF", 0.3, glossy=False)
    # bench + bins
    M.box("bench", (0.9, 0.3, 0.05), (-0.6, yb - 0.55, 0.52), M.mat("wood", "#5B3A22", rough=0.5))
    for dx in (-0.4, 0.4):
        M.box(f"benchleg{dx}", (0.04, 0.26, 0.4), (-0.6 + dx, yb - 0.55, 0.3), metal)
    # utility pole and wires
    px, py = 3.35, -0.35
    M.cyl("upole", 0.07, 5.8, (px, py, 3.0), M.mat("pole", "#2A2A2C", rough=0.7))
    M.box("crossarm", (0.8, 0.06, 0.06), (px, py, 5.5), M.mat("pole", "#2A2A2C"))
    # parked car (simple shapes, clearly a toy-scale model in a diorama)
    cxr, cyr = 0.6, -1.0
    M.box("car_body", (1.75, 0.74, 0.34), (cxr, cyr, 0.36), car_paint, bevel=0.06)
    M.box("car_cabin", (0.95, 0.66, 0.3), (cxr - 0.1, cyr, 0.66), car_paint, bevel=0.07)
    M.box("car_glass", (0.97, 0.67, 0.2), (cxr - 0.1, cyr, 0.68), M.mat("carglass", "#05070A", rough=0.02, coat=1.0))
    for dx in (-0.55, 0.55):
        for dy in (-0.37, 0.37):
            M.cyl(f"wheel{dx}{dy}", 0.16, 0.12, (cxr + dx, cyr + dy, 0.18), tyre, axis="Y")
    for dy in (-0.25, 0.25):
        M.box(f"tail{dy}", (0.02, 0.12, 0.05), (cxr + 0.88, cyr + dy, 0.42), tail)
        M.box(f"head{dy}", (0.02, 0.14, 0.05), (cxr - 0.88, cyr + dy, 0.42), head)
    M.spot("headbeam", (cxr - 0.9, cyr, 0.42), (cxr - 3.0, cyr - 0.2, 0.0), 120, "#FFF3DA", angle=50, blend=0.7, radius=0.05)
    M.point("tailglow", (cxr + 1.0, cyr, 0.42), 6, "#FF2A1A", 0.15, glossy=False)

    # --- light -----------------------------------------------------------------------------------------------------
    M.world("#040507", 1.0, light_color="#22334F", light_strength=0.9)
    M.sun("moon", (55, -10, -150), 1.6, "#9FB8FF", angle=4)
    M.area("shop_spill", (cx, yb + 0.6, 2.2), (cx, yb - 1.8, 0.0), 260, "#FFD3A0", size=sw - 0.4, size_y=0.6, glossy=False)
    M.area("fill_cool", (-7, -8, 5), (0, 0, 2.0), 900, "#7FA4FF", size=7, glossy=False)
    M.area("rim_back", (3, 7, 7), (0, 0, 2.0), 1400, "#9FB8FF", size=5)
    M.area("rim_left", (-7, 4, 4), (0, 0, 2.0), 700, "#D6892A", size=4, glossy=False)
    ctx.facts["lights"] += 8
    return made
