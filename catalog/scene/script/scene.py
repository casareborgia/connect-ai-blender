# SPDX-License-Identifier: MIT
# The smallest scene/script: build(ctx, **args) makes objects with plain bpy (or cab.make) and returns them by id.
from cab import make as M


def build(ctx, rows=5, color="#D6892A"):
    gold = M.mat("steps_gold", color, rough=0.25, metal=1.0)
    made = {}
    for i in range(int(rows)):
        made[f"step{i}"] = M.box(f"step{i}", (1.6 - i * 0.25, 1.6 - i * 0.25, 0.12), (0, 0, 0.06 + i * 0.12), gold, bevel=0.01)
    return {"stack": M.join("stack", list(made.values()))}
