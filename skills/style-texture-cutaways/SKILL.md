---
name: style-texture-cutaways
description: "Edit a talking-head video in the Texture Cutaways style - tactile, filmic cutaways: heavy grain and dust, quick full-screen cutaways to your b-roll on key words, small clean captions, hard punch-ins. Use when the user asks for texture, cutaways, b-roll, filmic, grainy, documentary-ish storytelling, \"cut to\" shots, or types /style-texture-cutaways."
---

# Texture Cutaways

Tactile, filmic cutaways: heavy grain and dust, quick full-screen cutaways to your b-roll on key words, small clean captions, hard punch-ins.

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and section 0 of `EDITING-RULES.md` there (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit. Keep replies short and do the work for the user.

## The look
- Warm film grade with strong grain, dust and a vignette
- Full-screen cutaways to your b-roll (0.8 s, slow Ken Burns push) on key words, with a whoosh
- Small clean captions that stay on top of the cutaways
- Hard alternating punch-ins

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4
$PY $ST plan texture-cutaways VIDEO.mp4 --images <photo folder>          # writes VIDEO_texture-cutaways.json and lists every layer
$PY $ST render VIDEO_texture-cutaways.json VIDEO.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_texture-cutaways.json VIDEO.mp4 VIDEO_texture-cutaways.mp4
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read.

Ask once for a folder of their photos or b-roll; if they have none, carry on (the plan's NOTE says what was used instead).

## Tuning
- Real cutaways need `--images` (photos, or clips: a still from 1 s in is used). Without it, cutaways become flash punch-ins.
- Longer cutaways: change `end` of each `sk-cutaway`. Torn-paper look: `"mode": "torn"`.
- Keep it to one cutaway every 3-5 s or it turns into a slideshow.
