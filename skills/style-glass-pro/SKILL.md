---
name: style-glass-pro
description: "Edit a talking-head video in the Glass Pro style - polished frosted glass for professional talking heads: a clean bright grade, captions on frosted-glass pills that blur what's behind them, glass quote cards with your key line, gentle punch-ins and an azure progress bar. Use when the user asks for professional, corporate, clean, glass, frosted, coach, consultant, founder, LinkedIn-style, polished business, or types /style-glass-pro."
---

# Glass Pro

Polished frosted glass for professional talking heads: a clean bright grade, captions on frosted-glass pills that blur what's behind them, glass quote cards with your key line, gentle punch-ins and an azure progress bar.

> Rebuilt from the `glass` theme of [blotato/contentskills](https://github.com/blotato/contentskills) (MIT, by Blotato): its palette, fonts and signature moves, redrawn for this engine. Original: [library/themes/glass/](https://github.com/blotato/contentskills/tree/b8b6b0fea1ab6678caaaebfa21e15ed43c4be5eb/library/themes/glass/).

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and `EDITING-RULES.md` there: its section 0 (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit, the rest before editing a plan by hand. Keep replies short and do the work for the user.

## The look
- A clean, bright grade
- Captions on frosted-glass pills that blur what is behind them, the spoken word in azure
- Frosted glass quote cards carry your key lines under your chin (captions step aside while a card is up)
- Gentle punch-ins with soft whooshes
- An azure progress bar along the top

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4 --jumpcut
$PY $ST plan glass-pro VIDEO_cut.mp4          # writes VIDEO_cut_glass-pro.json and lists every layer
$PY $ST render VIDEO_cut_glass-pro.json VIDEO_cut.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_cut_glass-pro.json VIDEO_cut.mp4 VIDEO_cut_glass-pro.mp4
$PY ~/.claude/skills/video-quality-check/scripts/qc.py VIDEO_cut_glass-pro.mp4 --words VIDEO_cut.words.json
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read. Fix every FAIL from the quality check.

## Tuning
- Fewer cards: delete `sk-quote` layers, and remove their spans from the captions `hide` list.
- A card can say who said it: `"by": "Your Name"`.
- Effects `glass-widgets` and `liquid-glass` fit here.
