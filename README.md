# Video Editing Blueprint

Twenty-three complete editing styles for talking-head videos, a pre-post quality check, and content-writing skills, packaged as Claude skills. Each style is a full edit, not a single effect: colour grade, captions synced to your words, overlays timed to your key words, camera moves, transitions, a film finish and sound effects.

Ask Claude *"edit my video in the creator punchy style"*, or type `/style-creator-punchy`.

**[Watch the style reel](docs/style-reel.mp4)**: the first 12 styles, 2 seconds each.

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
| <img src="docs/frames/comic-book.jpg" width="120"> | **`style-comic-book`** | Saturated grade with halftone dots, comic-lettered captions in cream boxes, POW bursts on key words, an ink-outlined word behind you | Loud, fun energy, gaming, pop culture |
| <img src="docs/frames/chalkboard-explainer.jpg" width="120"> | **`style-chalkboard-explainer`** | You inside a green slate, chalk handwriting captions with yellow chalk on the spoken word, chalk arrows and circles | Lessons and explainers |
| <img src="docs/frames/grunge-poster.jpg" width="120"> | **`style-grunge-poster`** | Photocopy grade, torn black edges with tape, black capitals on bone-paper strips, rubber stamps, a spray-paint word | Edgy takes, music, streetwear |
| <img src="docs/frames/horror-story.jpg" width="120"> | **`style-horror-story`** | Cold, nearly colourless, lamp flicker and scratches, small bone-white captions, giant letters switching on behind you | Scary stories, true crime, mysteries |
| <img src="docs/frames/archive-documentary.jpg" width="120"> | **`style-archive-documentary`** | Silver black and white with gate weave, film-gate edge, "from the archive" label, captions on dark bars, torn-paper b-roll | History, "the story of", retrospectives |
| <img src="docs/frames/sci-fi-hud.jpg" width="120"> | **`style-sci-fi-hud`** | Teal grade, glowing cyan brackets, timecode and scan line, mono captions in outlined plates, words assembling letter by letter | AI, futuristic tech, gaming |
| <img src="docs/frames/glass-pro.jpg" width="120"> | **`style-glass-pro`** | Clean bright grade, captions on frosted-glass pills, glass quote cards with your key lines, an azure progress bar | Coaches, consultants, founders |
| <img src="docs/frames/fashion-film.jpg" width="120"> | **`style-fashion-film`** | One white word at a time out of a soft blur, the shot shrinking to a card over a blurred copy of itself | Fashion, beauty, brand films |
| <img src="docs/frames/lifestyle-airy.jpg" width="120"> | **`style-lifestyle-airy`** | Lifted warm grade, dark captions on mint-cream pills, photos on paper mats, small labels. Nothing slams | Wellness, home, food, routines |
| <img src="docs/frames/minimal-launch.jpg" width="120"> | **`style-minimal-launch`** | Neutral dark grade, one line at the top revealed word by word, a dark quote card, a slow push | Product launches, announcements |
| <img src="docs/frames/ransom-collage.jpg" width="120"> | **`style-ransom-collage`** | Ransom-note captions cut from different magazines, taped polaroids, red doodles, torn-paper wipes | Crafty, artsy, zine-style recaps |

The last 11 are rebuilt from the themes of [blotato/contentskills](https://github.com/blotato/contentskills) (palettes, fonts and signature moves, redrawn for this engine).

## More skills

| Skill | What it does |
|---|---|
| **`style-from-reference`** | Give it a video whose editing you love (a link or a file). It studies a minute of it frame by frame, measures its pace, grade and colours against your footage, writes a style card, saves it as **your own style**, and edits your video in it. Next time: "edit this in my *name* style". |
| **`copy-video-style`** | Studies a reference video's style and makes a short original sample clip in it with HyperFrames, without touching your footage. Bundled unchanged from [claude-copy-style](https://github.com/jasonc00person/claude-copy-style). |
| **`openhouse-3d`** | Rebuilds a house as a 3D model from its listing photos and renders a walkthrough or fly-through film in Blender, with virtual staging, landscaping and photo-vs-render comparisons. Wraps [yunfanye/openhouse-3d](https://github.com/yunfanye/openhouse-3d) (MIT); `setup.sh` downloads the pinned version plus Blender as the `bpy` Python module (Python 3.13). Optional: `INSTALL_OPENHOUSE=1 bash install.sh`. |
| **Staging walkthrough** (in `video-styles`) | Turns an empty listing photo and an AI-staged photo of the same room into a vertical 1080x1920 before-and-after: a slow pan of the empty room, then the rug unrolls, wall art slides on and the furniture flies or drops in with dust and thumps, ending on the whole staged room. CPU only, about 20 s per video. Sample: [`docs/walkthrough-sample/`](docs/walkthrough-sample/). |
| **`video-quality-check`** | Checks a finished video before posting: 9:16 format, TikTok/Reels loudness (-14 LUFS), peaks, dead air, black or frozen frames, the face under the app's top bar, captions that don't match what's said. Draws the app safe zone on a contact sheet. |
| **`brand-brief`** | Captures your business, audience, offer and voice once, so every writing skill uses it. |
| **`content-coach`** | Turns "I don't know what to post" into a post: asks questions, picks the angle, drafts it. |
| **`post-writer`** | Writes a full post (hook, body, call to action) sized for the platform, then grades it. |
| **`post-grader`** | Scores a draft on hook, specificity, voice, CTA and platform fit, and rewrites the weak parts. |
| **`viral-hooks`** | Writes scroll-stopping first lines from proven hook patterns. |
| **`repurpose`** | Turns one piece (a video, a post, an article) into posts for each platform. |
| **`post-scheduler`** | Posts or schedules finished posts and videos through Blotato, if connected. Always confirms first. |

[`skills/video-styles/EDITING-RULES.md`](skills/video-styles/EDITING-RULES.md) holds the standing editing rules every style follows. **Section 0 is the house rules** and wins over the rest: transcribe first, storyboard with reasons before rendering, a smooth transition on every cut (`plan` adds them to jump cuts automatically), calls to action layered through the video (@LuisTheCloser) and the owner's end card, no phone number on screen for TikTok, and the real estate ad checks (brokerage name, Fair Housing, lending terms). The rest covers beats and variety, pace, the app safe zone, the face, captions and the house sound mix.

## Install

```bash
git clone --depth 1 https://github.com/EstrellaConsultingGroup/Video-editing-blueprint
bash video-editing-blueprint/install.sh
```

`--depth 1` downloads only the current files, not the repository's history. The installer is safe to rerun. It:
1. copies all 36 skills into `~/.claude/skills`: `effects`, `video-styles`, the 23 `style-*` skills, `style-from-reference`, `copy-video-style`, `openhouse-3d`, `video-quality-check` and the 7 writing skills, plus everything saved in `brand/` (your own video styles, the graphics and style cards learned from reference videos, and your brand brief) into `~/.claude/brand`;
2. on headless Linux, installs the EGL/GLES libraries MediaPipe needs;
3. runs the effects skill's setup (a Python environment with MediaPipe, OpenCV and Pillow);
4. installs speech-to-text for captions (`faster-whisper`, with `av<16` for compatibility);
5. installs `yt-dlp`, so you can give a link instead of a file;
6. only with `INSTALL_OPENHOUSE=1`: sets up `openhouse-3d` (about 400 MB: the toolkit and Blender as a Python module).

Needs ffmpeg and Python 3.10+; graphics and `copy-video-style` also need Node 22+ (it downloads HyperFrames and its render browser on first use, and loads GSAP from `cdn.jsdelivr.net`). The first transcription downloads a small Whisper model from Hugging Face.

## How it works

```
skills/
  effects/                 51 single effects + face/body tracking, fonts, models (bundled, MIT)
  video-styles/            hub skill: workflow, style picker, layer reference
    SKILL.md
    EDITING-RULES.md       the standing editing rules
    styles.json            the 23 style recipes
    scripts/style.py       the engine
    scripts/walkthrough.py empty + staged photo -> before-and-after staging video
    tests/                 sample photo pair + tests for walkthrough.py
    fonts/                 OFL fonts for the newer styles
    graphics/              built-in graphic templates (stat-counter, step-card, headline-bar) + _starter
    scripts/save-to-repo.sh  saves learned styles + graphics into this repository's brand/
  style-<name>/SKILL.md    one skill per style: the look, the recipe, tuning tips
  style-from-reference/    learn a reference's style, save it as yours (+ style-card.md)
  copy-video-style/        study a style, make a sample clip (bundled, MIT)
  openhouse-3d/            listing photos -> 3D house walkthrough film (setup.sh, bin/blender shim)
  video-quality-check/     pre-post checks (scripts/qc.py)
  brand-brief/, content-coach/, post-writer/, post-grader/, viral-hooks/, repurpose/, post-scheduler/
vendor/README.md           links to the upstream projects, pinned to the commits the skills were built from
brand/                     what Claude learned for you: video-styles.json, graphics/, style-cards/ (see brand/README.md)
install.sh
docs/                      style reel, preview frames, the staging walkthrough sample
```

`style.py` runs in four steps:

```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
$PY $ST prep video.mp4 --jumpcut                         # transcribe; optionally cut the pauses
$PY $ST plan creator-punchy video_cut.mp4                # write an editable plan (JSON)
$PY $ST render video_cut_creator-punchy.json video_cut.mp4 check.png --still 3.2,9.5   # check frames
$PY $ST render video_cut_creator-punchy.json video_cut.mp4 final.mp4                   # full render + sound
$PY ~/.claude/skills/video-quality-check/scripts/qc.py final.mp4 --words video_cut.words.json   # check before posting
```

The plan is a list of timed layers that Claude (or you) can edit before rendering: change a word, move a moment, delete a layer, or add any of the effects skill's 51 effects. The engine adds 19 style layers on top: `sk-grade` (19 looks), `sk-finish`, `sk-punch`, `sk-card`, `sk-flash`, `sk-captions` (19 caption styles), `sk-hook`, `sk-sticker`, `sk-photo`, `sk-cutaway`, `sk-kinetic`, `sk-burst`, `sk-stamp`, `sk-quote`, `sk-notify`, `sk-callout`, `sk-wipe`, `sk-frame`, `sk-lower-third` and `sk-graphic`. Renders level your voice to -14 LUFS, the TikTok and Reels level. Sound effects (pop, whoosh, thump, ding, click, shutter, paper, riser) are synthesised, so no audio files are needed. See [`skills/video-styles/SKILL.md`](skills/video-styles/SKILL.md) for every option.

### Copying a style *and* its graphics

Give Claude a reference video and say "edit mine like this". The `style-from-reference` skill then:
1. studies the reference;
2. saves its look as your own style;
3. rebuilds its signature graphics (stat cards, list cards, title bars and so on) as reusable HyperFrames templates in the same design language;
4. edits your video;
5. pushes the style, graphics and style card to `brand/`, so they come back in every future session.

The graphics fill themselves from what you say. For example, "it went from 2,000 to 200,000" becomes a card counting up to 200,000, labelled "up from 2,000". Only original rebuilds are saved: never the reference's footage, logos, people or exact artwork. This repository is public, so anything in `brand/` is visible to anyone.

```bash
$PY $ST graphic list                     # built-in and learned graphics
$PY $ST graphic test stat-counter --vars '{"value":48000,"label":"followers"}' --over video.mp4 --out g.jpg
```

Rendering takes about 7x the video length on a laptop CPU at 1080p.

## Credits

- `skills/effects` is [claude-video-effects](https://github.com/Vibha-Ramprakash/claude-video-effects) by Vibha Ramprakash (MIT licence), bundled unchanged at commit `60840ac`, the version these styles were tested against. Its fonts are under the SIL Open Font License, and its models under MIT (YuNet) and Apache 2.0 (MediaPipe Selfie Segmenter). The licence files are included in that folder. Use it on its own with `/effects`.
- [blotato/contentskills](https://github.com/blotato/contentskills) by Blotato (MIT licence), pinned at commit `b8b6b0f` (see [`vendor/README.md`](vendor/README.md)). From it come: the 7 writing skills (adapted to run without its local server), the editing rules, the quality check's thresholds and app safe zone, and the looks of the 11 theme-based styles. The fonts in `skills/video-styles/fonts` are from its theme folders, under the SIL Open Font License, with their licence files.
- [claude-copy-style](https://github.com/jasonc00person/claude-copy-style) by Jason Cooperson (MIT licence) is bundled unchanged as `skills/copy-video-style` (upstream commit `82e9a04`). Its study method and style card are the basis of `style-from-reference`. Its sample clips render with [HyperFrames](https://github.com/heygen-com/hyperframes) (Apache 2.0).
- The style categories follow common creator editing genres. Every look here is an original implementation and doesn't copy any creator's or product's templates.
- Preview frames use a public-domain NASA portrait and sample photos bundled with scikit-image. The test voice is a speech synthesiser, so a few captions in the reel contain mishears.

## Licence

MIT, Copyright (c) 2026 Estrella Consulting Group. The bundled effects skill, `copy-video-style`, the parts adapted from blotato/contentskills and the fonts keep their own licences: see [`LICENSE`](LICENSE).
