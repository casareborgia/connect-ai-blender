<p align="center"><b>Open source by CONNECT AI LAB</b> · <a href="https://www.youtube.com/@CONNECT-AI-LAB">YouTube</a> · <a href="https://www.aicitybuilders.com">aicitybuilders.com</a> · <a href="README.ko.md">한국어</a></p>

# connect-ai-blender

**Say it, and Blender builds and renders it.** Light rigs, camera moves, materials, geometry nodes, 3D text, physics and your own 3D files are 57 small recipes. You (or your coding agent) list the ones you want in one JSON file. The kit starts Blender in the background, renders, and then checks every frame of its own work.

![three finished shots: a logo intro, a product turntable, 3D letters inside the author's own video](docs/media/hero.webp)

```bash
npx connect-ai-blender demo
```

```mermaid
flowchart LR
  A["what you say<br/>'gold 3D logo on a black mirror floor,<br/>camera pushing in'"] --> S
  S["shot.json<br/>one line per recipe"] --> K
  subgraph K["connect-ai-blender"]
    direction TB
    R["57 recipes<br/>stage · light · camera · material<br/>geo nodes · text · physics · asset · look · plate"]
    C["self-check<br/>black frames · framing · face · time"]
  end
  V["your own video<br/>(optional)"] --> K
  L["your 3D files<br/>CC0 models · HDRIs · textures"] --> K
  K --> B["Blender, started as a program<br/>blender -b"]
  B --> O["mp4 · contact sheet · report"]
```

A shot is a list of recipes. Change one line and only that part of the scene changes.

```json
{
  "render": {"size": [1920, 1080], "fps": 24, "seconds": 5, "samples": 128},
  "steps": [
    {"use": "stage/gloss-floor"},
    {"use": "text/build-reveal", "id": "logo", "text": "CONNECT AI LAB", "material": "material/brushed-gold"},
    {"use": "light/rim-gold", "target": "logo"},
    {"use": "camera/dolly-in", "target": "logo", "fill": 0.8, "fstop": 2.8}
  ]
}
```

Like mixed martial arts took the best moves of every style and made them work together, this kit does not invent a renderer or one more add-on. It calls the Blender you already have, speaks to an open Blender through [MCP for Blender](https://github.com/ahujasid/mcp-for-blender) when you want to watch, reads the CC0 libraries you already downloaded, and adds one layer on top: a common shot format, cameras and lights that size themselves to the subject, and a check that reads the frames.

> **Licences.** This kit is MIT. Blender is not part of it: you install Blender yourself (free, GPL) and the kit starts it as a program. No code from Blender or from any add-on is in this repository. The Python files that run inside Blender are MIT, which is GPL-compatible. Blender's licence does not apply to what you render or to the .blend files you save; the rights in models, textures and footage you bring in stay what they are. Details: [NOTICE.md](NOTICE.md).

## See it

| | File | What to look at |
|---|---|---|
| Logo intro | [logo-hero.mp4](docs/media/logo-hero.mp4) | `shots/logo-hero`: letters rise from a mirror floor, 7 recipes |
| Product | [gold-product.mp4](docs/media/gold-product.mp4) | `shots/gold-product`: a bottle made from a profile curve, one full turn that loops |
| In my video | [in-my-video.mp4](docs/media/in-my-video.mp4) | `shots/in-my-video`: gold letters beside the author and a blurred knot on the shelf behind him; he is never re-rendered |
| Catalog | [docs/index.html](docs/index.html) | all 57 recipes as playing clips, each with the sentence that asks for it |
| Sheet | [catalog_sheet.jpg](docs/media/catalog_sheet.jpg) | one still per recipe |

## Try it

You need [Blender](https://www.blender.org/download/) (tested on 5.2 LTS; 4.2 or newer) and Node.js 18 or newer. For mp4 files and for camera match you also need ffmpeg on your computer; without it you still get PNG frames. The kit has no npm dependencies and downloads nothing.

```bash
git clone https://github.com/wonseokjung/connect-ai-blender.git
cd connect-ai-blender
npx connect-ai-blender doctor        # is Blender found? is ffmpeg found?
npx connect-ai-blender demo          # the logo shot as a quick draft
npx connect-ai-blender catalog       # every recipe
npx connect-ai-blender catalog camera/rack-focus   # its fields and an example
```

Your own shot:

```bash
npx connect-ai-blender new my-intro --from text/build-reveal
# edit my-intro/shot.json: your words, your colours
npx connect-ai-blender render my-intro --draft     # half size, seconds per frame
npx connect-ai-blender render my-intro             # the final + check + mp4
```

With a coding agent (Claude Code, Codex, Antigravity): `npx connect-ai-blender install-skill`, then ask it to "make a 3D logo intro for my channel" or "put a gold 3D object in my video, behind me".

## The catalog

`npx connect-ai-blender catalog` lists everything. Every recipe has an example shot in `catalog/<kind>/shot.json` that was rendered for [the catalog page](docs/index.html).

| Family | Count | Recipes |
|---|---|---|
| stage | 5 | infinity-cove, gloss-floor, pedestal, gradient-backdrop, shadow-catcher |
| object | 3 | primitive (11 shapes), shader-ball, product-bottle |
| light | 7 | three-point, softbox-top, rim-gold, window-strips, sun-sky, hdri, gobo |
| camera | 9 | still, turntable, orbit, dolly-in, crane-up, rack-focus, handheld, dolly-zoom, slide-macro |
| material | 10 | brushed-gold, satin-black, glass, ceramic, marble, concrete, car-paint, hologram-wire, clay, pbr-textures |
| geo (Geometry Nodes) | 7 | scatter, grid-wave, ring-array, curve-pipes, terrain, city-blocks, voxelize |
| text | 5 | extruded, engraved, on-curve, build-reveal, sign-board |
| physics | 3 | rigid-drop, dominoes, cloth-drape |
| asset | 1 | model (glb, gltf, obj, fbx, stl, ply, usd, blend) |
| look | 4 | color, depth-of-field, motion-blur, haze |
| plate (camera match) | 3 | camera, place, room-light |

Things the recipes do for you:

- **Cameras frame the subject.** `fill` is how much of the frame the subject takes. The camera measures the object and finds its own distance, for any lens and for vertical video too.
- **Light rigs size themselves.** The same `light/three-point` works on a ring and on a building.
- **Geometry Nodes are written by code.** Each `geo/` recipe builds its node tree from numbers, so `"count": 40` rebuilds the city.
- **Physics is baked to keyframes.** Simulated once, then stored, so the same shot always renders the same and a single frame can be re-rendered.
- **A black mirror floor stays black.** `stage/gloss-floor` uses light linking so lamps do not show up in it as white blobs, only the subject does.

## Your own files

```bash
npx connect-ai-blender assets model chair --library ~/my-3d-library
npx connect-ai-blender assets hdri studio
```

The search reads a library `index.json` (name, kind, license, paths) or walks a plain folder. By default it only shows files that need no credit line (CC0, public domain, your own); `--any` shows the rest. Nothing is downloaded. Three small CC0 files from [Poly Haven](https://polyhaven.com) come with the kit in `assets/cc0/` so every example runs.

## 3D inside your own video

![a gold knot hanging beside the author, partly behind his shoulder](docs/media/plate-place.webp)

```json
{
  "plate": {"video": "input/talk.mp4", "start": 12, "seconds": 4},
  "steps": [
    {"use": "plate/camera", "lens": 50, "focus": 1.55, "fstop": 2.0},
    {"use": "object/primitive", "id": "knot", "shape": "knot", "material": "material/brushed-gold"},
    {"use": "plate/place", "what": "knot", "px": [1450, 480], "depth": 1.75, "size": 0.3, "spin": 0.35},
    {"use": "plate/room-light", "lamps": [{"px": [165, 430], "depth": 3.2, "color": "#FFB067", "power": 700}]}
  ]
}
```

1. **`plate/camera`** copies the real camera: lens, focus distance, aperture. Far things blur like your real room because the lens is the same.
2. **`plate/place`** puts an object at a pixel of your video and a distance from the lens in metres. A little further than you = just behind you.
3. **`plate/room-light`** turns one frame of your video into the surroundings, so reflections and light colour come from your room. Lamps you can see get a line each.
4. The render is laid over the video, then **your own pixels are copied back on top**. You are never re-rendered, filtered or retouched: in the frames the kit writes, every pixel the matte calls you is the pixel from your video, and the check counts the ones that differ (it must be 0). The mp4 is then one near-lossless H.264 encode of those frames.

The camera-match examples use a 5 second clip of the author that lives in this repository (`docs/sample/`), not in the npm package; with your own clip: `render <shot> --video my-clip.mp4`.

On macOS the person matte and the face area come from Apple Vision, built in. On Windows and Linux bring a matte (`--matte <folder of grey PNGs, white = person>`, for example made with [rembg](https://github.com/danielgatis/rembg)) and the face box (`--face x,y,w,h`).

It works for a camera that does not move (a tripod shot). A moving camera needs a camera solve; this version does not do that.

## The self-check

After every render the kit reads the frames from disk and writes `out/report.md` in sentences:

| It says | When |
|---|---|
| Frame 37 is black. Render again, alone: `render --frames 37` | a frame is black (on Apple GPUs two renders at once can do this without any error) |
| Frame 12 is far darker than the frames before and after it | a failed frame hiding in the middle |
| "logo" is cut by the edge of the frame | the subject leaves the picture |
| "logo" takes only 3% of the frame. Small reads as unfinished | the hero is too small |
| The text "tag" is 11 px tall … cannot be read | in-scene text too small |
| A frame takes 74 s (your budget is 30 s). Lower "samples" from 256 to 128 | time per frame over budget |
| The render shows inside the face area | camera match: something lies on the face → ERROR |
| N pixels of the person differ from the original video | camera match: must be 0 → ERROR |

Only one render runs at a time (a lock file), because two GPU renders side by side are how black frames happen.

## With an open Blender (MCP)

The kit renders in the background and never touches a Blender you have open. If you want to look at a shot live and you use [MCP for Blender](https://github.com/ahujasid/mcp-for-blender), `npx connect-ai-blender live my-intro` prints the Python that builds the same shot into the open scene; your agent sends it with the MCP tool that runs code in Blender.

Want finished worlds to play in instead of building new ones? See our earlier repo [blender-mcp-vibecoding](https://github.com/wonseokjung/blender-mcp-vibecoding): six ready-made scenes, practice prompts and a daily autopilot.

## Take the scene elsewhere

```bash
npx connect-ai-blender export my-intro --blend     # out/my-intro.glb + out/my-intro.blend
npx connect-ai-blender render my-shot --layer      # a transparent ProRes 4444 .mov for an editor (transparent shots)
```

The `.glb` opens in a web page, in three.js and in AR viewers: shapes, simple materials, the camera and keyframed moves travel; procedural shaders and lights do not. The `.blend` opens in Blender if you want to keep going by hand.

## Honest limits

- A tripod shot only for camera match. No camera tracking yet.
- The person matte is automatic on macOS only.
- Tested on macOS with Apple Silicon and Blender 5.2 LTS. The Windows and Linux paths are written but were not run by us.
- Blender's Metal backend sometimes stops while it compiles its render kernels. The kit starts it again (up to three times) and keeps the frames already on disk.
- No characters, no rigs, no model generation. This kit lights, shoots and places things; it does not sculpt them.
- Not everything should be 3D. Titles, numbers and explanations on screen are a job for 2D motion graphics ([connect-ai-video-motion](https://github.com/wonseokjung/connect-ai-video-motion)).

## What is in here

```
bin/cli.mjs        the command: doctor, demo, catalog, new, render, check, export, gallery, assets, live, install-skill
lib/               find Blender, run it, check, ffmpeg, asset search, camera-match pipeline, skill installer
blender/run.py     entry point inside Blender
blender/cab/       the recipes (Python, bpy)
catalog/           per recipe: shot.json (the example) + meta.json; catalog.json; more.json (what is not in the kit, and why)
shots/             three finished shots
assets/cc0/        three small CC0 files so the examples run
docs/sample/       5 s of the author for the camera-match examples (repository only, not in the npm package)
skill/SKILL.md     what a coding agent reads
tests/             node tests/run.mjs  (add --blender to build every recipe with your Blender)
docs/              the catalog page and media
```

## Made by

**CONNECT AI LAB**, AI education for everyone. This kit is the tool for lessons 8 and 9 of the Visual Vibe Coding course by AI Mentor Jay.

- YouTube: [youtube.com/@CONNECT-AI-LAB](https://www.youtube.com/@CONNECT-AI-LAB)
- Courses: [aicitybuilders.com](https://www.aicitybuilders.com)

MIT License. See [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md).
