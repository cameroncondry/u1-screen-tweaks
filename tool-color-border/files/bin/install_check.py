# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Show each loaded tool's color once when the service starts, so an install is easy to confirm.

Right after an install, and after every reboot, the screen edge shows tool 1's color, then tool
2's, and so on, for a moment each, then clears. Seeing it means the plugin is running, can draw on
the screen and reads the right colors. It never runs over a print that is running or paused.
"""

from collections.abc import Callable

from border import BorderPainter
from printer_state import UNREADABLE_PRINTER, PrinterStatus, rgb_from_rgba
from restore_record import RestoreRecord

SECONDS_PER_TOOL = 1.5
WAIT_SECONDS = 1.0
BUSY_STATES = ("printing", "paused")


def wait_for_printer(
    read: Callable[[], PrinterStatus],
    sleep: Callable[[float], None],
    log: Callable[[str], None],
) -> PrinterStatus:
    """The first status Moonraker returns. At boot it may take a while to answer."""
    failures = 0
    while True:
        try:
            return read()
        except UNREADABLE_PRINTER as failure:
            failures += 1
            log_first_wait(failures, failure, log)
        sleep(WAIT_SECONDS)


def log_first_wait(failures: int, failure: Exception, log: Callable[[str], None]) -> None:
    if failures == 1:
        log(f"waiting for the printer to answer ({type(failure).__name__})")


def loaded_tool_colors(status: PrinterStatus) -> list[bytes]:
    colors = [rgb_from_rgba(rgba) for rgba in status.tool_colors]
    return [rgb for rgb in colors if rgb is not None]


def show_install_check(
    painter: BorderPainter,
    record: RestoreRecord,
    status: PrinterStatus,
    sleep: Callable[[float], None],
    log: Callable[[str], None],
) -> None:
    if status.print_state in BUSY_STATES:
        log("install check skipped: a print is running")
        return
    colors = loaded_tool_colors(status)
    log(f"install check: showing {len(colors)} tool colors")
    for rgb in colors:
        painter.paint(rgb)
        sleep(SECONDS_PER_TOOL)
    painter.restore()
    record.clear()
