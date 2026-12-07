---
name: style-paper-scrapbook
description: "Edit a talking-head video in the Paper Scrapbook style - handmade scrapbook: torn paper border with tape, marker captions on tape strips, taped polaroids and hand-drawn doodles around you. Use when the user asks for paper, scrapbook, journal, handmade, crafty, collage with tape, cosy, or types /style-paper-scrapbook."
---

# Paper Scrapbook

Handmade scrapbook: torn paper border with tape, marker captions on tape strips, taped polaroids and hand-drawn doodles around you.

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and section 0 of `EDITING-RULES.md` there (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit. Keep replies short and do the work for the user.

## The look
- Warm paper grade
- Torn cream paper border with tape on the corners around the whole video
- Marker captions on yellow tape strips, red on the spoken word
- Taped polaroids with hand-written captions and red marker doodles (arrow, star, loop) on key words
- Soft paper-rustle sounds

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4
$PY $ST plan paper-scrapbook VIDEO.mp4 --images <photo folder>          # writes VIDEO_paper-scrapbook.json and lists every layer
$PY $ST render VIDEO_paper-scrapbook.json VIDEO.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_paper-scrapbook.json VIDEO.mp4 VIDEO_paper-scrapbook.mp4
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read.

Ask once for a folder of their photos or b-roll; if they have none, carry on (the plan's NOTE says what was used instead).

## Tuning
- `--label "day 12 of 30"` writes a note on the bottom of the paper.
- Photos: `--images` with your own pictures; otherwise stills from the video.
- Effects `crayon-write`, `tape-label` and `scribble` fit perfectly.
