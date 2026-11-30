# Changelog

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
