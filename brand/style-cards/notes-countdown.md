# Style card: Notes Countdown

Learned from: Instagram reel DgffjOZRBDF ("20 new video effects in 20 seconds"), first 28.6 s, studied 6 Dec 2026.

**In one line:** a seated talking head in warm lamp light, with a countdown that never stops moving: a hot-pink counter chip and a notes-app checklist tick through every beat while tiny white words land at chest height.

## Palette
| Role | Hex | Share |
|---|---|---|
| warm wall / skin | #B39A74, #D2C1A4 | 30 % |
| darks (clothes, shadows) | #1F212A | 11 % |
| card white | #FCFCFB | 9 % |
| lamp gold (accent in the picture) | #ECBF6F | 6 % |
| counter pink (graphic accent) | #FF2A7B | small, always on |
| tick yellow | #F2B705 | small |
| follow blue / following violet | #4C8DF6 / #A23FEA | close only |

## Type
- Captions: bold grotesk (SF-like; matched with the engine's `uib`), white with a soft shadow, sentence case, 1-2 words, about 6 % of the width, at 66 % of the height (chest).
- Graphics: Inter 800 (a close match for the reference's system font), tight tracking.

## Rhythm
- 6.3 cuts a minute (one shot, 3 changes in 29 s), but something changes **every second**: the counter and checklist advance on every beat.
- Grade: warm and golden (measured: saturation x1.37, contrast x1.15, warmth +0.94 against the user's daylight footage; used softer: 1.14 / 1.08 / 0.55 so outdoor skin stays natural).

## Graphics (rebuilt as templates)
| Graphic | Fires on | Where | Look | Motion | Saved as |
|---|---|---|---|---|---|
| Counter chip | every beat (clause) | top-left, y 236 | pink #FF2A7B pill "02/05" + white "/slug" pill, Inter 800 34 px, 14 px corners | hard cut, 2-frame settle; stays until the next beat | `notes-countdown-chip` |
| Checklist | every beat | right side, chest height | white notes card, 26 px corners; done = yellow tick + grey, current = bold + yellow ring, next = grey ring; badge "02/05" | slides in once (0.25 s), then each beat ticks the last item (0.18 s pop) | `notes-countdown-checklist` |
| Follow close | the last line | top, under the chip | white profile card (initials avatar, name, bio), blue Follow button | card pops 0.28 s, cursor glides 0.5 s, click at 0.9 s turns it violet "Following ✓", bell rings | `notes-countdown-follow` |


**Also rebuilt (all saved in `graphics_optional`; move one into `graphics` to use it):**

| Graphic | Fires on | Look and motion | Saved as |
|---|---|---|---|
| Opening title | the start | black caps on a white bar + white on a green bar, bars wipe in 0.22 s | `notes-countdown-title` (default) |
| Phone controls | the start | red count bubble counting up, notification card, toggles flipping green, Continue pill, slider, Reels/Posts/Stories tabs | `notes-countdown-ui-kit` |
| Chrome word | a key word | polished chrome condensed letters, light streak, white swoosh | `notes-countdown-chrome-word` |
| Word + icon | a key word | heavy white word + drawn flame/star/bolt/heart/rocket that flickers | `notes-countdown-icon-word` |
| Exploding words | a key phrase | golden condensed words stack, then burst letter by letter in a flash | `notes-countdown-exploding-word` |
| Layered words | a key word | tall white condensed word + magenta script word written across it | `notes-countdown-layered-word` |
| Stacked word | a key word | small "and" over one huge white word | `notes-countdown-stack-word` |
| Notebook page | a key word | ruled spiral page, word written in blue marker over a yellow highlight, pencil | `notes-countdown-notebook` |
| Growth card | a number | white stats card, green count-up, growth line draws with a dot | `notes-countdown-growth-card` |
| Number wall | a number | wall of drawn phone screens behind you, giant white count-up | `notes-countdown-number-wall` |
| Offer slam | a number | big outlined words slam in, red tag with arrow, confetti | `notes-countdown-offer` |
| SFX timeline | "sound", "music"... | dark editor panel, coloured clips, waveform, red playhead | `notes-countdown-sfx-timeline` |
| Speed ramp | "speed", "fast"... | dark card, yellow curve with handles, playhead rides it, readout climbs | `notes-countdown-speed-ramp` |
| Comments sheet | "comment" | viewer comments your keyword, your reply pops in, a heart fills | `notes-countdown-comments` |
| DM card | "link", "DM"... | dark message card, blue button, optional second message with pink button | `notes-countdown-dm` |
| Website window | "website", "site"... | browser window flies in at an angle and floats | `notes-countdown-website` |
| Phone orbit | "reels", "videos"... | ring of phone screens swings round behind you in 3D | `notes-countdown-phone-orbit` |
| Card wheel | a key line | wheel of cards spins, stops on your line | `notes-countdown-card-wheel` |
| Paper plane | "send", "launch"... | paper plane loops on a dotted trail, paper clouds | `notes-countdown-paper-plane` |
| Silk ribbon | a key word | deep red ribbon ripples behind you | `notes-countdown-silk-ribbon` |
| Paper city | "world", "city"... | red paper buildings fold up behind you, cream paper frame | `notes-countdown-paper-city` |
| Icon skyline | "tools", "apps"... | line-drawn skyline sketches itself, your labelled tiles pop on the roofs | `notes-countdown-icon-skyline` |

## Signature moves
1. **The running countdown:** chip + checklist always on screen, advancing every beat.
2. **Tiny white chest captions:** 1-2 words, no box, no colour.
3. **The follow click:** a cursor clicks Follow on a profile card at the close.

## What this editor never does
No caption boxes or colour highlights, no zoom punches, no transitions: the graphics carry the energy.

## Left out
- Real app logos, the creator's photo, screenshots and the reel's own footage: the phone wall, orbit and skyline use drawn tiles and your labels instead.
- The comments and DM cards with real accounts, the profile photo, handle and verified badge: never copied. The follow card uses your name and initials.

## Saved as
`notes-countdown` in `~/.claude/brand/video-styles.json`; graphics in `~/.claude/brand/graphics/notes-countdown-*`; this card in `~/.claude/brand/style-cards/`, all pushed to the repository's `brand/`.
