# Changelog

## 0.2.1 (2026-12-01): reliability, Korean/CJK 3D text, instant validate, permanent install

- **Permanent runtime install (`install`):** copies the kit to `~/.connect-ai/connect-ai-blender/<version>/` (respecting `$CONNECT_AI_HOME`) and pins the full CLI path + commit fallback right into `SKILL.md` and `.connect-ai-blender.json`, so coding agents never break when npm cleans its `_npx` cache. Also supports fresh machines, validates `--agent`, checks Blender/ffmpeg readiness right after install, and adds `uninstall` alias.
- **Instant offline `validate <shot> [--json]`:** validates recipes (with fuzzy suggestions), fields, hex colours, inline materials, referenced files (with asset download hints), camera/light presence, and target IDs in milliseconds without launching Blender.
- **Automatic Korean & CJK 3D text:** `text/*` recipes and `cab.make.text()` automatically pick an installed system Korean/CJK font (macOS, Windows, Linux) when text contains Hangul, Kana or Han, so Korean shop signs and 3D logos render cleanly out of the box instead of blank.
- **Blender recipe & core fixes:**
  - `light/sweep` now keys along its true circular arc so the light stays at constant radius instead of cutting across wide logos.
  - `camera/handheld` walking bob is now FPS-independent (`2 steps/s` at 24/30/60 fps).
  - `camera/fit_distance` allows `fill` up to `4.0` (so close-up push-ins like `examples/03-gold-fractal` `fill: 2.6` are no longer silently clamped to `1.5`).
  - `bounds()` and `screen_facts()` now skip `hide_render` helper objects (such as boolean cutters); `build()` always restores `LIVE` state in `finally`; `col()` accepts 3-digit `#RGB` hex; rendered `size` matches Blender's integer `resolution_percentage`.
  - `geo/voxelize` and `geo/curve-pipes` set `bounds_frame = f1` when animated; `geo/grid-wave`, `geo/city-blocks`, `geo/voxelize`, `physics/rigid-drop`, `physics/dominoes` guard degenerate counts/sizes cleanly.
  - `text/engraved` hides its boolean cutter in the viewport too (cleaner `live` mode); `material/marble` adds `vein_metal` (default `1.0`) for non-metallic stone veins.
- **CLI, discovery & pipeline polish:**
  - CLI now supports `--key=value`, `-h`/`--help`, `-v`/`-V`, `--still` before shot path, and numeric flag validation; removed duplicate `version` case and duplicate `VAL` entries.
  - `new <name> --from <kind>` now copies sibling files (such as `scene.py` for `scene/script`) and recursively rewrites sample asset paths.
  - `doctor --gpu` renders in `os.tmpdir()` instead of writing inside the kit folder.
  - `findBlender` scans versioned `Blender*.app` bundles on macOS and prefers the highest supported version; `findFfmpeg` also checks standard Homebrew/local paths.
  - `probeVideo` runs ffmpeg once (was running twice per encode) and now verifies camera-match mp4s too; `plateShot` passes exact draft `W:H` to `extract()`; Swift compilation uses atomic rename.
  - `scout` stemmer no longer mangles `glass`, `physics`, `lens`, `focus`; multi-word Korean phrases (e.g. `내 영상`) and expanded Korean vocabulary now match accurately.
- **Docs & CI:** fixed all copy-paste commands to `npx github:wonseokjung/connect-ai-blender ...`, completed the 12-family / 60-recipe catalog tables in `README.md` and `README.ko.md`, fixed `package.json` recipe count (`60`), and added cross-platform GitHub Actions CI.

## 0.2.0 (2026-11-30): the AI Blender Agent

- One sentence becomes a video: `find` ranks our examples, the community library and fresh GitHub repositories for a sentence (Korean too); the skill walks the agent through find, pick, build, draft, film 16:9 and 9:16, check, credit.
- `examples` / `example <name> [--copy] [--video] [--9x16]`: four examples, each a sentence with its base and credit (logo film, rainy night shop diorama, gold fractal, antique pocket watch).
- `library`: 122 community Blender works in 12 categories and 4 lanes (adapt 56, install 30, assets 25, inspired 11), licences read from the licence text; `catalog/rejected.json` lists 117 left out, with reasons.
- `fetch <owner/repo> --to <folder>`: copies licence-cleared code only, writes the licence text and SOURCES.md, runs nothing.
- `--9x16` renders any shot as a 1080x1920 video (cameras refit); the vertical shot file is written next to the output. `"vertical": {"fill": k}` in a shot brings the cameras closer in 9:16 only.
- New recipes: `scene/script` (your own build(ctx) in a .py file), `look/rain` (looping rain, the same on every render), `light/sweep` (a light that travels across the subject). 60 recipes.
- `font: "brand"` = Libre Bodoni (SIL OFL), with whole-word kerning in `text/build-reveal`.
- Every mp4 is H.264 yuv420p, limited range, BT.709 primaries, transfer and matrix, constant frame rate; the check reads the file back (frame count and colour tags).
- A change to a `scene.py` re-renders the frames (it is part of the shot fingerprint).
- Apple GPU faults ("Command buffer not completed") and hangs are restarted, keeping the frames on disk; `CAB_METALRT=off` turns hardware ray tracing off.
- `install` (same as install-skill) also knows Cursor, and copies the recipe catalog and the community library next to the skill.
- Fixed: `.pyc` files are no longer in the repository.

## 0.1.0 (2026-11-21)

- 57 recipes behind one JSON shot file, headless Blender, camera match into your own video, a self-check that reads every frame.
