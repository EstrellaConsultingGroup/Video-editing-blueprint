---
name: style-comic-book
description: "Edit a talking-head video in the Comic Book style - a printed comic page come to life: punchy saturated grade with Ben-Day halftone dots in the shadows, comic-lettered captions in cream boxes with hard black shadows, jagged POW bursts on key words, a shouted word behind you outlined in ink. Use when the user asks for comic, comic book, cartoon, superhero, pop art, halftone, POW bursts, fun loud energy, kids or gaming content, or types /style-comic-book."
---

# Comic Book

A printed comic page come to life: punchy saturated grade with Ben-Day halftone dots in the shadows, comic-lettered captions in cream boxes with hard black shadows, jagged POW bursts on key words, a shouted word behind you outlined in ink.

> Rebuilt from the `comic` theme of [blotato/contentskills](https://github.com/blotato/contentskills) (MIT, by Blotato): its palette, fonts and signature moves, redrawn for this engine. Original: [library/themes/comic/](https://github.com/blotato/contentskills/tree/b8b6b0fea1ab6678caaaebfa21e15ed43c4be5eb/library/themes/comic/).

This style runs on the shared engine in the `video-styles` skill. Read `~/.claude/skills/video-styles/SKILL.md` once for setup, the check-and-render rules and the layer reference, and `EDITING-RULES.md` there: its section 0 (house rules: storyboard before render, smooth transitions on every cut, layered calls to action, the TikTok phone rule, ad compliance) before every edit, the rest before editing a plan by hand. Keep replies short and do the work for the user.

## The look
- Saturated, contrasty grade with Ben-Day halftone dots in the shadows
- Alternating snap punch-ins with whooshes
- Comic-lettered captions in cream boxes with a hard black drop shadow; the spoken word in red
- A jagged yellow burst with the key word pops beside your head on emphasis words
- One shouted word in yellow outlined in ink, behind your head

## Recipe
```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep VIDEO.mp4 --jumpcut
$PY $ST plan comic-book VIDEO_cut.mp4          # writes VIDEO_cut_comic-book.json and lists every layer
$PY $ST render VIDEO_cut_comic-book.json VIDEO_cut.mp4 check.png --still <2-4 key moments>
$PY $ST render VIDEO_cut_comic-book.json VIDEO_cut.mp4 VIDEO_cut_comic-book.mp4
$PY ~/.claude/skills/video-quality-check/scripts/qc.py VIDEO_cut_comic-book.mp4 --words VIDEO_cut.words.json
```
Look at the check frames before the full render and fix the plan if anything covers the face, gets cut off or is hard to read. Fix every FAIL from the quality check.

## Tuning
- Burst words: edit each `sk-burst` `text` to a sound word ("BAM", "WOW") where it suits.
- Fewer bursts: raise the gap between them, or delete some.
- Effects `reject-stamp` and `tap` fit here.
