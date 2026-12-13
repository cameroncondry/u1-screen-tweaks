# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Shade the strand without recomputing its shape or changing the filament hue."""

from math import cos, tau

from ring import EDGE, PERIOD, SHADOW, strip
from tool_label import badge

PALE = 175
DARK = 50


def shade(rgb: bytes, amount: float) -> bytes:
    target = 255 if amount >= 0 else 0
    return bytes(round(value + abs(amount) * (target - value)) for value in reversed(rgb))


def light(style: str, position: int, phase: float) -> float:
    distance = position / PERIOD - phase
    if style == "loop":
        lane, progress = divmod(position, 96)
        distance = progress / 96 + (phase if lane else -phase)
    wave = (1 + cos(tau * distance)) / 2
    if style == "smooth":
        return 0.58 * wave**20 + 0.14 * wave**3
    if style == "thread":
        return 0.39 * ((1 + cos(tau * ((position % 64) / 64 - phase))) / 2) ** 4
    if style == "loop":
        return 0.65 * wave**8
    return 0.68 * wave**10 + 0.07 * wave**2


class Filament:
    def __init__(self, style: str, size: int, rgb: bytes, label: str | None) -> None:
        geometry = strip(style, size)
        extra, self.badge = badge(label, rgb, style) if label else ([], [])
        self.spans = geometry.spans + extra
        self.indices = geometry.indices
        self.joins = geometry.joins
        self.lengths = [end - start for start, end in geometry.spans]
        self.style = style
        self.rgb = rgb
        self.pale = min(rgb) > PALE
        self.palette = [rgb[::-1]] * 256
        self.palette[255] = bytes(3)
        self.palette[EDGE] = shade(rgb, -0.23 if self.pale else 0.55)
        shadow = -0.18 if self.pale else -0.36
        self.palette[SHADOW] = shade(rgb, shadow if max(rgb) > DARK else 0.24)

    def _tone(self, index: int, phase: float | None) -> bytes:
        amount = 0.0 if phase is None else light(self.style, index, phase)
        if self.style == "thread":
            amount += (-0.28, 0.0, 0.35)[index // 64]
        if self.style == "loop" and index >= PERIOD // 2:
            amount += 0.18
        if self.pale:
            # A white strand has little headroom. Sweep a reflection over a pearl base.
            amount = amount * 0.16 - (0.11 if phase is not None else 0.0)
        return shade(self.rgb, amount)

    def frame(self, phase: float | None) -> list[bytes]:
        for index in range(PERIOD):
            self.palette[index] = self._tone(index, phase)
        pixels = bytearray(len(self.indices) * 4)
        for channel in range(3):
            table = bytes(color[channel] for color in self.palette)
            pixels[channel::4] = self.indices.translate(table)
        for offset, first, second, weight in self.joins:
            source = self.palette[first]
            target = self.palette[second]
            for channel in range(3):
                pixels[offset + channel] = round(
                    (((256 - weight) * source[channel] ** 2 + weight * target[channel] ** 2) / 256)
                    ** 0.5
                )
        result = []
        start = 0
        for length in self.lengths:
            result.append(bytes(pixels[start : start + length]))
            start += length
        return result + self.badge
