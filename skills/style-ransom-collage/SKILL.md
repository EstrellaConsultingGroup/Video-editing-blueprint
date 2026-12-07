---
name: style-ransom-collage
description: "Edit a talking-head video in the Ransom Collage style - a hand-made magazine collage: warm paper grade, ransom-note captions with every word cut from a different magazine, taped polaroids of your photos, red marker doodles and torn-paper wipes between sentences. Use when the user asks for collage, ransom note, magazine cut-out, zine, scrapbook letters, crafty, playful, art, or types /style-ransom-collage."
---

# Ransom Collage

A hand-made magazine collage: warm paper grade, ransom-note captions with every word cut from a different magazine, taped polaroids of your photos, red marker doodles and torn-paper wipes between sentences.

> Rebuilt from the `collage` theme of [blotato/contentskills](https://github.com/blotato/contentskills) (MIT, by Blotato): its palette, fonts and signature moves, redrawn for this engine. Original: [library/themes/collage/](https://github.com/blotato/contentskills/tree/b8b6b0fea1ab6678caaaebfa21e15ed43c4be5eb/library/themes/collage/).

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and `EDITING-RULES.md` there: its section 0 (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit, the rest before editing a plan by hand. Keep replies short and do the work for the user.

## The look
- A warm paper grade
- Ransom-note captions: every word cut from a different magazine, on its own torn tile, font and tilt
- Taped polaroids of your photos beside your head
- Red marker doodles on key words
- Torn-paper wipes between sentences

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4
$PY $ST plan ransom-collage VIDEO.mp4 --images PHOTOS_FOLDER          # writes VIDEO_ransom-collage.json and lists every layer
$PY $ST render VIDEO_ransom-collage.json VIDEO.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_ransom-collage.json VIDEO.mp4 VIDEO_ransom-collage.mp4
$PY ~/.claude/skills/video-quality-check/scripts/qc.py VIDEO_ransom-collage.mp4 --words VIDEO.words.json
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read. Fix every FAIL from the quality check.

## Tuning
- Photos: `--images <folder>`; without it, stills from your video are used.
- Effects `red-collage` and `scribble` fit here.
