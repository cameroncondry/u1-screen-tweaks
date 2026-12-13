# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Ask Moonraker which tool is printing, and decide the border color or no border at all."""

import http.client
import json
import string
import urllib.request
from dataclasses import dataclass
from typing import Any

MOONRAKER = "http://127.0.0.1:7125"
STATUS_QUERY = (
    "/printer/objects/query?print_stats=state&toolhead=extruder"
    "&motion_report=live_extruder_velocity&print_task_config=filament_color_rgba"
)
REQUEST_TIMEOUT_SECONDS = 2.0
RGBA_DIGITS = 8
# The U1 names its four physical extruders like this; anything else is not a tool.
TOOL_INDEX = {"extruder": 0, "extruder1": 1, "extruder2": 2, "extruder3": 3}
# Moonraker trusts loopback; a proxy from the environment must never sit in between.
LOOPBACK_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
# Every way a read of the printer can fail. Each means "no border", never a crash.
UNREADABLE_PRINTER = (OSError, http.client.HTTPException, ValueError, KeyError, TypeError)


@dataclass(frozen=True)
class PrinterStatus:
    print_state: str
    active_extruder: str
    extruder_velocity: float
    tool_colors: list[str]


def parse_status(reply: dict[str, Any]) -> PrinterStatus:
    status = reply["result"]["status"]
    return PrinterStatus(
        print_state=str(status["print_stats"]["state"]),
        active_extruder=str(status["toolhead"]["extruder"]),
        extruder_velocity=float(status["motion_report"]["live_extruder_velocity"]),
        tool_colors=[str(rgba) for rgba in status["print_task_config"]["filament_color_rgba"]],
    )


def read_status(moonraker: str = MOONRAKER) -> PrinterStatus:
    with LOOPBACK_OPENER.open(moonraker + STATUS_QUERY, timeout=REQUEST_TIMEOUT_SECONDS) as reply:
        return parse_status(json.load(reply))


def tool_rgb(status: PrinterStatus) -> bytes | None:
    """The active tool's color as three bytes, from the U1's RRGGBBAA color for that tool."""
    index = TOOL_INDEX.get(status.active_extruder)
    if index is None or index >= len(status.tool_colors):
        return None
    return rgb_from_rgba(status.tool_colors[index])


def rgb_from_rgba(rgba: str) -> bytes | None:
    if len(rgba) != RGBA_DIGITS or any(digit not in string.hexdigits for digit in rgba):
        return None
    return bytes.fromhex(rgba[:6])


class BorderDecision:
    """The border lights when the active tool first extrudes during a print and stays lit,
    through retractions and travel, until another tool becomes active or the print stops."""

    def __init__(self) -> None:
        self.lit_extruder: str | None = None
        self.printing = False

    def border_rgb(self, status: PrinterStatus) -> bytes | None:
        self.printing = status.print_state == "printing"
        if not self.printing:
            self.lit_extruder = None
            return None
        if status.active_extruder != self.lit_extruder:
            extruding = status.extruder_velocity > 0
            self.lit_extruder = status.active_extruder if extruding else None
        if self.lit_extruder is None:
            return None
        return tool_rgb(status)
