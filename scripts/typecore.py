#!/usr/bin/env python3
"""Pure maths for dimensional type: proportions, projection, tracking, timing and easing.

Standard library only and no bpy, so it runs in Blender, in CI and in plain Python.
All lengths passed to one function share one unit (font units, metres or pixels).
"""
from __future__ import annotations

import math
import random

# House thresholds. They are working limits to judge renders against, not a published standard.
SIDE_COMFORT = 0.5      # visible side wall / stem width: below this the face dominates
SIDE_LIMIT = 1.0        # above this the side wall is wider than the stroke it belongs to
FLAT_FACE_MIN = 0.6     # fraction of the thinnest stroke left flat after an inward bevel
MIN_STEM_PX = 3.0       # thinnest stroke at delivery resolution
MIN_COUNTER_PX = 3.0    # smallest counter at delivery resolution
MIN_CONTRAST = 3.0      # face against side or background, WCAG relative-luminance ratio


def blender_total_depth(extrude: float, bevel_depth: float) -> float:
    """Front face to back face of a Blender text object: extrude applies to both sides."""
    return 2.0 * (extrude + bevel_depth)


def blender_extrude_for_depth(total_depth: float, bevel_depth: float) -> float:
    """The `extrude` value that gives `total_depth` with the given bevel."""
    value = total_depth / 2.0 - bevel_depth
    if value < -1e-12:
        raise ValueError("bevel_depth is more than half the total depth; reduce the bevel or add depth")
    return max(0.0, value)


def three_total_depth(depth: float, bevel_thickness: float, bevel_enabled: bool = True) -> float:
    """Front to back extent of a Three.js TextGeometry."""
    return depth + (2.0 * bevel_thickness if bevel_enabled else 0.0)


def side_wall_ratio(total_depth: float, stem: float, angle_deg: float) -> float:
    """Projected side wall width divided by projected stem width at a view angle off the face normal.

    d*sin(a) / (s*cos(a)) = d*tan(a)/s. Use yaw for upright stems, pitch for crossbars.
    """
    if stem <= 0:
        raise ValueError("stem must be positive")
    if not -89.0 < angle_deg < 89.0:
        raise ValueError("view angle must be between -89 and 89 degrees")
    return total_depth * math.tan(math.radians(abs(angle_deg))) / stem


def max_depth_for_angle(stem: float, angle_deg: float, ratio: float = SIDE_COMFORT) -> float:
    """Largest total depth whose side wall stays within `ratio` of the stem at this view angle."""
    tangent = math.tan(math.radians(abs(angle_deg)))
    return math.inf if tangent < 1e-9 else ratio * stem / tangent


def flat_face_fraction(stem: float, offset: float) -> float:
    """Flat part of the front face across a stroke, as a fraction of the designed stroke width.

    With a Blender text curve the flat cap is the designed outline moved by `offset` only,
    so an inward offset of -b leaves stem - 2b flat.
    """
    return max(0.0, (stem + 2.0 * offset) / stem)


def outline_growth(bevel: float, offset: float) -> float:
    """How far the silhouette moves outward on each edge: stroke gains twice this, counters lose it."""
    return bevel + offset


def pixels(length: float, frame_height_px: int, view_height: float) -> float:
    """Length in pixels for a camera whose frame covers `view_height` at the text plane."""
    if view_height <= 0:
        raise ValueError("view_height must be positive")
    return length * frame_height_px / view_height


def view_height(focal_mm: float, distance: float, sensor_mm: float = 36.0, aspect: float = 16 / 9) -> float:
    """Frame height at `distance` for a horizontal sensor fit (Blender AUTO on a landscape frame)."""
    return distance * sensor_mm / focal_mm / aspect


def blender_tracking_to_spacing(tracking_milli_em: float, em_over_size: float) -> float:
    """`space_character` that adds the given tracking (thousandths of an em) to every advance.

    For values of 1 or more Blender adds (space_character - 1) / 2 * size after each character,
    so the result depends on the font's em-to-size ratio. Negative tracking is not representable
    as a constant (values below 1 scale with glyph width); place glyphs individually instead.
    """
    if tracking_milli_em < 0:
        raise ValueError("negative tracking is not a constant offset in space_character; lay glyphs out yourself")
    return 1.0 + 2.0 * tracking_milli_em / 1000.0 * em_over_size


def stagger_order(count: int, mode: str = "ltr", seed: int = 1) -> list[int]:
    """Start rank of each letter (0 starts first). Deterministic for a given seed."""
    if mode == "ltr":
        return list(range(count))
    if mode == "rtl":
        return list(range(count - 1, -1, -1))
    if mode == "centre":
        centre = (count - 1) / 2
        distances = sorted({abs(i - centre) for i in range(count)})
        return [distances.index(abs(i - centre)) for i in range(count)]
    if mode == "random":
        ranks = list(range(count))
        random.Random(seed).shuffle(ranks)
        return ranks
    raise ValueError(f"unknown order {mode!r}: use ltr, rtl, centre or random")


def stagger_frames(count: int, duration: int, total: int, mode: str = "ltr", seed: int = 1) -> list[int]:
    """Start frame offset of each letter so that the last letter lands exactly at `total` frames."""
    if duration < 1 or total < duration:
        raise ValueError("need duration >= 1 and total >= duration")
    ranks = stagger_order(count, mode, seed)
    top = max(ranks, default=0)
    step = 0.0 if top == 0 else (total - duration) / top
    return [round(rank * step) for rank in ranks]


def ease_out_cubic(t: float) -> float:
    t = min(1.0, max(0.0, t))
    return 1.0 - (1.0 - t) ** 3


def ease_out_back(t: float, overshoot: float = 1.70158) -> float:
    """Ends at 1 after passing it; the default overshoot peaks at about 1.10."""
    t = min(1.0, max(0.0, t))
    return 1.0 + (overshoot + 1.0) * (t - 1.0) ** 3 + overshoot * (t - 1.0) ** 2


def reading_hold_seconds(text: str, words_per_second: float = 3.0, minimum: float = 1.2) -> float:
    """Still time after the last letter lands. 3 words/s is a house planning rate for short titles."""
    return max(minimum, len(text.split()) / words_per_second)


def relative_luminance(rgb: tuple[float, float, float]) -> float:
    """WCAG 2.x relative luminance of an sRGB colour with components from 0 to 1."""
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast_ratio(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    high, low = sorted((relative_luminance(a), relative_luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)
