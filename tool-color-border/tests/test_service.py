# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Every way the service stops leaves the screen as the interface drew it."""

import http.client
import signal
import struct
from pathlib import Path
from typing import Any

import pytest
from border import BorderPainter
from framebuffer import (
    MEASURED_COLOR_LAYOUT,
    MEASURED_GEOMETRY,
    ROW_STRIDE,
    UnexpectedScreenError,
    check_screen,
)
from printer_state import PrinterStatus
from restore_record import RestoreRecord
from tool_color_border import STOP, StopRequestedError, serve

LIT = PrinterStatus("printing", "extruder", 3.0, ["009639FF"] * 4)


@pytest.fixture(autouse=True)
def fresh_stop_signals() -> None:
    STOP.requested = None
    STOP.restoring = False


class ScriptedPrinter:
    """Replies with each step in turn; an exception in the script is raised instead of a reply."""

    def __init__(self, *steps: PrinterStatus | Exception) -> None:
        self.steps = list(steps)

    def read(self) -> PrinterStatus:
        step = self.steps.pop(0)
        if isinstance(step, Exception):
            raise step
        return step


def stop_when_script_ends(printer: ScriptedPrinter) -> None:
    if not printer.steps:
        raise StopRequestedError("SIGTERM")


@pytest.mark.parametrize(
    "steps",
    [
        [LIT, LIT],
        [LIT, OSError("Moonraker down"), LIT],
        [LIT, http.client.IncompleteRead(b""), LIT],
        [LIT, RuntimeError("unexpected failure")],
    ],
    ids=["stopped by the daemon", "printer unreadable", "broken reply", "crash"],
)
def test_screen_is_restored_whatever_ends_the_service(
    screen: bytearray, tmp_path: Path, steps: list[PrinterStatus | Exception]
) -> None:
    original = bytearray(screen)
    record = RestoreRecord(tmp_path / "restore")
    printer = ScriptedPrinter(*steps)
    painter = BorderPainter(screen, before_write=record.save)
    with pytest.raises((StopRequestedError, RuntimeError)):
        serve(painter, record, printer.read, lambda _: stop_when_script_ends(printer))
    assert screen == original
    assert not record.path.exists()


class StoppedAgainWhileRestoring(bytearray):
    """A screen that receives a second stop signal during the first write of the cleanup."""

    def __setitem__(self, key: Any, value: Any) -> None:
        super().__setitem__(key, value)
        if STOP.restoring and not getattr(self, "signalled", False):
            self.signalled = True
            STOP.handle(signal.SIGTERM, None)


def test_a_second_stop_signal_cannot_cut_the_cleanup_short(
    screen: bytearray, tmp_path: Path
) -> None:
    stubborn_screen = StoppedAgainWhileRestoring(screen)
    record = RestoreRecord(tmp_path / "restore")
    printer = ScriptedPrinter(LIT, LIT)
    with pytest.raises(StopRequestedError):
        serve(BorderPainter(stubborn_screen), record, printer.read,
              lambda _: stop_when_script_ends(printer))
    assert stubborn_screen.signalled
    assert stubborn_screen == screen


def test_a_stop_during_crash_recovery_still_stops_the_service() -> None:
    with pytest.raises(StopRequestedError), STOP.held_off():
        STOP.handle(signal.SIGTERM, None)
        assert STOP.restoring, "recovery must finish before the stop takes effect"


def test_a_stop_during_the_start_up_check_restores_the_screen(
    screen: bytearray, tmp_path: Path
) -> None:
    original = bytearray(screen)
    record = RestoreRecord(tmp_path / "restore")
    idle = PrinterStatus("standby", "extruder", 0.0, ["009639FF"] * 4)

    def stop_mid_check(_seconds: float) -> None:
        assert screen != original, "the check should be showing a color"
        raise StopRequestedError("SIGTERM")

    with pytest.raises(StopRequestedError):
        serve(BorderPainter(screen, before_write=record.save), record, lambda: idle, stop_mid_check)
    assert screen == original
    assert not record.path.exists()


@pytest.mark.parametrize("killed_after", ["first color", "tool change to a second color"])
def test_a_restart_takes_down_a_border_a_killed_run_left(
    screen: bytearray, tmp_path: Path, killed_after: str
) -> None:
    original = bytearray(screen)
    record = RestoreRecord(tmp_path / "restore")
    killed_run = BorderPainter(screen, before_write=record.save)
    killed_run.paint(bytes.fromhex("009639"))
    if killed_after == "tool change to a second color":
        killed_run.paint(bytes.fromhex("D01010"))

    assert record.recover(BorderPainter(screen))
    assert screen == original
    assert not record.recover(BorderPainter(screen))


def test_a_record_that_is_not_a_plain_file_is_never_trusted(
    screen: bytearray, tmp_path: Path
) -> None:
    original = bytearray(screen)
    planted = tmp_path / "planted"
    planted.write_bytes(b"\xff" * 80_000)
    record = RestoreRecord(tmp_path / "restore")
    record.path.symlink_to(planted)

    assert record.recover(BorderPainter(screen))
    assert screen == original
    assert not record.path.exists() and planted.exists()


def screen_info(geometry: tuple[int, ...], color_layout: tuple[int, ...]) -> bytes:
    info = bytearray(160)
    struct.pack_into("=8I", info, 0, *geometry)
    struct.pack_into("=9I", info, 32, *color_layout)
    return bytes(info)


def test_only_the_measured_screen_is_drawn_on() -> None:
    check_screen(screen_info(MEASURED_GEOMETRY, MEASURED_COLOR_LAYOUT), ROW_STRIDE)
    double_buffered = (480, 320, 480, 640, 0, 0, 32, 0)
    rgb_order = (0, 8, 0, 8, 8, 0, 16, 8, 0)
    for info, stride in [
        (screen_info(double_buffered, MEASURED_COLOR_LAYOUT), ROW_STRIDE),
        (screen_info(MEASURED_GEOMETRY, rgb_order), ROW_STRIDE),
        (screen_info(MEASURED_GEOMETRY, MEASURED_COLOR_LAYOUT), ROW_STRIDE + 64),
    ]:
        with pytest.raises(UnexpectedScreenError):
            check_screen(info, stride)
