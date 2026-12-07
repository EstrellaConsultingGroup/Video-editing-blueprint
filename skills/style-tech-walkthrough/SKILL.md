---
name: style-tech-walkthrough
description: "Edit a talking-head video in the Tech Walkthrough style - clean tech explainer: cool crisp grade, viewfinder frame with REC and timecode, code-style chips typing out key words, mono captions on dark pills. Use when the user asks for tech, tutorial, walkthrough, coding, AI tools, software, how-to, explainer with a techy look, or types /style-tech-walkthrough."
---

# Tech Walkthrough

Clean tech explainer: cool crisp grade, viewfinder frame with REC and timecode, code-style chips typing out key words, mono captions on dark pills.

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and section 0 of `EDITING-RULES.md` there (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit. Keep replies short and do the work for the user.

## The look
- Cool crisp grade
- Camera-viewfinder frame: corner brackets, blinking REC, running timecode, a label bottom left
- Code-style chips (`> word()`) type out beside your head on key terms, with a click
- Mono captions on dark pills, accent colour on the spoken word
- Gentle punch-ins

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4
$PY $ST plan tech-walkthrough VIDEO.mp4          # writes VIDEO_tech-walkthrough.json and lists every layer
$PY $ST render VIDEO_tech-walkthrough.json VIDEO.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_tech-walkthrough.json VIDEO.mp4 VIDEO_tech-walkthrough.mp4
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read.

## Tuning
- Label: `--label "AI EDITING 101"` (or `sk-frame` `text`).
- Rewrite chip text in the plan to real commands or tool names.
- Mix in effects `checklist`, `select-resize`, `apple-toggles` or `liquid-glass-graph` for steps and numbers.
