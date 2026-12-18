---
name: video-styles
description: Edit a talking-head video in a complete creator style (23 styles - retro storytelling, playful photomontage, texture cutaways, sticker transitions, tech walkthrough, editorial overlays, paper scrapbook, physical notifications, creator punchy, motion storytelling, UGC storytelling, editing details, comic book, chalkboard explainer, grunge poster, horror story, archive documentary, sci-fi HUD, glass pro, fashion film, lifestyle airy, minimal launch, ransom collage). Use when the user asks to edit a video "in a style", wants a whole look (grade + captions + overlays + pacing + sound) rather than one effect, asks which style fits their video, or types /video-styles. Each style also has its own style-* skill.
---

# Video styles: whole-video creator looks

A style is a complete edit: colour grade, captions synced to their words, overlays timed to key words, camera moves, transitions, a film finish and synthesised sound effects. It's built on the `effects` skill (~/.claude/skills/effects), so any of its 51 effects can be mixed into a style plan.

The user is usually not technical. Keep replies short, do the work, never ask them to run commands.

**House rules first.** Before every edit, read section 0 of [`EDITING-RULES.md`](EDITING-RULES.md): transcribe, storyboard with reasons and wait for approval before rendering, a smooth transition on every cut, calls to action layered through the video and the owner's end card, no phone number on screen for TikTok, and the real estate ad checks (brokerage name, Fair Housing, lending terms).

```bash
PY=~/.claude/skills/effects/.venv/bin/python
ST=~/.claude/skills/video-styles/scripts/style.py
```

## 0. One-time setup (skip if `$PY` exists and `$PY -c "import faster_whisper"` works)
`bash ~/.claude/skills/effects/scripts/setup.sh`, then `$PY -m pip install -q faster-whisper "av<16"`.
On Linux without a desktop, MediaPipe also needs `apt-get install -y libegl1 libgles2`.

## 1. Pick the style
Run `$PY $ST list`. It includes the user's own styles (marked "(yours)", saved in `~/.claude/brand/video-styles.json`); a style they learned from a reference comes first when they say "my style". To make a new one from a video they like, use the `style-from-reference` skill. Match the user's words to a style. If they're unsure, recommend one from the table below and say why in a sentence.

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
| `comic-book` | loud fun energy, gaming, pop culture |
| `chalkboard-explainer` | lessons, explainers, "here's how it works" |
| `grunge-poster` | edgy takes, music, streetwear |
| `horror-story` | scary stories, true crime, mysteries |
| `archive-documentary` | history, "the story of", retrospectives |
| `sci-fi-hud` | AI, futuristic tech, launches, gaming |
| `glass-pro` | coaches, consultants, founders, polished business |
| `fashion-film` | fashion, beauty, brand films |
| `lifestyle-airy` | wellness, home, food, routines |
| `minimal-launch` | product launches, announcements, calm explainers |
| `ransom-collage` | crafty, artsy, zine-style recaps |

## 2. Prepare
- Styles marked jump-cut (`creator-punchy`, `ugc-storytelling`, `editing-details`, `comic-book`, `grunge-poster`, `glass-pro`) work best on a cut version: `$PY $ST prep <video> --jumpcut` writes `<video>_cut.mp4` with the pauses removed; use that file from here on. Others: `$PY $ST prep <video>` (transcribes only).
- Photo/b-roll styles (`playful-photomontage`, `texture-cutaways`, `paper-scrapbook`, `retro-storytelling`, `archive-documentary`, `lifestyle-airy`, `ransom-collage`) want a folder of the user's photos or clips: ask once ("Do you have photos or b-roll to drop in? Otherwise I'll use stills from your video"). Pass it as `--images <folder>`.

## 3. Plan
`$PY $ST plan <style> <video> [--images DIR] [--title "..."] [--handle "@..."] [--name "..."] [--hook "..."] [--label "..."]`
- `--title` / `--handle`: editorial masthead. `--name` + `--title`: editorial name title. `--hook`: UGC hook text (default: first sentence). `--label`: paper scrapbook bottom note, or the tech frame's label.
- It writes `<video>_<style>.json` and prints every layer with its time. Read the NOTE lines.
- Edit the JSON when the auto-picks are wrong: emphasis words come from a heuristic (numbers, names, long words). Change `text`, move `start`/`end`, delete layers, or add any `effects` skill effect (`{"fx": "orbit", "start": 3, "end": 6}`) or any `sk-*` layer below.

Before editing a plan by hand, read [`EDITING-RULES.md`](EDITING-RULES.md) (beats and variety, pace, the app safe zone, the face, captions, the sound mix).

## 4. Check, render, quality-check
1. Check frames (fast): `$PY $ST render <plan.json> <video> <folder>/check.png --still 2.1,6.4,11.0`, picking the middle of the key moments in the plan. Look at the PNGs yourself. Fix anything covering the face, cut off at the edge, or unreadable.
2. Render: `$PY $ST render <plan.json> <video> <name>_<style>.mp4`. It keeps the original audio and mixes in sound effects (`--no-sfx` to skip, `--sfx-gain 0.4` to make them quieter). 1080p by default (`--width 2160` for 4K, slower). Allow about 7x the video length to render on a laptop.
   The voice is levelled to -14 LUFS (TikTok/Reels) with a limiter; `--lufs 0` leaves the sound as it is.
3. Run the `video-quality-check` skill on the result (`$PY ~/.claude/skills/video-quality-check/scripts/qc.py <out>.mp4 --words <video>.words.json`) and look at its sheet. Fix every FAIL.
4. Tell them where the file is, and remind them in one line to watch it before posting.

The "Exception ignored ... NoneType" lines at the end of a render are harmless MediaPipe shutdown noise.

## Custom styles
A recipe in `~/.claude/brand/video-styles.json` uses the same keys as `styles.json`, plus:
- `grade_custom`: a measured grade (`sat`, `con`, `warm`, `lift`, `crush`, `expo`, `sh`, `hi`), passed to `sk-grade` as `params`;
- `caption_cfg`: overrides for the caption style (`kind`, `size`, `fill`, `hl`, `box`, `outline`, `upper`, `lower`, `words`...), passed to `sk-captions` as `cfg`. `glow` (`#hex`) and `glow_size` add a neon halo around the letters, and `title` sets Title Case. Font `brush` is Kaushan Script, a brush script. Set `em_kind` (a font, e.g. `didonei`), `em_scale` (default 1.9) and `em_fill` to set the punchline word (the last word of a line that ends a sentence or clause, or comes before a pause) on its own line in another font.

`$PY $ST measure ref.mp4 --against mine.mp4` prints a reference's pace, picture and colours and a starting recipe for the user's footage.

## Graphics (templates rendered with HyperFrames)
A graphic is a designed element with a transparent background: a stat card, a list card, a title bar. It is a small HyperFrames composition (`index.html` plus `graphic.json`) with variables for its text and colours, and it is laid over the video by the `sk-graphic` layer. It needs Node 22+; the first render downloads HyperFrames, and GSAP loads from `cdn.jsdelivr.net`. Renders are cached by content.
- Built-in graphics are in `~/.claude/skills/video-styles/graphics/`: `stat-counter` (the number you say counts up), `step-card` (FIRST / SECOND... cards) and `headline-bar` (the opening line on word blocks).
- The user's own graphics, rebuilt from reference videos, are in `~/.claude/brand/graphics/`. These win over built-ins of the same name.
- Commands:
```bash
$PY $ST graphic list                                   # every graphic, its trigger and variables
$PY $ST graphic new <name>                             # start one from the template in ~/.claude/brand/graphics/
$PY $ST graphic test <name> --vars '{...}' --over video.mp4 --at 3 --out g.jpg   # 8-moment sheet with the safe zone
```
- In a recipe (built-in or custom), `"graphics"` is a list of entries:
  - `graphic`: its name;
  - `on`: `start`, `number`, `list`, `sentence`, `clause` (sentences split at commas), `last` (the closing line), `words` (any of the spoken words in a `words` list, e.g. ["speed", "fast"]) or `emphasis`;
  - `every` and `max`: how often, and the most per video;
  - `duration` (seconds, or `"next"` to stay on until the next firing, like a running counter) and `lead`;
  - `fills`: which words fill each variable (`word`, `word_lower`, `number`, `after`, `before`, `phrase`, `sentence`, `rest`, `beat` (the line as said), `keyword`, `slug` (/keyword), `count` (01), `total` (05), `index` (0-based), `items` (every firing's keyword, split with |), or fixed text);
  - `vars`: fixed values;
  - `behind`, `hide_captions` and `sfx`;
  - `follow: "face"`: the graphic is drawn around a face centred at (540, 960) and 300 px wide, and it tracks and scales with the real face (tracking brackets, text that curves around the head);
  - `silhouette: "#hex"` (with `behind`): a full-screen card where the person becomes a flat cut-out shape in that colour. Dark ink that crosses the cut-out prints in the card colour (`silhouette_ink`, default cream) so words stay readable.

  `plan` places them on the matching words, keeps them apart from other moments, and hides captions under cards that set `hide_captions`. In "went from 2,000 to 200,000", a stat counts to 200,000 and is labelled "up from 2,000".
- A recipe can also keep `graphics_optional`: graphics saved with the style but not placed. Move an entry into `graphics` to use it.
- To save every learned style, graphic and style card to the user's Video-editing-blueprint repository, run `bash ~/.claude/skills/video-styles/scripts/save-to-repo.sh "<message>"`. The repository is public.

## Virtual staging on request: furniture flies into an empty room (`sk-furnish`)
For walkthrough videos of empty rooms. **Add it only when the user asks** ("stage the living room", "make the furniture fly
in", "add furniture at 0:04"); it is never part of a style by itself. It works on any style or on a plain video, on the CPU.

- The pieces are real 3D renders from the furniture kit in `~/.claude/brand/furniture` (sofa, armchair, coffee table, side
  table, floor lamp, plant, dining set, bed, nightstand, console; five angles each). If it's missing, make it once
  (~20 min): `bash ~/.claude/skills/openhouse-3d/setup.sh`, then
  `~/.claude/skills/openhouse-3d/bin/blender -b --python ~/.claude/skills/video-styles/scripts/furniture_kit.py`.
- Rooms: `living` (rug, sofa, coffee table, armchair, side table, lamp, plant), `bedroom`, `dining`, `office`. Pieces
  are placed in metres on the floor, sized and angled for where they stand; the rug unrolls first, then each piece flies
  in on an arc with motion blur, lands with a squash, a contact shadow, dust and a thump; the floor is tracked so they stay
  put while the camera moves.
- **Always check the floor first** with a grid picture of the start frame, and look at it:
  `$PY $S furnish room.mp4 out.mp4 --room living --at 1.2 --grid` -> `out_grid.png`. The orange line is the `horizon` (eye
  level: about 1.5 m up the walls, where a door handle's height sits a bit below it); the white grid is 1 m squares.
  Set `horizon` (share of the frame height) so the grid's lines run into the room's own floor lines, and `center` (the
  middle of the arrangement, shares of width and height) on open floor. Footprints must stay on the floor, clear of walls,
  doors and stairs; `scale` resizes everything if the room reads bigger or smaller.
- Plain video: `$PY $S furnish room.mp4 staged.mp4 --room living --at 1.2 --opts '{"horizon": 0.44, "center": [0.5, 0.7]}'`
  (keeps the sound, adds the whooshes and thumps; `--still 2,4` for check frames).
- With a style: `$PY $S plan luxury-tour tour.mp4 --furnish living@1.2 --furnish-opts '{"horizon": 0.44, "center": [0.5, 0.7]}'`
  (repeat `--furnish bedroom@9.5-14` for more rooms; each runs from its start to the end time or the end of the video).
- Best on a steady, slow shot of one empty room that holds for 3 s or more: the pieces take about 0.4 s each. A shot that
  cuts away ends the staging (give each room its own `--furnish` with an end time).

## Before-and-after staging from two photos (`walkthrough.py`)
When the user has an **empty listing photo and a staged photo of the same room** (usually AI-staged) and wants the
"furniture flies in" reel. Different from `sk-furnish`: no video needed, and the furniture is the staged photo's own,
so the video ends exactly on their staged look. CPU only, about 20 s per video.

```bash
W=~/.claude/skills/video-styles/scripts/walkthrough.py
$PY $W empty.jpg staged.jpg out.mp4 --check        # out_check.png + out_pieces.json: look at it first
$PY $W empty.jpg staged.jpg out.mp4                # 1080x1920 with whooshes and thumps
$PY $W empty.jpg staged.jpg check.png --still 3,5,8   # check frames
```
- The video: a slow pan of the empty room (`--pan`, 2.6 s), then the pieces arrive one by one: the rug unrolls, wall
  art slides on, furniture flies in from the side or drops from above, with motion blur, a squash, dust and a thump
  (big pieces shake the frame). The camera follows each piece, the frame settles exactly on the staged photo, then
  pulls back to show the whole room over a blurred copy of it (`--no-fit-end` stays close). `--hold` (3 s), `--gap`,
  `--fly`, `--zoom`, `--size 1080x1350` for a 4:5 post, `--no-sfx`.
- **Always look at the check picture.** Pieces are found automatically (what changed between the photos, split by
  colour and position) and coloured by kind: rug (yellow), wall (blue), fly (green), drop (pink). Auto pieces are
  chunks, not always whole objects: a sofa can come in two halves. For a clean result, write the pieces yourself
  from the check picture and pass `--pieces pieces.json`:
  `[{"box": [x0, y0, x1, y1], "kind": "rug"}, ...]` in shares (0-1) of the staged photo, in arrival order: rug first,
  wall art, then furniture; a piece that sits on another (cushions, a vase, a coffee table on the rug) after it.
  A later piece wins where boxes overlap; `"shape": "ellipse"` for round things. Example:
  [`docs/walkthrough-sample/pieces.json`](../../docs/walkthrough-sample/pieces.json). Hidden parts (the rug under the
  table) are filled in from the piece's own colours, so no hole shows before the next piece lands.
- `--horizon` (0.5): eye level as a share of the photo height; pieces wholly above it and rectangular are wall art.
- The two photos must be the same room from the same spot. Small shifts and exposure changes are corrected.
- Tests and the sample pair: `$PY -m pytest ~/.claude/skills/video-styles/tests` (makes `empty.jpg`/`staged.jpg`
  from the furniture kit with `tests/sample_pair.py`).

## Style layers (`sk-*`) for hand-edited plans
| Layer | What it does | Options |
|---|---|---|
| `sk-grade` | colour grade | `params` (custom: sat, con, warm, lift, crush, expo, sh, hi); `look`: retro, film-warm, editorial, tech, ugc, punchy, clean, paper, mono, comic, chalk, grunge, horror, archive, scifi, glass, fashion, airy, minimal; `amount` |
| `sk-finish` | film finish (a recipe's `finish` is a dict of these, or just a list of names for the defaults) | `grain` (0-0.12), `vignette` (0-0.5), `leak` (light leak 0-0.6), `dust`, `scan`, `halftone` (comic dots 0-0.5), `flicker` (failing lamp 0-0.4) |
| `sk-card` | the shot shrinks to a card over a blurred copy of itself | `scale` (0.7-0.9), `radius` |
| `sk-punch` | camera move on the face | `zoom` (max 2), `mode`: snap, smooth, out; `from` |
| `sk-flash` | flash of light | `color`, `strength` |
| `sk-captions` | captions synced to words | `style`: pop, clean, box, type, serif, hand, sticker, mono, comic, chalk, grunge, horror, archive, hud, glass (frosted), fashion (one word, blur-in), lifestyle, minimal (word-by-word reveal), ransom (magazine cut-outs); `pos`: low, mid, top or 0-1; `color` (highlight); `max_words`; `scale`; `cfg` (override any caption setting); `hide`: [[t0, t1], ...] spans with no captions |
| `sk-hook` | hook text above the head | `text`, `style`, `scale` |
| `sk-sticker` | die-cut sticker beside the head | `kind`: star, sparkle, heart, smiley, burst, label, arrow, doodle-star, doodle-circle; `text`, `color`, `side`, `x`, `y`, `size`, `rot` |
| `sk-photo` | polaroid of a photo | `images`, `index`, `caption`, `tape`, `side`, `x`, `y`, `size`, `behind` |
| `sk-cutaway` | cutaway to b-roll | `images`, `index`, `mode`: full, torn, polaroid; `grade` |
| `sk-kinetic` | big word slams in | `text`, `color`, `pos`: behind, front, low; `y` (0-1, kept below the app's top bar); `font` (anton, comic, chalk, spray, bebas, orbit, oldstd, stencil...), `size`, `stroke` (outline colour), `reveal`: stagger, random (letters switch on, leave as streaks) |
| `sk-burst` | comic burst with a shouted word beside the head | `text`, `color`, `side`, `size` |
| `sk-stamp` | rubber stamp slams on | `text`, `color`, `side`, `x`, `y`, `rot` |
| `sk-quote` | quote card under the chin (hide captions for its span) | `text`, `by`, `theme`: glass, dark, paper, comic; `y` |
| `sk-notify` | stacking notification cards | `items`: [{at, app, title, body}], `keep`, `theme`: light/dark, `pos`: chin/top |
| `sk-callout` | code chip types out | `text`, `side`, `color` |
| `sk-wipe` | full-frame transition | `kind`: stripes, blob, paper; `colors` |
| `sk-frame` | whole-video frame | `kind`: paper, retro, vhs, editorial, tech, progress, hud, chalk, grunge, archive; `title`, `handle`, `issue`, `date`, `text`, `total`, `color` |
| `sk-lower-third` | editorial name title | `text`, `sub`, `y` |
| `sk-whip` | a whip transition: motion blur and a punch-in peaking at the cut | `direction` (`v` or `h`), `strength` |
| `sk-furnish` | virtual staging, only on request: furniture flies into the empty room and lands on the tracked floor (see below) | `room`, `center`, `horizon`, `cam_h`, `scale`, `items`, `add`, `rug`, `from`, `gap`, `fly`, `shake`, `dust`, `behind` |
| `sk-graphic` | a HyperFrames graphic (see Graphics) | `graphic`, `vars`, `behind`, `guard` (keep off the face, default on unless behind), `hold` (keep the last frame), `dx`, `dy`, `alpha`, `follow` (`face`), `silhouette` (`#hex`) |

Graphics beside the head (`sk-sticker`, `sk-burst`, `sk-stamp`) pick the side with room and shrink to fit, so they never land on the face.

Every layer also takes `sfx` (pop, whoosh, thump, ding, click, shutter, paper, riser, or null), `sfx_at` and `sfx_gain`. Common names are mapped (boom, hit, slam -> thump; swoosh, swish -> whoosh; bell, chime -> ding); any other name prints a warning before the render and stays silent.

## Rules
- Never cover the face. If a check frame shows something on the face, move it (`x`/`y`/`side`/`pos`), shorten the text, or put it `behind`.
- **Never crowd the frame.** A style can hold any number of moves and graphics, but the engine shows them one at a time:
  - one graphic on screen at once; small always-on elements (a counter chip) don't count, and side elements marked `"yield": true` in graphic.json (a checklist) step aside while another graphic plays;
  - a new graphic at most every `graphic_gap` seconds (recipe key, default 2.5);
  - when graphics compete for a moment, specific triggers win (opening, close, a number, a named word), then key-word headlines rotate so none repeats;
  - a graphic that would touch the face moves above the head or below the chin, shrinking to no less than 55 %; if it still can't fit, it is skipped rather than crowd the face;
  - captions pause while a card uses their space.
  If a check frame still looks busy, raise `graphic_gap` or cut graphics from the recipe.
- These are original looks inspired by common creator editing genres, not copies of any creator's or product's templates. Music isn't included; suggest they add a track in CapCut or their app.
