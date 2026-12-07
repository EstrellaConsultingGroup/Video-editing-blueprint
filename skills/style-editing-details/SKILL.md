---
name: style-editing-details
description: "Edit a talking-head video in the Editing Details style - the polish pass: jump cuts, gentle alternating zooms with soft whooshes, clean captions, a progress bar, subtle grade and vignette. Small details that add up. Use when the user asks for polish, clean up, subtle edit, \"make it look professional\", small details, finishing pass, or types /style-editing-details."
---

# Editing Details

The polish pass: jump cuts, gentle alternating zooms with soft whooshes, clean captions, a progress bar, subtle grade and vignette. Small details that add up.

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and section 0 of `EDITING-RULES.md` there (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit. Keep replies short and do the work for the user.

## The look
- Jump cuts, each covered by a quick whip or flash (house rule)
- Clean subtle grade, a light vignette and a hint of grain
- Gentle alternating 1.07x punch-ins, each with a soft whoosh
- Clean captions: spoken word bright, upcoming words dimmed, with a soft band
- A thin progress bar across the top

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4 --jumpcut
$PY $ST plan editing-details VIDEO_cut.mp4          # writes VIDEO_cut_editing-details.json and lists every layer
$PY $ST render VIDEO_cut_editing-details.json VIDEO_cut.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_cut_editing-details.json VIDEO_cut.mp4 VIDEO_cut_editing-details.mp4
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read.

## Tuning
- Brand colour for the bar: `sk-frame` (progress) `"color": "#hex"`.
- Even subtler: `--sfx-gain 0.35` at render, or delete the punches.
- This is a good base layer: add one or two effects from the effects skill on top.
