---
name: style-sticker-transitions
description: Edit a talking-head video in the Sticker Transitions style - colourful sticker wipes between every sentence, die-cut stickers on key words, bubbly captions, zoom changes hidden under the wipes. Use when the user asks for sticker transitions, wipes, colourful transitions between points, fun fast list videos, or types /style-sticker-transitions.
---

# Sticker Transitions

Colourful sticker wipes between every sentence, die-cut stickers on key words, bubbly captions, zoom changes hidden under the wipes.

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and section 0 of `EDITING-RULES.md` there (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit. Keep replies short and do the work for the user.

## The look
- Punchy grade
- A full-frame sticker wipe between every sentence, cycling colour stripes, blobs and a torn-paper sheet, with whooshes
- Zoom changes hidden under the wipes
- Die-cut stickers on key words (starburst with the word, star, label pill, sparkle)
- Bubbly outlined captions

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4
$PY $ST plan sticker-transitions VIDEO.mp4          # writes VIDEO_sticker-transitions.json and lists every layer
$PY $ST render VIDEO_sticker-transitions.json VIDEO.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_sticker-transitions.json VIDEO.mp4 VIDEO_sticker-transitions.mp4
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read.

## Tuning
- Brand colours: give each `sk-wipe` `"colors": ["#hex", "#hex", "#hex"]`.
- One wipe type only: set `"kind"` on every `sk-wipe`.
- Wipes are 0.5 s; keep them between thoughts, never mid-sentence.
