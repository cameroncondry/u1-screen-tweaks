# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The start-up check shows each loaded tool's color in turn, then leaves the screen as it was."""

from pathlib import Path

import pytest
from border import BorderPainter
from install_check import show_install_check, wait_for_printer
from printer_state import PrinterStatus
from restore_record import RestoreRecord

TOOL_COLORS = ["FF0000FF", "00FF00FF", "unset", "0000FFFF"]


@pytest.mark.parametrize(
    ("print_state", "expected_corner_colors"),
    [
        ("standby", ["FF0000", "00FF00", "0000FF"]),
        ("complete", ["FF0000", "00FF00", "0000FF"]),
        ("printing", []),
        ("paused", []),
    ],
)
def test_install_check_shows_each_tool_then_clears(
    screen: bytearray, tmp_path: Path, print_state: str, expected_corner_colors: list[str]
) -> None:
    original = bytearray(screen)
    corner_colors: list[str] = []

    def note_corner_color(_seconds: float) -> None:
        corner_colors.append(bytes(reversed(screen[0:3])).hex().upper())

    status = PrinterStatus(print_state, "extruder", 0.0, TOOL_COLORS)
    record = RestoreRecord(tmp_path / "restore")
    painter = BorderPainter(screen, before_write=record.save)
    show_install_check(painter, record, status, note_corner_color, lambda _: None)

    assert corner_colors == expected_corner_colors
    assert screen == original
    assert not record.path.exists()


def test_the_check_waits_for_the_printer_to_answer() -> None:
    answers: list[PrinterStatus | Exception] = [OSError("booting"), OSError("booting")]
    answers.append(PrinterStatus("standby", "extruder", 0.0, TOOL_COLORS))
    log_lines: list[str] = []

    def read() -> PrinterStatus:
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    status = wait_for_printer(read, lambda _: None, log_lines.append)
    assert status.print_state == "standby"
    assert len(log_lines) == 1, "one line while waiting, not one per retry"
