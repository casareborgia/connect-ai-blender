# NOTICE

connect-ai-blender is MIT licensed (see LICENSE), copyright CONNECT AI LAB.

## Blender

This kit does not contain Blender and does not contain any code copied from Blender or from a Blender add-on.
You install Blender yourself (https://www.blender.org, GNU GPL v3 or later) and the kit starts it as a separate program (`blender -b`).

The Python files in `blender/` import Blender's `bpy` module and run inside Blender. We publish them under the MIT license, which is compatible with the GPL.
When those files run inside Blender, the running combination is covered by Blender's GPL. Blender's licence does not extend to what you render or to the scene files you save. Rights in the models, textures and footage you use stay what they are.

## Tools the kit can call if you have them

| Tool | License | How it is used |
|---|---|---|
| Blender | GPL-3.0-or-later | started as a program; never bundled |
| ffmpeg | LGPL/GPL (depends on the build) | started as a program if found on your computer, to write mp4 and read video frames; never bundled, never downloaded |
| Apple Vision (macOS) | part of macOS | person matte and face box for camera match, through two small Swift files in `lib/adapters/` (our own code) |
| MCP for Blender (ahujasid/mcp-for-blender) | GPL-3.0 (read 2026-11-30; older copies were MIT) | optional: the `live` command prints Python you can send through it; you install it yourself, none of its code is included |

## Files in `assets/`

| File | Source | License |
|---|---|---|
| `assets/cc0/marble_bust_01/` | Marble Bust 01 by Rico Cilliers, Poly Haven, https://polyhaven.com/a/marble_bust_01 | CC0 |
| `assets/cc0/photo_studio_loft_hall_1k.hdr` | Photo Studio Loft Hall by Sergej Majboroda, Poly Haven, https://polyhaven.com/a/photo_studio_loft_hall | CC0 |
| `assets/cc0/marble_01/` | Marble 01, Poly Haven, https://polyhaven.com/a/marble_01 | CC0 |


| `assets/fonts/LibreBodoni.ttf` | Libre Bodoni, The Libre Bodoni Project Authors, https://github.com/googlefonts/Libre-Bodoni | SIL Open Font License 1.1 (text in `licenses/fonts-LibreBodoni-OFL.txt`) |

CC0 needs no credit; the names are here so you can find the originals. The font keeps its own licence (OFL), which allows bundling it with software.

## Examples (`examples/`)

| Example | Built on | License |
|---|---|---|
| `01-logo-film` | our recipes; the idea of a gold logo with a passing light comes from mominbot999/blender-studio-skills (https://github.com/mominbot999/blender-studio-skills) | MIT (ours); idea only, no code copied |
| `02-night-shop` | our own `scene.py`; inspired by the rainy-night shop diorama in JiaYang-BUAA/blender-code-dioramas (https://github.com/JiaYang-BUAA/blender-code-dioramas) | MIT (ours); idea only, no code copied |
| `03-gold-fractal` | our own `scene.py`; inspired by Blender's CC0 demo file "Repeat Zone Raymarch Fractal" (https://www.blender.org/download/demo-files/) | MIT (ours); idea only |
| `04-pocket-watch` | "Vintage Pocket Watch" by Tal Swicegood, Poly Haven (https://polyhaven.com/a/vintage_pocket_watch), not included: download it into `models/` | CC0 model; MIT shot |

## The community library (`catalog/community.json`, `catalog/rejected.json`)

A list of links with the licence we read from each project's licence text on 2026-11-30. No code, model or file from these projects is in this package. `fetch` copies code only from projects in the adapt lane, into your own folder, with the licence text and a SOURCES.md; GPL projects are in the install lane (you install them in Blender yourself).

## The sample video (GitHub repository only, not in the npm package)

`docs/sample/talking_head_night.mp4` is 5 seconds of the author (AI Mentor Jay, CONNECT AI LAB), without sound, so the camera-match examples can be tried from a clone.
It is © CONNECT AI LAB and is not under the MIT license: use it to try the examples, do not reuse his likeness. The npm package contains no person, no voice and no personal data; there, give your own video with `--video`.

## Ideas, no code

The recipe list was shaped by reading how these projects describe their work. No code or text was copied from them.
See `licenses/README.md` for the full table of what was looked at and what was (not) taken.
