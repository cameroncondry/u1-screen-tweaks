# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""A copy of the border's pixels on disk, so a restart after a crash can take a stuck border down.

A crash or a kill cannot run the painter's restore. The daemon restarts the service, and the new
process finds this record and puts back every pixel that still shows the old color. The painter
saves the record before it writes any pixel, so the record always covers what is on screen.

The record lives in /run: only root can write there, so no other process can plant a record or
point it somewhere else, and it is memory-backed, so a reboot (which also clears the screen)
removes it and redraws cost no flash wear.
"""

import os
import stat
from pathlib import Path

from border import BORDER_SPANS, BorderPainter

DEFAULT_RECORD = Path("/run/tool-color-border.restore")
SPAN_SIZES = [end - start for start, end in BORDER_SPANS]
BORDER_SIZE = sum(SPAN_SIZES)


def split_spans(packed: bytes) -> list[bytearray]:
    spans = []
    position = 0
    for size in SPAN_SIZES:
        spans.append(bytearray(packed[position : position + size]))
        position += size
    return spans


class RestoreRecord:
    def __init__(self, path: Path = DEFAULT_RECORD) -> None:
        self.path = path

    def save(self, painter: BorderPainter) -> None:
        staging = self.path.with_suffix(".staging")
        staging.write_bytes(b"".join(painter.under) + b"".join(painter.painted))
        os.replace(staging, self.path)

    def clear(self) -> None:
        self.path.unlink(missing_ok=True)

    def recover(self, painter: BorderPainter) -> bool:
        """Take down a border a crashed run left behind. Returns True if a record was found."""
        try:
            details = self.path.lstat()
        except FileNotFoundError:
            return False
        trusted = stat.S_ISREG(details.st_mode) and details.st_uid == os.geteuid()
        packed = self.path.read_bytes() if trusted else b""
        if len(packed) == 2 * BORDER_SIZE:
            painter.under = split_spans(packed[:BORDER_SIZE])
            painter.painted = split_spans(packed[BORDER_SIZE:])
            painter.restore()
        self.clear()
        return True
