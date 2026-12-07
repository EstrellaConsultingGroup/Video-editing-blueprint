---
name: style-horror-story
description: "Edit a talking-head video in the Horror Story style - a horror title sequence for scary stories and true crime: cold, nearly colourless footage, a failing lamp flicker, grain and scratches, small wide bone-white captions with the spoken word in rose red, giant letters that switch on in random order behind you. Use when the user asks for horror, scary story, true crime, creepy, mystery, unsolved, paranormal, dark storytelling, or types /style-horror-story."
---

# Horror Story

A horror title sequence for scary stories and true crime: cold, nearly colourless footage, a failing lamp flicker, grain and scratches, small wide bone-white captions with the spoken word in rose red, giant letters that switch on in random order behind you.

> Rebuilt from the `horror` theme of [blotato/contentskills](https://github.com/blotato/contentskills) (MIT, by Blotato): its palette, fonts and signature moves, redrawn for this engine. Original: [library/themes/horror/](https://github.com/blotato/contentskills/tree/b8b6b0fea1ab6678caaaebfa21e15ed43c4be5eb/library/themes/horror/).

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and `EDITING-RULES.md` there: its section 0 (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit, the rest before editing a plan by hand. Keep replies short and do the work for the user.

## The look
- Cold, nearly colourless grade, crushed blacks
- A failing-lamp flicker, grain, dust, scratches and a heavy vignette
- Small, wide bone-white captions with the spoken word in rose red
- Giant letters switch on in random order behind you, then leave as vertical streaks, with a riser
- Slow pushes in. Nothing pops

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4
$PY $ST plan horror-story VIDEO.mp4          # writes VIDEO_horror-story.json and lists every layer
$PY $ST render VIDEO_horror-story.json VIDEO.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_horror-story.json VIDEO.mp4 VIDEO_horror-story.mp4
$PY ~/.claude/skills/video-quality-check/scripts/qc.py VIDEO_horror-story.mp4 --words VIDEO.words.json
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read. Fix every FAIL from the quality check.

## Tuning
- Keep it sparse: one or two big words in the whole video. Delete extra `sk-kinetic` layers.
- Silence before the reveal works better than a sound: set `"sfx": null` on a layer.
- Atmosphere only: no gore, no jump-scare graphics.
