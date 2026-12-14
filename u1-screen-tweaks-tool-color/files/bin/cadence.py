"""Keep one frame clock across printer reads, including fractional-frame poll periods."""

from collections.abc import Callable
from concurrent.futures import Future, wait

from playback import FRAME_SECONDS, Display, Playback
from printer_state import PrinterStatus

MAX_VISIBLE_AGE = 1.0
REPAIR_SECONDS = 1 / 60
Reading = tuple[PrinterStatus | None, str | None]


class Cadence:
    def __init__(self, clock: Callable[[], float], sleep: Callable[[float], None]) -> None:
        self.clock = clock
        self.sleep = sleep
        self.moving = False
        self.next_frame = 0.0
        self.valid_until = float("inf")
        self.preview_until = float("inf")

    def _expire(self, display: Display) -> None:
        display.clear()
        self.moving = False
        self.next_frame = float("inf")
        self.preview_until = float("inf")

    def receive(self, pending: Future[Reading], display: Display, playback: Playback) -> Reading:
        """Keep one read in flight. A late response cannot resurrect an expired frame."""
        deadline = min(self.valid_until, self.clock() + MAX_VISIBLE_AGE)
        while True:
            now = self.clock()
            if now >= deadline:
                self._expire(display)
                pending.result()
                return None, "stale status"
            if pending.done():
                return pending.result()
            if now >= self.preview_until:
                self._expire(display)
            target = min(
                deadline,
                self.preview_until,
                self.next_frame if display.key is not None else float("inf"),
            )
            timeout = max(0, target - now)
            if wait([pending], timeout=timeout).done:
                continue
            if display.key is not None and self.clock() < min(deadline, self.preview_until):
                self.frame(display, playback)

    def frame(self, display: Display, playback: Playback) -> None:
        self.sleep(max(0, self.next_frame - self.clock()))
        now = self.clock()
        if now >= min(self.valid_until, self.preview_until):
            self._expire(display)
            return
        if self.moving:
            display.render(playback, now)
            interval = FRAME_SECONDS
        else:
            display.repair(playback, now)
            interval = REPAIR_SECONDS
        # Drop missed slots instead of painting a burst of obsolete frames.
        slots = 1 + int(max(0, now - self.next_frame) / interval)
        self.next_frame += slots * interval

    def refresh(self, display: Display, playback: Playback, status: PrinterStatus | None) -> None:
        now = self.clock()
        poll = now + playback.update(status, now)
        self.valid_until = now + MAX_VISIBLE_AGE if playback.visible else float("inf")
        self.preview_until = playback.preview.expires()
        poll = min(poll, self.preview_until)
        if not playback.visible or not playback.visible.moving:
            self.moving = False
            display.render(playback, now)
            self.next_frame = now + REPAIR_SECONDS if playback.visible else float("inf")
        elif not self.moving:
            self.next_frame = now
            self.moving = True
        while self.next_frame < poll - 1e-6:
            self.frame(display, playback)
        self.sleep(max(0, poll - self.clock()))
