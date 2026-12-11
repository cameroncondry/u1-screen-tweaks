# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""When the border is on, and in which color, as a sequence of printer states."""

import pytest
from printer_state import BorderDecision, PrinterStatus, parse_status

COLORS = ["FF0000FF", "00FF00FF", "0000FFFF", "not-hex!"]
RED, GREEN = bytes.fromhex("FF0000"), bytes.fromhex("00FF00")


def status(state: str, extruder: str, velocity: float) -> PrinterStatus:
    return PrinterStatus(state, extruder, velocity, COLORS)


# Each step: the printer's state, then the border color expected after it (None means no border).
PRINT_STORIES = {
    "idle printer draws nothing": [(status("standby", "extruder", 5.0), None)],
    "start gcode before the first extrusion": [(status("printing", "extruder", 0.0), None)],
    "first extrusion lights the tool": [
        (status("printing", "extruder", 0.0), None),
        (status("printing", "extruder", 3.0), RED),
    ],
    "retraction and travel keep it lit": [
        (status("printing", "extruder", 3.0), RED),
        (status("printing", "extruder", -30.0), RED),
        (status("printing", "extruder", 0.0), RED),
    ],
    "tool change goes dark until the new tool extrudes": [
        (status("printing", "extruder", 3.0), RED),
        (status("printing", "extruder1", 0.0), None),
        (status("printing", "extruder1", -2.0), None),
        (status("printing", "extruder1", 4.0), GREEN),
    ],
    "pause, cancel or finish turns it off": [
        (status("printing", "extruder", 3.0), RED),
        (status("paused", "extruder", 0.0), None),
        (status("printing", "extruder", 0.0), None),
        (status("printing", "extruder", 3.0), RED),
        (status("cancelled", "extruder", 3.0), None),
        (status("complete", "extruder", 3.0), None),
    ],
    "a tool without a usable color draws nothing": [(status("printing", "extruder3", 2.0), None)],
    "an extruder that is not a tool draws nothing": [
        (status("printing", "extruder_stepper", 2.0), None)
    ],
}


@pytest.mark.parametrize("story", PRINT_STORIES.values(), ids=PRINT_STORIES.keys())
def test_border_follows_the_print(story: list[tuple[PrinterStatus, bytes | None]]) -> None:
    decision = BorderDecision()
    for printer_status, expected_rgb in story:
        assert decision.border_rgb(printer_status) == expected_rgb


def test_moonraker_reply_is_read_into_a_status() -> None:
    reply = {
        "result": {
            "status": {
                "print_stats": {"state": "printing"},
                "toolhead": {"extruder": "extruder2"},
                "motion_report": {"live_extruder_velocity": 1.5},
                "print_task_config": {"filament_color_rgba": COLORS},
            }
        }
    }
    assert parse_status(reply) == PrinterStatus("printing", "extruder2", 1.5, COLORS)
    with pytest.raises(KeyError):
        parse_status({"result": {"status": {}}})
