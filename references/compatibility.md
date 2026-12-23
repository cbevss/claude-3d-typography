# Compatibility

Statuses: `Tested` (run here), `Documented, not tested`, `Conceptual`.

| Item | Status | Notes |
|---|---|---|
| Blender 5.3.1, Windows 11, Cycles CPU | Tested | All Blender scripts, examples and previews |
| Text curve `fill_solver`, `fill_rule` | Tested on 5.3.1 | Present in the 5.3 API page, absent from the 4.2, 4.5 and 5.0 pages; the script sets them only if present |
| Blender 4.2 LTS to 5.2 | Documented, not tested | `Mesh.set_sharp_from_angle` (4.1+) is required; without the CDT fill solver overlapping outlines may fill differently |
| Blender 4.1 | Conceptual | Same API surface expected; not run |
| Eevee | Conceptual | Only the render engine differs; not rendered here |
| Fonts: TrueType outlines | Tested | Two instances of Inter and the built-in Bfont |
| Fonts: CFF (.otf) | Tested | A CFF conversion of the bundled Bold: kerned layout, watertight build, same size rule. `prepare_font.py` removes CFF overlaps with fontTools 4.69.1; older releases may handle only TrueType |
| Legacy `kern` table fallback | Tested | A synthetic font in `tests/test_fonts.py`; the bundled fonts use GPOS |
| Python 3.13.14, fontTools 4.69.1, skia-pathops 0.9.2, Pillow 13.0.0 | Tested | Python 3.10+ expected |
| three 0.188.0, troika-three-text 0.54.0, esbuild 0.28.2, playwright-core 1.66.1 | Tested | Node 26.15.1, headless Chrome with SwiftShader |
| Other browsers, GPU rendering of the web example | Documented, not tested | WebGL2 required by current three |
| `TTFLoader` | Documented, not tested | Read from source; it imports opentype.js from a CDN and keeps no kerning |
| macOS and Linux | Documented, not tested | No platform-specific code; CI runs the non-Blender tests on Ubuntu |
| Right-to-left and shaped scripts | Not supported | One code point per letter |
