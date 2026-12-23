import json

import pytest

pytest.importorskip("fontTools")

import font_to_typeface  # noqa: E402
import fontmetrics  # noqa: E402
import prepare_font  # noqa: E402
from conftest import BOLD, FONTS, LIGHT, ROOT  # noqa: E402


@pytest.fixture(scope="module")
def bold():
    return fontmetrics.open_font(BOLD)


def test_measured_proportions(bold):
    p = fontmetrics.proportions(bold)
    assert (p["units_per_em"], p["cap_height"], p["bbox_height"]) == (2048, 1490, 2529)
    assert p["stem"] == 308 and p["crossbar"] == 264
    light = fontmetrics.proportions(fontmetrics.open_font(LIGHT))
    assert light["stem"] == 135 and light["o_counter"] > p["o_counter"]


def test_bundled_fonts_have_no_overlapping_contours_and_allow_embedding():
    chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789&@?!"
    for path in (BOLD, LIGHT):
        font = fontmetrics.open_font(path)
        assert fontmetrics.overlapping_glyphs(font, chars) == []
        assert font["OS/2"].fsType == 0
    assert "SIL Open Font License" in (FONTS / "OFL.txt").read_text(encoding="utf-8")


def test_overlap_detector_sees_crossing_squares():
    square = [(0, 0), (10, 0), (10, 10), (0, 10)]
    shifted = [(x + 5, y + 5) for x, y in square]
    inner = [(2, 2), (8, 2), (8, 8), (2, 8)]
    assert fontmetrics.has_overlap([square, shifted])
    assert not fontmetrics.has_overlap([square, inner])


def test_overlap_detector_sees_a_contour_crossing_itself():
    bow_tie = [(0, 0), (10, 10), (10, 0), (0, 10)]
    assert fontmetrics.has_overlap([bow_tie])
    assert not fontmetrics.has_overlap([[(0, 0), (10, 0), (10, 10), (0, 10), (0, 0)]])


def cff_font(path, kern=None):
    """A minimal CFF (.otf) font: H, A and V, where A is two overlapping boxes."""
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.t2CharStringPen import T2CharStringPen
    from fontTools.ttLib import newTable
    from fontTools.ttLib.tables._k_e_r_n import KernTable_format_0

    boxes = {
        ".notdef": [], "space": [], "V": [(0, 0, 300, 700)], "A": [(0, 0, 300, 700), (200, 200, 500, 400)],
        "H": [(0, 0, 100, 700), (400, 0, 500, 700), (100, 300, 400, 400)],
    }
    charstrings = {}
    for name, rectangles in boxes.items():
        pen = T2CharStringPen(600, None)
        for x0, y0, x1, y1 in rectangles:
            pen.moveTo((x0, y0))
            for point in ((x1, y0), (x1, y1), (x0, y1)):
                pen.lineTo(point)
            pen.closePath()
        charstrings[name] = pen.getCharString()
    builder = FontBuilder(1000, isTTF=False)
    builder.setupGlyphOrder(list(boxes))
    builder.setupCharacterMap({32: "space", 65: "A", 72: "H", 86: "V"})
    builder.setupCFF("Test-Regular", {}, charstrings, {})
    builder.setupHorizontalMetrics({name: (600, 0) for name in boxes})
    builder.setupHorizontalHeader(ascent=800, descent=-200)
    builder.setupNameTable({"familyName": "Test", "styleName": "Regular"})
    builder.setupOS2()
    builder.setupPost()
    if kern:
        table = newTable("kern")
        table.version = 0
        pairs = KernTable_format_0()
        pairs.coverage, pairs.kernTable = 1, kern
        table.kernTables = [pairs]
        builder.font["kern"] = table
    builder.save(str(path))


def test_prepare_font_removes_overlaps_from_cff(tmp_path):
    pytest.importorskip("pathops")
    source, out = tmp_path / "source.otf", tmp_path / "clean.otf"
    cff_font(source)
    assert fontmetrics.overlapping_glyphs(fontmetrics.open_font(source), "A") == ["A"]
    prepare_font.prepare(str(source), str(out), {}, [32, 65, 72])
    font = fontmetrics.open_font(out)
    assert "CFF " in font and fontmetrics.overlapping_glyphs(font, "AH") == []
    assert len(fontmetrics.glyph_contours(font, font.getBestCmap()[65])) == 1


def test_legacy_kern_table_is_used_without_gpos(tmp_path):
    path = tmp_path / "kern.otf"
    cff_font(path, {("A", "V"): -80})
    font = fontmetrics.open_font(path)
    assert [g["kern"] for g in fontmetrics.layout(font, "AVA")["letters"]] == [0, -80, 0]
    data = font_to_typeface.convert(font, "AVH")
    assert data["kerning"] == {"AV": -80} and data["capHeight"] == 700


def test_layout_applies_gpos_kerning(bold):
    kerned = fontmetrics.layout(bold, "AVA To")
    plain = fontmetrics.layout(bold, "AVA To", kerning=False)
    assert [g["kern"] for g in kerned["letters"]] == [0, -222, -222, 0, -251]
    assert [g["x"] for g in plain["letters"]][:3] == [0, 1461, 1461 + 1445]
    assert kerned["width"] == plain["width"] - 222 - 222 - 251
    assert [g["word"] for g in kerned["letters"]] == [0, 0, 0, 1, 1]


def test_tracking_is_thousandths_of_an_em(bold):
    base = fontmetrics.layout(bold, "HH")
    wide = fontmetrics.layout(bold, "HH", tracking=100)
    assert wide["letters"][1]["x"] - base["letters"][1]["x"] == pytest.approx(204.8)


def test_layout_rejects_missing_glyphs_and_newlines(bold):
    for text in ("\u4e2d", "a\nb"):
        with pytest.raises(SystemExit):
            fontmetrics.layout(bold, text)


def test_typeface_round_trip(bold):
    data = font_to_typeface.convert(bold, "AVo ")
    assert data["resolution"] == 2048 and data["capHeight"] == 1490
    assert data["kerning"]["AV"] == -222
    assert data["glyphs"][" "]["o"] == ""
    commands = data["glyphs"]["o"]["o"].split()
    assert commands.count("m") == 2 and "q" in commands
    assert "Open Font License" in data["original_font_information"]["licence"]


def test_committed_typeface_matches_the_font(bold):
    path = ROOT / "examples" / "intermediate" / "three-title" / "inter-bold.typeface.json"
    committed = json.loads(path.read_text(encoding="utf-8"))
    fresh = font_to_typeface.convert(bold, "".join(committed["glyphs"]))
    assert fresh["glyphs"] == committed["glyphs"] and fresh["kerning"] == committed["kerning"]


def test_prepare_font_subsets_and_keeps_kerning(tmp_path):
    pytest.importorskip("pathops")
    out = tmp_path / "av.ttf"
    prepare_font.prepare(str(BOLD), str(out), {}, prepare_font.parse_ranges("20,41,56,48,6F"))
    font = fontmetrics.open_font(out)
    assert set(font.getBestCmap()) == {0x20, 0x41, 0x56, 0x48, 0x6F}
    assert fontmetrics.layout(font, "AV")["letters"][1]["kern"] == -222


def test_range_and_axis_parsing():
    assert prepare_font.parse_ranges("41-43,20") == [65, 66, 67, 32]
    assert prepare_font.parse_axes(["wght=700"]) == {"wght": 700.0}
    for bad in (lambda: prepare_font.parse_ranges("43-41"), lambda: prepare_font.parse_axes(["wght"])):
        with pytest.raises(ValueError):
            bad()
