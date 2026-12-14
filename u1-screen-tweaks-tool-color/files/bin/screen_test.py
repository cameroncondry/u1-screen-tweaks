# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""A button press queues a preview. Each printer reading can cancel it."""

from typing import NamedTuple

from printer_state import PrinterStatus, rgb_from_rgba
from settings import STYLES, Settings

SECONDS_PER_STEP = 3.0
IDLE_STATES = ("standby", "complete", "cancelled")


class Step(NamedTuple):
    label: str | None
    rgb: bytes
    style: str
    moving: bool


def steps_for(status: PrinterStatus, settings: Settings) -> list[Step]:
    mode, _, choice = status.test_name.partition(":")
    if mode not in ("tools", "motion", "static"):
        return []
    styles = STYLES if choice == "all" else (choice or settings.style,)
    moving = mode == "motion" and not settings.disabled
    tools = zip(status.tool_colors[:4], status.tool_loaded)
    loaded = [
        (number, rgb_from_rgba(color)) for number, (color, present) in enumerate(tools) if present
    ]
    return [
        Step(f"T{number}", rgb, style, moving)
        for style in styles
        if style in STYLES
        for number, rgb in loaded
        if rgb is not None
    ]


class Preview:
    def __init__(self) -> None:
        self.presses: int | None = None
        self.steps: list[Step] = []
        self.started = 0.0

    def requested(self, status: PrinterStatus | None) -> bool:
        earlier = self.presses
        self.presses = status.test_presses if status else None
        if not status or status.print_state not in IDLE_STATES:
            self.steps = []
            return False
        if earlier is None or status.test_presses < earlier:
            self.steps = []
            return False
        return status.test_presses > earlier

    def expires(self) -> float:
        """Allow the display clock to end a test even if the next status read stalls."""
        return self.started + len(self.steps) * SECONDS_PER_STEP if self.steps else float("inf")

    def current(self, now: float) -> Step | None:
        index = int((now - self.started) / SECONDS_PER_STEP)
        if index >= len(self.steps):
            self.steps = []
            return None
        return self.steps[index]
