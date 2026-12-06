---
name: style-from-reference
description: "Learn the editing style of a reference video (a YouTube, Instagram or TikTok link, or a file) and apply it to the user's OWN talking-head footage: studies up to a minute of the reference frame by frame, measures its pace, grade and colours, writes a one-page style card, turns it into a saved custom style for the video-styles engine, then edits the user's video in it. Use when the user shares a video and says edit mine like this, copy this style onto my video, make my videos look like this creator's, match this look, or types /style-from-reference. To only study a style and get a sample clip (no footage of theirs), use copy-video-style."
---

# Style from a reference: copy the look onto your own video

> Learned from [jasonc00person/claude-copy-style](https://github.com/jasonc00person/claude-copy-style) (MIT, by Jason Cooperson). It teaches how to study a reference: wide sheets first, then 12-fps bursts through each signature move, measured cuts and real colours, all written up on a style card. That kit stops at a sample clip. Here the style becomes a reusable custom style that edits the user's own footage. Original: `vendor/claude-copy-style/`.

The user is usually a creator, not a coder: plain words, one line on what you're doing, then do it. Never ask them to run commands.

```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
KIT=~/.claude/skills/copy-video-style/kit/style.mjs     # the study tools (sheets, frames, cuts, colours)
```

## 0. Ready?
Check `node --version` (22+), `ffmpeg -version`, and `yt-dlp --version` (needed for links). If any are missing, follow `~/.claude/skills/copy-video-style/setup.md`. Also run the `video-styles` setup (its SKILL.md step 0).

## 1. Bring the reference in and study it
1. Make a study folder (default `~/copy-style/<short-name>`). Bring in up to a minute of the reference: the first minute, unless they name a part.
   ```bash
   node $KIT init ~/copy-style/<name> && cd ~/copy-style/<name>
   node style.mjs reference "<link or file>" [--from 2:10]
   node style.mjs cuts && node style.mjs sheet && node style.mjs colors
   ```
   If a link won't download (Instagram and TikTok sometimes block it), ask them to save the video and drop the file in.
2. **Read every sheet**, every tile, in order. Write down in plain words what happens and what keeps coming back.
3. **Pick the signature moves: three at most.** These are the things a viewer would recognise this editor by.
4. **Get close on each one:**
   - `node style.mjs sheet --from 3 --to 4.5 --fps 12` shows each move frame by frame. Each tile is 1/12 s, so count tiles to time the move.
   - `node style.mjs frames --at 3.9` gives full-size stills for type, sizes, margins and boxes.
5. **Measure the look against their footage** (this is what makes it theirs):
   ```bash
   $PY $ST measure reference/study.mp4 --against <their video> --out study/measure.json
   ```
   It reports:
   - the reference's pace (cuts a minute);
   - its picture: brightness, blacks, whites, contrast, saturation and warmth;
   - its main colours and its accent colour.

   It also writes a **starting recipe**: a grade (exposure included) that moves *their* footage toward the reference's look, the camera pace, and an accent colour.

The kit prints times as seconds into the studied stretch. When you studied from a `--from` start, add that start before telling the user a moment.

## 2. Write the style card
Copy [style-card.md](style-card.md) into the study folder and fill it in with real numbers (hex codes, seconds, cuts a minute, shares of the frame). Keep it to one page. Show the user its key lines ("Here's what I found: ...") and keep going.

## 3. Turn the card into a custom style
Write a recipe in the user's styles file, `~/.claude/brand/video-styles.json`. If the file is missing, create it as `{}`. If it exists, read it first and keep the other styles. Start from `recipe` in `study/measure.json`, then map the card onto the engine (`~/.claude/skills/video-styles/SKILL.md` lists every option):

| Card says | Recipe key |
|---|---|
| the grade (from `measure`) | `grade_custom`: `sat`, `con`, `warm`, `lift`, `crush`, `expo`, plus `sh`/`hi` tints. Nudge by eye after the first check frames |
| pace: cuts a minute | `camera` (`alternate` fast, `gentle` medium, `push` slow, `card` for a shrink-to-card move), `zoom`, `jumpcut`, `emphasis_gap` |
| captions: font feel, colours, box, words at a time | `captions` (the closest built-in style), plus `caption_cfg` to override any of: `kind` (font: anton, bold, montb, tight, bebas, comic, comicb, chalk, mono, techmono, didonei, hand...), `size` (share of width, 0.05-0.11), `fill`, `hl` (the spoken word), `box` (`#rrggbbaa`), `outline`, `stroke`, `upper`, `words`, `radius`, `scrim`, `reveal`, `one`, `frost` |
| caption position | `caption_pos`: low, mid, top, or 0-1 |
| the accent colour | `accent`, `caption_color`, `kinetic_color`, `burst_color` |
| big words behind the person | `behind: "kinetic"`, `behind_count`, `kinetic_font`, `kinetic_stroke`, `kinetic_reveal` |
| graphics on key words | `moments`: sticker, photo, cutaway, flash, callout, doodle, burst, stamp, quote (plus `stickers`, `quote_theme`) |
| transitions | `transitions`: wipe (`wipe`: stripes, blob, paper) or flash |
| texture | `finish`: grain, vignette, leak, dust, scan, halftone, flicker; `frame`: any `sk-frame` kind |
| a hook box, progress bar or name title | `hook`, `progress`, `lower_third` |

Also set:
- `"about"`: one sentence, the way an editor would say it;
- `"learned_from"`: the reference's title or file name.

Name the style after the reference in a few words.

If a signature move has no layer in the engine, say so. Then use the nearest layer, or add an `effects` skill effect to the plan by hand.

`$PY $ST list` shows the saved style, marked "(yours)".

## 4. Edit their video, compare, fix
```bash
$PY $ST prep <their video> [--jumpcut]            # --jumpcut when the recipe has "jumpcut": true
$PY $ST plan <style-name> <video or video_cut>
$PY $ST render <plan.json> <video> check.png --still <3-4 key moments>
```
Put each check frame next to a reference sheet and actually compare. Do they share the colour feel, type feel, amount of air and kind of motion? Change the recipe (or the plan) and check again, until someone who knows the reference would say the same editor cut it. Then render the full video and run `video-quality-check` on it. Fix every FAIL.

## 5. Hand it over
- Say where the edited video and the style card are.
- Describe the style in one sentence, and name the moves you carried over.
- Say what you couldn't copy and why (a 3D shot, a font you could only match closely, a move with no layer yet).
- Tell them the style is saved: "say *edit this in my <name> style* next time."
- To keep the style across cloud sessions, offer to save a copy as `brand/video-styles.json` in the Video-editing-blueprint repository. That repository is public: say so, and commit only if they agree.

## Rules
- **Copy the style, not the content.** Take general traits: colours, type feel, pace and how things move. Never take the reference's footage, logos, people, script, or its exact graphics and layouts.
- Use three signature moves at most. Leave the rest out rather than crowd the frame.
- Readability and the safe zone (`video-styles/EDITING-RULES.md`) beat matching the reference.
- Fonts: you can't know the exact font from a still. Pick the closest one the engine has, and say it's a close match.
