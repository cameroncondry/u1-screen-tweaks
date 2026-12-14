# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Ask Moonraker which tool is printing, and decide the border color or no border at all."""

import http.client
import json
import math
import string
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any

MOONRAKER = "http://127.0.0.1:7125"
TEST_MACRO = "gcode_macro _SCREEN_TEST"
STATUS_QUERY = (
    "/printer/objects/query?print_stats=state&toolhead=extruder"
    "&extruder=real_extruder_stats&machine_state_manager=action_code"
    "&motion_report=live_extruder_velocity&print_task_config=filament_color_rgba,filament_exist"
    f"&{urllib.parse.quote(TEST_MACRO)}=presses,test"
)
REQUEST_TIMEOUT_SECONDS = 2.0
RGBA_DIGITS = 8
# The U1 names its four physical extruders like this; anything else is not a tool.
TOOL_INDEX = {"extruder": 0, "extruder1": 1, "extruder2": 2, "extruder3": 3}
# Moonraker trusts loopback; a proxy from the environment must never sit in between.
LOOPBACK_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
# Every way a read of the printer can fail. Each means "no border", never a crash.
UNREADABLE_PRINTER = (
    OSError,
    http.client.HTTPException,
    ValueError,
    KeyError,
    TypeError,
    OverflowError,
    RecursionError,
)


@dataclass(frozen=True)
class PrinterStatus:
    print_state: str
    active_extruder: str
    extruder_velocity: float
    tool_colors: list[str]
    tool_loaded: list[bool]
    test_presses: int = 0
    test_name: str = ""
    mounted: str | None = None
    action: int | None = None


def mounted_tool(extruder: object) -> str | None:
    """A parked U1 still names the last logical extruder. Only code 0 means mounted."""
    if not isinstance(extruder, dict):
        return None
    match extruder.get("real_extruder_stats"):
        case [str(name), code] if type(code) is int and code == 0 and name in TOOL_INDEX:
            return name
    return None


def tool_colors(value: object) -> list[str]:
    """Preserve the slot positions. A malformed color cannot become another tool's color."""
    if not isinstance(value, list):
        raise ValueError("missing tool colors")
    return [color if isinstance(color, str) else "" for color in value[: len(TOOL_INDEX)]]


def velocity(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value):
        raise ValueError("invalid extrusion speed")
    return float(value)


def parse_status(reply: dict[str, Any]) -> PrinterStatus:
    status = reply["result"]["status"]
    if not isinstance(status, dict):
        raise ValueError("invalid status")
    tools = status["print_task_config"]
    manager = status.get("machine_state_manager")
    action = manager.get("action_code") if isinstance(manager, dict) else None
    macro = status.get(TEST_MACRO)
    if not isinstance(macro, dict):
        macro = {}
    return PrinterStatus(
        mounted=mounted_tool(status.get("extruder")),
        action=action if type(action) is int else None,
        print_state=str(status["print_stats"]["state"]),
        active_extruder=str(status["toolhead"]["extruder"]),
        extruder_velocity=velocity(status["motion_report"]["live_extruder_velocity"]),
        tool_colors=tool_colors(tools["filament_color_rgba"]),
        # Klipper answers null for a field it lacks. Only the test buttons need these.
        tool_loaded=[loaded is True for loaded in tools["filament_exist"] or []],
        test_presses=int(macro.get("presses") or 0),
        test_name=str(macro.get("test") or ""),
    )


def read_status(moonraker: str = MOONRAKER) -> PrinterStatus:
    with LOOPBACK_OPENER.open(moonraker + STATUS_QUERY, timeout=REQUEST_TIMEOUT_SECONDS) as reply:
        return parse_status(json.load(reply))


def tool_rgb(status: PrinterStatus) -> bytes | None:
    """The active tool's color as three bytes, from the U1's RRGGBBAA color for that tool."""
    index = TOOL_INDEX.get(status.mounted or "")
    if index is None or index >= len(status.tool_colors):
        return None
    return rgb_from_rgba(status.tool_colors[index])


def rgb_from_rgba(rgba: str) -> bytes | None:
    if len(rgba) != RGBA_DIGITS or any(digit not in string.hexdigits for digit in rgba):
        return None
    return bytes.fromhex(rgba[:6])


class BorderDecision:
    """The mount sensor owns visibility, even on the manual controls screen."""

    def __init__(self) -> None:
        self.lit_extruder: str | None = None
        self.printing = False

    def border_rgb(self, status: PrinterStatus | None) -> bytes | None:
        self.printing = status is not None and status.print_state == "printing"
        if status is None or status.print_state not in (
            "standby",
            "printing",
            "paused",
            "complete",
            "cancelled",
        ):
            self.lit_extruder = None
            return None
        rgb = tool_rgb(status)
        self.lit_extruder = status.mounted if rgb is not None else None
        return rgb
