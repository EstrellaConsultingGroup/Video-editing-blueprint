---
name: style-archive-documentary
description: "Edit a talking-head video in the Archive Documentary style - an archive documentary: silver black-and-white footage with gate weave, grain and dust, a film-gate edge, a 'from the archive' label with a crimson bar, condensed white captions on dark label bars, your b-roll as torn-paper cutaways. Use when the user asks for documentary, history, archive, old footage, black and white, retrospective, biography, \"the story of\", or types /style-archive-documentary."
---

# Archive Documentary

An archive documentary: silver black-and-white footage with gate weave, grain and dust, a film-gate edge, a 'from the archive' label with a crimson bar, condensed white captions on dark label bars, your b-roll as torn-paper cutaways.

> Rebuilt from the `historical` theme of [blotato/contentskills](https://github.com/blotato/contentskills) (MIT, by Blotato): its palette, fonts and signature moves, redrawn for this engine. Original: [library/themes/historical/](https://github.com/blotato/contentskills/tree/b8b6b0fea1ab6678caaaebfa21e15ed43c4be5eb/library/themes/historical/).

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and `EDITING-RULES.md` there: its section 0 (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit, the rest before editing a plan by hand. Keep replies short and do the work for the user.

## The look
- Silver black-and-white grade with gate weave, grain, dust and a slight flicker
- A rounded film-gate edge
- A "From the archive" label with a crimson bar (and a date if you give one)
- Condensed white captions on dark label bars
- Your b-roll photos as torn-paper cutaways on key words

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4
$PY $ST plan archive-documentary VIDEO.mp4 --images PHOTOS_FOLDER          # writes VIDEO_archive-documentary.json and lists every layer
$PY $ST render VIDEO_archive-documentary.json VIDEO.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_archive-documentary.json VIDEO.mp4 VIDEO_archive-documentary.mp4
$PY ~/.claude/skills/video-quality-check/scripts/qc.py VIDEO_archive-documentary.mp4 --words VIDEO.words.json
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read. Fix every FAIL from the quality check.

## Tuning
- Label and date: edit the `sk-frame` `text` and `date` ("Brooklyn, 1987").
- Photos stay in colour inside the cutaways; set `"grade": "archive"` on `sk-cutaway` for black and white.
