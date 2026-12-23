# Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Spacing looks loose at AV, To, LT | Blender and TextGeometry ignore kerning | `fontmetrics.py layout`, then `--layout` |
| Title is a different size with a subset font | Blender sizes by the font bounding box | Size by measured cap height, as `build_title.py` does |
| `layout was made for different text` | `--text` differs from the layout file | Regenerate the layout |
| Letters report non-manifold edges | Folded inward offset, overlapping contours, or an unwelded mesh | Offset 0, smaller bevel, `prepare_font.py`, merge by distance |
| Bfont `Q` never passes `--strict` | The built-in outline overlaps itself | Use a cleaned font, or `--voxel 0.01` |
| Holes filled in `O` or `e` | Sweep-line fill or even-odd on overlapping contours | `fill_solver` CDT with NONZERO, or clean the font |
| Triangular shading patches on flat faces | Smooth shading across long cap triangles | Flat shade the caps; remesh before bending |
| Curved sides look faceted | Low `resolution_u`/`curveSegments`, or flat normals in TextGeometry | Raise to 12; `toCreasedNormals` |
| Bevel modifier has no visible effect | Clamp Overlap limited by the smallest triangle edge | Bevel on the curve |
| Highlight line shimmers | Bevel under 1.5 px | Widen it, add samples, or remove it |
| Rendered colour differs from the brand value | AgX view transform and lighting | `view_transform` Standard for flat brand colour; grade later |
| Line not centred | Trailing space, or centring on advance width | Centre on ink bounds |
| Letters intersect during a flip | Stagger too small for tight tracking | More tracking, or `turn` and `rise` with a longer stagger |
| `blender` exits 0 although the script failed | Missing `--python-exit-code 1` | Add it before `--python` |
| Three.js: `typeface has no glyph for` | Character not converted | `font_to_typeface.py --chars` including it |
| Three.js: blank SDF text in a screenshot | Captured before `sync` completed | Await the `sync` callback |
| troika requests a CDN | No `font`, or a glyph missing from it | Set `font`; choose a font with the glyphs |
| `Could not resolve "three"` from a template | Template lives outside the package folder | `nodePaths` in the esbuild options, or copy the file in |
| `prepare_font: skia-pathops is required` | Package missing | `python -m pip install skia-pathops` |
| WOFF2 input fails | Brotli missing | `python -m pip install brotli` |
