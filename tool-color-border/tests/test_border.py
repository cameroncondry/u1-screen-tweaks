# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Where the border lands, what color it is, and that the screen comes back exactly."""

from border import BorderPainter
from framebuffer import ROW_STRIDE, SCREEN_HEIGHT, SCREEN_WIDTH

SPOOL_GREEN = bytes.fromhex("009639")
SPOOL_RED = bytes.fromhex("D01010")


def pixel_at(screen: bytearray, column: int, row: int) -> bytes:
    offset = row * ROW_STRIDE + column * 4
    return bytes(screen[offset : offset + 4])


def painted_pixels(before: bytearray, after: bytearray) -> set[tuple[int, int]]:
    return {
        (column, row)
        for row in range(SCREEN_HEIGHT)
        for column in range(SCREEN_WIDTH)
        if pixel_at(before, column, row) != pixel_at(after, column, row)
    }


def test_border_covers_the_measured_edge_in_the_spool_color(screen: bytearray) -> None:
    original = bytearray(screen)
    saves: list[bytes] = []
    painter = BorderPainter(screen, before_write=lambda _: saves.append(bytes(screen)))
    painter.paint(SPOOL_GREEN)
    painter.paint(SPOOL_GREEN)
    assert saves == [bytes(original)], "save once, before any pixel changes, and not again"

    painted = painted_pixels(original, screen)
    # The proof of concept's opaque band for a 3 px border with the right edge one pixel wider.
    assert len(painted) == 5078
    assert sorted(column for column, row in painted if row == 160) == [0, 1, 2, 476, 477, 478, 479]
    assert sorted(row for column, row in painted if column == 240) == [0, 1, 2, 317, 318, 319]
    for column, row in [(0, 0), (479, 160), (240, 319)]:
        blue_green_red = pixel_at(screen, column, row)[:3]
        assert blue_green_red == bytes(reversed(SPOOL_GREEN))
        assert pixel_at(screen, column, row)[3] == pixel_at(original, column, row)[3]


def test_restore_shows_the_interface_as_it_is_now(screen: bytearray) -> None:
    original = bytearray(screen)
    painter = BorderPainter(screen)
    painter.paint(SPOOL_GREEN)
    redrawn_while_lit = 0 * ROW_STRIDE + 10 * 4
    screen[redrawn_while_lit : redrawn_while_lit + 4] = b"\x01\x02\x03\x04"
    painter.paint(SPOOL_GREEN)
    redrawn_after_last_paint = 100 * ROW_STRIDE + 1 * 4
    screen[redrawn_after_last_paint : redrawn_after_last_paint + 4] = b"\x05\x06\x07\x08"

    painter.paint(SPOOL_RED)
    painter.paint(SPOOL_RED)
    painter.restore()

    expected = bytearray(original)
    expected[redrawn_while_lit : redrawn_while_lit + 4] = b"\x01\x02\x03\x04"
    expected[redrawn_after_last_paint : redrawn_after_last_paint + 4] = b"\x05\x06\x07\x08"
    assert screen == expected
