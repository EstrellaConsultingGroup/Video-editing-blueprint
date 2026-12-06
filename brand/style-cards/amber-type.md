# Style card: Amber Type

**Learned from:** Instagram reel DfMiYjYRbMI (custom kinetic captions made with an AI editor), the full 33 s.
**In one line:** the captions *are* the edit. Small bold lowercase words blur in, the punchline lands as a big italic serif word, and every few lines the type turns into a graphic, all over a warm, dark amber room.

## Palette
| Role | Hex | Where |
|---|---|---|
| Room / shadows | #211108, #522A13 | 74 % of the frame: walnut, low lamp light |
| Mid warm | #774527, #A36032 | skin, wood, lamp glow |
| Type | #FFFFFF, soft black shadow | almost every word |
| Cream card | #F1EDE4 | full-screen cut-out cards |
| Bronze ribbon | #4A2A12 → #C8955E | the ribbon on cream cards |
| Tracking yellow | #F5C84C | face brackets, mono readout, big number |
| Coral accent | #E07B66 | a tool or new idea named on screen |
| Warning red | #A3191F | "never"-type words |
| Gold | #FFF4C2 → #8A5A16 | the closing CTA word |

## Type (close matches, not the originals)
- **Words:** heavy rounded grotesk, lowercase, tight tracking → Inter 800–900.
- **Punchline:** high-contrast italic serif → Playfair Display Italic.
- **Big words:** condensed capitals → Anton; outlined versions with a 5 px white stroke.
- **Data:** a mono typeface → Space Mono Bold.

## Rhythm
- 25 cuts a minute (a shot every 2.2 s), with lots of different angles and locations.
- Words blur in one at a time, in 0.25–0.35 s (blur 16 px → 0, 14 px rise).
- Exits blur out in 0.25 s.
- White flash transitions between scenes.

## Layout
- Small text runs about 4–6 % of the width; punchline words 2× that.
- Text sits above the head, beside it, or on the chest, never on the face.
- Big words often go behind the head.

## Captions
Small, white, bold, lowercase, about four words, revealed word by word. The last word of a sentence or clause is set in big serif italic on its own line ("end up underneath / *them.*"). Engine: `caption_cfg.em_kind`.

## Signature moves → graphics (all 22, rebuilt as original templates)
| Graphic | Fires on | What it does |
|---|---|---|
| serif-hook | start | opening words in big glowing italic serif |
| word-drift | every 3rd sentence | the line floats as loose 3D words |
| cream-card | emphasis | cut to cream, you as a black cut-out, bronze ribbon, huge italic word (stencil-inverted where it crosses you) |
| cream-scan | track / focus / see… | cream card, typewriter capitals + yellow cursor, ticking mono readout |
| grunge-slam | wow / crazy / no way… | tilted heavy capitals with a rough edge slam in and shake off dust |
| condensed-stack | emphasis | 2–3 words in huge condensed capitals behind your head, then a 3D flip away |
| font-switch | change / switch / style… | one word cycles typefaces |
| neon-glow | glow / light / colour… | rounded neon word; the room tints amber → red → blue |
| italic-dissolve | emphasis | chunky slanted words on the chest that dissolve to dust |
| accent-spark | tool / app / AI… | coral word with a hand-drawn sparkle |
| type-spec | design / font / caption… | italic word with designer guides (X-HEIGHT, BASELINE, WGHT ticking) |
| word-stair | every 3rd sentence | words climb a staircase, landing on a big italic word |
| face-scan | a number | yellow brackets track your face, mono readout, the number types out above you |
| tilt-stack | clause | tilted stack: small bold, bigger bold, italic serif |
| hand-arrows | this / button / tap… | three hand-drawn arrows down the right edge |
| red-serif | never / don't / stop… | deep-red italic word with a ghost glow |
| corner-frame | clause | dashed corner bracket with the line set inside it |
| arc-text | sentence | the line curves up and over your head (tracks the face) |
| spotlight-bg | just / only / sitting… | the room behind you becomes a bronze spotlight with grain |
| outline-word | room / space / home… | huge outlined capitals behind your head |
| wireframe | real / exist / fake… | white lines sketch the corner of a room behind you |
| gold-cta | last line | "comment" arched over a gold-chrome word, with an arrow |

All 22 are in `graphics`, and the engine's frame budget keeps them from crowding: one at a time, 2.5 s apart, off the face and captions.

## Grade
Warm and slightly dark: sat 1.12, con 0.96, warm 0.9, expo −0.16, a little crush, warm shadows. Plus light grain and a vignette. The reference's measured numbers (sat 1.6, warm 1.2, expo −0.4) were too heavy for daylight footage, so they're scaled back.

## Left out
- **The dashed outline traced around the body:** needs a live outline of you; arc-text keeps the curved type.
- **The glowing white silhouette flash:** the engine's white flash is used instead.
- **The reference's logo-like starburst:** replaced with an original sparkle.
- **Location changes and lying-on-the-floor shots:** those are filming, not editing.
- **No footage, people, script or brand marks were copied.**
