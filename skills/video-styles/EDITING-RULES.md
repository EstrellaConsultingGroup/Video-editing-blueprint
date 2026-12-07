# Editing rules (every style, every video)

> The standing rules from [blotato/contentskills](https://github.com/blotato/contentskills) `docs/VIDEO-RULES.md` (MIT, by Blotato), rewritten for this engine: the `style.py` plan and its `sk-*` layers instead of storyboards and server jobs. The original is at [docs/VIDEO-RULES.md](https://github.com/blotato/contentskills/tree/b8b6b0fea1ab6678caaaebfa21e15ed43c4be5eb/docs/VIDEO-RULES.md).

Read this before you edit a plan by hand. The style recipes already follow most of it; these rules are how to judge a plan and fix one.

## 0. House rules (Estrella Consulting Group): these win over everything below

These are the owner's standing rules for every video edited with this blueprint. Where a rule further down disagrees,
this section wins.

**The workflow ("activate Luis editing flow")**
1. Transcribe every clip first (`style.py prep`), and read the transcript before choosing anything.
2. Decide which blend of styles and effects fits each clip, and why: what will make a viewer stop, watch, and like,
   follow, subscribe, buy, sell, invest or learn.
3. Before rendering anything, deliver a storyboard: one panel per beat on a real frame, showing the effect and a
   one-line reason it was chosen, plus a map of every call to action. Wait for approval, then render.
4. Deliver the video, then a cover (thumbnail) and a caption for each platform when asked.

**Cuts and transitions**
- Use as many cuts as it takes to keep the viewer watching, but never a bare jump cut and never two hard cuts back to
  back. Every cut gets a smooth transition (whip, flash, wipe, zoom, slide or dissolve), and the types are mixed.
  `plan` does this automatically for the cuts made by `prep --jumpcut` (opt out per style with `"smooth_cuts": false`).
- Mix editing styles within a video: speed ramps on walking shots with no talking, slow pushes on reveals,
  punch-ins on key words.

**Calls to action, layered through the video**
- Spread small call-to-action pills through the video, about one every 20 s, each tied to what is on screen at that
  moment (for example "Double-tap if you would cook here" on a kitchen line): Follow, Like, Subscribe to
  **@LuisTheCloser**, and "Buying, selling or investing? Ask me" for viewers who aren't the buyer.
- Keep pills inside the safe zone (section 3) and clear of the speaker's face, including a picture-in-picture face cam.
- Always end on the owner's call to action: an end card with the listing's text-in keyword (for example
  TEXT "MAPLEWOOD"), "number in the caption", MEETLUIS.COM, Follow @LuisTheCloser, and the brokerage line.

**Platform and compliance**
- TikTok: never put a phone number in the video itself (TikTok flags it). The end card says the number is in the
  caption; the number goes in the post caption only.
- Real estate ads carry the brokerage name (for example "Keller Williams Village Square Realty") on the end card or in
  the caption.
- Fair Housing: describe the property and the location, never who the home is "perfect for" (families, singles, a
  religion, an age group and so on).
- Lending terms: a down payment amount or percentage, a monthly payment or a rate in an ad can trigger Truth in
  Lending (Regulation Z) disclosures. When one is said or shown, label the loan type and terms on screen (for example
  "FHA LOAN | 3.5% DOWN"), add "+ CLOSING COSTS", add a short disclosure ("Example only. Closing costs and other costs
  extra. Subject to credit approval. Not a commitment to lend."), and tell the owner that APR and repayment terms may
  also be required before the video is posted or boosted.
- Claims that can be checked (commute times, "steps from", school names) are used as the owner states them, softened
  with "about" when they vary, and flagged to the owner when they couldn't be confirmed.
- Music recorded in the footage (a song in the car, a store's speakers) is likely copyrighted: deliver a version
  without it so the owner can add a licensed sound in the app.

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
- Jump cuts: cut pauses over 0.3 s (`prep --jumpcut`, `--max-gap`), and cover every cut with a transition (section 0;
  `plan` adds them from `<video>_cut.cuts.json`). Hide a zoom change under a cut.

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
- When the reference can't be opened (Instagram and TikTok often block downloads), ask for the video file. Don't save
  a style from a reference you couldn't study frame by frame.
- Look before you render: check frames side by side with a reference sheet. Plan three renders (the first shows what's wrong, the second fixes it, the third is the one).
- Rebuild the reference's graphics as templates in its design language (`graphic new`, `graphic test`), with new content from the user's words. Never copy its logos, people, footage or exact artwork.
- Save every learned style, graphic and style card to the Video-editing-blueprint repository (`scripts/save-to-repo.sh`) so it is there in future sessions.

## 9. Before you hand it over

1. Check frames: `style.py render plan.json video.mp4 check.png --still t1,t2,t3` at the key moments. Look at them.
2. Render, then run `video-quality-check` on the result. Fix every FAIL.
3. Tell the user in one line what you made and where the file is.
