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

## Signature moves
1. **The running countdown:** chip + checklist always on screen, advancing every beat.
2. **Tiny white chest captions:** 1-2 words, no box, no colour.
3. **The follow click:** a cursor clicks Follow on a profile card at the close.

## What this editor never does
No caption boxes or colour highlights, no zoom punches, no transitions: the graphics carry the energy.

## Left out
- The 20 one-off showcase effects (chrome word, reel globe, exploding captions...) are the reel's *content*, not its style.
- The comments and DM cards with real accounts, the profile photo, handle and verified badge: never copied. The follow card uses your name and initials.

## Saved as
`notes-countdown` in `~/.claude/brand/video-styles.json`; graphics in `~/.claude/brand/graphics/notes-countdown-*`; this card in `~/.claude/brand/style-cards/`, all pushed to the repository's `brand/`.
