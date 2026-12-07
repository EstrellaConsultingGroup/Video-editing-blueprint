---
name: style-motion-storytelling
description: "Edit a talking-head video in the Motion Storytelling style - cinematic motion story: slow pushes, giant kinetic words slamming in behind you, warm film look with light leaks, flash transitions, elegant serif captions. Use when the user asks for cinematic, motion graphics, kinetic typography, storytelling, launches, big statements, emotional, or types /style-motion-storytelling."
---

# Motion Storytelling

Cinematic motion story: slow pushes, giant kinetic words slamming in behind you, warm film look with light leaks, flash transitions, elegant serif captions.

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and section 0 of `EDITING-RULES.md` there (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit. Keep replies short and do the work for the user.

## The look
- Warm cinematic film grade with a slow light leak and grain
- Slow push-in through every sentence
- Three giant kinetic words slam in behind your head (with motion blur and a thump)
- White flash between sentences
- Elegant italic serif captions with a soft band

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4
$PY $ST plan motion-storytelling VIDEO.mp4          # writes VIDEO_motion-storytelling.json and lists every layer
$PY $ST render VIDEO_motion-storytelling.json VIDEO.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_motion-storytelling.json VIDEO.mp4 VIDEO_motion-storytelling.mp4
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read.

## Tuning
- Choose the kinetic words yourself in the plan: the 3 words the story hinges on.
- Pair with effects `spotlight` (glitter look), `led-sign`, `huge-strike` or `rabbit-hole` for the climax.
- No captions for a pure cinematic feel: delete `sk-captions`.
