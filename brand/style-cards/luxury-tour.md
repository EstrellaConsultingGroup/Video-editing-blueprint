# Style card: Luxury Tour

**Learned from:** Instagram reel DgGb1OXPCQJ, a new-construction house tour (studied: the first 60 s of 1:25).
**In one line:** a bright, crisp property tour. A short presenter hook with glowing orange-edged brush-script captions, then fast push-ins and fly-throughs stitched together with motion-blur whips.

## Palette
| Role | Hex | Where |
|---|---|---|
| Walls / sky | #BDB7AF, #D9D8D4, #F0F8F8 | clean whites and greys dominate |
| Wood / warm | #9F958A, #A97B50 | floors, fixtures |
| Accent sky | #015BA8, #0380CD | deep blue exterior skies |
| Caption glow | #FF5A1F (edge #FF4A12) | the orange neon halo on captions |

## Type
- **Captions:** an informal brush script, white with a tight orange outline and a soft orange glow, in Title Case.
- **Closest free match:** Kaushan Script (OFL), engine font `brush`.
- **Size:** about 6 % of the width, 2–4 words, built word by word, wrapping to a second line.
- **Position:** low, at about 74 % of the height, around knee height.

## Rhythm
- 30 cuts a minute (a shot every 1.9 s).
- Every cut is hidden in a whip: about 0.4 s of directional motion blur with a slight punch-in and a lift in exposure, alternating vertical and horizontal.
- Constant forward camera motion: push-ins, drone pull-backs, FPV fly-throughs.

## Grade
Bright and punchy: sat 1.28, con 1.14, expo +0.12, slightly cool whites (warm −0.15), a little crush. The measured numbers (sat 0.72, warm −1.2) were skewed by the grey interiors, so the grade was set by eye from the exterior shots.

## Signature moves → engine
- **Glowing script captions:** `caption_cfg` `kind: brush`, `glow`, `stroke_fill`, `title`, `reveal`.
- **Whip transitions:** `transitions: whip`, `whip_mix`, `transition_on: clause` (also at commas, so short clips get them).
- **Push-ins:** `camera: alternate`, `zoom: 1.1`, with whoosh sounds.
- **Furniture flying into empty rooms (on request):** rebuilt without AI video as `sk-furnish`: 3D-rendered pieces fly in and land on the tracked floor. Add with `plan luxury-tour tour.mp4 --furnish living@1.2` (see video-styles, Virtual staging).

## Graphics
The reel has no designed graphics beyond its captions (no cards, titles or stickers), so there was nothing else to rebuild.

## Left out
- **Drone and FPV shots:** filming, not editing.
- **The presenter, the car and the house:** not copied.
