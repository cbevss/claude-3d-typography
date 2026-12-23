# Basic: check, lay out and render one kerned title

Demonstrates the smallest complete pass: proportions checked first, the font's kerning applied, one object
per letter, a report that proves every letter is watertight.

Run from the repository root with Blender on PATH:

```bash
python scripts/legibility_check.py --font templates/fonts/Inter-Bold-subset.ttf --depth 0.18 --bevel 0.008 --yaw 18 --pitch 6 --view-height 5
python scripts/fontmetrics.py layout --font templates/fonts/Inter-Bold-subset.ttf --text "AVATAR" --tracking 30 --out out/avatar.json
blender -b -t 4 --python-exit-code 1 --python scripts/build_title.py -- --text "AVATAR" --font templates/fonts/Inter-Bold-subset.ttf --layout out/avatar.json --depth 0.18 --report out/avatar-report.json --render out/avatar.png --strict
```

Expected: every check prints `pass`; the build prints
`build_title: 6 letters, width ..., non-watertight: none`; `out/avatar.png` is a 960 x 540 still.

Status: Tested with Blender 5.3.1, Python 3.13, fontTools 4.69.1 on Windows 11.
