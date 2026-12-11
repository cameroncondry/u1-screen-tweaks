# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Paint a solid border in one color around the screen, and put back what was under it.

The stock interface keeps drawing while the border is up. Whatever it draws under the border is
remembered as the new "under" pixel and painted over again, so a restore shows the interface's
latest drawing. A drawing that lands in the instant between reading and writing a span is lost
until the interface next redraws that spot, and so is interface drawing in exactly the border color.
Neither can leave the border color itself behind.

Before any pixel is written, the planned state is handed to `before_write`, so a restore record
on disk always describes what is on screen.
"""

from collections.abc import Callable

from framebuffer import BYTES_PER_PIXEL, ROW_STRIDE, SCREEN_HEIGHT, SCREEN_WIDTH, Screen

BORDER_WIDTH = 3
# The proof of concept widened the right edge by one pixel to look even with the other three.
RIGHT_EDGE_EXTRA = 1
# Blue, green and red come before alpha in each pixel. Only the color bytes say "ours".
COLOR_BYTES = 3
ALPHA_OFFSET = COLOR_BYTES


def border_spans() -> list[tuple[int, int]]:
    """Byte ranges of the framebuffer the border covers, one contiguous range at a time."""
    right_width = (BORDER_WIDTH + RIGHT_EDGE_EXTRA) * BYTES_PER_PIXEL
    spans = []
    for row in range(SCREEN_HEIGHT):
        row_start = row * ROW_STRIDE
        row_end = row_start + SCREEN_WIDTH * BYTES_PER_PIXEL
        if row < BORDER_WIDTH or row >= SCREEN_HEIGHT - BORDER_WIDTH:
            spans.append((row_start, row_end))
            continue
        spans.append((row_start, row_start + BORDER_WIDTH * BYTES_PER_PIXEL))
        spans.append((row_end - right_width, row_end))
    return spans


BORDER_SPANS = border_spans()


def solid_paint(under: bytes | bytearray, rgb: bytes) -> bytearray:
    """The span painted in one color, keeping each pixel's own alpha byte."""
    painted = bytearray(under)
    pixel_count = len(under) // BYTES_PER_PIXEL
    for channel, value in enumerate(reversed(rgb)):
        painted[channel::BYTES_PER_PIXEL] = bytes([value]) * pixel_count
    return painted


def shows_paint(current: bytes | bytearray, painted: bytearray, offset: int) -> bool:
    return current[offset : offset + COLOR_BYTES] == painted[offset : offset + COLOR_BYTES]


def pixels_showing_paint(current: bytes | bytearray, painted: bytearray) -> list[int]:
    offsets = range(0, len(current), BYTES_PER_PIXEL)
    return [offset for offset in offsets if shows_paint(current, painted, offset)]


def pixels_drawn_over(current: bytes | bytearray, painted: bytearray) -> list[int]:
    offsets = range(0, len(current), BYTES_PER_PIXEL)
    return [offset for offset in offsets if differs(current, painted, offset)]


def differs(current: bytes | bytearray, painted: bytearray, offset: int) -> bool:
    pixel = slice(offset, offset + BYTES_PER_PIXEL)
    return current[pixel] != painted[pixel]


def copy_pixel(source: bytes | bytearray, target: bytearray, offset: int) -> None:
    target[offset : offset + BYTES_PER_PIXEL] = source[offset : offset + BYTES_PER_PIXEL]


class BorderPainter:
    """Owns the border while it is on screen: what it painted, and what was under it."""

    def __init__(
        self, screen: Screen, before_write: Callable[["BorderPainter"], None] = lambda _: None
    ) -> None:
        self.screen = screen
        self.before_write = before_write
        self.rgb: bytes | None = None
        self.under: list[bytearray] = []
        self.painted: list[bytearray] = []

    def paint(self, rgb: bytes) -> None:
        """Paint the border, or paint again over anything the interface drew under it."""
        if rgb != self.rgb:
            self.restore()
            self._cover(rgb)
            return
        self._repaint_over_interface_drawing()

    def restore(self) -> None:
        """Put back every border pixel still showing our color; leave newer interface drawing."""
        for (start, end), under, painted in zip(BORDER_SPANS, self.under, self.painted):
            current = self.screen[start:end]
            if current == painted:
                self.screen[start:end] = under
                continue
            restored = bytearray(current)
            for offset in pixels_showing_paint(current, painted):
                copy_pixel(under, restored, offset)
            self.screen[start:end] = restored
        self.rgb = None
        self.under = []
        self.painted = []

    def _cover(self, rgb: bytes) -> None:
        self.under = [bytearray(self.screen[start:end]) for start, end in BORDER_SPANS]
        self.painted = [solid_paint(under, rgb) for under in self.under]
        self.rgb = rgb
        self.before_write(self)
        for (start, end), painted in zip(BORDER_SPANS, self.painted):
            self.screen[start:end] = painted

    def _repaint_over_interface_drawing(self) -> None:
        drawn_spans = []
        for index, (start, end) in enumerate(BORDER_SPANS):
            current = self.screen[start:end]
            if current == self.painted[index]:
                continue
            for offset in pixels_drawn_over(current, self.painted[index]):
                copy_pixel(current, self.under[index], offset)
                self.painted[index][offset + ALPHA_OFFSET] = current[offset + ALPHA_OFFSET]
                drawn_spans.append(index)
        if not drawn_spans:
            return
        self.before_write(self)
        for index in sorted(set(drawn_spans)):
            start, end = BORDER_SPANS[index]
            self.screen[start:end] = self.painted[index]
