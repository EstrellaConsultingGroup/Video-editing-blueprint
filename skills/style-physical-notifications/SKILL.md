---
name: style-physical-notifications
description: "Edit a talking-head video in the Physical Notifications style - story told through notifications: each line you say drops in under your chin as a phone notification that bounces and stacks, with a ding. The cards carry the words, so no captions. Use when the user asks for notifications, texts, messages popping up, reminders, \"texts I got\", day-in-the-life, dialogue told as notifications, or types /style-physical-notifications."
---

# Physical Notifications

Story told through notifications: each line you say drops in under your chin as a phone notification that bounces and stacks, with a ding. The cards carry the words, so no captions.

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and section 0 of `EDITING-RULES.md` there (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit. Keep replies short and do the work for the user.

## The look
- Clean grade
- Every sentence you say drops in under your chin as a phone notification card: it falls, tilts, bounces and settles, with a ding
- Newer cards push older ones down; only the 2 newest stay
- Alternating punch-ins. No captions: the cards carry the words.

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4
$PY $ST plan physical-notifications VIDEO.mp4          # writes VIDEO_physical-notifications.json and lists every layer
$PY $ST render VIDEO_physical-notifications.json VIDEO.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_physical-notifications.json VIDEO.mp4 VIDEO_physical-notifications.mp4
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read.

## Tuning
- Rewrite the cards in the plan (`items`: `at` seconds after the layer start, `app`, `title`, `body`): real-sounding texts are the whole point.
- Dark cards: `"theme": "dark"`. Cards at the top: `"pos": "top"`. More cards: `"keep": 3`.
- For iMessage-style bubbles use the effects skill `messages` instead or as well.
