# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Crash recovery in memory-backed /run.

Replace the geometry and background atomically on native redraws. For motion,
alternate two checksummed paint slots. A torn slot leaves the prior frame valid.
Only start writing the screen once the new slot is complete.
"""

import json
import os
import stat
import zlib
from pathlib import Path

from border import BorderPainter, Span, check_spans

DEFAULT_RECORD = Path("/run/u1-screen-tweaks-tool-color.restore")
FORMAT = b"frames:"
CHECKSUM_SIZE = 4


def checksum(payload: bytes) -> bytes:
    return zlib.crc32(payload).to_bytes(CHECKSUM_SIZE, "little")


def checked(payload: bytes) -> bytes:
    return checksum(payload) + payload


def split(pixels: bytes, spans: list[Span]) -> list[bytes]:
    pieces = []
    position = 0
    for start, end in spans:
        size = end - start
        pieces.append(pixels[position : position + size])
        position += size
    return pieces


def frames(packed: bytes, header: bytes, size: int) -> list[bytes]:
    slot_size = CHECKSUM_SIZE + size
    base_size = len(header) + size
    if len(packed) != base_size + CHECKSUM_SIZE + 2 * slot_size:
        raise ValueError("wrong frame record size")
    if checksum(packed[:base_size]) != packed[base_size : base_size + CHECKSUM_SIZE]:
        raise ValueError("corrupt background")
    slots = (packed[-2 * slot_size : -slot_size], packed[-slot_size:])
    intact = [slot[CHECKSUM_SIZE:] for slot in slots if slot == checked(slot[CHECKSUM_SIZE:])]
    if not intact:
        raise ValueError("no intact frame")
    return intact


def unpack(packed: bytes, painter: BorderPainter) -> None:
    ranges, separator, pixels = packed.partition(b"\n")
    spans = [(start, end) for start, end in json.loads(ranges.removeprefix(FORMAT))]
    check_spans(spans, len(painter.screen))
    size = sum(end - start for start, end in spans)
    if ranges.startswith(FORMAT):
        paints = frames(packed, ranges + separator, size)
    elif separator and len(pixels) == 2 * size:
        paints = [pixels[size:]]  # Previous single-frame version.
    else:
        raise ValueError("unrecognized record")
    painter.spans = spans
    painter.under = list(map(bytearray, split(pixels[:size], spans)))
    painter.previous = split(paints[0], spans)
    painter.painted = split(paints[-1], spans)


class RestoreRecord:
    def __init__(self, path: Path = DEFAULT_RECORD) -> None:
        self.path = path
        self.staging = path.with_suffix(".staging")
        self.background: object | None = None
        self.first_slot = 0
        self.next_slot = 0

    def save(self, painter: BorderPainter) -> None:
        incoming = checked(b"".join(painter.painted))
        if self.background is not painter.background:
            self._replace(painter, incoming)
            return
        offset = self.first_slot + self.next_slot * len(incoming)
        with os.fdopen(os.open(self.path, os.O_WRONLY | os.O_NOFOLLOW), "wb") as record:
            if os.pwrite(record.fileno(), incoming, offset) != len(incoming):
                raise OSError("incomplete frame record")
        self.next_slot = 1 - self.next_slot

    def _replace(self, painter: BorderPainter, incoming: bytes) -> None:
        header = FORMAT + json.dumps(painter.spans).encode() + b"\n"
        base = header + b"".join(painter.under)
        flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW
        with os.fdopen(os.open(self.staging, flags, 0o600), "wb") as staging:
            staging.write(base + checksum(base))
            self.first_slot = staging.tell()
            staging.write(checked(b"".join(painter.previous)))
            staging.write(incoming)
        os.replace(self.staging, self.path)
        self.background = painter.background
        self.next_slot = 0

    def clear(self) -> None:
        self.background = None
        self.path.unlink(missing_ok=True)

    def recover(self, painter: BorderPainter) -> bool:
        self.staging.unlink(missing_ok=True)
        try:
            details = self.path.lstat()
        except FileNotFoundError:
            return False
        if stat.S_ISREG(details.st_mode) and details.st_uid == os.geteuid():
            self._take_down(painter)
        self.clear()
        return True

    def _take_down(self, painter: BorderPainter) -> None:
        try:
            unpack(self.path.read_bytes(), painter)
        except (ValueError, TypeError, RecursionError):
            return
        painter.restore()
