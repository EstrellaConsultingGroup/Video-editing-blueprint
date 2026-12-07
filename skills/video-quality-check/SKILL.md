---
name: video-quality-check
description: "Check a finished short-form video before it is posted: format (9:16, size, length), sound (TikTok/Reels loudness, peaks, dead air, silence before the first word), picture (black or frozen frames), the face under the app's top bar, captions that don't match what is said, and a contact sheet with the app safe zone drawn on to spot captions or graphics on the face. Use after every render from video-styles or effects, when the user asks to check, review or QA a video, asks \"is this ready to post\", or types /video-quality-check."
---

# Video quality check

> The checks, thresholds and safe zone are adapted from the `quality-check` skill of [blotato/contentskills](https://github.com/blotato/contentskills) (MIT, by Blotato), rebuilt to run on any video file without its server. Original: [skills/quality-check/SKILL.md](https://github.com/blotato/contentskills/tree/b8b6b0fea1ab6678caaaebfa21e15ed43c4be5eb/skills/quality-check/SKILL.md).

Run it on every finished video before you hand it over. Fix every FAIL, then look at the WARNs and the sheet.

```bash
PY=~/.claude/skills/effects/.venv/bin/python
QC=~/.claude/skills/video-quality-check/scripts/qc.py
$PY $QC final.mp4 --words video.words.json      # --words: the words the captions were made from
```

`--sheet path.jpg` names the contact sheet (default `<video>_qc.jpg`), `--json report.json` saves the report, `--lufs -14` sets the house voice level, `--no-faces` skips the face checks. It exits 1 when anything FAILs. It takes about 2 s per 10 s of video, plus a re-transcription when `--words` is given.

## What it checks

| Check | Level | Meaning | Usual fix |
|---|---|---|---|
| `format` | FAIL / WARN | Not portrait, under 3 s (FAIL); not 9:16, under 1080 wide, odd frame rate, over 3 min (WARN) | Render with `--width 1080` from a 9:16 source |
| `audio` | FAIL / WARN | Silent; voice more than 7 LU under or 4 LU over the house level of -14 LUFS (FAIL); true peak over -0.5 dBFS, loudness range over 10 LU, silence before the first word, pauses over 1.5 s (WARN) | `style.py render` levels the voice to -14 LUFS by default. Otherwise `ffmpeg -af loudnorm=I=-14:TP=-1:LRA=9`. Pauses: `prep --jumpcut` |
| `picture` | WARN | Black frames (fades at the start and end are fine), or nothing moving for 2 s or more | A layer failed to draw, or a gap. Add a punch-in, a graphic or a cut |
| `face-top-bar` | FAIL | The face (forehead included) goes above y 220 of 1920, under the app's top bar and search field | A smaller punch-in `zoom`, or less `from` offset |
| `face-tracking` | WARN | No face in over 30% of the sampled frames | Fine during cutaways and b-roll; otherwise something covers the face |
| `captions-heard` | FAIL / WARN | The finished audio, transcribed again, differs from the caption words (FAIL above 8% and at least 3 words) | Fix the misheard words in the words JSON (names and numbers spelled as said), re-plan, re-render |

## Look at the sheet yourself

The script cannot read the captions or graphics drawn on the picture, so open the sheet (12 frames) with the Read tool and check:

- **Green box**: where graphics and big words may go (x 35-1045, y 220-1470 on 1080x1920). Anything outside it sits under the app's top bar, caption or buttons.
- **Orange line** (y 1660): the lowest a caption may go.
- **Red box** (right of x 945, below y 1160): the like, comment and share buttons. Keep text out of it.
- **Magenta box**: the face. Nothing may cover it (a caption over 3% of it, or a graphic over 25% of it for half a second, is a fail).
- Captions readable: letters at least 34 px tall at 1080 wide, with a box, outline or scrim where the picture behind them is bright.
- A caption does not sit on a graphic.

For any frame you want to see closer, render it from the plan: `style.py render plan.json video.mp4 check.png --still 3.2`.

## Report to the user

One line: passed, or what you fixed. Don't paste the whole report. If you can't fix something (a mumbled word, a shot where the face is cut off), say it in one plain sentence.
