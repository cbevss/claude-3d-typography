# Intermediate: per-letter title, in Blender and on the web

## Blender entrance

```bash
python scripts/fontmetrics.py layout --font templates/fonts/Inter-Bold-subset.ttf --text "FLIP IN" --tracking 40 --out out/flip.json
blender -b -t 4 --python-exit-code 1 --python scripts/build_title.py -- --text "FLIP IN" --font templates/fonts/Inter-Bold-subset.ttf --layout out/flip.json --anim flip --order centre --duration 18 --total 34 --render-frames out/flip --every 2 --width 640 --height 360 --samples 24
python scripts/frames_to_preview.py --frames out/flip --gif out/flip.gif --width 480
```

Expected: letters hinge up from the baseline, centre first, and all are at rest on frame 35.

Status: Tested with Blender 5.3.1 on Windows 11.

## Three.js

[`three-title/`](three-title/README.md): extruded, kerned letters with a distance-field caption, captured
headlessly.
