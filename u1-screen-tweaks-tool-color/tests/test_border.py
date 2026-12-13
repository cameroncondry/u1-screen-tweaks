# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Exercise the actual palette, geometry, badge, repaint and cleanup together."""

import pytest
from border import BorderPainter, check_spans
from filament import Filament
from framebuffer import ROW_STRIDE
from settings import STYLES

GREEN = bytes.fromhex("009639")


@pytest.mark.parametrize("style", STYLES)
@pytest.mark.parametrize("size", [2, 4, 6])
def test_strand_stays_in_bounds_and_leaves_ip_clear(
    style: str, size: int, screen: bytearray
) -> None:
    original = bytes(screen)
    strand = Filament(style, size, GREEN, "T0")
    check_spans(strand.spans, len(screen))
    assert strand.spans[0][0] >= 12 * 4
    assert strand.spans[0][1] <= 468 * 4
    painter = BorderPainter(screen)
    static = strand.frame(None)
    assert GREEN[::-1] in b"".join(static)
    assert static != strand.frame(0.0) != strand.frame(0.25)
    for phase in [None, 0.1, 0.2]:
        painter.draw(style, strand.spans, strand.frame(phase))
        assert original[3::4] == screen[3::4]
        for row in range(299, 320):
            corner = slice(row * ROW_STRIDE, row * ROW_STRIDE + 122 * 4)
            assert original[corner] == screen[corner]
    painter.restore()
    assert screen == original


def test_black_and_white_keep_a_visible_outline() -> None:
    for rgb in [bytes(3), bytes([255] * 3)]:
        pixels = Filament("smooth", 4, rgb, None).frame(None)
        assert pixels[0][100:103] != rgb
        assert pixels[1][100:103] == rgb


def test_native_redraw_under_badge_and_edge_survives_tool_change(screen: bytearray) -> None:
    expected = screen.copy()
    painter = BorderPainter(screen)
    strand = Filament("smooth", 4, GREEN, "T1")
    painter.draw("first", strand.spans, strand.frame(None))
    for start, end in (strand.spans[0], strand.spans[-1]):
        screen[start:end] = expected[start:end] = bytes([17]) * (end - start)
    painter.draw("first", strand.spans, strand.frame(None))
    edge = strand.spans[0][0]
    assert screen[edge : edge + 4] != expected[edge : edge + 4]
    next_tool = Filament("spool", 4, bytes(3), None)
    painter.draw("second", next_tool.spans, next_tool.frame(0.2))
    painter.restore()
    assert screen == expected


def test_white_spool_keeps_a_bright_core() -> None:
    spool = Filament("spool", 4, bytes([255] * 3), None)
    spool.frame(0)
    assert min(min(color) for color in spool.palette[:192]) >= 215


def test_both_sides_leave_two_pixels_between_strand_and_native_cards() -> None:
    spans = Filament("smooth", 4, GREEN, None).spans
    assert [
        (start // 4 % 480, (end - 1) // 4 % 480) for start, end in spans if start // 1920 == 160
    ] == [(0, 5), (472, 477)]
    assert min(start // 4 % 480 for start, end in spans if start // 1920 >= 299) == 122


def test_loop_meets_at_corners_and_side_centers() -> None:
    from ring import texture

    for positions, expected in [((0, 480, 800, 1280), 0), ((240, 640, 1040, 1440), 48)]:
        for position in positions:
            assert texture("loop", position, 1, 4) == expected
            assert texture("loop", position, 4, 4) == expected + 96


def test_style_badges_are_distinct_and_only_appear_in_tests() -> None:
    names = set()
    for style in STYLES:
        test = Filament(style, 4, GREEN, "T0")
        printing = Filament(style, 4, GREEN, None)
        assert not printing.badge
        rows = test.spans[len(printing.spans) :]
        assert all(
            11 <= start // ROW_STRIDE < 52
            and start % ROW_STRIDE >= 64 * 4
            and end % ROW_STRIDE <= 150 * 4
            for start, end in rows
        )
        names.add(b"".join(test.badge[-14:]))
    assert len(names) == 4
