# Advanced techniques

## Deforming type

A converted text mesh has a few very long triangles across each cap. Bend it and lighting breaks into
facets (see `assets/previews/bend-remesh.jpg`). Fix by resampling first:

1. Join the letters if one deformer must act on the whole line (per-object Simple Deform computes its
   range from each object's own bounds).
2. Voxel remesh with a voxel of 1/15 to 1/20 of the stem. In the end card a 0.012 voxel on a 0.21 stem gave
   118,046 vertices against 8,006 raw.
3. Re-assign materials by face direction; a remesh discards the old slots.
4. Deform. `examples/advanced/end_card.py` animates a Simple Deform bend from 150 degrees to 0.

Remeshing rounds edges by about a voxel, so a bevel smaller than the voxel disappears. For crisp edges on a
letter that must bend, subdivide the flat extrusion instead and accept more manual cleanup. Keep the
unmodified letters for the hold: swap visibility on the frame the deformation reaches zero.

## Metal and glass

- Metal shows the room. Black backdrop plus small lamps gives paint-like faces and black walls. The brass
  look keeps the camera background flat while reflections see a gradient (Light Path, Is Camera Ray).
- A flat face mirrors a narrow cone, about as wide as the lens angle, so a gradient that only runs from floor
  to ceiling tints it one flat tone. In a look file `reflections.sweep` tilts the gradient sideways and
  `reflections.range` sets where along it the change happens; the brass look uses 1.0 and [-0.8, 0.0], set
  for a camera turned about 10 to 20 degrees. Move the range if the camera goes elsewhere. You can also tilt the title 3-8 degrees, move a strip
  light across it, or give the face a large radius bulge only if the brand allows.
- Roughness 0.2-0.35 on faces, 0.1-0.18 on the bevel, so the edge line stays brighter than the face.
- Glass letters need a background with structure behind them and at least 3:1 edge contrast; use for one
  large word, never for a line of copy. Material values: `photorealistic-materials`.

## Depth as motion

`grow` scales each letter in depth from a plate. Because the pivot is at mid depth, both faces move; to keep
the front face fixed, move the letter by half the depth change or put the origin on the face plane.
In Three.js scale `mesh.scale.z`; normals stay correct for axis scaling.

## Text along a curve

For static copy use the text curve's `follow_curve`; the Blender manual recommends the Curve modifier for
more control. For kerned per-letter placement, map each letter's x from the layout to arc length on the
curve and set position and tangent rotation, which keeps letters rigid instead of bent.

## Geometry Nodes

The `String to Curves` node yields one instance per character, which suits procedural per-letter effects.
Its inputs in 5.3.1 are String, Size, Font, alignment, character, word and line spacing and a text box; its
handling of font kerning was not tested here, so verify a pair such as AV before relying on it.

## SDF tuning (troika)

`sdfGlyphSize` 128 for hero sizes; `glyphGeometryDetail` above 1 only when a vertex shader bends the text;
`outlineWidth` as a percentage string keeps outlines proportional; `preloadFont` before a timed sequence so
the first frame is not empty; `dispose()` on removal. Glyphs missing from your font are fetched from a
CDN through `unicodeFontsURL`; host fallback data yourself for offline or CSP-bound pages.

## Exporting to other tools

Convert to mesh before glTF export (text curves are not a glTF primitive), apply modifiers, and keep one
object per letter with the same origins. Exporting outlines distributes the font shapes: check the licence.
