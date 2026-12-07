---
name: style-lifestyle-airy
description: "Edit a talking-head video in the Lifestyle Airy style - a bright, airy lifestyle look: lifted warm grade, heavy dark captions on pale mint-cream paper pills with the spoken word in terracotta, your photos on paper mats and little pill labels on key words. Nothing slams. Use when the user asks for lifestyle, wellness, home, food, morning routine, soft, airy, bright, calm, vlog, or types /style-lifestyle-airy."
---

# Lifestyle Airy

A bright, airy lifestyle look: lifted warm grade, heavy dark captions on pale mint-cream paper pills with the spoken word in terracotta, your photos on paper mats and little pill labels on key words. Nothing slams.

> Rebuilt from the `lifestyle` theme of [blotato/contentskills](https://github.com/blotato/contentskills) (MIT, by Blotato): its palette, fonts and signature moves, redrawn for this engine. Original: [library/themes/lifestyle/](https://github.com/blotato/contentskills/tree/b8b6b0fea1ab6678caaaebfa21e15ed43c4be5eb/library/themes/lifestyle/).

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and `EDITING-RULES.md` there: its section 0 (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit, the rest before editing a plan by hand. Keep replies short and do the work for the user.

## The look
- A bright, lifted, warm grade
- Heavy dark captions on pale mint-cream pills, the spoken word in terracotta
- Your photos on white paper mats beside your head
- Small pill labels and sparkles on key words
- Slow pushes. Nothing slams

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4
$PY $ST plan lifestyle-airy VIDEO.mp4 --images PHOTOS_FOLDER          # writes VIDEO_lifestyle-airy.json and lists every layer
$PY $ST render VIDEO_lifestyle-airy.json VIDEO.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_lifestyle-airy.json VIDEO.mp4 VIDEO_lifestyle-airy.mp4
$PY ~/.claude/skills/video-quality-check/scripts/qc.py VIDEO_lifestyle-airy.mp4 --words VIDEO.words.json
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read. Fix every FAIL from the quality check.

## Tuning
- Photos: `--images <folder>`; without it, stills from your video are used.
- Turn the sound effects down for a calmer feel: `--sfx-gain 0.3`.
