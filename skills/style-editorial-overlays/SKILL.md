---
name: style-editorial-overlays
description: "Edit a talking-head video in the Editorial Overlays style - magazine editorial: muted warm grade, thin rules with small-caps masthead and handle, an italic serif name title, serif captions, one huge serif word behind you. Use when the user asks for editorial, magazine, essay, elegant, minimal luxury, founder or brand content with serif type, or types /style-editorial-overlays."
---

# Editorial Overlays

Magazine editorial: muted warm grade, thin rules with small-caps masthead and handle, an italic serif name title, serif captions, one huge serif word behind you.

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and section 0 of `EDITING-RULES.md` there (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit. Keep replies short and do the work for the user.

## The look
- Muted warm editorial grade, light grain
- Masthead: thin cream rules top and bottom, small-caps title and handle, an issue line and a page number
- Italic serif name title under the masthead for the first 3 s
- Italic serif captions with a soft band behind them
- One huge serif word behind your head on the strongest moment
- Slow pushes

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4
$PY $ST plan editorial-overlays VIDEO.mp4          # writes VIDEO_editorial-overlays.json and lists every layer
$PY $ST render VIDEO_editorial-overlays.json VIDEO.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_editorial-overlays.json VIDEO.mp4 VIDEO_editorial-overlays.mp4
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read.

## Tuning
- Always pass `--title`, `--handle` and `--name`. Issue line: `sk-frame` `"issue": "NO. 12 · ON CRAFT"`.
- For a full magazine-cover moment add effect `cover-star` with `look: editorial`.
- Effects `split-headline` and `headline-box` match this look.
