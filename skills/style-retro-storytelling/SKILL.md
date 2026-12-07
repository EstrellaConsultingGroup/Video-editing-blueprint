---
name: style-retro-storytelling
description: "Edit a talking-head video in the Retro Storytelling style - nostalgic home-movie storytelling: faded warm film, halation, grain, light leaks, rounded film frame with an orange date stamp, typewriter captions, slow pushes. Use when the user asks for retro, nostalgic, vintage, film, 90s, home-movie, \"old camera\", date stamp, or storytelling with a warm faded look, or types /style-retro-storytelling."
---

# Retro Storytelling

Nostalgic home-movie storytelling: faded warm film, halation, grain, light leaks, rounded film frame with an orange date stamp, typewriter captions, slow pushes.

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and section 0 of `EDITING-RULES.md` there (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit. Keep replies short and do the work for the user.

## The look
- Faded warm film grade with lifted blacks and halation glow on highlights
- Grain, dust specks, a drifting orange light leak and a soft vignette
- Rounded film-frame corners with a glowing orange date stamp (bottom right)
- Typewriter captions that type out as you speak, with a soft dark band behind them
- Slow push-in during every sentence, warm flash between sentences
- Polaroids of your photos on key moments (needs --images)

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4
$PY $ST plan retro-storytelling VIDEO.mp4 --images <photo folder>          # writes VIDEO_retro-storytelling.json and lists every layer
$PY $ST render VIDEO_retro-storytelling.json VIDEO.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_retro-storytelling.json VIDEO.mp4 VIDEO_retro-storytelling.mp4
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read.

Ask once for a folder of their photos or b-roll; if they have none, carry on (the plan's NOTE says what was used instead).

## Tuning
- Set the date: `sk-frame` option `"date": "JUL 14 '98"`, or `"kind": "vhs"` for a PLAY + tape counter look.
- Less film: lower `sk-finish` `grain`/`leak`; more nostalgic: `sk-grade` look `mono` for a black-and-white memory.
- Pairs well with effects `pause-point` (freeze on a moment) and `huge-strike`.
