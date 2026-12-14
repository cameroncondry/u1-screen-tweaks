# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""When the border is on, and in which color, as a sequence of printer states."""

import pytest
from printer_state import BorderDecision, PrinterStatus, parse_status

COLORS = ["FF0000FF", "00FF00FF", "0000FFFF", "not-hex!"]
ALL_LOADED = [True] * 4
RED, GREEN = bytes.fromhex("FF0000"), bytes.fromhex("00FF00")


def status(state: str, extruder: str, velocity: float) -> PrinterStatus:
    return PrinterStatus(state, extruder, velocity, COLORS, ALL_LOADED, mounted=extruder)


# Each step: the printer's state, then the border color expected after it (None means no border).
PRINT_STORIES = {
    "manual controls show the mounted color": [(status("standby", "extruder", 0.0), RED)],
    "start gcode before the first extrusion": [(status("printing", "extruder", 0.0), RED)],
    "mounted color remains on at first extrusion": [
        (status("printing", "extruder", 0.0), RED),
        (status("printing", "extruder", 3.0), RED),
    ],
    "retraction and travel keep it lit": [
        (status("printing", "extruder", 3.0), RED),
        (status("printing", "extruder", -30.0), RED),
        (status("printing", "extruder", 0.0), RED),
    ],
    "newly mounted tool shows immediately": [
        (status("printing", "extruder", 3.0), RED),
        (status("printing", "extruder1", 0.0), GREEN),
        (status("printing", "extruder1", -2.0), GREEN),
        (status("printing", "extruder1", 4.0), GREEN),
    ],
    "pause and job end retain the color until docking": [
        (status("printing", "extruder", 3.0), RED),
        (status("paused", "extruder", 0.0), RED),
        (status("printing", "extruder", 0.0), RED),
        (status("printing", "extruder", 3.0), RED),
        (status("cancelled", "extruder", 0.0), RED),
        (status("complete", "extruder", 0.0), RED),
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


@pytest.mark.parametrize(
    "reading, expected",
    [
        (["extruder1", 0], "extruder1"),
        (["extruder", 1], None),
        (["unknown extruder", 2], None),
        (["extruder", False], None),
        (None, None),
        (["unknown", 0], None),
    ],
)
def test_moonraker_reply_is_read_into_a_status(reading: object, expected: str | None) -> None:
    reply = {
        "result": {
            "status": {
                "print_stats": {"state": "printing"},
                "toolhead": {"extruder": "extruder2"},
                "motion_report": {"live_extruder_velocity": 1.5},
                "print_task_config": {
                    "filament_color_rgba": COLORS,
                    "filament_exist": [True, False, True, True],
                },
                "extruder": {"real_extruder_stats": reading},
                "machine_state_manager": {"action_code": 320},
                "gcode_macro _SCREEN_TEST": {"presses": 4, "test": "glow"},
            }
        }
    }
    assert parse_status(reply) == PrinterStatus(
        "printing", "extruder2", 1.5, COLORS, [True, False, True, True], 4, "glow", expected, 320
    )


def test_a_missing_test_button_leaves_the_print_border_working() -> None:
    """Klipper answers null for a field it doesn't have."""
    reply = {
        "result": {
            "status": {
                "print_stats": {"state": "printing"},
                "toolhead": {"extruder": "extruder2"},
                "motion_report": {"live_extruder_velocity": 1.5},
                "print_task_config": {"filament_color_rgba": COLORS, "filament_exist": None},
                "gcode_macro _SCREEN_TEST": {"presses": None, "test": None},
            }
        }
    }
    assert parse_status(reply) == PrinterStatus("printing", "extruder2", 1.5, COLORS, [], 0)
    reply["result"]["status"]["gcode_macro _SCREEN_TEST"] = None
    assert parse_status(reply).test_presses == 0
    with pytest.raises(KeyError):
        parse_status({"result": {"status": {}}})


@pytest.mark.parametrize("malformed", [[12345678], {"12345678": True}, "12345678", None])
def test_malformed_color_cannot_light_the_ring(malformed: object) -> None:
    reply = {
        "result": {
            "status": {
                "print_stats": {"state": "standby"},
                "extruder": {"real_extruder_stats": ["extruder", 0]},
                "toolhead": {"extruder": "extruder"},
                "motion_report": {"live_extruder_velocity": 0},
                "print_task_config": {"filament_color_rgba": malformed, "filament_exist": [True]},
            }
        }
    }
    if isinstance(malformed, list):
        assert BorderDecision().border_rgb(parse_status(reply)) is None
    else:
        with pytest.raises(ValueError):
            parse_status(reply)
