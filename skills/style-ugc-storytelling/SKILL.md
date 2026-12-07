---
name: style-ugc-storytelling
description: "Edit a talking-head video in the Ugc Storytelling style - native, authentic UGC: almost no grade, platform-style white box captions in sentence case, a hook box on top for the first 3 seconds. Nothing flashy. Use when the user asks for UGC, ad, testimonial, native TikTok look, authentic, raw, unpolished, \"doesn't look edited\", or types /style-ugc-storytelling."
---

# Ugc Storytelling

Native, authentic UGC: almost no grade, platform-style white box captions in sentence case, a hook box on top for the first 3 seconds. Nothing flashy.

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and section 0 of `EDITING-RULES.md` there (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit. Keep replies short and do the work for the user.

## The look
- Jump cuts, each covered by a quick whip or flash (house rule), almost no grade
- A hook box at the top (white rounded boxes, black text) for the first 3 s
- Native-looking white-box captions in sentence case, one sentence at a time
- Nothing else: authenticity is the style

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4 --jumpcut
$PY $ST plan ugc-storytelling VIDEO_cut.mp4          # writes VIDEO_cut_ugc-storytelling.json and lists every layer
$PY $ST render VIDEO_cut_ugc-storytelling.json VIDEO_cut.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_cut_ugc-storytelling.json VIDEO_cut.mp4 VIDEO_cut_ugc-storytelling.mp4
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read.

## Tuning
- Always write the hook yourself: `--hook "I tried this for 30 days"`. Ask the user for the claim or product.
- Captions lower: `sk-captions` `"pos": "low"`.
- Resist adding effects; one `tap` (follow) at the end is the most to add.
