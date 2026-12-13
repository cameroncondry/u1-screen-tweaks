# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Draw only changed spans, remembering native redraws underneath the filament.

An independent framebuffer writer can still race a span write. Its drawing in exactly
our RGB is indistinguishable from our own. The fourth byte always belongs to the UI.
"""

from collections.abc import Callable

from framebuffer import BYTES_PER_PIXEL, Screen

Span = tuple[int, int]
ALPHA = slice(3, None, BYTES_PER_PIXEL)


def check_spans(spans: list[Span], limit: int) -> None:
    last_end = 0
    for start, end in sorted(spans):
        if type(start) is not int or type(end) is not int:
            raise ValueError("pixel endpoints must be integers")
        if not last_end <= start < end <= limit or (start | end) % BYTES_PER_PIXEL:
            raise ValueError("invalid framebuffer span")
        last_end = end


def remember_native(
    current: bytes | bytearray, painted: bytes | bytearray, under: bytearray
) -> bool:
    """An alpha-only change never makes the overlay itself the new background."""
    changed = False
    for offset in range(0, len(current), BYTES_PER_PIXEL):
        color = slice(offset, offset + 3)
        if current[color] != painted[color]:
            under[color] = current[color]
            changed = True
    return changed


class BorderPainter:
    def __init__(
        self, screen: Screen, before_write: Callable[["BorderPainter"], None] = lambda _: None
    ) -> None:
        self.screen = screen
        self.before_write = before_write
        self._reset()

    def _reset(self) -> None:
        self.painted: list[bytes] = []
        self.shown: object = None
        self.background = object()
        self.spans: list[Span] = []
        self.under: list[bytearray] = []
        self.previous: list[bytes] = []
        self.requested: list[bytes] = []

    def _begin(self, key: object, spans: list[Span]) -> None:
        self.restore()
        check_spans(spans, len(self.screen))
        self.shown = key
        self.spans = spans.copy()
        self.under = [bytearray(self.screen[start:end]) for start, end in spans]
        self.painted = list(map(bytes, self.under))

    def draw(self, key: object, spans: list[Span], pixels: list[bytes]) -> None:
        """Spans have fixed geometry per key. Pixels are BGRA with ignored alpha."""
        if self.shown != key or not self.spans:
            self._begin(key, spans)
        if spans != self.spans or len(pixels) != len(spans):
            raise ValueError("frame geometry changed without a new key")

        background = self.background
        pending = self.painted.copy()
        changed = {}
        for index, (start, end) in enumerate(spans):
            current = self.screen[start:end]
            if (
                current == self.painted[index]
                and self.requested
                and pixels[index] == self.requested[index]
            ):
                continue
            pending[index] = self._compose(index, current, pixels[index])
            if pending[index] != current:
                changed[index] = current
        self.requested = pixels.copy()
        self.previous = self.painted
        self.painted = pending
        if changed or self.background is not background:
            self.before_write(self)
            for index, sampled in changed.items():
                self._write(index, sampled, pending[index])
        self.previous = []

    def _compose(self, index: int, current: bytes | bytearray, pixels: bytes) -> bytes:
        if len(pixels) != len(current):
            raise ValueError("span size mismatch")
        old = self.painted[index]
        if current != old and remember_native(current, old, self.under[index]):
            self.background = object()
        painted = bytearray(pixels)
        painted[ALPHA] = current[ALPHA]
        return bytes(painted)

    def _write(
        self, index: int, sampled: bytes | bytearray, pending: bytes
    ) -> None:
        """A native redraw may have landed while the journal was being saved."""
        start, end = self.spans[index]
        current = self.screen[start:end]
        if current == sampled:
            self.screen[start:end] = pending
            return
        merged = bytearray(pending)
        merged[ALPHA] = current[ALPHA]
        remember_native(current, sampled, merged)
        if current != merged:
            self.screen[start:end] = merged

    def restore(self) -> None:
        """After an interrupted write, either frame may be visible in any pixel."""
        for index, painted in enumerate(self.painted):
            start, end = self.spans[index]
            current = self.screen[start:end]
            previous = self.previous[index] if self.previous else painted
            restored = bytearray(current)
            for offset in range(0, len(painted), BYTES_PER_PIXEL):
                color = slice(offset, offset + 3)
                if current[color] in (painted[color], previous[color]):
                    restored[color] = self.under[index][color]
            if restored != current:
                self.screen[start:end] = restored
        self._reset()
