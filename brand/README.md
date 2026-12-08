# brand/: what Claude has learned for you

`install.sh` copies this folder into `~/.claude/brand`, so everything here comes back in every new session.

| File | What it is |
|---|---|
| `video-styles.json` | your own styles, each learned from a reference video (`style-from-reference`); use one with "edit this in my *name* style" |
| `graphics/<name>/` | graphics rebuilt from a reference in its design language: `index.html` (a HyperFrames template with variables), `graphic.json` (when it fires and what fills it) |
| `style-cards/<name>.md` | the one-page study of each reference: palette, type, motion, rhythm, signature moves |
| `furniture/` | the furniture kit for virtual staging (`sk-furnish`): transparent 3D renders of sofas, chairs, tables, a bed, lamps and plants from several angles, plus `kit.json` (size and floor point of each). Made on the CPU by `skills/video-styles/scripts/furniture_kit.py` from openhouse-3d's procedural furniture (MIT); no photos or third-party models |
| `brand-brief.md` | your brand brief, if you chose to save it here |

Claude adds to this folder with `skills/video-styles/scripts/save-to-repo.sh` after each new style. The repository is public, so anything saved here can be seen by anyone. Only original rebuilds are saved here: no footage, logos, people or copied artwork from the reference.
