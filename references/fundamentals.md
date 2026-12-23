# Fundamentals

## Contents

- Units and sizing
- Depth, bevel and weight
- Legibility geometry
- Choosing a face
- Timing
- Font licensing

## Units and sizing

A font is drawn on an em square of `unitsPerEm` units (1000 or 2048 are usual). Cap height, x-height,
ascender and descender are separate measurements. Work in cap heights: they are what the eye sees.

| Tool | What `size` means | Cap height in scene units |
|---|---|---|
| Blender text object (TrueType and CFF files tested) | `head.yMax - head.yMin` of the file | `size * capHeight / bbox_height` |
| Blender built-in Bfont | measured | `0.682 * size` |
| Three.js with `scripts/font_to_typeface.py` | the em | `size * capHeight / unitsPerEm` |
| Three.js with `TTFLoader` | `100000 / (unitsPerEm * 72)` units per font unit at resolution 1000, so about 1.389 em | `1.389 * size * capHeight / unitsPerEm` |
| troika `fontSize` | the em | `fontSize * capHeight / unitsPerEm` |

The bundled Bold file has cap height 1490 and bounding box 2529, so `size 1` gives capitals 0.589 units
tall; the Light file (box 2497) gives 0.597. Because the box depends on which glyphs are in the file,
never carry a Blender `size` from one build of a font to another. Measure `H` and scale.

## Depth, bevel and weight

Blender text curve (the values are radii and half-depths):

```text
front-to-back depth = 2 * (extrude + bevel_depth)
silhouette growth   = bevel_depth + offset          (per edge)
stroke after bevel  = stem + 2 * (bevel_depth + offset)
flat face on stroke = stem + 2 * offset
```

Three.js `TextGeometry`:

```text
front-to-back depth = depth + 2 * bevelThickness
silhouette growth   = bevelSize + bevelOffset
```

Inward offsetting is not a true polygon offset: points move along normals, and where the outline has a
tight join (the bowl of `e`, `a`, `g`, the crotch of `r`) the moved curve crosses itself. Glyphs with
non-manifold edges after welding, out of 66 (A-Z, a-z, 0-9 and four symbols), cap height 1:

| Bevel (cap) | Bold, offset -b | Bold, offset 0 | Light, offset -b | Light, offset 0 |
|---|---|---|---|---|
| 0.006 | 2 | 1 | 1 | 0 |
| 0.012 | 9 | 1 | 10 | 1 |
| 0.02 | 15 | 2 | 18 | 1 |
| 0.04 | 23 | 1 | 47 | 0 |

Offset 0 still lets the bevel overlap itself inside concave corners. It is buried inside the solid and did
not show in renders here, but it matters for booleans and 3D printing.

So: keep bevel at or below 0.012 cap, leave offset at 0, and if the weight gain (`2b / stem`) matters,
pick or instance a weight whose stem is `target - 2b`. A variable font makes that exact.

Bevel size by role: a highlight line needs at least 1.5 px at delivery; more than 5 percent of the
stem adds over 10 percent to the stroke (the checker's warning level). At 1080p with capitals 200 px tall, 0.008 cap is 1.6 px.

Depth by role, as a share of cap height: 0.05-0.12 refined sans and serif titles; 0.15-0.25 product and
tech titles; 0.3-0.5 only for heavy faces seen nearly head on. These are house starting points; the check
below decides.

## Legibility geometry

At angle `a` off the face normal, an upright stroke of width `s` projects to `s cos a` and its side wall of
depth `d` to `d sin a`:

```text
side / stroke = d * tan(a) / s
largest depth = 0.5 * s / tan(a)
```

| Face | stem / cap | crossbar / cap | max depth at yaw 10 | 20 | 30 |
|---|---|---|---|---|---|
| Bundled Bold | 0.207 | 0.177 | 0.59 | 0.28 | 0.18 |
| Bundled Light | 0.091 | 0.082 | 0.26 | 0.12 | 0.08 |

Use yaw against stems and pitch against crossbars. The same ratio with the counter width in place of the
stem tells you how much of a counter or letter gap the wall covers.

Thresholds (house limits used by `legibility_check.py`): ratio at or under 0.5 passes, to 1.0 warns,
beyond fails; thinnest stroke and `o` counter at least 3 px; face contrast at least 3:1 (the WCAG 2.x
relative-luminance formula, applied to rendered colours; WCAG defines it for flat web content, so treat
it as a floor).

## Choosing a face

- Good: medium to bold weights, open counters, stroke contrast near 1, simple joins.
- Risky: hairlines (Didone serifs vanish below 3 px and fold when offset), scripts with overlapping strokes,
  ultra-black faces whose counters close under side walls, inline or distressed display faces.
- Brand wordmarks are artwork, not type: import the SVG instead of retyping (`cinematic-logo-reveals`).
- Ligatures and complex scripts: the layout here places one code point at a time. For Arabic, Indic and
  other shaped scripts, convert shaped outlines from a design tool, or use troika for flat text.

## Timing

One letter 12-20 frames at 24 fps; stagger 1-3 frames; all letters down within about 1.5 s. Hold the
complete word for max(1.2 s, words / 3). Reading-speed budgets for longer copy belong to
`kinetic-typography`.

## Font licensing

An extruded letter is still a use of the font software. Read the licence before building; this is not
legal advice.

| Licence type | Rendered video or stills | Shipping the outlines (typeface JSON, glTF, web font file) | Modifying (subset, instance, overlaps) |
|---|---|---|---|
| SIL OFL 1.1 | Allowed; the FAQ names titling, logos and 3D shapes | Allowed with the licence and copyright notice; stays OFL; not sold on its own | Allowed; no Reserved Font Name on the result |
| Commercial desktop EULA | Varies: broadcast, streaming, logo and ad use are often separate licences | Usually forbidden without a web, app or server licence | Usually forbidden |
| Subscription font services | Follow the service terms | Do not export the font or its outlines unless they say so | Usually forbidden |
| "Free" with no licence file | Unknown | Do not | Do not |

`OS/2.fsType` in the file records embedding permission (0 installable, 2 restricted, 4 preview and print,
8 editable; bits 0x0100 no subsetting, 0x0200 bitmap only). It is a flag, not the licence.
Keep the licence file next to the font and write down the version used for the job.
