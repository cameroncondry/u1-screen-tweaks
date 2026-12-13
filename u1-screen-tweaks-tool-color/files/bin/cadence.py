"""Keep one frame clock across printer reads, including fractional-frame poll periods."""

from collections.abc import Callable

from playback import FRAME_SECONDS, Display, Playback
from printer_state import PrinterStatus


class Cadence:
    def __init__(self, clock: Callable[[], float], sleep: Callable[[float], None]) -> None:
        self.clock = clock
        self.sleep = sleep
        self.moving = False
        self.next_frame = 0.0

    def frame(self, display: Display, playback: Playback) -> None:
        self.sleep(max(0, self.next_frame - self.clock()))
        now = self.clock()
        display.render(playback, now)
        # Drop missed slots instead of painting a burst of obsolete frames.
        slots = 1 + int(max(0, now - self.next_frame) / FRAME_SECONDS)
        self.next_frame += slots * FRAME_SECONDS

    def refresh(self, display: Display, playback: Playback, status: PrinterStatus | None) -> None:
        now = self.clock()
        poll = now + playback.update(status, now)
        if not playback.visible or not playback.visible.moving:
            self.moving = False
            display.render(playback, now)
            self.sleep(max(0, poll - self.clock()))
            return
        if not self.moving:
            self.next_frame = now
        self.moving = True
        while self.next_frame < poll - 1e-6:
            self.frame(display, playback)
        self.sleep(max(0, poll - self.clock()))
