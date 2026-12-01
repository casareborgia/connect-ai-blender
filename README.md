<p align="center">
  <b>CONNECT AI LAB</b> · AI education for everyone · 모두를 위한 AI 교육<br>
  <a href="https://wonseokjung.github.io/connect-ai-blender/"><b>Live catalog</b></a> · <a href="https://www.youtube.com/@CONNECT-AI-LAB">YouTube: CONNECT AI LAB</a> · <a href="https://www.aicitybuilders.com/vibecoding">Course: Visual Vibe Coding</a> · <a href="README.ko.md">한국어</a>
</p>

# connect-ai-blender · AI Blender Agent

**Say one sentence, get a finished Blender video.** The AI Blender Agent starts from the best base it can find for that sentence (our examples, a library of 122 licence-checked community Blender works, or a fresh find on GitHub), builds your version, renders it in 16:9 and 9:16 (frame-exact H.264, BT.709), checks every frame of its own work, and credits the authors it built on.

Under it: 60 small recipes (light rigs, camera moves, materials, geometry nodes, 3D text, physics, your own 3D files) behind one JSON shot file, Blender started in the background (`blender -b`), or your open Blender through MCP when you want to watch.

[![three finished shots: a logo intro, a product turntable, 3D letters inside the author's own video](docs/media/hero.webp)](https://wonseokjung.github.io/connect-ai-blender/)

```bash
npx github:wonseokjung/connect-ai-blender install   # teach your AI agent + install local runtime
npx github:wonseokjung/connect-ai-blender demo      # render the logo shot as a quick draft
```

```mermaid
flowchart LR
  A["what you say<br/>'gold 3D logo on a black mirror floor,<br/>camera pushing in'"] --> S
  S["shot.json<br/>one line per recipe"] --> K
  subgraph K["connect-ai-blender"]
    direction TB
    R["60 recipes<br/>stage · light · camera · material<br/>geo nodes · text · physics · asset · look · plate"]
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

## From one sentence to a video

| | Say | Base · credit |
|---|---|---|
| <img src="examples/01-logo-film/preview.jpg" width="260" alt="Gold logo film"> | "Make the opening of my channel: my name rises letter by letter out of a black mirror floor in brushed gold, a line of light sweeps across it, the camera pushes in slowly." | our recipes · idea from [mominbot999/blender-studio-skills](https://github.com/mominbot999/blender-studio-skills) (MIT) |
| <img src="examples/02-night-shop/preview.jpg" width="260" alt="Rainy night shop diorama"> | "Make a night opening for my shop: a miniature street in the rain on a black stand, my shop sign glowing in gold, wet road with puddles, a street lamp and a parked car, the camera slowly circling." | our scene.py · inspired by [JiaYang-BUAA/blender-code-dioramas](https://github.com/JiaYang-BUAA/blender-code-dioramas) (MIT), no code copied |
| <img src="examples/03-gold-fractal/preview.jpg" width="260" alt="Gold fractal"> | "Make a title background for my AI lecture: a gold fractal cube whose holes go on forever, turning slowly in the dark, light shafts through it, the camera pushing in towards its glowing heart." | our scene.py · idea from Blender's CC0 demo file Repeat Zone Raymarch Fractal |
| <img src="examples/04-pocket-watch/preview.jpg" width="260" alt="Antique pocket watch"> | "Make a luxury product film for my watch shop: an antique pocket watch standing on a black pedestal, gold edge light, the camera gliding slowly around it, a soft shine passing over the case." | [Vintage Pocket Watch](https://polyhaven.com/a/vintage_pocket_watch) by Tal Swicegood, Poly Haven (CC0, download once) |

```bash
npx github:wonseokjung/connect-ai-blender examples                          # the four, with the sentence and the credit
npx github:wonseokjung/connect-ai-blender find "a rainy night sign for my cafe"   # rank our examples, the library and GitHub for a sentence
npx github:wonseokjung/connect-ai-blender example night-shop --copy my-shop  # make it yours: change "sign" in my-shop/shot.json
npx github:wonseokjung/connect-ai-blender validate my-shop                  # instant check (no Blender needed)
npx github:wonseokjung/connect-ai-blender render my-shop --draft            # half size, quick look
npx github:wonseokjung/connect-ai-blender render my-shop                    # 16:9 final + check + mp4
npx github:wonseokjung/connect-ai-blender render my-shop --9x16             # the same shot as a 1080x1920 short
npx github:wonseokjung/connect-ai-blender example logo-film --video logo.mp4 # film a kit example as it is
```

With a coding agent (Claude Code, Codex, Antigravity, Cursor, Gemini CLI): `npx github:wonseokjung/connect-ai-blender install`, open a new chat and say the sentence. The installer copies the kit into `~/.connect-ai/connect-ai-blender/<version>/` so your agent never depends on npm's temporary `_npx` cache. The agent follows the same steps: find, pick the base and say why, build, validate, draft, film 16:9 and 9:16, check, credit.

## The community library

`npx github:wonseokjung/connect-ai-blender library` lists 122 Blender works, each with its repository, its licence (read from the licence text, not the GitHub label) and the lane it may be used in. 117 more were checked and left out, each with the reason, in [catalog/rejected.json](catalog/rejected.json) (most often: credit-required CC BY assets, or no licence shown).

| Lane | Count | What you may do |
|---|---|---|
| adapt | 56 | MIT, Apache-2.0, BSD, ISC, Zlib, Unlicense or CC0 code: `fetch` copies it into your folder with the licence text and SOURCES.md, and runs nothing |
| install | 30 | GPL add-ons (Sverchok, FLIP Fluids, Gaffer …): you install them in Blender yourself; their code is never copied |
| assets | 25 | CC0 libraries and Blender's own demo files: download when you choose, keep the licence note |
| inspired | 11 | prompts people shared: the agent writes its own code from the idea and credits "inspired by" |

| Category | Works | For example |
|---|---|---|
| Geometry Nodes and procedural | 25 | Sverchok, Building Tools, tree-gen |
| Agent and MCP tools | 22 | MCP for Blender, Blender Agent Skills |
| Blender official demo files | 16 | Classroom, Fishy Cat |
| Shared prompts | 11 | low-poly dungeon with a dragon, studio light and isometric camera |
| Light, world and look | 9 | Gaffer, HDRI Sun Aligner |
| Free asset libraries (CC0) | 9 | Poly Haven, ambientCG, Kenney |
| Physics and simulation | 7 | FLIP Fluids, Molecular Nodes |
| Letters and logos | 6 | Animation Nodes, Commotion |
| Code-made dioramas and films | 6 | MIDIAnimator, Blender Code Dioramas |
| Product and brand | 5 | Blender studio skills, product film skill |
| Camera and cinematography | 3 | Camera Shakify, AutoCam Free |
| Worlds and nature | 3 | Infinigen, earth-sim |

## Find and fetch

- `find "<sentence>"` turns the sentence into Blender words (Korean too), ranks our examples, the library and fresh GitHub repositories (`blender … stars:>5 pushed:>12mo`), and says the next command for each. GPL repositories come back in the install lane; repositories without a licence are skipped and named. `--offline` uses the library only.
- `fetch <owner/repo> --to <folder>` makes a shallow copy in a temporary folder, reads the licence text, copies only code files (no .blend, models, textures or video unless you pass `--with-assets` after reading its credits), writes `LICENSE-<repo>.txt` and `SOURCES.md`, and never runs anything from the repository.
- Browser mode (in the agent skill): with [ELDO Browser](https://eldobrowser.com) or Ego Lite, the agent also reads X and Threads for fresh Blender work and shared prompts, read only, in its own tab space.

## See it

| | File | What to look at |
|---|---|---|
| Examples | [night-shop](docs/media/ex-night-shop.mp4) · [9:16](docs/media/ex-night-shop-9x16.mp4) · [logo-film](docs/media/ex-logo-film.mp4) · [gold-fractal](docs/media/ex-gold-fractal.mp4) · [pocket-watch](docs/media/ex-pocket-watch.mp4) | the four examples above, 6 s each, rendered by `example <name> --video` (1280-wide copies) |
| Logo intro | [logo-hero.mp4](docs/media/logo-hero.mp4) | `shots/logo-hero`: letters rise from a mirror floor, 7 recipes |
| Product | [gold-product.mp4](docs/media/gold-product.mp4) | `shots/gold-product`: a bottle made from a profile curve, one full turn that loops |
| In my video | [in-my-video.mp4](docs/media/in-my-video.mp4) | `shots/in-my-video`: gold letters beside the author and a blurred knot on the shelf behind him; he is never re-rendered |
| Catalog | [wonseokjung.github.io/connect-ai-blender](https://wonseokjung.github.io/connect-ai-blender/) | all 60 recipes as playing clips, each with the sentence that asks for it |
| Sheet | [catalog_sheet.jpg](docs/media/catalog_sheet.jpg) | one still per recipe |

## Try it

You need [Blender](https://www.blender.org/download/) (tested on 5.2 LTS; 4.2 or newer) and Node.js 18 or newer. For mp4 files and for camera match you also need ffmpeg on your computer; without it you still get PNG frames. The kit has no npm dependencies and downloads nothing.

```bash
git clone https://github.com/wonseokjung/connect-ai-blender.git
cd connect-ai-blender
node bin/cli.mjs doctor                      # is Blender found? is ffmpeg found?
node bin/cli.mjs demo                        # the logo shot as a quick draft
node bin/cli.mjs catalog                     # every recipe
node bin/cli.mjs catalog camera/rack-focus   # its fields and an example
```

Your own shot:

```bash
node bin/cli.mjs new my-intro --from text/build-reveal
# edit my-intro/shot.json: your words, your colours
node bin/cli.mjs validate my-intro           # check recipes, fields, colours and files in milliseconds
node bin/cli.mjs render my-intro --draft     # half size, seconds per frame
node bin/cli.mjs render my-intro             # the final + check + mp4
```

With a coding agent (Claude Code, Codex, Antigravity, Cursor, Gemini CLI): `npx github:wonseokjung/connect-ai-blender install`, then ask it to "make a 3D logo intro for my channel" or "put a gold 3D object in my video, behind me".

## The recipe catalog

`npx github:wonseokjung/connect-ai-blender catalog` lists everything. Every recipe has an example shot in `catalog/<kind>/shot.json` that was rendered for [the live catalog page](https://wonseokjung.github.io/connect-ai-blender/).

| Family | Count | Recipes |
|---|---|---|
| stage | 5 | infinity-cove, gloss-floor, pedestal, gradient-backdrop, shadow-catcher |
| object | 3 | primitive (11 shapes), shader-ball, product-bottle |
| light | 8 | three-point, softbox-top, rim-gold, window-strips, sun-sky, hdri, gobo, sweep |
| camera | 9 | still, turntable, orbit, dolly-in, crane-up, rack-focus, handheld, dolly-zoom, slide-macro |
| material | 10 | brushed-gold, satin-black, glass, ceramic, marble, concrete, car-paint, hologram-wire, clay, pbr-textures |
| geo (Geometry Nodes) | 7 | scatter, grid-wave, ring-array, curve-pipes, terrain, city-blocks, voxelize |
| text | 5 | extruded, engraved, on-curve, build-reveal, sign-board |
| physics | 3 | rigid-drop, dominoes, cloth-drape |
| asset | 1 | model (glb, gltf, obj, fbx, stl, ply, usd, blend) |
| scene | 1 | script (your own `build(ctx, **args)` in `scene.py`) |
| look | 5 | color, depth-of-field, motion-blur, haze, rain |
| plate (camera match) | 3 | camera, place, room-light |

Things the recipes do for you:

- **Cameras frame the subject.** `fill` is how much of the frame the subject takes. The camera measures the object and finds its own distance, for any lens and for vertical video too.
- **Light rigs size themselves.** The same `light/three-point` works on a ring and on a building.
- **Geometry Nodes are written by code.** Each `geo/` recipe builds its node tree from numbers, so `"count": 40` rebuilds the city.
- **Physics is baked to keyframes.** Simulated once, then stored, so the same shot always renders the same and a single frame can be re-rendered.
- **A black mirror floor stays black.** `stage/gloss-floor` uses light linking so lamps do not show up in it as white blobs, only the subject does.
- **Korean and CJK 3D text works out of the box.** `text/*` recipes and `cab.make.text()` automatically select an installed system CJK font when your words contain Hangul, Kana or Han (pass `"font"` to override).

## Your own files

```bash
npx github:wonseokjung/connect-ai-blender assets model chair --library ~/my-3d-library
npx github:wonseokjung/connect-ai-blender assets hdri studio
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

The kit renders in the background and never touches a Blender you have open. If you want to look at a shot live and you use [MCP for Blender](https://github.com/ahujasid/mcp-for-blender), `npx github:wonseokjung/connect-ai-blender live my-intro` prints the Python that builds the same shot into the open scene; your agent sends it with the MCP tool that runs code in Blender.

Want finished worlds to play in instead of building new ones? See our earlier repo [blender-mcp-vibecoding](https://github.com/wonseokjung/blender-mcp-vibecoding): six ready-made scenes, practice prompts and a daily autopilot.

## Take the scene elsewhere

```bash
npx github:wonseokjung/connect-ai-blender export my-intro --blend     # out/my-intro.glb + out/my-intro.blend
npx github:wonseokjung/connect-ai-blender render my-shot --layer      # a transparent ProRes 4444 .mov for an editor (transparent shots)
```

The `.glb` opens in a web page, in three.js and in AR viewers: shapes, simple materials, the camera and keyframed moves travel; procedural shaders and lights do not. The `.blend` opens in Blender if you want to keep going by hand.

## Honest limits

- A tripod shot only for camera match. No camera tracking yet.
- The person matte is automatic on macOS only.
- Tested on macOS with Apple Silicon and Blender 5.2 LTS. The Windows and Linux paths are written but were not run by us.
- On Apple GPUs Blender sometimes stops (a kernel compile abort, a "Command buffer not completed" GPU fault, or a hang). The kit starts it again and keeps the frames already on disk; a hang is stopped after 5 minutes without output. `CAB_METALRT=off` turns hardware ray tracing off on a Mac that keeps faulting.
- The library is a list we checked on 2026-11-30; licences and repositories can change. `fetch` reads the licence again when it copies.
- No characters, no rigs, no model generation. This kit lights, shoots and places things; it does not sculpt them.
- Not everything should be 3D. Titles, numbers and explanations on screen are a job for 2D motion graphics ([connect-ai-video-motion](https://github.com/wonseokjung/connect-ai-video-motion)).

## What is in here

```
bin/cli.mjs        the command: doctor, demo, catalog, new, validate, render, check, export, gallery, assets, live, examples, example, library, find, fetch, install
lib/               find Blender, run it, validate, check, ffmpeg, asset search, camera-match pipeline, runtime + skill installer
blender/run.py     entry point inside Blender
blender/cab/       the recipes (Python, bpy)
catalog/           community.json (122 works) and rejected.json (117, with reasons); per recipe: shot.json (the example) + meta.json; catalog.json; more.json (what is not in the kit, and why)
shots/             three finished shots
examples/          four sentences that became videos (shot.json, scene.py, credit)
assets/fonts/      Libre Bodoni (SIL OFL), the brand serif for "font": "brand"
assets/cc0/        three small CC0 files so the examples run
docs/sample/       5 s of the author for the camera-match examples (repository only, not in the npm package)
skill/SKILL.md     what a coding agent reads
tests/             node tests/run.mjs  (add --blender to build every recipe with your Blender)
docs/              the catalog page and media
```

<!-- team:start -->
## CONNECT AI LAB's AI agents · ELDO Browser

I build AI agents in the open, one by one: agents become a team, and teams become an AI company. Grab the one you need, or install the 14 in the ELDO set with [ELDO Browser](https://eldobrowser.com) and [`wonseokjung/eldo`](https://github.com/wonseokjung/eldo) (`npx github:wonseokjung/eldo`). The AI Blender Agent is not in that set yet.

<table>
<tr><td width="34%" valign="top"><b>ELDO Browser · Open-Source Hub</b><br><a href="https://eldobrowser.com"><code>eldobrowser.com</code></a> · <a href="https://github.com/wonseokjung/eldo"><code>eldo</code></a></td><td valign="top">The free Browser for AI Agents (Apple Notarized macOS &amp; Windows). Sign in once; AI agents work in isolated gold spaces and hand off auth and payments to you.</td></tr>
<tr><td width="34%" valign="top"><b>AI autonomous company HQ</b><br><a href="https://github.com/wonseokjung/connect-ai-autonomous-company"><code>connect-ai-autonomous-company</code></a></td><td valign="top">Local AI company OS connecting your life, AI agents, automations, and ELDO browser.</td></tr>
<tr><td width="34%" valign="top"><b>AI Developer Agent</b><br><a href="https://github.com/wonseokjung/connect-ai-developer"><code>connect-ai-developer</code></a></td><td valign="top">One sentence in, a service with sign-up, database, test payments, GitHub and deploy plans out.</td></tr>
<tr><td width="34%" valign="top"><b>AI Accounting Agent</b><br><a href="https://github.com/wonseokjung/connect-ai-accountant"><code>connect-ai-accountant</code></a></td><td valign="top">Receipts, 홈택스, card and bank in. A monthly sheet and a package for your tax accountant out.</td></tr>
<tr><td width="34%" valign="top"><b>AI Marketing Agent</b><br><a href="https://github.com/wonseokjung/connect-ai-marketer"><code>connect-ai-marketer</code></a></td><td valign="top">A team of 8 agents handling replies, social listening and YouTube uploads 24/7 in your browser.</td></tr>
<tr><td width="34%" valign="top"><b>AI Writing Agent</b><br><a href="https://github.com/wonseokjung/connect-ai-writer"><code>connect-ai-writer</code></a></td><td valign="top">Give it one video or topic; it researches and writes platform posts in your voice, with pictures.</td></tr>
<tr><td width="34%" valign="top"><b>AI Business Analysis Agent</b><br><a href="https://github.com/wonseokjung/reversebusiness"><code>reversebusiness</code></a></td><td valign="top">Give it a website URL, and it breaks down how that business makes money and designs your version.</td></tr>
<tr><td width="34%" valign="top"><b>AI Image Agent</b><br><a href="https://github.com/wonseokjung/connect-ai-image"><code>connect-ai-image</code></a></td><td valign="top">Free-first local ComfyUI + FLUX or logged-in browser image series for every platform.</td></tr>
<tr><td width="34%" valign="top"><b>AI Presentation Agent</b><br><a href="https://github.com/wonseokjung/connect-ai-slides-web"><code>connect-ai-slides-web</code></a></td><td valign="top">Turn a few lines or an old PPT into a motion-first 3D web deck and a real PowerPoint (.pptx) file.</td></tr>
<tr><td width="34%" valign="top"><b>AI Web 3D Agent</b><br><a href="https://github.com/wonseokjung/connect-ai-three"><code>connect-ai-three</code></a></td><td valign="top">Say it: it finds the best community three.js work, films it in 16:9 and 9:16 and credits the authors.</td></tr>
<tr><td width="34%" valign="top"><b>AI Blender Agent</b> · <b>this one</b><br><a href="https://github.com/wonseokjung/connect-ai-blender"><code>connect-ai-blender</code></a></td><td valign="top">Say it: it starts from the best community Blender work, renders 16:9 and 9:16, checks every frame and credits the authors.</td></tr>
<tr><td width="34%" valign="top"><b>AI Motion Graphics Agent</b><br><a href="https://github.com/wonseokjung/connect-ai-motion"><code>connect-ai-motion</code></a></td><td valign="top">Give it a few lines of text, and it makes a 16:9 and 9:16 motion graphics video. No footage needed.</td></tr>
<tr><td width="34%" valign="top"><b>AI Video Editing Agent</b><br><a href="https://github.com/wonseokjung/connect-ai-video-motion"><code>connect-ai-video-motion</code></a></td><td valign="top">Give it your video, and it puts 80 body-aware motion graphics in the empty space around you.</td></tr>
<tr><td width="34%" valign="top"><b>AI XR Agent</b><br><a href="https://github.com/wonseokjung/connect-ai-xr"><code>connect-ai-xr</code></a></td><td valign="top">Give it one sentence, and it makes a WebXR app for Meta Quest passthrough AR, VR, and desktop.</td></tr>
<tr><td width="34%" valign="top"><b>AI Product Photo Agent</b><br><a href="https://github.com/wonseokjung/connect-ai-product-photo"><code>connect-ai-product-photo</code></a></td><td valign="top">Drop phone product photos in a folder and get platform-ready studio shots keeping real sharp labels.</td></tr>
<tr><td width="34%" valign="top"><b>AI Translation Agent</b><br><a href="https://github.com/wonseokjung/connect-ai-localizer"><code>connect-ai-localizer</code></a></td><td valign="top">Rewrite your Korean post or subtitles natively for English, Japanese and Spanish in your own voice.</td></tr>
</table>
<!-- team:end -->

---

I teach how to build tools like this with your own AI agent in [Visual Vibe Coding](https://www.aicitybuilders.com/vibecoding).

<table><tr>
<td width="140" valign="top"><img src="docs/brand/jay.jpg" width="128" alt="AI Mentor Jay"></td>
<td valign="top"><b>Made by AI Mentor Jay</b> · CONNECT AI LAB<br>
I'll keep releasing AI agents as open source, one by one, growing them from agents into teams and into an AI company, and show how on YouTube and in my course.<br>
<a href="https://www.youtube.com/@CONNECT-AI-LAB">YouTube</a> · <a href="https://www.aicitybuilders.com/vibecoding">Visual Vibe Coding</a> · <a href="https://github.com/wonseokjung">More open source</a></td>
</tr></table>

MIT · CONNECT AI LAB · [LICENSE](LICENSE) · [NOTICE.md](NOTICE.md)
