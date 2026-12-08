---
name: openhouse-3d
description: "Rebuild a house as a 3D model from its real-estate listing photos and render a cinematic walkthrough or fly-through video of it in Blender, with virtual staging (furniture, rugs, art), landscaping, photo-matched stills, a photo-vs-render gallery and a side-by-side comparison video. Uses yunfanye/openhouse-3d (MIT). Use when the user wants a 3D house tour, a walkthrough or drone-style fly-through video made from listing photos, virtually staged renders of a property, or types /openhouse-3d. Not for editing filmed footage (use video-styles)."
---

# OpenHouse 3D: listing photos → 3D house → walkthrough video

> Wraps [yunfanye/openhouse-3d](https://github.com/yunfanye/openhouse-3d) (MIT, by Yunfan Ye), pinned at commit `b6e5d9b`. The toolkit lives in `repo/`; its own docs are the source of truth: `repo/README.md`, `repo/docs/workflow.md` (photos → plan → model), `repo/docs/realism.md`, `repo/docs/production.md` (rendering and delivery), `repo/docs/lessons.md`, and each example house's README.

**What it is:** a modelling toolkit, not a one-click service and not photogrammetry. You (Claude) read the listing photos, lay out the plan and write a small house package in Python. The library builds the geometry, stages the rooms and renders stills and the film. Hidden parts of the house are inferred: say so, and never call the result a survey.

The user is usually a creator or agent, not a 3D artist. Say what you're doing in one line, show renders, and never ask them to run commands.

## Set up (once per machine)
```bash
OH=~/.claude/skills/openhouse-3d
bash $OH/setup.sh        # clones the pinned repo if missing, makes repo/.venv, installs bpy 5.2.1 (Blender as a Python module) and the dependencies, then runs a test render
```
Run every command below from `$OH/repo`, with these set:
```bash
cd ~/.claude/skills/openhouse-3d/repo
export PATH="$HOME/.claude/skills/openhouse-3d/bin:$PATH" ARCHVIZ_PYTHON="$PWD/.venv/bin/python"
PY=.venv/bin/python
```
- **The `blender` command:** `bin/blender` stands in for it. It runs the same `blender -b [scene.blend] --python-exit-code 1 --python script.py -- args` calls through the `bpy` module, because Blender's own download site may be blocked in cloud sessions. If a real Blender 5.2 is installed, set `BLENDER=/path/to/blender` and put it first on `PATH` instead.
- **Rendering speed:** without a GPU, use `--device CPU` and keep test renders small (`--scale 25 --samples 16 --no-polish`). A full film on CPU takes hours, so render proof frames and short shots first, and tell the user before starting a long render.

## Quick check
```bash
blender -b --python-exit-code 1 --python run.py -- --house _template --cam hero --samples 16 --scale 25 --no-polish --device CPU
```
→ `houses/_template/output/renders/hero.png` (a synthetic house, no downloads, about 10 s on CPU).

## Making a house from listing photos
1. **Photos and rights.**
   - The user must own the photos or have permission to use them.
   - Create the house: `$PY tools/new_house.py <name> --title "<Address or title>"`.
   - Put the photos in `houses/<name>/photos/`, numbered `01.jpg`, `02.jpg`...
   - Write `houses/<name>/REFERENCES.md`: for each photo, the room, the walls in view, the view direction, the lens, its source and rights; any measured dimensions; and every assumption.
2. **Plan.**
   - `plan.py` holds one coordinate system: metres, Z up, X left-right from the street, Y street-to-rear. It sets levels, walls, openings and room volumes.
   - Solve each photo's camera: `tools/photo_grid.py`, `tools/solve_camera.py`, `tools/solve_scene.py`, `tools/intcam_solve.py` for interiors.
   - Follow `docs/workflow.md`.
3. **Build.**
   - Architecture and permanent fixtures go in `house.py`, `exterior.py` and `interior.py`, then `landscape.py` and `site.py`.
   - Check every photo, not just the hero shot: `blender ... --python run.py -- --house <name> --cam <cam> ...` renders from a photo's camera, and `tools/overlay.py` / `tools/compare.py` compare the render with the photo.
4. **Virtual staging.**
   - Furniture, soft goods, rugs and art come from `archviz/furnish.py` and `archviz/stagekit.py` (see `houses/stanford/ig_staging.py`).
   - Keep staged items labelled as staging, separate from what the photos show.
5. **Film.**
   - Shots and timed takes live in `shots.py`.
   - Run `run.py -- --house <name> --norender --save`, then `tools/render_scene.py -- prepare --shot <shot>`, then `tools/audit_scene.py` (camera clearance, whip pans).
   - Render with `$PY -m archviz.production --scene ... --device CPU`.
   - All of this is in `docs/production.md`.
6. **Deliver.**
   - Build the gallery and the comparison video (`docs/comparisons.md`).
   - Watch the whole movie: decode it and inspect native frames and every transition.
   - Record checksums with `$PY -m archviz.delivery houses/<name>/output --record`.

Learn from the worked examples in `houses/stanford/`, `houses/webster/` and `houses/walsh/`, and read `docs/lessons.md` before modelling. It records what went wrong on each house and how it was fixed.

## Using it with the video editor
A finished walkthrough (`houses/<name>/output/final/*.mp4`) is ordinary footage. Cut it into a tour with the `luxury-tour` style (whips, glowing script captions) or any other `video-styles` style, or use its staged stills as b-roll and cutaways.

This toolkit's furniture also powers **`sk-furnish`** in video-styles: furniture flying into the empty rooms of a *filmed*
walkthrough. `skills/video-styles/scripts/furniture_kit.py` renders the pieces once as transparent cut-outs into
`~/.claude/brand/furniture` with this Blender (see video-styles, Virtual staging).

## Rules (from the toolkit's maintainer notes, applied here)
- **Before coding:** read `README.md` and the house's own README before changing a workflow.
- **Where code goes:** general helpers go in `archviz/`; house-specific choices go in `houses/<name>/`. The library never imports a house.
- **Before handing over:**
  - run `$PY -m pytest -q` and `$PY -m ruff check .`;
  - after Blender changes, do a small CPU render with `--python-exit-code 1`;
  - look at the renders yourself, because passing tests are not a visual review.
- **When rendering:**
  - never resume frames after changing a scene or its settings in the same run folder;
  - put accepted files in `output/final/` and record their checksums.
- **Photos and publishing:**
  - listing photos, floor plans and third-party assets keep their own rights; the MIT licence covers only the code;
  - new house photo folders stay local and out of git;
  - don't publish renders built from photos the user has no rights to.
