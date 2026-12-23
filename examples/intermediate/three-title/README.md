# Three.js title: TextGeometry letters and an SDF caption

`main.js` builds `WAVEFORM` with `templates/three/kerned-text.js` (one mesh per letter, font kerning, 30
tracking, creased normals, caps and sides as separate materials) and sets a troika caption under it.
`inter-bold.typeface.json` was made with `scripts/font_to_typeface.py`; it and `inter-light.ttf` are Inter
under the SIL Open Font License (`templates/fonts/OFL.txt`).

```bash
cd examples/intermediate/three-title
npm install
node capture.mjs
```

Needs Node 22 or newer and Google Chrome (`BROWSER_CHANNEL=msedge` for Edge). No window opens.

Expected: `out/title.png` at 960 x 540 and one JSON line with 8 letters, geometry groups `[0, 1]`, depth
0.22 and no external requests or console errors.

Status: Tested with three 0.188.0, troika-three-text 0.54.0, esbuild 0.28.2, playwright-core 1.66.1,
Node 26.15.1 and headless Chrome on Windows 11. npm 12 reports that it skipped esbuild's install script;
the bundle still built.

To rebuild the typeface file:

```bash
python ../../../scripts/font_to_typeface.py --font ../../../templates/fonts/Inter-Bold-subset.ttf --chars "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .,:!?&'-" --out inter-bold.typeface.json
```
