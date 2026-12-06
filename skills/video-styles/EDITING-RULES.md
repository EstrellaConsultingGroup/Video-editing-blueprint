# Editing rules (every style, every video)

> The standing rules from [blotato/contentskills](https://github.com/blotato/contentskills) `docs/VIDEO-RULES.md` (MIT, by Blotato), rewritten for this engine: the `style.py` plan and its `sk-*` layers instead of storyboards and server jobs. The original is at `vendor/contentskills/docs/VIDEO-RULES.md`.

Read this before you edit a plan by hand. The style recipes already follow most of it; these rules are how to judge a plan and fix one.

## 1. Plan the beats before the layers

Read the transcript (`<video>.words.json`) and split it into **beats**: a beat is a phrase, not a sentence. Give each a kind:

- **text**: a big type moment (`sk-kinetic` behind the speaker, a `sk-hook`, a headline effect) for punch;
- **talk**: just the speaker, no graphic. A breather that makes the next visual hit harder;
- **picture**: something that *explains* the idea (a photo or b-roll `sk-cutaway`, `sk-photo`, `sk-notify`, a `sk-callout`, an `effects` widget such as a checklist, timeline or graph). Ask: what would make this land in one second on a phone, with the sound off? Never the spoken sentence repeated in big type.

Then read the sequence as a whole:

- never the same kind three beats running;
- at least three kinds in a video of six beats or more;
- for a video that teaches something, at least a third of the beats explain with a picture;
- something new lands at least every 3 s outside a talk beat, and no talk beat runs over 4 s;
- the hook lands in the first second: the first word at 0.0-0.3 s (`prep --jumpcut` trims the start).

## 2. Pace

- Something lands on every stressed word, about 0.4-0.8 s apart in a fast style and every 1-1.5 s in a calm one: a punch-in, a caption highlight, a sticker, a word. In between, something keeps moving (a slow push, the captions).
- Time every layer to the word that triggers it: take `start` from that word's `s` in the words JSON, and start a graphic 0.03-0.1 s before the word so it lands *on* it.
- Split long sentences into two or three beats rather than one long graphic.
- Jump cuts: cut pauses over 0.3 s (`prep --jumpcut`, `--max-gap`). Hide a zoom change under a cut.

## 3. Where things go (the app safe zone)

TikTok, Reels and Shorts draw their own UI on a 1080x1920 frame. Scale these numbers for other sizes:

| Zone | 1080x1920 | Keep out |
|---|---|---|
| top bar and search field | y 0-220 | all text, and the face (forehead included) |
| bottom caption, name and buttons | y 1470-1920 | graphics; captions may go down to y 1660 |
| side margins | 35 px each side | all text |
| the like / comment / share column | x 945-1080, below y 1160 | all text |

So: graphics and big words inside x 35-1045, y 220-1470; captions inside x 35-1045 (945 below y 1160), y 220-1660. `sk-kinetic` keeps itself below the top bar. Check with `video-quality-check`: its sheet draws the zones.

## 4. The speaker's face

- Nothing ever covers the face. Put panels and words above the head, beside it or below the chin, or `behind` the person (the engine cuts them out with the person mask).
- The face never sits at the very top of the frame: keep the forehead below y 220. A big `sk-punch` `zoom` can push it up there; lower the zoom.
- Words must be readable on the picture behind them: light letters over a bright patch (a white top, a pale wall, the sky) need a box, a dark outline or a scrim (caption styles `box`, `pop`, `sticker`, `mono` carry their own; `clean`, `serif`, `type` get a scrim).
- Captions at least 34 px tall at 1080 wide (never under 28); graphic text at least 26 px.
- A caption never sits on a graphic: end the graphic sooner, start it after the phrase, or move it.

## 5. Captions

- The word being said is always in the caption on screen, and a caption leaves within 1 s of the words stopping.
- A phrase never spans a jump cut or a cutaway's start.
- Names and numbers spelled the way they are said. Fix misheard words in the words JSON, then re-plan.
- Captions on all the way through, except styles that carry the words another way (`physical-notifications`).

## 6. Sound (the house mix)

- The voice is levelled to **-14 LUFS** (the TikTok/Reels level) and is always the loudest thing. `style.py render` does this by default (`--lufs`), with a limiter keeping the true peak under -1 dBFS.
- Sound effects sit 14-22 dB under the voice and never two within 0.25 s. About one sound every 1.5-2 s; cuts and slams always get one, pops and ticks need room.
- A whoosh leads a cut by about 0.12 s (`sfx_at: -0.12`).
- Plan the few sounds that carry the story: a `riser` building into a reveal or a big number (it starts early so it peaks on the moment), a `thump` on the biggest line, a `ding` on a win, and silence before a punchline (`"sfx": null`). Save the big cues for a few moments; they stop working when every beat has one.
- Only use sounds and music the user has the right to share. The engine's effects are synthesised, so they are free to use. No music ships: suggest the user adds a track in their app.

## 7. Content

- Don't invent statistics. A number on screen comes from what they said, or is labelled illustrative. Make up figures only when the user asks, and tell them which ones are made up.
- Every look is original: take general traits from a reference (colours, type feel, pace), never its layouts, graphics or assets.
- Learn from the user's notes. A note that shows a taste ("too many graphics", "captions too big", "hate the blue") applies to every next video: remember it, and if they keep a brand brief (`~/.claude/brand/brand-brief.md`), add it there under a "Video" heading.

## 8. Copying a reference's style

(From [jasonc00person/claude-copy-style](https://github.com/jasonc00person/claude-copy-style), MIT; the `style-from-reference` skill does it step by step.)

- Study wide, then close. Start with a sheet of one still a second over the whole minute. Then make 12-fps bursts through each signature move, and count tiles to get real timings (12 tiles = 1 s).
- Measure; don't guess. Use the cuts a minute, real hex colours, and the reference's brightness, contrast, saturation and warmth compared with your footage (`style.py measure ... --against ...`).
- Carry over every signature move, with no limit on how many, written on a one-page style card with numbers. Rebuild every graphic the reference uses.
- No limit on moves is not a licence to crowd: one graphic on screen at a time, spaced out, never on the face or on top of the captions. The engine enforces this (see the video-styles SKILL.md rules); if a frame still looks busy, space graphics further apart.
- Copy the style, not the content: never its footage, people, logos, script, or exact artwork.
- Look before you render: check frames side by side with a reference sheet. Plan three renders (the first shows what's wrong, the second fixes it, the third is the one).
- Rebuild the reference's graphics as templates in its design language (`graphic new`, `graphic test`), with new content from the user's words. Never copy its logos, people, footage or exact artwork.
- Save every learned style, graphic and style card to the Video-editing-blueprint repository (`scripts/save-to-repo.sh`) so it is there in future sessions.

## 9. Before you hand it over

1. Check frames: `style.py render plan.json video.mp4 check.png --still t1,t2,t3` at the key moments. Look at them.
2. Render, then run `video-quality-check` on the result. Fix every FAIL.
3. Tell the user in one line what you made and where the file is.
