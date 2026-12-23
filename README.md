<p align="center">
  <img src="assets/banner.svg" alt="3D Typography: Dimensional type with clean bevels, correct kerning and good light" width="100%">
</p>

# 3D Typography

> With this skill installed, Claude can build and animate 3D titles in Blender and Three.js that keep the font's kerning, stay readable from the camera's angle and have clean geometry.

[![Validate](https://github.com/cbevss/claude-3d-typography/actions/workflows/validate.yml/badge.svg)](https://github.com/cbevss/claude-3d-typography/actions/workflows/validate.yml)
[![Release](https://img.shields.io/github/v/release/cbevss/claude-3d-typography?sort=semver)](https://github.com/cbevss/claude-3d-typography/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-informational)](https://agentskills.io)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-skill-8A63D2)](https://code.claude.com/docs/en/skills)

Extruding a word is one click. The trouble follows: pairs such as AV fall apart because neither Blender's
text object nor Three.js `TextGeometry` applies the font's kerning table, an inward bevel folds the outline
inside an `e`, a variable font leaves walls crossing inside its letters, and a deep extrusion seen at an
angle buries the strokes. This skill gives Claude the measurements, rules and scripts to handle those.

![Brass extruded word DIMENSION on a near-black background](assets/previews/hero-brass.jpg)

*Rendered by `scripts/build_title.py` with `templates/looks/brass.json` and a 0.016 bevel through `examples/make_previews.py`,
Blender 5.3.1, Cycles on CPU.*

## What it does

- Measures a font's stem, crossbar, counter and licence strings, and finds overlapping contours.
- Lays out a line with GPOS kerning and tracking for tools that ignore the kerning table.
- Builds one pivoted, welded mesh per letter in Blender, on one or more lines, with face, bevel and side
  materials, and renders with or without the background.
- Checks depth, bevel, view angle, pixel size and contrast before rendering.
- Keys per-letter entrances (rise, flip, push, turn, grow) with left, right, centre or seeded order.
- Converts fonts to Three.js typeface JSON with kerning pairs, and sets SDF captions.

## Use cases

- Opening titles and end cards for a product film.
- A dimensional headline in a web hero, rendered live.
- Price or feature words that need to hinge, rise or push in one letter at a time.
- Diagnosing a title that looks uneven, pinched, faceted or hard to read.

## Install

Requires [Claude Code](https://code.claude.com/docs/en/setup). The commands use the [`skills` CLI](https://github.com/vercel-labs/skills), which needs Node.js 22.20 or newer.

Every project on this machine:

```bash
npx skills add cbevss/claude-3d-typography --agent claude-code --global --yes
```

One project (run in the project root):

```bash
npx skills add cbevss/claude-3d-typography --agent claude-code --yes
```

Without Node.js, clone the repository into your skills folder under the skill's name:

```bash
git clone https://github.com/cbevss/claude-3d-typography.git ~/.claude/skills/3d-typography
```

On Windows PowerShell use `git clone https://github.com/cbevss/claude-3d-typography.git "$HOME\.claude\skills\3d-typography"`. For a single project, clone into `.claude/skills/3d-typography` inside it.

Start a new Claude Code session, or run `/reload-skills`, then type `/3d-typography`.

To update: `npx skills update 3d-typography --global`. To remove: `npx skills remove 3d-typography --global --agent claude-code`.

To install the whole collection, see [Cinematic Production Director](https://github.com/cbevss/claude-cinematic-production-director).

## Use

Claude loads the skill when a task mentions extruded or 3D text, or you can call `/3d-typography` with the
job.

```text
Make a brass 3D title reading NORTHLINE with this font and render a 1920x1080 still.
The bevel on our 3D headline has spikes inside the e. Fix it.
Why is there so much space between A and V in this Blender title?
Animate these letters flipping up from the baseline, centre first, over 1.5 seconds.
Is this extrusion too deep to read at the camera angle in shot 3?
Put a kerned extruded heading with a sharp caption in our Three.js page.
Prepare this variable font for extrusion at weight 700 and tell me if the licence allows it.
```

## Example output

Depth against stroke width, with the ratio `legibility_check.py` computed for each render:

![The word Readable at three extrusion depths, becoming harder to read as the side walls widen](assets/previews/depth-legibility.jpg)

```text
$ python scripts/legibility_check.py --font templates/fonts/Inter-Light-subset.ttf --depth 0.3 --yaw 32 --pitch 10
stem 0.0906  crossbar 0.08188  counter 0.4709  depth 0.3
fail  side wall / stroke (yaw 32 deg): 2.069 (limit <= 0.5) depth <= 0.0725, or turn the text less
warn  side wall / stroke (pitch 10 deg): 0.646 (limit <= 0.5) depth <= 0.2322, or turn the text less
pass  side wall / o counter width: 0.398 (limit < 0.5)
```

Kerning, the same font and words, without and with a layout file:

![Two lines of AVATAR To. LT, the lower one with tighter A V and T o pairs](assets/previews/kerning.jpg)

Per-letter flip (`build_title.py --anim flip --order centre`) and the end card
(`examples/advanced/end_card.py`):

![Letters of FLIP IN hinging up from the baseline](assets/previews/flip-entrance.gif)
![A brass wordmark unrolling while a smaller line rises beneath it](assets/previews/end-card.gif)

Why deformed type is remeshed first:

![The same bent wordmark with faceted faces above and smooth faces below](assets/previews/bend-remesh.jpg)

Three.js extruded letters with a troika caption
(`examples/intermediate/three-title/capture.mjs`, three 0.188.0, headless Chrome, SwiftShader):

![White and orange extruded WAVEFORM with a thin caption](assets/previews/three-title.png)

The two look presets besides brass:

![Type and Depth in a dark studio look and a light paper look](assets/previews/looks.jpg)

The Blender images come from `examples/make_previews.py` (Blender 5.3.1, Cycles CPU). The fonts are the
bundled Inter subsets.

## Compatibility

| Item | Status |
|---|---|
| Blender 5.3.1, Cycles CPU, Windows 11 | Tested |
| Blender 4.2 LTS to 5.2 | Documented, not tested |
| three 0.188.0, troika-three-text 0.54.0, headless Chrome | Tested |
| TrueType fonts (Inter instances, built-in Bfont) | Tested |
| CFF/OTF fonts (a CFF conversion of the bundled Bold) | Tested |
| Eevee | Conceptual |
| macOS and Linux | Documented, not tested |

Details in [references/compatibility.md](references/compatibility.md).

## Requirements

To use the guidance: Claude Code only.

To run the scripts:

- Blender 5.3 for `build_title.py`, `animate_letters.py` and the end card.
- Python 3.10 or newer; `fonttools` for layout and conversion, `skia-pathops` for `prepare_font.py`,
  `brotli` for WOFF2 input, `pillow` for previews.
- For the web example: Node.js 22 or newer and Google Chrome or Edge.

## Repository structure

```text
SKILL.md                     working manual Claude reads
references/                  fundamentals, workflows, advanced, compatibility, troubleshooting, QC, sources
scripts/
  fontmetrics.py             measure a font, kerned layout
  prepare_font.py            instance, remove overlaps, subset
  legibility_check.py        depth, bevel, angle, pixels, contrast
  build_title.py             Blender build, light, animate, render
  bpytype.py                 Blender mesh functions
  animate_letters.py         per-letter entrances
  typecore.py                pure maths
  font_to_typeface.py        Three.js typeface JSON with kerning
  frames_to_preview.py       GIF and contact sheet
  validate.py                repository checks
templates/                   looks, title brief, Three.js kerned text, OFL test fonts
examples/                    basic, intermediate (Blender and Three.js), advanced, preview generator
tests/                       pytest suite
assets/previews/             output of the code above
```

## Testing and validation

```bash
python -m pip install -r tests/requirements.txt
python scripts/validate.py
python -m pytest tests -q
```

The tests cover known answers for depth, projection, stagger and easing; kerning and proportions of the
bundled fonts; overlap removal and the legacy kerning table on a synthetic CFF font; the typeface file against its
font; command lines; look presets; real Blender builds with one and two lines, animation, alpha and report (needs `blender` on PATH, or `BLENDER`, or a full command in `BLENDER_CMD`); and the
Three.js render compared with the Python layout (needs `npm install` in its folder). CI runs the validator
and the tests on Ubuntu, where the Blender and browser tests skip.

Local run on Windows 11, 2026-12-22: 61 passed, 0 failed, 0 skipped (Python 3.13, fontTools 4.69.1,
pytest 9.2.0, Blender 5.3.1, Node 26.15.1, headless Chrome). The validator reports 0 errors and 3 warnings,
one for each bundled `.ttf` file, which it does not list as a known file type.

Not tested: Blender versions other than 5.3.1, Eevee, macOS and Linux runs of the Blender and browser
parts, right-to-left or shaped scripts, and GPU rendering.

## Troubleshooting

- Uneven pairs: pass a layout file from `fontmetrics.py` with `--layout`.
- Spikes inside letters: remove `--keep-weight`, or reduce `--bevel`.
- Script failed but Blender exited 0: add `--python-exit-code 1` before `--python`.
- Three.js reports a missing glyph: run `font_to_typeface.py` again with that character.
- More in [references/troubleshooting.md](references/troubleshooting.md).

## FAQ

**Can I use my brand font?** If its licence covers the output. Shipping outlines to the web or changing the
font usually needs more than a desktop licence.

**Why one object per letter?** Each needs its own pivot and timing, and it lets the layout apply kerning.

**Does it handle paragraphs?** No. It is for titles of a few short lines, each with its own layout file.

**Why is the capital I serifed in the previews?** The test fonts come from the Inter copy shipped with
Blender, which uses that form.

## Known limitations

- No ligatures, complex-script shaping or vertical text in the kerned layout.
- `--keep-weight` can fold outlines; offset 0 adds weight equal to twice the bevel.
- A bevel with offset 0 can overlap itself inside concave corners, which matters for 3D printing and
  booleans, not for the renders here.
- The built-in Bfont `Q` is not watertight.
- Without `--layout`, `--tracking` is an approximation.
- The entrance presets do not fade; a letter appears on its first frame.
- The legibility thresholds are house limits, not a standard.

## Related skills

- [kinetic-typography](https://github.com/cbevss/claude-kinetic-typography) owns flat animated type, captions and reading speed.
- [cinematic-logo-reveals](https://github.com/cbevss/claude-cinematic-logo-reveals) owns logo artwork and reveals.
- [photorealistic-materials](https://github.com/cbevss/claude-photorealistic-materials) owns surface authoring.
- [cinematic-lighting](https://github.com/cbevss/claude-cinematic-lighting) owns lighting rigs.
- [blender-procedural-modelling](https://github.com/cbevss/claude-blender-procedural-modelling) owns other modelling from code.

The collection hub is [Cinematic Production Director](https://github.com/cbevss/claude-cinematic-production-director).

## Contributing

Corrections with sources and tested examples are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md).

If this skill saves you time, a star helps other people find it.

## License

[MIT](LICENSE). The font files in `templates/fonts/` and `examples/intermediate/three-title/`, including
the typeface JSON, are modified versions of Inter under the SIL Open Font License 1.1
([templates/fonts/OFL.txt](templates/fonts/OFL.txt)).
