import math

import pytest

import typecore as t


def test_blender_depth_counts_extrude_and_bevel_on_both_faces():
    assert t.blender_total_depth(0.1, 0.02) == pytest.approx(0.24)
    assert t.blender_extrude_for_depth(0.24, 0.02) == pytest.approx(0.1)
    assert t.blender_extrude_for_depth(0.2, 0.1) == 0.0
    with pytest.raises(ValueError):
        t.blender_extrude_for_depth(0.02, 0.02)


def test_three_depth_adds_bevel_thickness_twice():
    assert t.three_total_depth(0.2, 0.01) == pytest.approx(0.22)
    assert t.three_total_depth(0.2, 0.01, bevel_enabled=False) == 0.2


def test_side_wall_ratio_is_depth_tan_over_stem():
    assert t.side_wall_ratio(0.2, 0.2, 45) == pytest.approx(1.0)
    assert t.side_wall_ratio(0.2, 0.1, -45) == pytest.approx(2.0)
    assert t.side_wall_ratio(0.2, 0.1, 0) == 0
    depth = t.max_depth_for_angle(0.2, 30)
    assert t.side_wall_ratio(depth, 0.2, 30) == pytest.approx(t.SIDE_COMFORT)
    assert t.max_depth_for_angle(0.2, 0) == math.inf
    for bad in (lambda: t.side_wall_ratio(1, 0, 10), lambda: t.side_wall_ratio(1, 1, 90)):
        with pytest.raises(ValueError):
            bad()


def test_bevel_and_offset_arithmetic():
    assert t.flat_face_fraction(0.2, -0.01) == pytest.approx(0.9)
    assert t.flat_face_fraction(0.02, -0.02) == 0.0
    assert t.outline_growth(0.01, -0.01) == 0
    assert t.outline_growth(0.01, 0) == 0.01


def test_pixels_and_view_height():
    assert t.view_height(36.0, 10.0, aspect=2.0) == pytest.approx(5.0)
    assert t.pixels(1.0, 1080, 5.0) == pytest.approx(216.0)
    with pytest.raises(ValueError):
        t.pixels(1, 1080, 0)


def test_tracking_to_space_character():
    # Blender adds (spacing - 1) / 2 * size per character.
    spacing = t.blender_tracking_to_spacing(100, 0.8)
    assert (spacing - 1) / 2 == pytest.approx(0.08)
    with pytest.raises(ValueError):
        t.blender_tracking_to_spacing(-10, 0.8)


@pytest.mark.parametrize("mode,expected", [("ltr", [0, 1, 2, 3, 4]), ("rtl", [4, 3, 2, 1, 0]),
                                           ("centre", [2, 1, 0, 1, 2])])
def test_stagger_orders(mode, expected):
    assert t.stagger_order(5, mode) == expected


def test_random_order_is_seeded():
    assert t.stagger_order(9, "random", 3) == t.stagger_order(9, "random", 3)
    assert sorted(t.stagger_order(9, "random", 3)) == list(range(9))
    with pytest.raises(ValueError):
        t.stagger_order(3, "spiral")


def test_stagger_last_letter_lands_on_total():
    starts = t.stagger_frames(8, duration=18, total=36)
    assert starts[0] == 0 and max(starts) + 18 == 36
    assert t.stagger_frames(1, 10, 30) == [0]
    with pytest.raises(ValueError):
        t.stagger_frames(3, 20, 10)


def test_easing_ends_at_rest_and_back_overshoots_ten_percent():
    for ease in (t.ease_out_cubic, t.ease_out_back):
        assert ease(0) == pytest.approx(0) and ease(1) == pytest.approx(1)
    assert max(t.ease_out_back(i / 1000) for i in range(1001)) == pytest.approx(1.10, abs=0.001)


def test_reading_hold():
    assert t.reading_hold_seconds("Go") == 1.2
    assert t.reading_hold_seconds("one two three four five six") == 2.0


def test_contrast_ratio_known_values():
    assert t.contrast_ratio((0, 0, 0), (1, 1, 1)) == pytest.approx(21.0)
    assert t.contrast_ratio((0.5, 0.5, 0.5), (0.5, 0.5, 0.5)) == 1.0
