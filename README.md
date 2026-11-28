# Video Editing Blueprint

Twelve complete editing styles for talking-head videos, packaged as Claude skills. Each style is a full edit, not a single effect: colour grade, captions synced to your words, overlays timed to your key words, camera moves, transitions, a film finish and sound effects.

Ask Claude *"edit my video in the creator punchy style"*, or type `/style-creator-punchy`.

**[Watch the style reel](docs/style-reel.mp4)**: all 12 styles, 2 seconds each.

## The styles

| | Style | The look | Best for |
|---|---|---|---|
| <img src="docs/frames/retro-storytelling.jpg" width="120"> | **`style-retro-storytelling`** | Faded warm film, halation, grain, light leaks, rounded film frame with an orange date stamp, typewriter captions, slow pushes, polaroids | Personal stories, nostalgia, "how it started" |
| <img src="docs/frames/playful-photomontage.jpg" width="120"> | **`style-playful-photomontage`** | Polaroids of your photos and die-cut stickers pop in around you, bubbly outlined captions, snappy punch-ins | Lifestyle, travel, recaps with lots of photos |
| <img src="docs/frames/texture-cutaways.jpg" width="120"> | **`style-texture-cutaways`** | Heavy grain and dust, full-screen b-roll cutaways on key words, small clean captions, hard punch-ins | Storytelling with b-roll, filmic topics |
| <img src="docs/frames/sticker-transitions.jpg" width="120"> | **`style-sticker-transitions`** | Colour stripe, blob and torn-paper wipes between sentences, stickers on key words, bubbly captions | Fun, fast, list-style videos |
| <img src="docs/frames/tech-walkthrough.jpg" width="120"> | **`style-tech-walkthrough`** | Cool crisp grade, viewfinder frame with REC and timecode, code chips typing out key words, mono captions | Tutorials, tools, AI, coding |
| <img src="docs/frames/editorial-overlays.jpg" width="120"> | **`style-editorial-overlays`** | Magazine masthead, serif name title, italic serif captions, one huge serif word behind you | Essays, opinions, founders, brand content |
| <img src="docs/frames/paper-scrapbook.jpg" width="120"> | **`style-paper-scrapbook`** | Torn paper border with tape, marker captions on tape strips, taped polaroids, red doodles | Crafts, journaling, cosy personal content |
| <img src="docs/frames/physical-notifications.jpg" width="120"> | **`style-physical-notifications`** | Each sentence drops in under your chin as a phone notification that bounces, stacks and dings | "Texts I got", reminders, day-in-the-life |
| <img src="docs/frames/creator-punchy.jpg" width="120"> | **`style-creator-punchy`** | Jump cuts, alternating punch-ins with whooshes, bold captions with the spoken word highlighted, slam words behind you | High-retention tips and hot takes |
| <img src="docs/frames/motion-storytelling.jpg" width="120"> | **`style-motion-storytelling`** | Cinematic warm grade, slow pushes, giant kinetic words behind you, flash transitions, serif captions | Cinematic stories, launches, big statements |
| <img src="docs/frames/ugc-storytelling.jpg" width="120"> | **`style-ugc-storytelling`** | Native look: jump cuts, a hook box for the first 3 seconds, white-box captions, nothing flashy | Ads, testimonials, authentic TikToks |
| <img src="docs/frames/editing-details.jpg" width="120"> | **`style-editing-details`** | The polish pass: jump cuts, gentle zooms with soft whooshes, clean captions, a progress bar | A subtle finish on any talking head |

## Install

```bash
git clone https://github.com/EstrellaConsultingGroup/video-editing-blueprint
bash video-editing-blueprint/install.sh
```

The installer is safe to rerun. It:
1. copies all 14 skills into `~/.claude/skills`: `effects`, `video-styles` and the 12 `style-*` skills;
2. on headless Linux, installs the EGL/GLES libraries MediaPipe needs;
3. runs the effects skill's setup (a Python environment with MediaPipe, OpenCV and Pillow);
4. installs speech-to-text for captions (`faster-whisper`, with `av<16` for compatibility).

Needs ffmpeg and Python 3.10+. The first transcription downloads a small Whisper model from Hugging Face.

## How it works

```
skills/
  effects/                 51 single effects + face/body tracking, fonts, models (bundled, MIT)
  video-styles/            hub skill: workflow, style picker, layer reference
    SKILL.md
    styles.json            the 12 style recipes
    scripts/style.py       the engine
  style-<name>/SKILL.md    one skill per style: the look, the recipe, tuning tips
install.sh
docs/                      style reel and preview frames
```

`style.py` runs in four steps:

```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep video.mp4 --jumpcut                         # transcribe; optionally cut the pauses
$PY $ST plan creator-punchy video_cut.mp4                # write an editable plan (JSON)
$PY $ST render video_cut_creator-punchy.json video_cut.mp4 check.png --still 3.2,9.5   # check frames
$PY $ST render video_cut_creator-punchy.json video_cut.mp4 final.mp4                   # full render + sound
```

The plan is a list of timed layers that Claude (or you) can edit before rendering: change a word, move a moment, delete a layer, or add any of the effects skill's 51 effects. The engine adds 15 style layers on top: `sk-grade`, `sk-finish`, `sk-punch`, `sk-flash`, `sk-captions` (8 caption styles), `sk-hook`, `sk-sticker`, `sk-photo`, `sk-cutaway`, `sk-kinetic`, `sk-notify`, `sk-callout`, `sk-wipe`, `sk-frame` and `sk-lower-third`. Sound effects (pop, whoosh, thump, ding, click, shutter, paper, riser) are synthesised, so no audio files are needed. See [`skills/video-styles/SKILL.md`](skills/video-styles/SKILL.md) for every option.

Rendering takes about 7x the video length on a laptop CPU at 1080p.

## Credits

- `skills/effects` is [claude-video-effects](https://github.com/Vibha-Ramprakash/claude-video-effects) by Vibha Ramprakash (MIT licence), bundled unchanged at commit `60840ac`, the version these styles were tested against. Its fonts are under the SIL Open Font License, and its models under MIT (YuNet) and Apache 2.0 (MediaPipe Selfie Segmenter). The licence files are included in that folder. Use it on its own with `/effects`.
- The style categories follow common creator editing genres. Every look here is an original implementation and doesn't copy any creator's or product's templates.
- Preview frames use a public-domain NASA portrait and sample photos bundled with scikit-image. The test voice is a speech synthesiser, so a few captions in the reel contain mishears.
