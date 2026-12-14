# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Exercise the same preview and motion decisions as the service."""

import configparser
import json
from dataclasses import replace
from pathlib import Path

import pytest
from border import BorderPainter
from playback import Display, Playback
from printer_state import TEST_MACRO, PrinterStatus
from restore_record import RestoreRecord
from screen_test import steps_for
from settings import STYLES, Settings

IDLE = PrinterStatus(
    "standby",
    "extruder",
    0,
    ["009639FF", "000000FF", "ABA190FF", "FF671FFF"],
    [True] * 4,
    0,
    "tools",
)
PRINT = replace(IDLE, print_state="printing", extruder_velocity=1.0, mounted="extruder")


@pytest.mark.parametrize("mode", ["static", "motion"])
def test_all_four_styles_show_all_four_tools(mode: str) -> None:
    status = replace(IDLE, test_name=mode + ":all")
    steps = steps_for(status, Settings())
    assert [(step.style, step.label) for step in steps] == [
        (style, f"T{tool}") for style in STYLES for tool in range(4)
    ]
    assert all(step.moving == (mode == "motion") for step in steps)
    assert not any(step.moving for step in steps_for(status, Settings(disabled=True)))


def test_empty_unknown_and_extra_tools_are_skipped() -> None:
    status = replace(
        IDLE,
        tool_colors=["009639FF", "unset", "000000FF", "FF671FFF", "123456FF"],
        tool_loaded=[True, True, False, True, True],
    )
    assert [step.label for step in steps_for(status, Settings())] == ["T0", "T3"]
    assert not steps_for(replace(status, test_name="motion:unknown"), Settings())


@pytest.mark.parametrize("interrupt", [PRINT, replace(IDLE, print_state="paused"), None])
def test_preview_is_interruptible(interrupt: PrinterStatus | None) -> None:
    playback = Playback()
    playback.update(IDLE, 0)
    pressed = replace(IDLE, test_presses=1)
    playback.update(pressed, 1)
    assert playback.visible and playback.visible.label == "T0"
    playback.update(pressed, 4)
    assert playback.visible and playback.visible.label == "T1"
    playback.update(interrupt, 4.25)
    assert not playback.preview.steps
    assert not playback.visible or playback.visible.label is None


def test_first_read_restart_and_busy_press_never_start_a_test() -> None:
    playback = Playback()
    for reading in [
        replace(IDLE, test_presses=3),
        IDLE,
        replace(IDLE, print_state="paused", test_presses=1),
        replace(IDLE, test_presses=1),
    ]:
        playback.update(reading, 0)
        assert playback.visible is None


def test_travel_freezes_phase_then_resumes_without_a_jump(
    screen: bytearray, tmp_path: Path
) -> None:
    playback = Playback()
    display = Display(BorderPainter(screen), RestoreRecord(tmp_path / "record"))
    for now, flow, moving in [
        (0, 1, True),
        (0.1, -1, True),
        (0.2, 0, False),
        (2, 0, False),
        (3, 1, True),
    ]:
        playback.update(replace(PRINT, extruder_velocity=flow), now)
        display.render(playback, now)
        assert playback.visible and playback.visible.moving is moving
        if now >= 0.1:
            assert display.phase == pytest.approx(0.1 / 1.6)
    playback.update(
        replace(PRINT, active_extruder="extruder1", mounted=None, extruder_velocity=0), 4
    )
    display.render(playback, 4)
    assert display.key is None


def test_disabled_renders_once_even_on_retraction(screen: bytearray, tmp_path: Path) -> None:
    playback = Playback(lambda: Settings(disabled=True))
    display = Display(BorderPainter(screen), RestoreRecord(tmp_path / "record"))
    playback.update(PRINT, 0)
    display.render(playback, 0)
    first = display.pixels
    for now in range(1, 5):
        playback.update(replace(PRINT, extruder_velocity=-1), now)
        display.render(playback, now)
        assert display.pixels is first and display.last_frame is None


def test_macro_contract() -> None:
    plugin = Path(__file__).resolve().parents[1]
    macros = configparser.ConfigParser(interpolation=None)
    manifest = json.loads((plugin / "manifest.json").read_text())
    placements = manifest["install"]["place"]
    assert all(place["class"] == "klipper-config" for place in placements)
    assert sorted(place["name"] for place in placements) == [
        f"{plugin.name}-design-tests.cfg",
        f"{plugin.name}.cfg",
    ]
    for place in placements:
        source = Path(place["src"])
        assert source.parent == Path("files/cfg/klipper") and source.suffix == ".cfg"
        macros.read_string((plugin / source).read_text(), source=place["src"])
    shared = macros[TEST_MACRO]
    assert (shared["variable_presses"], shared["variable_test"]) == ("0", '""')
    names = {macro["name"] for macro in manifest["macros"]}
    assert set(macros.sections()) == {TEST_MACRO, *("gcode_macro " + name for name in names)}
    assert "Watch the edge of the touchscreen." in shared["gcode"]
    assert names == {"TEST_TOOL_COLORS", "TEST_FILAMENT"}
    assert all("_SCREEN_TEST TEST=" in macros["gcode_macro " + name]["gcode"] for name in names)
    assert all(style in macros["gcode_macro TEST_FILAMENT"]["gcode"] for style in STYLES)


def test_static_press_replaces_motion_on_the_same_tool(screen: bytearray, tmp_path: Path) -> None:
    playback = Playback()
    display = Display(BorderPainter(screen), RestoreRecord(tmp_path / "record"))
    playback.update(IDLE, 0)
    for press, mode in enumerate(["static", "motion", "static"], start=1):
        playback.update(replace(IDLE, test_presses=press, test_name=mode + ":smooth"), press)
        display.render(playback, press)
        if press == 1:
            solid = display.pixels
        elif mode == "motion":
            assert display.pixels != solid
        else:
            assert display.pixels == solid
