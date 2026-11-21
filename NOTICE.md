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
| MCP for Blender (ahujasid/mcp-for-blender) | MIT | optional: the `live` command prints Python you can send through it; none of its code is included |

## Files in `assets/`

| File | Source | License |
|---|---|---|
| `assets/cc0/marble_bust_01/` | Marble Bust 01 by Rico Cilliers, Poly Haven, https://polyhaven.com/a/marble_bust_01 | CC0 |
| `assets/cc0/photo_studio_loft_hall_1k.hdr` | Photo Studio Loft Hall by Sergej Majboroda, Poly Haven, https://polyhaven.com/a/photo_studio_loft_hall | CC0 |
| `assets/cc0/marble_01/` | Marble 01, Poly Haven, https://polyhaven.com/a/marble_01 | CC0 |


CC0 needs no credit; the names are here so you can find the originals.

## The sample video (GitHub repository only, not in the npm package)

`docs/sample/talking_head_night.mp4` is 5 seconds of the author (AI Mentor Jay, CONNECT AI LAB), without sound, so the camera-match examples can be tried from a clone.
It is © CONNECT AI LAB and is not under the MIT license: use it to try the examples, do not reuse his likeness. The npm package contains no person, no voice and no personal data; there, give your own video with `--video`.

## Ideas, no code

The recipe list was shaped by reading how these projects describe their work. No code or text was copied from them.
See `licenses/README.md` for the full table of what was looked at and what was (not) taken.
