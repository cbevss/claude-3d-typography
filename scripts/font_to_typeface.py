#!/usr/bin/env python3
"""Convert a TTF/OTF to the typeface JSON that Three.js FontLoader reads, plus its kerning pairs.

    python font_to_typeface.py --font Font.ttf --chars "DIMENSIONAL TYPE" --out font.typeface.json

The resolution is the font's units per em, so TextGeometry `size` is the em size in scene units.
Kerning pairs are stored under "kerning" (font units); FontLoader ignores the key, so apply them
with templates/three/kerned-text.js. Check the font's licence before shipping the output: the file
is a copy of the glyph outlines.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fontmetrics  # noqa: E402


def outline_string(font, name: str) -> tuple[str, float, float]:
    """Glyph outline as Three.js path commands, plus its horizontal extent."""
    from fontTools.pens.basePen import BasePen
    from fontTools.pens.boundsPen import BoundsPen

    class Typeface(BasePen):
        def __init__(self, glyphset):
            super().__init__(glyphset)
            self.parts: list[str] = []

        def add(self, command, *points):
            self.parts.append(command)
            for x, y in points:
                self.parts += [str(round(x)), str(round(y))]

        def _moveTo(self, p):
            self.add("m", p)

        def _lineTo(self, p):
            self.add("l", p)

        def _qCurveToOne(self, control, end):
            self.add("q", end, control)  # end point first

        def _curveToOne(self, c1, c2, end):
            self.add("b", end, c1, c2)

    glyphs = font.getGlyphSet()
    pen = Typeface(glyphs)
    glyphs[name].draw(pen)
    ink = BoundsPen(glyphs)  # true extremes: control points can lie outside the curve
    glyphs[name].draw(ink)
    low, high = (ink.bounds[0], ink.bounds[2]) if ink.bounds else (0, 0)
    return " ".join(pen.parts), low, high


def convert(font, characters: str) -> dict:
    cmap = font.getBestCmap()
    wanted = sorted(set(characters) | ({"?"} if ord("?") in cmap else set()))
    missing = [ch for ch in wanted if ord(ch) not in cmap]
    if missing:
        sys.exit(f"font_to_typeface: font has no glyph for {missing}")
    head = font["head"]
    glyphs = {}
    for ch in wanted:
        name = cmap[ord(ch)]
        outline, low, high = outline_string(font, name)
        glyphs[ch] = {"ha": font["hmtx"][name][0], "x_min": round(low), "x_max": round(high), "o": outline}
    lookups = fontmetrics.pair_lookups(font)
    kerning = {}
    for a in wanted:
        for b in wanted:
            value = fontmetrics.pair_kern(font, cmap[ord(a)], cmap[ord(b)], lookups)
            if value:
                kerning[a + b] = value
    names = font["name"]
    post = font["post"]
    return {
        "glyphs": glyphs,
        "familyName": names.getDebugName(1),
        "ascender": font["hhea"].ascent,
        "descender": font["hhea"].descent,
        "underlinePosition": post.underlinePosition,
        "underlineThickness": post.underlineThickness,
        "boundingBox": {"xMin": head.xMin, "xMax": head.xMax, "yMin": head.yMin, "yMax": head.yMax},
        "resolution": head.unitsPerEm,
        "capHeight": getattr(font["OS/2"], "sCapHeight", None) or fontmetrics.cap_height(font),
        "original_font_information": {"copyright": names.getDebugName(0), "licence": names.getDebugName(13),
                                      "licence_url": names.getDebugName(14)},
        "kerning": kerning,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Convert a font to Three.js typeface JSON with kerning pairs.")
    parser.add_argument("--font", required=True)
    parser.add_argument("--chars", help="only these characters (default: printable ASCII the font has)")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    font = fontmetrics.open_font(args.font)
    cmap = font.getBestCmap()
    characters = args.chars or "".join(chr(c) for c in range(32, 127) if c in cmap)
    overlaps = fontmetrics.overlapping_glyphs(font, characters)
    if overlaps:
        print(f"warning: overlapping contours in {''.join(overlaps)}; remove overlaps before extruding",
              file=sys.stderr)
    data = convert(font, characters)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False, sort_keys=True) + "\n",
                   encoding="utf-8")
    print(f"wrote {args.out}: {len(data['glyphs'])} glyphs, {len(data['kerning'])} kerning pairs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
