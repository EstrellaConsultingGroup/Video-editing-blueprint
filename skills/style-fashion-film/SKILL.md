---
name: style-fashion-film
description: "Edit a talking-head video in the Fashion Film style - a fashion film where the footage carries everything: a crisp, slightly desaturated grade, one white word at a time coming out of a soft blur, and every other line the shot shrinks to a clean card over a blurred copy of itself. Use when the user asks for fashion, beauty, luxury, editorial film, model, outfit, brand film, aesthetic, minimal type, or types /style-fashion-film."
---

# Fashion Film

A fashion film where the footage carries everything: a crisp, slightly desaturated grade, one white word at a time coming out of a soft blur, and every other line the shot shrinks to a clean card over a blurred copy of itself.

> Rebuilt from the `fashion` theme of [blotato/contentskills](https://github.com/blotato/contentskills) (MIT, by Blotato): its palette, fonts and signature moves, redrawn for this engine. Original: [library/themes/fashion/](https://github.com/blotato/contentskills/tree/b8b6b0fea1ab6678caaaebfa21e15ed43c4be5eb/library/themes/fashion/).

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and `EDITING-RULES.md` there: its section 0 (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit, the rest before editing a plan by hand. Keep replies short and do the work for the user.

## The look
- A crisp, slightly desaturated grade
- One white word at a time in heavy capitals, its letters coming out of a soft blur
- Every other line the shot shrinks to a clean rounded card over a blurred, enlarged copy of itself
- Very little else: the footage carries it

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4
$PY $ST plan fashion-film VIDEO.mp4          # writes VIDEO_fashion-film.json and lists every layer
$PY $ST render VIDEO_fashion-film.json VIDEO.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_fashion-film.json VIDEO.mp4 VIDEO_fashion-film.mp4
$PY ~/.claude/skills/video-quality-check/scripts/qc.py VIDEO_fashion-film.mp4 --words VIDEO.words.json
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read. Fix every FAIL from the quality check.

## Tuning
- Card size: `sk-card` `scale` (0.7 smaller, 0.9 subtle).
- Works best on well-lit footage with movement.
