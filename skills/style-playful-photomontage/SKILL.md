---
name: style-playful-photomontage
description: "Edit a talking-head video in the Playful Photomontage style - bright, playful collage: polaroids of your photos pop in around you, die-cut stickers, bubbly outlined captions, snappy punch-ins. Use when the user asks for photomontage, collage, scrapbook-y photos popping in, playful, fun recap, lifestyle or travel edits with lots of pictures, or types /style-playful-photomontage."
---

# Playful Photomontage

Bright, playful collage: polaroids of your photos pop in around you, die-cut stickers, bubbly outlined captions, snappy punch-ins.

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and section 0 of `EDITING-RULES.md` there (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit. Keep replies short and do the work for the user.

## The look
- Bright punchy grade
- Polaroids of your photos pop in beside your head on key words, each with a hand-written caption
- Die-cut stickers (stars, sparkles, hearts, smileys) alternate with the photos
- Bubbly outlined captions, yellow on the spoken word
- Snappy alternating punch-ins every other sentence, pops on every sticker

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4
$PY $ST plan playful-photomontage VIDEO.mp4 --images <photo folder>          # writes VIDEO_playful-photomontage.json and lists every layer
$PY $ST render VIDEO_playful-photomontage.json VIDEO.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_playful-photomontage.json VIDEO.mp4 VIDEO_playful-photomontage.mp4
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read.

Ask once for a folder of their photos or b-roll; if they have none, carry on (the plan's NOTE says what was used instead).

## Tuning
- Give it a folder of 6-12 photos (`--images`). Without it, stills from your own video are used.
- Change photo captions in the plan (`caption`), or set `"tape": true` for a taped look.
- More chaos: lower `emphasis_gap` in styles.json or duplicate `sk-photo` layers with different `index`/`x`/`y`. Effects `fan-build` and `noise` fit this style.
