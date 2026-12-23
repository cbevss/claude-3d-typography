#!/usr/bin/env python3
"""Measure a TrueType/OpenType font for 3D work and lay out a line with the font's own kerning.

    python fontmetrics.py info   --font Font.ttf
    python fontmetrics.py layout --font Font.ttf --text "AVATAR" --tracking 0 --out layout.json

Blender text objects and Three.js TextGeometry ignore font kerning tables, so `layout` reads the
GPOS `kern` feature (or the legacy kern table) and writes a pen position for every character.
Ligatures and complex-script shaping are not applied. Requires fontTools (pip install fonttools).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path


def need_fonttools():
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        sys.exit("fontmetrics: fontTools is required: python -m pip install fonttools")
    return TTFont


def open_font(path: str | Path):
    TTFont = need_fonttools()
    if not Path(path).is_file():
        sys.exit(f"fontmetrics: font file not found: {path}")
    return TTFont(str(path))


def glyph_contours(font, name: str, steps: int = 12) -> list[list[tuple[float, float]]]:
    """Outline of a glyph as closed polylines in font units, curves flattened."""
    from fontTools.pens.basePen import BasePen

    class Flatten(BasePen):
        def __init__(self, glyphset):
            super().__init__(glyphset)
            self.contours: list[list[tuple[float, float]]] = []

        def _moveTo(self, p):
            self.contours.append([p])

        def _lineTo(self, p):
            self.contours[-1].append(p)

        def _qCurveToOne(self, c, p):
            a = self.contours[-1][-1]
            for i in range(1, steps + 1):
                t = i / steps
                u = 1 - t
                self.contours[-1].append(tuple(u * u * a[k] + 2 * u * t * c[k] + t * t * p[k] for k in (0, 1)))

        def _curveToOne(self, c1, c2, p):
            a = self.contours[-1][-1]
            for i in range(1, steps + 1):
                t = i / steps
                u = 1 - t
                self.contours[-1].append(tuple(
                    u ** 3 * a[k] + 3 * u * u * t * c1[k] + 3 * u * t * t * c2[k] + t ** 3 * p[k] for k in (0, 1)))

    glyphs = font.getGlyphSet()
    pen = Flatten(glyphs)
    glyphs[name].draw(pen)
    return pen.contours


def crossings(contours, axis: int, value: float) -> list[float]:
    """Sorted coordinates where the line `coordinate[axis] == value` crosses the outline."""
    found = []
    other = 1 - axis
    for contour in contours:
        for a, b in zip(contour, contour[1:] + contour[:1]):
            if (a[axis] <= value < b[axis]) or (b[axis] <= value < a[axis]):
                t = (value - a[axis]) / (b[axis] - a[axis])
                found.append(a[other] + t * (b[other] - a[other]))
    return sorted(found)


def _segments_cross(p1, p2, p3, p4) -> bool:
    def side(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return side(p3, p4, p1) * side(p3, p4, p2) < 0 and side(p1, p2, p3) * side(p1, p2, p4) < 0


def has_overlap(contours) -> bool:
    """True if contours cross each other or a contour crosses itself; both break a clean extrusion."""
    for i, first in enumerate(contours):
        edges = [(a, b) for a, b in zip(first, first[1:] + first[:1]) if a != b]
        for j, (a, b) in enumerate(edges):
            for c, d in edges[j + 2:]:
                if _segments_cross(a, b, c, d):
                    return True
        for second in contours[i + 1:]:
            for a, b in zip(first, first[1:] + first[:1]):
                for c, d in zip(second, second[1:] + second[:1]):
                    if _segments_cross(a, b, c, d):
                        return True
    return False


def proportions(font) -> dict:
    """Cap height, stem, crossbar and counter widths in font units, measured from H and o."""
    cmap = font.getBestCmap()
    for required in "Ho":
        if ord(required) not in cmap:
            sys.exit(f"fontmetrics: font has no glyph for {required!r}; measure it by hand")
    h = glyph_contours(font, cmap[ord("H")])
    xs = [p[0] for c in h for p in c]
    ys = [p[1] for c in h for p in c]
    cap = max(ys)
    low = crossings(h, 1, cap * 0.2)          # horizontal cut below the crossbar: two stems
    stem = low[1] - low[0]
    bar = crossings(h, 0, (min(xs) + max(xs)) / 2)   # vertical cut through the crossbar
    crossbar = bar[1] - bar[0]
    o = glyph_contours(font, cmap[ord("o")])
    top = max(p[1] for c in o for p in c)
    cut = crossings(o, 1, top / 2)
    counter = cut[2] - cut[1] if len(cut) == 4 else 0.0
    return {
        "units_per_em": font["head"].unitsPerEm,
        "cap_height": cap,
        "stem": round(stem, 1),
        "crossbar": round(crossbar, 1),
        "o_counter": round(counter, 1),
        "stem_over_cap": round(stem / cap, 4),
        "bbox_height": font["head"].yMax - font["head"].yMin,
        "hhea_height": font["hhea"].ascent - font["hhea"].descent,
    }


def cap_height(font) -> float | None:
    """Top of the H outline, or OS/2 sCapHeight when the font has no H."""
    cmap = font.getBestCmap()
    if ord("H") in cmap:
        return max(p[1] for c in glyph_contours(font, cmap[ord("H")]) for p in c)
    return getattr(font["OS/2"], "sCapHeight", None) or None


def ink_width(font, result: dict) -> float:
    """Left edge of the first outline to right edge of the last, in font units."""
    cmap = font.getBestCmap()
    edges = [g["x"] + p[0] for g in result["letters"] for c in glyph_contours(font, cmap[ord(g["char"])]) for p in c]
    return max(edges) - min(edges) if edges else 0.0


def overlapping_glyphs(font, characters: str) -> list[str]:
    cmap = font.getBestCmap()
    return [ch for ch in characters if ord(ch) in cmap and has_overlap(glyph_contours(font, cmap[ord(ch)], 8))]


def pair_lookups(font):
    """PairPos subtables of each lookup used by the GPOS 'kern' feature, extensions unwrapped."""
    if "GPOS" not in font:
        return []
    table = font["GPOS"].table
    if not table.FeatureList or not table.LookupList:
        return []
    indices = sorted({i for record in table.FeatureList.FeatureRecord if record.FeatureTag == "kern"
                      for i in record.Feature.LookupListIndex})
    lookups = []
    for index in indices:
        lookup = table.LookupList.Lookup[index]
        subtables = []
        for sub in lookup.SubTable:
            kind = lookup.LookupType
            if kind == 9:
                kind, sub = sub.ExtensionLookupType, sub.ExtSubTable
            if kind == 2:
                subtables.append(sub)
        lookups.append(subtables)
    return lookups


def pair_kern(font, left: str, right: str, lookups=None) -> int:
    """Horizontal adjustment in font units between two glyph names."""
    lookups = pair_lookups(font) if lookups is None else lookups
    total = 0
    for subtables in lookups:
        for sub in subtables:
            coverage = sub.Coverage.glyphs
            if left not in coverage:
                continue
            if sub.Format == 1:
                records = sub.PairSet[coverage.index(left)].PairValueRecord
                match = next((r for r in records if r.SecondGlyph == right), None)
                if match is None:
                    continue
                value = match.Value1
            else:
                first = sub.ClassDef1.classDefs.get(left, 0)
                second = sub.ClassDef2.classDefs.get(right, 0)
                value = sub.Class1Record[first].Class2Record[second].Value1
            total += getattr(value, "XAdvance", 0) if value is not None else 0
            break  # the first subtable that applies ends this lookup
    if not lookups and "kern" in font:
        for table in font["kern"].kernTables:
            total += getattr(table, "kernTable", {}).get((left, right), 0)
    return total


def layout(font, text: str, tracking: float = 0.0, kerning: bool = True) -> dict:
    """Pen positions in font units for one line. Tracking is in thousandths of an em."""
    if "\n" in text:
        sys.exit("fontmetrics: lay out one line at a time")
    cmap = font.getBestCmap()
    missing = sorted({ch for ch in text if ord(ch) not in cmap})
    if missing:
        sys.exit(f"fontmetrics: font has no glyph for {missing}")
    metrics = font["hmtx"]
    lookups = pair_lookups(font) if kerning else None
    track = tracking / 1000.0 * font["head"].unitsPerEm
    pen = 0.0
    letters = []
    names = [cmap[ord(ch)] for ch in text]
    word = 0
    for i, (ch, name) in enumerate(zip(text, names)):
        kern = pair_kern(font, names[i - 1], name, lookups) if (kerning and i) else 0
        if i:
            pen += kern + track
        advance = metrics[name][0]
        if ch.isspace():
            word += 1
        else:
            letters.append({"char": ch, "index": len(letters), "word": word, "x": round(pen, 2),
                            "advance": advance, "kern": kern})
        pen += advance
    reference = None
    if ord("H") in cmap:
        reference = {"char": "H", "y_max": max(p[1] for c in glyph_contours(font, cmap[ord("H")]) for p in c)}
    return {"text": text, "units_per_em": font["head"].unitsPerEm, "tracking": tracking,
            "kerning": kerning, "width": round(pen, 2), "reference": reference, "letters": letters}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Measure a font and lay out kerned glyph positions.")
    sub = parser.add_subparsers(dest="command", required=True)
    info = sub.add_parser("info", help="proportions, licence strings and overlap report as JSON")
    info.add_argument("--font", required=True)
    info.add_argument("--chars", default="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789&@")
    lay = sub.add_parser("layout", help="pen positions for a line, for build_title.py")
    lay.add_argument("--font", required=True)
    lay.add_argument("--text", required=True)
    lay.add_argument("--tracking", type=float, default=0.0, help="thousandths of an em")
    lay.add_argument("--no-kerning", action="store_true")
    lay.add_argument("--out", help="output JSON file (default: standard output)")
    args = parser.parse_args(argv)
    font = open_font(args.font)
    if args.command == "info":
        names = font["name"]
        result = {
            "family": names.getDebugName(1), "style": names.getDebugName(2),
            "copyright": names.getDebugName(0), "licence": names.getDebugName(13),
            "licence_url": names.getDebugName(14), "fs_type": font["OS/2"].fsType,
            "variable": "fvar" in font, **proportions(font),
            "overlapping_glyphs": overlapping_glyphs(font, args.chars),
        }
    else:
        result = layout(font, args.text, args.tracking, not args.no_kerning)
        result["font_sha256"] = hashlib.sha256(Path(args.font).read_bytes()).hexdigest()
        cap = cap_height(font)
        result["width_in_caps"] = round(ink_width(font, result) / cap, 3) if cap else None
    output = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if getattr(args, "out", None):
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(output, encoding="utf-8")
        print(f"wrote {args.out}: {result['width_in_caps']} cap heights wide")
    else:
        sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
