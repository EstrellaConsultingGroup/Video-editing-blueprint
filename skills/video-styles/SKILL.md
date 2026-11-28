---
name: video-styles
description: Edit a talking-head video in a complete creator style (12 styles - retro storytelling, playful photomontage, texture cutaways, sticker transitions, tech walkthrough, editorial overlays, paper scrapbook, physical notifications, creator punchy, motion storytelling, UGC storytelling, editing details). Use when the user asks to edit a video "in a style", wants a whole look (grade + captions + overlays + pacing + sound) rather than one effect, asks which style fits their video, or types /video-styles. Each style also has its own style-* skill.
---

# Video styles: whole-video creator looks

A style is a complete edit: colour grade, captions synced to their words, overlays timed to key words, camera moves, transitions, a film finish and synthesised sound effects. It's built on the `effects` skill (~/.claude/skills/effects), so any of its 51 effects can be mixed into a style plan.

The user is usually not technical. Keep replies short, do the work, never ask them to run commands.

```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
```

## 0. One-time setup (skip if `$PY` exists and `$PY -c "import faster_whisper"` works)
`bash ~/.claude/skills/effects/scripts/setup.sh`, then `$PY -m pip install -q faster-whisper "av<16"`.
On Linux without a desktop, MediaPipe also needs `apt-get install -y libegl1 libgles2`.

## 1. Pick the style
Run `$PY $ST list`. Match the user's words to a style. If they're unsure, recommend one from the table below and say why in a sentence.

| Style | Best for |
|---|---|
| `retro-storytelling` | personal stories, nostalgia, "how it started" |
| `playful-photomontage` | lifestyle, travel, recaps with lots of photos |
| `texture-cutaways` | storytelling with b-roll, moody/filmic topics |
| `sticker-transitions` | fun, fast, list-style videos |
| `tech-walkthrough` | tutorials, tools, AI, coding, how-tos |
| `editorial-overlays` | essays, opinions, founders, polished brand content |
| `paper-scrapbook` | crafts, journaling, soft personal content |
| `physical-notifications` | "texts I got", reminders, day-in-the-life, dialogue stories |
| `creator-punchy` | high-retention talking head, tips, hot takes |
| `motion-storytelling` | cinematic stories, big statements, launches |
| `ugc-storytelling` | ads, testimonials, native-looking TikToks |
| `editing-details` | a subtle polish pass on any talking head |

## 2. Prepare
- Styles marked jump-cut (`creator-punchy`, `ugc-storytelling`, `editing-details`) work best on a cut version: `$PY $ST prep <video> --jumpcut` writes `<video>_cut.mp4` with the pauses removed; use that file from here on. Others: `$PY $ST prep <video>` (transcribes only).
- Photo/b-roll styles (`playful-photomontage`, `texture-cutaways`, `paper-scrapbook`, `retro-storytelling`) want a folder of the user's photos or clips: ask once ("Do you have photos or b-roll to drop in? Otherwise I'll use stills from your video"). Pass it as `--images <folder>`.

## 3. Plan
`$PY $ST plan <style> <video> [--images DIR] [--title "..."] [--handle "@..."] [--name "..."] [--hook "..."] [--label "..."]`
- `--title` / `--handle`: editorial masthead. `--name` + `--title`: editorial name title. `--hook`: UGC hook text (default: first sentence). `--label`: paper scrapbook bottom note, or the tech frame's label.
- It writes `<video>_<style>.json` and prints every layer with its time. Read the NOTE lines.
- Edit the JSON when the auto-picks are wrong: emphasis words come from a heuristic (numbers, names, long words). Change `text`, move `start`/`end`, delete layers, or add any `effects` skill effect (`{"fx": "orbit", "start": 3, "end": 6}`) or any `sk-*` layer below.

## 4. Check, then render
1. Check frames (fast): `$PY $ST render <plan.json> <video> <folder>/check.png --still 2.1,6.4,11.0`, picking the middle of the key moments in the plan. Look at the PNGs yourself. Fix anything covering the face, cut off at the edge, or unreadable.
2. Render: `$PY $ST render <plan.json> <video> <name>_<style>.mp4`. It keeps the original audio and mixes in sound effects (`--no-sfx` to skip, `--sfx-gain 0.4` to make them quieter). 1080p by default (`--width 2160` for 4K, slower). Allow about 7x the video length to render on a laptop.
3. Tell them where the file is, and remind them in one line to watch it before posting.

The "Exception ignored ... NoneType" lines at the end of a render are harmless MediaPipe shutdown noise.

## Style layers (`sk-*`) for hand-edited plans
| Layer | What it does | Options |
|---|---|---|
| `sk-grade` | colour grade | `look`: retro, film-warm, editorial, tech, ugc, punchy, clean, paper, mono; `amount` |
| `sk-finish` | film finish | `grain` (0-0.12), `vignette` (0-0.5), `leak` (light leak 0-0.6), `dust`, `scan` |
| `sk-punch` | camera move on the face | `zoom` (max 2), `mode`: snap, smooth, out; `from` |
| `sk-flash` | flash of light | `color`, `strength` |
| `sk-captions` | captions synced to words | `style`: pop, clean, box, type, serif, hand, sticker, mono; `pos`: low, mid, top or 0-1; `color` (highlight); `max_words`; `scale` |
| `sk-hook` | hook text above the head | `text`, `style`, `scale` |
| `sk-sticker` | die-cut sticker beside the head | `kind`: star, sparkle, heart, smiley, burst, label, arrow, doodle-star, doodle-circle; `text`, `color`, `side`, `x`, `y`, `size`, `rot` |
| `sk-photo` | polaroid of a photo | `images`, `index`, `caption`, `tape`, `side`, `x`, `y`, `size`, `behind` |
| `sk-cutaway` | cutaway to b-roll | `images`, `index`, `mode`: full, torn, polaroid; `grade` |
| `sk-kinetic` | big word slams in | `text`, `color`, `pos`: behind, front, low; `font`, `size` |
| `sk-notify` | stacking notification cards | `items`: [{at, app, title, body}], `keep`, `theme`: light/dark, `pos`: chin/top |
| `sk-callout` | code chip types out | `text`, `side`, `color` |
| `sk-wipe` | full-frame transition | `kind`: stripes, blob, paper; `colors` |
| `sk-frame` | whole-video frame | `kind`: paper, retro, vhs, editorial, tech, progress; `title`, `handle`, `issue`, `date`, `text`, `total`, `color` |
| `sk-lower-third` | editorial name title | `text`, `sub`, `y` |

Every layer also takes `sfx` (pop, whoosh, thump, ding, click, shutter, paper, riser, or null), `sfx_at` and `sfx_gain`.

## Rules
- Never cover the face. If a check frame shows something on the face, move it (`x`/`y`/`side`/`pos`), shorten the text, or put it `behind`.
- Don't stack too much: about one moment every 2-4 seconds. Delete layers rather than crowd the frame.
- These are original looks inspired by common creator editing genres, not copies of any creator's or product's templates. Music isn't included; suggest they add a track in CapCut or their app.
