# What was looked at, and what was taken

No source code from any of these projects is in this repository. Licenses were read from the GitHub API on 2026-11-21.

| Project | License | Used how |
|---|---|---|
| [Blender](https://www.blender.org) | GPL-3.0-or-later | the engine; started as a program, never bundled |
| [ahujasid/mcp-for-blender](https://github.com/ahujasid/mcp-for-blender) | GPL-3.0 since its rename (MIT before; read 2026-11-30) | optional bridge: `live` prints Python you can send through it |
| [wonseokjung/blender-mcp-vibecoding](https://github.com/wonseokjung/blender-mcp-vibecoding) | MIT (code) | our earlier repo: finished worlds to play in; this kit builds new ones |
| [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) | MIT | idea: task families, background Blender without MCP |
| [arjun988/blender-skills](https://github.com/arjun988/blender-skills) | MIT | idea: one entry point that picks the right skill |
| [RobLe3/cc-blender-skill](https://github.com/RobLe3/cc-blender-skill) | MIT | read for comparison |
| [elvarofficial/teardown](https://github.com/elvarofficial/teardown) | MIT | idea: real units, one input drives everything, stills at every beat |
| [OpenColorIO](https://github.com/AcademySoftwareFoundation/OpenColorIO) | BSD-3-Clause | the colour system inside Blender that `look/color` sets |
| [danielgatis/rembg](https://github.com/danielgatis/rembg) | MIT | one way to make a person matte on Windows/Linux; not included |
| [Poly Haven](https://polyhaven.com) | CC0 | three small sample files in `assets/cc0/`, and the folder naming the asset search understands |

GPL add-ons (for example scenario-labs/blender-plugin, Kiri-Innovation/3dgs-render-blender-addon) and AGPL tools (HaD0Yun/CozyClay) were not used in any form.

## Added in 0.2.0

| Project | License | Used how |
|---|---|---|
| [JiaYang-BUAA/blender-code-dioramas](https://github.com/JiaYang-BUAA/blender-code-dioramas) | MIT | idea for `examples/02-night-shop` (a rainy night shop diorama made by code); our scene.py is new code, nothing copied |
| [mominbot999/blender-studio-skills](https://github.com/mominbot999/blender-studio-skills) | MIT | idea for `examples/01-logo-film` (a gold logo with a light sweep) and for `light/sweep` |
| Blender demo file "Repeat Zone Raymarch Fractal" ([blender.org/download/demo-files](https://www.blender.org/download/demo-files/)) | CC0 | idea for `examples/03-gold-fractal`; our Menger sponge is real geometry made by new code, nothing from the file |
| [Vintage Pocket Watch](https://polyhaven.com/a/vintage_pocket_watch) by Tal Swicegood, Poly Haven | CC0 | the model in `examples/04-pocket-watch`; not shipped, you download it once |
| [Libre Bodoni](https://github.com/googlefonts/Libre-Bodoni) | SIL OFL 1.1 | `assets/fonts/LibreBodoni.ttf`, the `"font": "brand"` serif; licence text in `fonts-LibreBodoni-OFL.txt` |
| 122 community works in `catalog/community.json` | per entry | a list with links and the licence read from each licence text; no code from them is in this repository. `fetch` copies code only from the adapt lane, into your own folder, with the licence text |
