# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Map each strand to a strip of palette indices. Only the palette moves."""

from collections.abc import Iterator
from functools import lru_cache
from itertools import chain
from math import atan2, cos, hypot, pi, tau
from typing import NamedTuple

from framebuffer import ROW_STRIDE, SCREEN_HEIGHT, SCREEN_WIDTH

IP_TOP = 299
# The captured address ends at column 91. Reserve three more 9 px digits and a gap.
IP_RIGHT = 122
RIGHT_INSET = 2
RADIUS = 25
EDGE = 192
SHADOW = 194
PERIOD = 192
PITCH = {"spool": 320, "smooth": 400}
GROOVE_WIDTH = 0.085
CYCLE_SECONDS = {"thread": 1.6, "smooth": 2.4, "loop": 2.8, "spool": 2.1}


class Strip(NamedTuple):
    spans: list[tuple[int, int]]
    indices: bytes
    joins: list[tuple[int, int, int, int]]


def edge_position(column: int, row: int) -> tuple[int, int]:
    """Clockwise distance and depth from the nearest edge."""
    right = SCREEN_WIDTH - column - 1 - RIGHT_INSET
    bottom = SCREEN_HEIGHT - row - 1
    depth = min(column, row, right, bottom)
    if depth == row:
        return column, depth
    if depth == right:
        return SCREEN_WIDTH + row, depth
    if depth == bottom:
        return SCREEN_WIDTH + SCREEN_HEIGHT + right + RIGHT_INSET, depth
    return 2 * SCREEN_WIDTH + SCREEN_HEIGHT + bottom, depth


def strand(style: str, along: int, depth: int, size: int) -> int | None:
    if depth > size + 1:
        return None
    # The two open ends curl in around the address instead of stopping square.
    bottom_tip = SCREEN_WIDTH * 2 + SCREEN_HEIGHT - 1 - IP_RIGHT
    left_tip = (SCREEN_WIDTH + SCREEN_HEIGHT) * 2 - IP_TOP
    distance = min(abs(along - bottom_tip), abs(along - left_tip))
    inset = round((size / 2) * max(0, 1 - distance / 8) ** 2)
    if depth < inset or depth > size + 1 - inset:
        return None
    if depth in (inset, size + 1 - inset) or not distance:
        return EDGE
    return texture(style, along, depth, size)


def texture(style: str, along: int, depth: int, size: int) -> int:
    if style == "loop":
        side = along % 1600
        origin, width = next(
            (start, length)
            for start, length in ((0, 480), (480, 320), (800, 480), (1280, 320))
            if side < start + length
        )
        lane = int(depth > size / 2)
        return lane * 96 + round((side - origin) * 96 / width) % 96
    if style == "thread":
        twist = round(1 + cos(tau * (along / 16 + depth / 6)))
        return twist * 64 + round(along * 64 / 160) % 64
    return grooved_strand(style, along, depth, size)


def grooved_strand(style: str, along: int, depth: int, size: int) -> int:
    if style == "spool" and round(along * 132 / 1600 + depth / 12, 4) % 1 < GROOVE_WIDTH:
        return SHADOW
    if style == "smooth" and depth == size:
        return SHADOW
    return along * PERIOD // PITCH[style] % PERIOD


def sample(column: int, row: int, style: str, size: int) -> tuple[int, int, int] | None:
    right = SCREEN_WIDTH - 1 - RIGHT_INSET - column
    if right < 0:
        return None
    bottom = SCREEN_HEIGHT - 1 - row
    radius = 22.3
    inward = radius - min(column, right) - 0.5
    upward = radius - min(row, bottom) - 0.5
    if min(inward, upward) <= 0 or (column < RADIUS and bottom < RADIUS):
        along, depth = edge_position(column, row)
        index = strand(style, along, depth, size)
        return None if index is None else (index, index, 0)
    radial_depth = radius - hypot(inward, upward) - 0.5
    if radial_depth <= -1 or radial_depth >= size + 2:
        return None
    # Each bend uses its own local angle. Reversing the top right twice flips the bottom.
    turn = 2 * atan2(upward, inward) / pi
    if column < RADIUS:
        along = round(-radius + 2 * radius * turn)
    elif row < RADIUS:
        along = round(SCREEN_WIDTH + radius - (2 * radius + RIGHT_INSET) * turn)
    else:
        along = round(SCREEN_WIDTH + SCREEN_HEIGHT - radius + (2 * radius + RIGHT_INSET) * turn)
    base = int(radial_depth // 1)

    first = radial_color(style, along, base, size)
    second = radial_color(style, along, base + 1, size)
    return first, second, round(256 * (radial_depth - base))


def radial_color(style: str, along: int, level: int, size: int) -> int:
    if level < 0 or level > size + 1:
        return 255
    if level in (0, size + 1):
        return EDGE
    return texture(style, along, level, size)


def row_pixels(row: int, style: str, size: int) -> Iterator[tuple[int, tuple[int, int, int]]]:
    margin = RADIUS
    columns: Iterator[int] = iter(range(SCREEN_WIDTH))
    if margin <= row < SCREEN_HEIGHT - margin:
        columns = chain(range(margin), range(SCREEN_WIDTH - margin, SCREEN_WIDTH))
    for column in columns:
        if row >= IP_TOP and column < IP_RIGHT:
            continue
        index = sample(column, row, style, size)
        if index is not None:
            yield column, index


@lru_cache(maxsize=5)
def strip(style: str, size: int) -> Strip:
    spans: list[tuple[int, int]] = []
    indices = bytearray()
    joins = []
    for row in range(SCREEN_HEIGHT):
        for column, index in row_pixels(row, style, size):
            offset = row * ROW_STRIDE + column * 4
            if spans and spans[-1][1] == offset and column:
                spans[-1] = (spans[-1][0], offset + 4)
            else:
                spans.append((offset, offset + 4))
            first, second, weight = index
            if first != second:
                joins.append((len(indices) * 4, first, second, weight))
            indices.append(first)
    return Strip(spans, bytes(indices), joins)
