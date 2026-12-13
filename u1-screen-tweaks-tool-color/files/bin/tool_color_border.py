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
from concurrent.futures import ThreadPoolExecutor, wait
from contextlib import contextmanager
from types import FrameType

from border import BorderPainter
from cadence import Cadence
from framebuffer import UnexpectedScreenError, open_screen
from playback import Display, Playback
from printer_state import UNREADABLE_PRINTER, PrinterStatus, read_status
from restore_record import RestoreRecord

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


def read_or_reason(read: Callable[[], PrinterStatus]) -> tuple[PrinterStatus | None, str | None]:
    """The printer's status, or the reason there is none."""
    try:
        return read(), None
    except UNREADABLE_PRINTER as failure:
        return None, type(failure).__name__


def serve(
    painter: BorderPainter,
    record: RestoreRecord,
    read: Callable[[], PrinterStatus],
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> None:
    playback = Playback()
    display = Display(painter, record)
    cadence = Cadence(clock, sleep)
    previous_problem = None
    with ThreadPoolExecutor(max_workers=1) as reader:
        try:
            while True:
                pending = reader.submit(read_or_reason, read)
                while (
                    cadence.moving
                    and not wait([pending], timeout=max(0, cadence.next_frame - clock())).done
                ):
                    cadence.frame(display, playback)
                status, problem = pending.result()
                if problem != previous_problem:
                    log(f"printer status unavailable ({problem})" if problem else "printer back")
                    previous_problem = problem
                cadence.refresh(display, playback, status)
        finally:
            with STOP.held_off():
                display.clear()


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
