---
name: style-minimal-launch
description: "Edit a talking-head video in the Minimal Launch style - a quiet product-launch explainer: neutral, slightly dark grade with a vignette, one line of narration at the top revealed word by word, a slow push, and a dark quote card for the key line. Lots of room. Use when the user asks for minimal, product launch, Apple-style, keynote, announcement, calm explainer, premium, understated, or types /style-minimal-launch."
---

# Minimal Launch

A quiet product-launch explainer: neutral, slightly dark grade with a vignette, one line of narration at the top revealed word by word, a slow push, and a dark quote card for the key line. Lots of room.

> Rebuilt from the `minimal` theme of [blotato/contentskills](https://github.com/blotato/contentskills) (MIT, by Blotato): its palette, fonts and signature moves, redrawn for this engine. Original: [library/themes/minimal/](https://github.com/blotato/contentskills/tree/b8b6b0fea1ab6678caaaebfa21e15ed43c4be5eb/library/themes/minimal/).

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and `EDITING-RULES.md` there: its section 0 (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit, the rest before editing a plan by hand. Keep replies short and do the work for the user.

## The look
- A neutral, slightly dark grade with a soft vignette
- One line of narration at the top, revealed word by word
- A dark quote card for the key line
- A slow push. Lots of empty space

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4
$PY $ST plan minimal-launch VIDEO.mp4          # writes VIDEO_minimal-launch.json and lists every layer
$PY $ST render VIDEO_minimal-launch.json VIDEO.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_minimal-launch.json VIDEO.mp4 VIDEO_minimal-launch.mp4
$PY ~/.claude/skills/video-quality-check/scripts/qc.py VIDEO_minimal-launch.mp4 --words VIDEO.words.json
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read. Fix every FAIL from the quality check.

## Tuning
- One quote card is enough: delete the others and their `hide` spans.
- Effects `spotlight` and `dot-reveal` fit a launch.
