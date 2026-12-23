# Quality control

## Before building

- [ ] Font file, version and licence recorded; licence covers this output and any modification.
- [ ] `fontmetrics.py info`: no overlapping or self-crossing glyphs.
- [ ] Text proofread against the brief, including punctuation and diacritics.

## Geometry

- [ ] Kerned layout used; tracking 20-60 for extruded caps unless the brand specifies otherwise.
- [ ] Report: 0 non-manifold edges per letter.
- [ ] Depth, bevel and offset identical across all lines of one lock-up.
- [ ] No intersecting letter pairs at rest.

## Legibility (run `legibility_check.py` at the worst camera angle)

| Check | Pass | Limit |
|---|---|---|
| Side wall / stroke | <= 0.5 | 1.0 |
| Thinnest stroke at delivery | >= 3 px | 3 px |
| Smallest counter | >= 3 px | 3 px |
| Bevel radius | >= 1.5 px | remove below |
| Weight change from bevel | <= 10 % | 25 % |
| Face against side and background | >= 3:1 | 3:1 |

- [ ] Reads in one second at phone size (scale the frame to 360 px wide).
- [ ] Reads in greyscale.

## Motion

- [ ] Every letter ends on its rest pose; no sub-pixel creep during the hold.
- [ ] Hold >= max(1.2 s, words / 3).
- [ ] No letter passes through another or leaves the safe area (5 percent inset at least).
- [ ] First, middle and rest frames viewed at full size; no fireflies on bevels.

## Delivery

- [ ] Rest frame supplied as a still.
- [ ] Fonts and typeface files shipped only where the licence allows, with its text.
