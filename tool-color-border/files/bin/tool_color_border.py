# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Outline the U1 touchscreen in the active tool's color while that tool is printing.

Nothing is drawn unless every step succeeds. Any failure takes the border down, and every way the
process can stop on its own (an error, a stop signal from the daemon) puts the screen back first.
Only the first stop signal counts. If it arrives while the screen is being put back, it waits until
the screen is back and then stops the service; later signals are ignored.
"""

import signal
import sys
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from types import FrameType

from border import BorderPainter
from framebuffer import UnexpectedScreenError, open_screen
from install_check import show_install_check, wait_for_printer
from printer_state import UNREADABLE_PRINTER, BorderDecision, PrinterStatus, read_status
from restore_record import RestoreRecord

PRINTING_POLL_SECONDS = 0.25
IDLE_POLL_SECONDS = 1.0
STOP_SIGNALS = (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)


class StopRequestedError(Exception):
    """The daemon or a person asked the service to stop."""


class StopSignals:
    """Raises the first stop signal as StopRequestedError, held back during a restore."""

    def __init__(self) -> None:
        self.restoring = False
        self.requested: str | None = None

    def handle(self, signum: int, frame: FrameType | None) -> None:
        if self.requested:
            return
        self.requested = signal.Signals(signum).name
        if not self.restoring:
            raise StopRequestedError(self.requested)

    @contextmanager
    def held_off(self) -> Iterator[None]:
        self.restoring = True
        try:
            yield
        finally:
            self.restoring = False
        if self.requested:
            raise StopRequestedError(self.requested)


STOP = StopSignals()


def log(message: str) -> None:
    print(message, flush=True)


def wanted_rgb(
    decision: BorderDecision, read: Callable[[], PrinterStatus]
) -> tuple[bytes | None, str | None]:
    """The color to show now and the reason there is none, if the printer could not be read."""
    try:
        return decision.border_rgb(read()), None
    except UNREADABLE_PRINTER as failure:
        decision.lit_extruder = None
        decision.printing = False
        return None, type(failure).__name__


def show(painter: BorderPainter, record: RestoreRecord, rgb: bytes | None) -> None:
    if rgb is not None:
        painter.paint(rgb)
        return
    painter.restore()
    record.clear()


def serve(
    painter: BorderPainter,
    record: RestoreRecord,
    read: Callable[[], PrinterStatus],
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    """Follow the printer until stopped. The finally block is the guarantee every exit takes."""
    decision = BorderDecision()
    shown: tuple[bytes | None, str | None] = (None, None)
    try:
        show_install_check(painter, record, wait_for_printer(read, sleep, log), sleep, log)
        while True:
            wanted = wanted_rgb(decision, read)
            if wanted != shown:
                log_change(wanted)
                shown = wanted
            show(painter, record, wanted[0])
            sleep(PRINTING_POLL_SECONDS if decision.printing else IDLE_POLL_SECONDS)
    finally:
        with STOP.held_off():
            painter.restore()
            record.clear()


def log_change(wanted: tuple[bytes | None, str | None]) -> None:
    rgb, problem = wanted
    if problem:
        log(f"printer status unavailable ({problem}), border off")
        return
    log(f"border #{rgb.hex().upper()}" if rgb else "border off")


def main() -> int:
    for stop_signal in STOP_SIGNALS:
        signal.signal(stop_signal, STOP.handle)
    try:
        with open_screen() as screen:
            record = RestoreRecord()
            painter = BorderPainter(screen, before_write=record.save)
            with STOP.held_off():
                if record.recover(painter):
                    log("took down a border left by an earlier run")
            serve(painter, record, read_status)
    except UnexpectedScreenError as refusal:
        log(f"not drawing anything: {refusal}")
        return wait_for_stop()
    except StopRequestedError as request:
        log(f"stopped by {request}, screen restored")
    return 0


def wait_for_stop() -> int:
    """Stay up without drawing, so the daemon does not restart the service in a loop."""
    try:
        while True:
            signal.pause()
    except StopRequestedError:
        return 0


if __name__ == "__main__":
    sys.exit(main())
