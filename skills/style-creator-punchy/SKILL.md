---
name: style-creator-punchy
description: "Edit a talking-head video in the Creator Punchy style - classic high-retention creator edit: tight jump cuts, alternating punch-ins with whooshes, big bold captions with the spoken word highlighted, a slam word behind you. Use when the user asks for punchy, high retention, fast talking-head edit, Hormozi-style captions, jump cuts, zooms, \"make it viral\", tips or hot takes, or types /style-creator-punchy."
---

# Creator Punchy

Classic high-retention creator edit: tight jump cuts, alternating punch-ins with whooshes, big bold captions with the spoken word highlighted, a slam word behind you.

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and section 0 of `EDITING-RULES.md` there (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit. Keep replies short and do the work for the user.

## The look
- Tight jump cuts (pauses removed), each covered by a quick whip or flash (house rule)
- Punchy grade
- Alternating snap punch-ins every other sentence, each with a whoosh
- Big bold condensed captions, 3 words at a time, the spoken word in yellow
- A giant word slams in behind your head on the 2 strongest moments, with a thump
- Starburst stickers on key words

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4 --jumpcut
$PY $ST plan creator-punchy VIDEO_cut.mp4          # writes VIDEO_cut_creator-punchy.json and lists every layer
$PY $ST render VIDEO_cut_creator-punchy.json VIDEO_cut.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_cut_creator-punchy.json VIDEO_cut.mp4 VIDEO_cut_creator-punchy.mp4
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read.

## Tuning
- Highlight colour: `sk-captions` `"color": "#00e5ff"`.
- Slam words should be the payoff (numbers, results): edit the `sk-kinetic` `text`.
- Effects `lean-in`, `backdrop-word`, `reject-stamp` and `tap` (follow button) fit here.
