# Workflows

## Blender title, end to end

1. Brief: fill `templates/title_brief.yaml`.
2. Font:

   ```bash
   python scripts/fontmetrics.py info --font Font.ttf
   python scripts/prepare_font.py --font Variable.ttf --axis wght=700 --out Font.ttf   # if variable or overlapping
   ```

3. Layout: `python scripts/fontmetrics.py layout --font Font.ttf --text "NEW SEASON" --tracking 30 --out l.json`
4. Check: `python scripts/legibility_check.py --font Font.ttf --depth 0.18 --bevel 0.008 --yaw 18 --pitch 6 --view-height 4 --frame-height 1080`
   `view-height` is the frame height at the text in cap heights: the larger of title width / fill / aspect
   and title height / fill. `fontmetrics.py layout` prints the width; `build_title.py` prints the exact
   view height and writes `view_height` and `bevel_px` to the report, so check again after the first build.
5. Still:

   ```bash
   blender -b -t 4 --python-exit-code 1 --python scripts/build_title.py -- --text "NEW SEASON" \
       --font Font.ttf --layout l.json --depth 0.18 --bevel 0.008 --yaw 18 \
       --look templates/looks/studio-dark.json --report report.json --render still.png --save title.blend --strict
   ```

6. Judge the still at 100 percent and at 25 percent, then in greyscale.
7. Motion: add `--anim flip --order centre --duration 18 --total 34 --render-frames frames`, or run
   `animate_letters.py` on the saved file.
8. Deliver the frames to `ffmpeg-production` or `video-compositing`.

Decision points:

- Report shows non-manifold edges: was `--keep-weight` set? Remove it. Otherwise lower `--bevel`, then check
  the font for overlaps.
- Camera moves more than 30 degrees off the face: cut depth to what the check allows at the worst frame.
- Two or more lines: one layout per line, then repeat the options in the same order:
  `--text "LAST TRAIN" --text "leaves at midnight" --layout l1.json --layout l2.json --line-scale 1 0.5`.
  `--leading` (default 1.4; 1.3-1.6 is the useful range) is measured in the mean cap height of the two
  lines; `--align` is centre, left or right. Depth and bevel stay the same across the lock-up, so check the
  smallest line with `--cap-height` set to its scale.
- Compositing over footage: `--transparent` writes RGBA frames. Light to match the plate, because the world
  still lights the letters.
- 25 or 30 fps delivery: set `--fps`, and scale `--duration` and `--total`, which are frames.

## What `build_title.py` does

One curve per character (`fill_solver` CDT and `fill_rule` NONZERO where they exist) at the size that gives
the requested cap height; mesh conversion; merge by distance at 1e-5 of size; optional voxel remesh; flat
caps, sharp edges above 35 degrees; material slots face, bevel, side; rotation so the face looks along -Y;
origin at the letter's middle on the baseline; an empty called `title` as parent; custom properties
`glyph_index`, `glyph_word`, `glyph_char`, `cap_height`. Lights scale with the longer of cap height and a
fifth of the line width.

Doing it by hand, the API that matters:

```python
curve = bpy.data.curves.new("t", "FONT")
curve.body, curve.font, curve.size = "A", bpy.data.fonts.load(path), 1.0
curve.extrude, curve.bevel_depth, curve.bevel_resolution = 0.09, 0.01, 3
curve.align_x, curve.align_y = "LEFT", "TOP_BASELINE"
obj = bpy.data.objects.new("t", curve)
bpy.context.scene.collection.objects.link(obj)
deps = bpy.context.evaluated_depsgraph_get()
mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(deps), depsgraph=deps)  # no operators needed
```

Spacing controls, if you keep a single text object (static copy only):

| Property | Effect measured in 5.3.1 |
|---|---|
| `space_character` s >= 1 | adds `(s - 1) / 2 * size` after each character |
| `space_character` s < 1 | adds `(s - 1) * glyph width` |
| `space_word` | multiplies the space's advance |
| `body_format[i].kerning` k | adds `advance(i) * k / 40` after character i |

`body_format` resets when `body` is assigned, so set the text first. A kerning pair of `v` font units can be
reproduced as `k = 40 * v / advance(left)`.

## Three.js title

1. `python scripts/font_to_typeface.py --font Font.ttf --chars "..." --out font.typeface.json`
2. Load with `FontLoader`; build with `kernedText()` from `templates/three/kerned-text.js`.
3. `size = capHeight * data.resolution / data.capHeight`.
4. Materials: `[caps, sides and bevel]`; `ExtrudeGeometry` puts front and back caps in group 0.
5. Animate `mesh.position` and `mesh.rotation`; the pivot is already on the letter's centre line.
6. Dispose geometries when text changes. Do not rebuild geometry every frame.

Captions: troika `Text` with a .ttf, .otf or .woff file (not .woff2), then await `sync()` before the first
frame you capture:

```js
const label = new Text();
label.font = 'font.ttf';
label.text = 'Caption';
label.fontSize = 0.34;
label.anchorX = 'center';
await new Promise((done) => label.sync(done));
```

## Choosing between geometry and SDF

Geometry: thick type, real lighting on sides, close-ups, deformation. Cost grows with letters,
`curveSegments` and `bevelSegments` (the eight-letter example draws 11,650 triangles). SDF: many labels,
small sizes, text that changes, outlines and glows; flat only, and very large sizes round sharp corners
unless `sdfGlyphSize` is raised (powers of two, default 64).
