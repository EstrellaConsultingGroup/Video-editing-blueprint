---
name: style-grunge-poster
description: "Edit a talking-head video in the Grunge Poster style - a photocopied street poster: crushed, desaturated high-contrast footage, torn black paper edges with tape, black capitals on bone-paper strips, rubber stamps slammed onto key words, a spray-paint word behind you. Use when the user asks for grunge, punk, street poster, photocopy, zine, raw, gritty, edgy, music, streetwear, or types /style-grunge-poster."
---

# Grunge Poster

A photocopied street poster: crushed, desaturated high-contrast footage, torn black paper edges with tape, black capitals on bone-paper strips, rubber stamps slammed onto key words, a spray-paint word behind you.

> Rebuilt from the `grunge` theme of [blotato/contentskills](https://github.com/blotato/contentskills) (MIT, by Blotato): its palette, fonts and signature moves, redrawn for this engine. Original: [library/themes/grunge/](https://github.com/blotato/contentskills/tree/b8b6b0fea1ab6678caaaebfa21e15ed43c4be5eb/library/themes/grunge/).

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and `EDITING-RULES.md` there: its section 0 (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit, the rest before editing a plan by hand. Keep replies short and do the work for the user.

## The look
- Crushed, desaturated, high-contrast photocopy grade with heavy grain and dust
- Torn black paper edges top and bottom with tape
- Black capitals on bone-paper tape strips, the spoken word in hot red-orange
- Rubber stamps slam onto key words with a thump
- A spray-paint word behind your head
- Hard snap punch-ins with thumps

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4 --jumpcut
$PY $ST plan grunge-poster VIDEO_cut.mp4          # writes VIDEO_cut_grunge-poster.json and lists every layer
$PY $ST render VIDEO_cut_grunge-poster.json VIDEO_cut.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_cut_grunge-poster.json VIDEO_cut.mp4 VIDEO_cut_grunge-poster.mp4
$PY ~/.claude/skills/video-quality-check/scripts/qc.py VIDEO_cut_grunge-poster.mp4 --words VIDEO_cut.words.json
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read. Fix every FAIL from the quality check.

## Tuning
- A stencil label at the bottom: `--label "VOL. 07"`.
- Stamp words: edit each `sk-stamp` `text` (e.g. "FACT", "NOPE").
