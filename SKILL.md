---
name: 3d-typography
description: "Builds and animates 3D text in Blender and Three.js: extrusion and bevel, font kerning, per-letter rigs, TextGeometry, SDF text, legibility and font licences. Use for extruded titles, broken or pinched bevels, uneven spacing, unreadable depth, or letters that shade badly when bent. Not for flat animated type (kinetic-typography), logo reveals (cinematic-logo-reveals) or general modelling (blender-procedural-modelling)."
license: MIT
compatibility: "Blender 5.3 for the build scripts (tested 5.3.1); Python 3.10+ with fontTools for kerning layout, skia-pathops to clean fonts, Pillow for previews; Node 22+, three 0.188 and Chrome for the web example."
metadata:
  author: cbevss
  version: "1.0.0"
  collection: cinematic-production-skills
  category: motion-and-graphics
---

# 3D Typography

Make dimensional type that is still typography: the font's spacing survives, strokes and counters stay
readable from the camera angle used, the mesh is clean, and every letter can move on its own.
The core principle: **the front face carries the word; depth, bevel and light may support it but never
compete with it.** Decide depth and bevel from the font's stroke width and the view angle, not by eye on
one letter.

## Settle first

Inspect the project for brand fonts (and their licence files), an existing .blend or Three.js scene, the
delivery size and aspect. Ask only what changes the result:

1. Which font, and does its licence cover video or web use of 3D outlines? (`references/fundamentals.md`, licensing)
2. The exact words, the delivery resolution and how long they are on screen.
3. Still or moving, and the largest camera angle off the face.
4. Rendered video (Blender) or live in a browser (Three.js).

## Choose the approach

| Need | Use | Avoid |
|---|---|---|
| Rendered titles, metal, soft shadows | Blender text curve per letter, `scripts/build_title.py` | One text object for the whole line when letters animate |
| Extruded type on the web | `TextGeometry` per letter, `templates/three/kerned-text.js` | One `TextGeometry` for the string: no kerning, no per-letter pivots |
| Flat labels and captions in a 3D scene | SDF text (`troika-three-text`) | Extruding small body copy |
| Bend, twist, wave, displacement | Join, voxel remesh, then deform | Deforming the raw text triangulation |
| Flat animated type | `kinetic-typography` | 3D for its own sake |

## Workflow

1. **Prepare the font.** `python "${CLAUDE_SKILL_DIR}/scripts/fontmetrics.py" info --font Font.ttf` gives
   stem, crossbar, counter, licence strings and overlapping glyphs. If any glyph overlaps, or the font is
   variable, run `prepare_font.py` (only if the licence allows modification).
   Exit check: `overlapping_glyphs` is empty and the licence is recorded.
2. **Lay out with kerning.** `fontmetrics.py layout --text ... --tracking 20..60 --out layout.json`.
   Blender text objects and Three.js ignore the font's kerning table. The command prints the line's width in
   cap heights, which step 3 needs.
   Exit check: `kerning: true` and pairs such as AV or To carry a negative `kern`.
3. **Set proportions.** Work in cap heights. Start with depth 0.15-0.25, bevel 0.006-0.012. Run
   `legibility_check.py` with the camera's yaw and pitch, `--frame-height` in delivery pixels, and
   `--view-height` = max(width in caps / fill / aspect, block height in caps / fill); fill 0.8 is the default.
   Exit check: no `fail`; every `warn` has a stated reason.
4. **Build.** `build_title.py` (or `kernedText()` on the web). Several lines: repeat `--text` and `--layout`,
   size them with `--line-scale 1 0.5`. Set `--fps`; add `--transparent` for frames to composite.
   Exit check: the report shows `non_manifold_edges` 0 for every letter (`--strict` enforces it).
5. **Light for the face.** Face brightest, sides clearly darker or a different hue, bevel catching a thin
   highlight. Metals need something to reflect (`templates/looks/brass.json`).
   Exit check: a render at delivery size reads in a one-second glance, also in greyscale.
6. **Animate per letter.** Stagger 1-3 frames between letters, one letter 12-20 frames at 24 fps, all
   landed by about 1.5 s, then hold at least max(1.2 s, words / 3) with nothing moving. The presets do not
   fade: each letter appears on its first frame, so start `rise` and `push` behind an edge, a matte or a cut,
   or use `turn`, `flip` or `grow` in open space.
   Exit check: the last letter's final key equals its rest pose; the hold is long enough.
7. **Verify** against `references/quality-control.md` on the first, middle and rest frames.

## Rules and reasons

- **Kern yourself.** Measured in Blender 5.3.1: `AV` is exactly the two unkerned advances.
- **Blender `size` is not the cap height or the em.** For the TrueType and CFF files tested it scales the font's
  bounding-box height (`head.yMax - head.yMin`) to `size`, so subsetting a font changes its rendered size.
  Set the cap height by measuring `H`.
- **Front-to-back depth is `2 * (extrude + bevel_depth)`** in Blender and `depth + 2 * bevelThickness` in
  Three.js.
- **A positive bevel thickens every stroke by twice its radius.** `offset = -bevel` keeps the weight but
  folded the outline on 9 of 66 bold test glyphs at bevel 0.012 cap. Keep offset 0 and a small bevel, or
  choose a lighter weight to compensate; use `--keep-weight` only with `--strict`.
- **Weld before anything else.** A text curve converts to separate cap, bevel and wall strips; merge by
  distance.
- **Variable fonts keep overlapping contours.** The fill may look right while the walls cross inside the
  letter. Remove overlaps in the font.
- **Kerned pairs collide in depth.** A tight AV or WA touches once extruded and turned; add 20-60 units of
  tracking.
- **Turn less or extrude less.** Side wall / stroke = depth x tan(angle) / stroke. Keep it at or under 0.5.
- **Pivot per letter at its own centre on the baseline**, or letters orbit instead of hinging.
- **TextGeometry defaults suit a scene 100 units wide** (size 100, depth 50, bevel 10 and 8). Always set them,
  and run `toCreasedNormals` or curves render faceted.
- **Give troika a font file.** With none it fetches a default from a CDN.

## Failure, cause, fix

| Symptom | Cause | Fix |
|---|---|---|
| Loose, uneven pairs (AV, To, LT) | Kerning table ignored | Layout file, one object per letter |
| Spikes or pinches inside e, a, g | Inward offset folded the outline | Offset 0, smaller bevel |
| Black slivers, boolean or remesh errors | Unwelded strips or overlapping contours | Merge by distance; `prepare_font.py` |
| Triangular facets on flat faces after a bend | Long cap triangles | Voxel remesh, voxel about 1/15 to 1/20 of the stem |
| Modifier bevel does nothing | Clamp Overlap limited by tiny cap triangles | Bevel on the curve instead |
| Word off centre | Trailing space counted by CENTER align, or centred on advances | Centre on the ink bounds |
| Metal looks like flat paint, sides black | Nothing to reflect | `reflections` in the look file, with `sweep` so the tone changes along the word |
| Three.js letter missing or `?` | Glyph not in the typeface JSON | Convert again with those characters |

## Acceptance criteria

- Kerning applied; no letter pair touches at the camera angle unless intended.
- Side wall / stroke at or under 0.5 (1.0 absolute limit, with contrast); thinnest stroke and smallest
  counter at least 3 px at delivery size; bevel at least 1.5 px or removed.
- Face against side and background at least 3:1 in the render.
- Every letter watertight; no shading artefacts on any frame checked.
- Hold at least max(1.2 s, words / 3); safe margins respected.
- Font licence recorded and it covers this use.

## Scripts

| Script | Does | Command |
|---|---|---|
| `scripts/fontmetrics.py` | Proportions, overlaps, kerned layout | `python "${CLAUDE_SKILL_DIR}/scripts/fontmetrics.py" layout --font F.ttf --text "TITLE" --out l.json` |
| `scripts/legibility_check.py` | Depth, bevel and angle against strokes | `python "${CLAUDE_SKILL_DIR}/scripts/legibility_check.py" --font F.ttf --depth 0.2 --yaw 20 --view-height 3` |
| `scripts/prepare_font.py` | Instance, de-overlap, subset | `python "${CLAUDE_SKILL_DIR}/scripts/prepare_font.py" --font V.ttf --axis wght=700 --out B.ttf` |
| `scripts/build_title.py` | Build, light, animate, render, report | `blender -b -t 4 --python-exit-code 1 --python "${CLAUDE_SKILL_DIR}/scripts/build_title.py" -- --text "TITLE" --font F.ttf --layout l.json --render t.png` |
| `scripts/animate_letters.py` | Entrances on a saved title | `blender -b -t 4 t.blend --python-exit-code 1 --python "${CLAUDE_SKILL_DIR}/scripts/animate_letters.py" -- --preset flip --save a.blend` |
| `scripts/font_to_typeface.py` | Three.js typeface JSON with kerning | `python "${CLAUDE_SKILL_DIR}/scripts/font_to_typeface.py" --font F.ttf --out f.typeface.json` |
| `scripts/frames_to_preview.py` | GIF or contact sheet from frames | `python "${CLAUDE_SKILL_DIR}/scripts/frames_to_preview.py" --frames dir --gif a.gif` |

`scripts/typecore.py` (maths) and `scripts/bpytype.py` (Blender bindings) are imported by the others.

## Read when

| File | Open it when |
|---|---|
| `references/fundamentals.md` | Sizing, depth, bevel formulas, font choice, licensing |
| `references/workflows.md` | Doing a title end to end in Blender or Three.js |
| `references/advanced-techniques.md` | Deformation, metals, depth animation, text on curves, SDF tuning |
| `references/compatibility.md` | Another Blender, Three.js or OS version |
| `references/troubleshooting.md` | Something looks or behaves wrong |
| `references/quality-control.md` | Before delivering |
| `references/sources.md` | Checking where a claim comes from |
| `templates/title_brief.yaml` | Collecting requirements for a title |
| `templates/looks/` | Ready looks: dark studio, brass, light paper |
| `templates/three/kerned-text.js` | Extruded, kerned letters in Three.js |
| `templates/fonts/` | OFL test fonts (not a brand recommendation) |
| `examples/basic/README.md` | Smallest still |
| `examples/intermediate/three-title/` | TextGeometry plus SDF caption in a page |
| `examples/advanced/README.md` | Animated end card with a bend |

## Related skills

`kinetic-typography` (flat animated type and reading speed), `cinematic-logo-reveals` (logo artwork and
reveals), `photorealistic-materials` (surfaces), `cinematic-lighting` (rigs),
`blender-procedural-modelling` (other geometry). If one is not installed, say where the boundary is and
carry on with the basics here.
