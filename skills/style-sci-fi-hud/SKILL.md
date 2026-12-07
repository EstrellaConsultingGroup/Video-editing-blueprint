---
name: style-sci-fi-hud
description: "Edit a talking-head video in the Sci-Fi HUD style - a sci-fi interface: cool teal grade, glowing cyan corner brackets, a timecode readout and a scanning line, mono captions in outlined dark plates, glowing words behind you, command chips typing out key words. Use when the user asks for sci-fi, futuristic, HUD, interface, cyberpunk, AI, tech launch, gaming, space, or types /style-sci-fi-hud."
---

# Sci-Fi HUD

A sci-fi interface: cool teal grade, glowing cyan corner brackets, a timecode readout and a scanning line, mono captions in outlined dark plates, glowing words behind you, command chips typing out key words.

> Rebuilt from the `futuristic` theme of [blotato/contentskills](https://github.com/blotato/contentskills) (MIT, by Blotato): its palette, fonts and signature moves, redrawn for this engine. Original: [library/themes/futuristic/](https://github.com/blotato/contentskills/tree/b8b6b0fea1ab6678caaaebfa21e15ed43c4be5eb/library/themes/futuristic/).

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and `EDITING-RULES.md` there: its section 0 (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit, the rest before editing a plan by hand. Keep replies short and do the work for the user.

## The look
- Cool teal grade with scanlines
- Glowing cyan corner brackets, a ruler, a timecode readout and a slow scanning line
- Mono captions in dark plates with a cyan outline, the spoken word in cyan
- Command chips type out key words beside your head
- A glowing word assembles letter by letter behind you

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4
$PY $ST plan sci-fi-hud VIDEO.mp4          # writes VIDEO_sci-fi-hud.json and lists every layer
$PY $ST render VIDEO_sci-fi-hud.json VIDEO.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_sci-fi-hud.json VIDEO.mp4 VIDEO_sci-fi-hud.mp4
$PY ~/.claude/skills/video-quality-check/scripts/qc.py VIDEO_sci-fi-hud.mp4 --words VIDEO.words.json
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read. Fix every FAIL from the quality check.

## Tuning
- Readout text: edit the `sk-frame` `text` ("MISSION LOG // DAY 12").
- Effects `glass-widgets` and `timeline` fit here.
