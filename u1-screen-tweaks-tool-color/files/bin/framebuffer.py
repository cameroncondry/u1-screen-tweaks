# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Open the U1 touchscreen framebuffer, refusing any screen this plugin was not measured on."""

import fcntl
import mmap
import struct
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

FRAMEBUFFER_DEVICE = Path("/dev/fb0")
ROW_STRIDE_FILE = Path("/sys/class/graphics/fb0/stride")
FBIOGET_VSCREENINFO = 0x4600
SCREEN_INFO_SIZE = 160
SCREEN_WIDTH = 480
SCREEN_HEIGHT = 320
BYTES_PER_PIXEL = 4
ROW_STRIDE = SCREEN_WIDTH * BYTES_PER_PIXEL
# Visible and virtual size, pan offset, bits per pixel, grayscale: one page, no double buffering.
MEASURED_GEOMETRY = (480, 320, 480, 320, 0, 0, 32, 0)
# Red, green and blue bitfields as (offset, length, msb_right): pixels are B, G, R, A in memory.
MEASURED_COLOR_LAYOUT = (16, 8, 0, 8, 8, 0, 0, 8, 0)

Screen = bytearray | mmap.mmap


class UnexpectedScreenError(Exception):
    """The framebuffer differs from the U1 screen the border was measured on."""


def check_screen(screen_info: bytes, row_stride: int) -> None:
    if struct.unpack_from("=8I", screen_info) != MEASURED_GEOMETRY:
        raise UnexpectedScreenError("unexpected framebuffer size or depth")
    if struct.unpack_from("=9I", screen_info, 32) != MEASURED_COLOR_LAYOUT:
        raise UnexpectedScreenError("unexpected framebuffer color layout")
    if row_stride != ROW_STRIDE:
        raise UnexpectedScreenError("unexpected framebuffer row length")


@contextmanager
def open_screen(
    device: Path = FRAMEBUFFER_DEVICE, row_stride_file: Path = ROW_STRIDE_FILE
) -> Iterator[mmap.mmap]:
    with open(device, "r+b", buffering=0) as framebuffer:
        screen_info = bytearray(SCREEN_INFO_SIZE)
        fcntl.ioctl(framebuffer, FBIOGET_VSCREENINFO, screen_info)
        check_screen(bytes(screen_info), int(row_stride_file.read_text()))
        size = SCREEN_HEIGHT * ROW_STRIDE
        with mmap.mmap(framebuffer.fileno(), size, access=mmap.ACCESS_WRITE) as pixels:
            yield pixels
