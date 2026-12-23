# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [1.0.0] - 2026-12-22

### Added

- Skill instructions and reference files for dimensional type in Blender and Three.js.
- `fontmetrics.py`: stroke, counter and overlap measurement, and kerned glyph layout from GPOS.
- `prepare_font.py`: variable font instancing, overlap removal and subsetting.
- `legibility_check.py`: side wall, bevel, pixel size and contrast checks.
- `build_title.py` and `bpytype.py`: per-letter Blender titles of one or more lines with bevel, welding, optional voxel remesh,
  materials, camera, lights, optional alpha output and a JSON report.
- `animate_letters.py`: five per-letter entrances with seeded ordering.
- `font_to_typeface.py` and `templates/three/kerned-text.js`: kerned TextGeometry.
- Three.js example with an SDF caption, an animated end card, three look presets, a title brief and two
  OFL test fonts.
- Tests for the maths, fonts, command lines, templates, Blender build and Three.js render.
