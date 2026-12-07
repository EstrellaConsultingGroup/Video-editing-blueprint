---
name: style-from-reference
description: "Learn the editing style of a reference video (a YouTube, Instagram or TikTok link, or a file) and apply it to the user's OWN talking-head footage: studies up to a minute of the reference frame by frame, measures its pace, grade and colours, writes a one-page style card, turns it into a saved custom style for the video-styles engine, rebuilds its signature graphics (stat cards, list cards, title bars...) as reusable templates in the same design language, edits the user's video in it, and saves the style and graphics to the user's Video-editing-blueprint repository. Use when the user shares a video and says edit mine like this, copy this style onto my video, make my videos look like this creator's, match this look, or types /style-from-reference. To only study a style and get a sample clip (no footage of theirs), use copy-video-style."
---

# Style from a reference: copy the look onto your own video

> Learned from [jasonc00person/claude-copy-style](https://github.com/jasonc00person/claude-copy-style) (MIT, by Jason Cooperson). It teaches how to study a reference: wide sheets first, then 12-fps bursts through each signature move, measured cuts and real colours, all written up on a style card. That kit stops at a sample clip. Here the style becomes a reusable custom style that edits the user's own footage. Original: [claude-copy-style](https://github.com/jasonc00person/claude-copy-style/tree/82e9a04f3587c58cd98077c6ee17f72f25b3ecc5/).

The user is usually a creator, not a coder: plain words, one line on what you're doing, then do it. Never ask them to run commands.

```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
KIT=~/.claude/skills/copy-video-style/kit/style.mjs     # the study tools (sheets, frames, cuts, colours)
```

## 0. Ready?
Check `node --version` (22+), `ffmpeg -version`, and `yt-dlp --version` (needed for links). If any are missing, follow `~/.claude/skills/copy-video-style/setup.md`. Also run the `video-styles` setup (its SKILL.md step 0). Graphics render with HyperFrames (Node 22+, downloaded on first use; GSAP comes from `cdn.jsdelivr.net`).

## 1. Bring the reference in and study it
1. Make a study folder (default `~/copy-style/<short-name>`). Bring in up to a minute of the reference: the first minute, unless they name a part.
   ```bash
   node $KIT init ~/copy-style/<name> && cd ~/copy-style/<name>
   node style.mjs reference "<link or file>" [--from 2:10]
   node style.mjs cuts && node style.mjs sheet && node style.mjs colors
   ```
   If a link won't download (Instagram and TikTok sometimes block it), ask them to save the video and drop the file in.
2. **Read every sheet**, every tile, in order. Write down in plain words what happens and what keeps coming back.
3. **Pick the signature moves: all of them.** Every move a viewer would recognise this editor by. There is no cap.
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
Copy [style-card.md](style-card.md) into the study folder and fill it in with real numbers (hex codes, seconds, cuts a minute, shares of the frame). Keep it to one page. Also save a copy as `~/.claude/brand/style-cards/<style-name>.md`. Show the user its key lines ("Here's what I found: ...") and keep going.

List the reference's **graphics** on the card too: every designed element that isn't captions, such as stat cards, step or list cards, title bars, labels, arrows, progress bars and lower thirds. For each one, note:
- when it appears (on a number, a list word, each sentence, the opening);
- where it sits;
- its colours, type and corner shapes;
- how it comes in and goes out, in tiles at 12 fps.

## 3. Turn the card into a custom style
Write a recipe in the user's styles file, `~/.claude/brand/video-styles.json`. If the file is missing, create it as `{}`. If it exists, read it first and keep the other styles. Start from `recipe` in `study/measure.json`, then map the card onto the engine (`~/.claude/skills/video-styles/SKILL.md` lists every option):

| Card says | Recipe key |
|---|---|
| the grade (from `measure`) | `grade_custom`: `sat`, `con`, `warm`, `lift`, `crush`, `expo`, plus `sh`/`hi` tints. Nudge by eye after the first check frames |
| pace: cuts a minute | `camera` (`alternate` fast, `gentle` medium, `push` slow, `card` for a shrink-to-card move), `zoom`, `jumpcut`, `emphasis_gap` |
| captions: font feel, colours, box, words at a time | `captions` (the closest built-in style), plus `caption_cfg` to override any of: `kind` (font: anton, bold, montb, tight, bebas, comic, comicb, chalk, mono, techmono, didonei, hand...), `size` (share of width, 0.05-0.11), `fill`, `hl` (the spoken word), `box` (`#rrggbbaa`), `outline`, `stroke`, `upper`, `words`, `radius`, `scrim`, `reveal`, `one`, `frost`, `glow` (neon halo), `title` (Title Case), plus `em_kind`/`em_scale` for a punchline word in a second font |
| caption position | `caption_pos`: low, mid, top, or 0-1 |
| the accent colour | `accent`, `caption_color`, `kinetic_color`, `burst_color` |
| big words behind the person | `behind: "kinetic"`, `behind_count`, `kinetic_font`, `kinetic_stroke`, `kinetic_reveal` |
| graphics on key words | `moments`: sticker, photo, cutaway, flash, callout, doodle, burst, stamp, quote (plus `stickers`, `quote_theme`) |
| transitions | `transitions`: wipe (`wipe`: stripes, blob, paper), flash, or whip (motion-blur whip; `whip_mix` alternates direction). `transition_on: clause` also puts them at commas |
| texture | `finish`: grain, vignette, leak, dust, scan, halftone, flicker; `frame`: any `sk-frame` kind |
| a hook box, progress bar or name title | `hook`, `progress`, `lower_third` |

Also set:
- `"about"`: one sentence, the way an editor would say it;
- `"learned_from"`: the reference's title or file name.

Name the style after the reference in a few words.

If a signature move has no layer in the engine, say so. Then use the nearest layer, or add an `effects` skill effect to the plan by hand. If it's a designed graphic, rebuild it in step 3b.

`$PY $ST list` shows the saved style, marked "(yours)".

## 3b. Rebuild the signature graphics
Rebuild **every** designed graphic in the reference (not just the signature moves) as a reusable template **in the same design language**: same feel, colours, type, shapes, position and motion, with *new* content filled from what the user says. Each one is a small HyperFrames composition with a transparent background, laid over the video by the `sk-graphic` layer.

1. Start one from the template. It goes in `~/.claude/brand/graphics/<name>/`; name it `<style-name>-<what>`, e.g. `neon-hustle-stat`.
   ```bash
   $PY $ST graphic new <name>
   ```
2. Rewrite its `index.html` from the close-up frames. The rules are in the comment at its top. In short:
   - 1080x1920 with a transparent background, inside the safe zone;
   - one variable for each piece of text or colour that changes;
   - GSAP timings counted from the 12-fps tiles (tiles ÷ 12 = seconds);
   - the measured hex colours, and the closest font (or a `.ttf` in `assets/`).

   The built-in graphics show the patterns: `stat-counter` (a count-up), `step-card` (list steps) and `headline-bar` (word-by-word blocks). They're in `~/.claude/skills/video-styles/graphics/`.
3. Fill in `graphic.json`:
   - `description`;
   - `kind`;
   - `style`: the style's name;
   - `learned_from`;
   - `on`: when it fires (`start`, `number`, `list`, `sentence`, `clause`, `last`, `words` with a `words` list, `emphasis`), and `duration` (`"next"` for an always-on element that advances, like a counter);
   - `fills`: which words fill each variable. The options are `word`, `word_lower`, `number`, `after`, `before`, `phrase`, `sentence`, `rest`, `beat`, `keyword`, `slug`, `count`, `total`, `index`, `items`, or fixed text;
   - `hide_captions`, `behind`, `lead` and `sfx`;
   - `follow: "face"` for a graphic that tracks the face (draw it around a face at 540, 960, 300 px wide), and `silhouette: "#hex"` for a full-screen card where the person becomes a cut-out shape.
4. Test it over their footage, and over a still of the reference next to it, then compare:
   ```bash
   $PY $ST graphic test <name> --vars '{"value": 48000, "label": "followers"}' --over <their video> --at 3 --out g.jpg
   ```
   The sheet shows 8 moments with the safe zone in green. Compare it with the reference's 12-fps sheet: entrance, hold, exit, colours and weight. Fix it and test again until it reads as the same designer's work.
5. Add the signature graphics to the style's recipe as entries in `graphics`, and every other one to `graphics_optional` (saved, listed, not placed until moved into `graphics`). Values in the recipe override graphic.json:
   ```json
   "graphics": [{"graphic": "neon-hustle-stat", "on": "number", "max": 2, "vars": {"suffix": "+"}},
                {"graphic": "neon-hustle-step", "on": "list"}]
   ```
   `every` (every Nth sentence), `max`, `duration`, `fills` and `vars` are also allowed. `plan` then places them on the right words. Captions step aside during cards whose `hide_captions` is true.

Rebuild the look, never the artwork:
- no logos, brand names, watermarks, mascots, photos, people or footage from the reference;
- no tracing its exact layout pixel for pixel.

If a graphic needs a picture (an icon, say), draw a simple original one in CSS or SVG.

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
- **Save it to the repository.** The user has asked for every copied style and graphic to be kept there. Run this without asking:
  ```bash
  bash ~/.claude/skills/video-styles/scripts/save-to-repo.sh "Save learned style: <name> (from <reference title>)"
  ```
  It copies `~/.claude/brand/video-styles.json`, `graphics/` and `style-cards/` into the clone's `brand/` folder, then commits and pushes. End the commit message with the session's attribution lines, if any.
  - If no clone is found, or the push is refused: in a cloud session, attach `EstrellaConsultingGroup/Video-editing-blueprint` with push access (the `add_repo` tool), clone it, and pass its path as the second argument.
  - The repository is public: mention that once, the first time you save.
  - The next `install.sh` brings everything back in any new session.

## Rules
- **Copy the style, not the content.** Take general traits: colours, type feel, pace and how things move. Rebuild its graphics as original templates in that design language, with new content. Never take the reference's footage, logos, people, script, or its exact artwork.
- Carry over every signature move and rebuild every graphic the reference uses. There is no limit on how many. Put them all in `graphics`; use `graphics_optional` only for a graphic the user asks to keep out of their edits. But never crowd the frame: the engine shows one graphic at a time, spaced at least `graphic_gap` seconds apart (default 2.5), keeps them off the face and the captions, and skips one rather than crowd. Check the frames, and raise `graphic_gap` if it still feels busy.
- Readability, the safe zone and the house rules (`video-styles/EDITING-RULES.md`, section 0) beat matching the reference.
- Fonts: you can't know the exact font from a still. Pick the closest one the engine has, and say it's a close match.
