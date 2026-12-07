---
name: style-chalkboard-explainer
description: "Edit a talking-head video in the Chalkboard Explainer style - a classroom blackboard for fast explainers: you inside a green slate frame, captions chalked on the board in handwriting with yellow chalk for the word you're saying, chalk arrows and circles on key words. Use when the user asks for chalkboard, blackboard, classroom, teacher, lesson, explainer, maths, \"explain like I am five\", educational, or types /style-chalkboard-explainer."
---

# Chalkboard Explainer

A classroom blackboard for fast explainers: you inside a green slate frame, captions chalked on the board in handwriting with yellow chalk for the word you're saying, chalk arrows and circles on key words.

> Rebuilt from the `chalkboard` theme of [blotato/contentskills](https://github.com/blotato/contentskills) (MIT, by Blotato): its palette, fonts and signature moves, redrawn for this engine. Original: [library/themes/chalkboard/](https://github.com/blotato/contentskills/tree/b8b6b0fea1ab6678caaaebfa21e15ed43c4be5eb/library/themes/chalkboard/).

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and `EDITING-RULES.md` there: its section 0 (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit, the rest before editing a plan by hand. Keep replies short and do the work for the user.

## The look
- You inside a deep green slate frame with chalk lines
- Captions chalked in handwriting on green, the spoken word in yellow chalk
- Chalk arrows, stars and circles beside your head on key words
- One big yellow chalk word behind you
- Gentle punch-ins

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4
$PY $ST plan chalkboard-explainer VIDEO.mp4          # writes VIDEO_chalkboard-explainer.json and lists every layer
$PY $ST render VIDEO_chalkboard-explainer.json VIDEO.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_chalkboard-explainer.json VIDEO.mp4 VIDEO_chalkboard-explainer.mp4
$PY ~/.claude/skills/video-quality-check/scripts/qc.py VIDEO_chalkboard-explainer.mp4 --words VIDEO.words.json
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read. Fix every FAIL from the quality check.

## Tuning
- A board label: `--label "Lesson 3: hooks"` writes it at the bottom of the board.
- Effects `checklist`, `timeline` and `crayon-write` fit the classroom feel.
