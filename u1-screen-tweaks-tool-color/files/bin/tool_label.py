# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""A spool and tool number in the gap before the bed temperature."""

from framebuffer import ROW_STRIDE

PADDING = 4
# Each font dot becomes a square this many pixels wide.
DOT_PIXELS = 2
# Almost white on almost black. The interface is unlikely to use these exact colors, so its own
# drawing under the label is never mistaken for ours when the screen is put back.
INK = bytes([0xFC, 0xFD, 0xFE])
PLATE = bytes([0x03, 0x01, 0x02])
GLYPHS = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "0": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."),
}


def label_rows(label: str) -> list[str]:
    """The label as rows of '#' and '.', one character per screen pixel."""
    dot_rows = [".".join(row) for row in zip(*(GLYPHS[character] for character in label))]
    side = "." * PADDING
    inked = [side + "".join(dot * DOT_PIXELS for dot in row) + side for row in dot_rows]
    blank = ["." * len(inked[0])] * PADDING
    return blank + [row for row in inked for _ in range(DOT_PIXELS)] + blank


def badge(label: str, rgb: bytes, style: str) -> tuple[list[tuple[int, int]], list[bytes]]:
    rows = label_rows(label)
    spool = bytes(reversed(rgb))
    outline = bytes([182, 182, 182])
    spans = []
    pixels = []
    for row, dots in enumerate(rows):
        start = (row + 11) * ROW_STRIDE + 78 * 4
        colors = [spool_pixel(column, row, spool, outline) for column in range(25)]
        colors.extend(INK if dot == "#" else PLATE for dot in dots)
        pixels.append(b"".join(color + b"\x00" for color in colors))
        spans.append((start, start + len(pixels[-1])))
    # The native cards start at row 52. Leave the nozzle and bed readouts untouched.
    for row, dots in enumerate(label_rows(style.upper())[PADDING:-PADDING]):
        start = (row + 35) * ROW_STRIDE + (106 - len(dots) // 2) * 4
        line = b"".join((INK if dot == "#" else PLATE) + b"\x00" for dot in dots)
        pixels.append(line)
        spans.append((start, start + len(line)))
    return spans, pixels


def spool_pixel(column: int, row: int, spool: bytes, outline: bytes) -> bytes:
    radius = (column - 12) ** 2 + (row - 10) ** 2
    if radius in range(64, 86) or radius in range(6, 15):
        return outline
    if radius in range(15, 64):
        return spool
    return PLATE
