# Advanced: animated end card with a bend

A brass wordmark unrolls from a curve while the line under it rises letter by letter from the centre.
It combines two fonts and two kerned layouts, a joined and voxel-remeshed wordmark for deformation,
per-letter keys for the sub-line, a reflection environment for the metal and a computed hold.

```bash
python scripts/fontmetrics.py layout --font templates/fonts/Inter-Bold-subset.ttf --text NORTHLINE --tracking 60 --out out/name.json
python scripts/fontmetrics.py layout --font templates/fonts/Inter-Light-subset.ttf --text "made to be read" --tracking 40 --out out/line.json
blender -b -t 4 --python-exit-code 1 --python examples/advanced/end_card.py -- --layouts out/name.json out/line.json --render out/end_card.png
blender -b -t 4 --python-exit-code 1 --python examples/advanced/end_card.py -- --layouts out/name.json out/line.json --render-frames out/card --every 2 --width 640 --height 360 --samples 32
python scripts/frames_to_preview.py --frames out/card --gif out/end_card.gif --width 480
```

Add `--compare --frame 9 --render out/raw.png` to see the bend without the remesh.

Expected: the wordmark lands on frame 30, the sub-line by frame 43, and the scene ends after the hold.
`NORTHLINE` is a fictional name.

Status: Tested with Blender 5.3.1 (Cycles CPU) on Windows 11.
