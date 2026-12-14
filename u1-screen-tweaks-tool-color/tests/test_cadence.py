"""Status checks must not introduce a long frame every quarter second."""

from concurrent.futures import Future
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest
from border import BorderPainter
from cadence import Cadence, Reading
from playback import Display, Playback
from printer_state import PrinterStatus
from restore_record import RestoreRecord
from tool_color_border import serve


class SimulatedClock:
    def __init__(self) -> None:
        self.stamp = 0.0

    def advance(self, delay: float) -> None:
        self.stamp += delay

    def now(self) -> float:
        return self.stamp


def test_motion_preview_keeps_one_clock_across_polls(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, screen: bytearray
) -> None:
    clock = SimulatedClock()
    frames: list[float] = []
    reads = 0

    def read() -> PrinterStatus:
        nonlocal reads
        reads += 1
        if reads == 7:
            raise StopIteration
        return PrinterStatus(
            "standby", "extruder", 0, ["009639FF"], [True], int(reads > 1), "motion:thread"
        )

    def render(display: Display, playback: Playback, now: float) -> None:
        if playback.visible:
            frames.append(now)
            display.last_frame = now

    monkeypatch.setattr(Display, "render", render)
    with pytest.raises(StopIteration):
        serve(
            BorderPainter(screen),
            RestoreRecord(tmp_path / "record"),
            read,
            clock.advance,
            clock.now,
        )
    assert len(frames) in (37, 38)
    assert max(after - before for before, after in zip(frames, frames[1:])) < 0.034


@pytest.mark.parametrize("mode", ["motion", "static"])
def test_late_read_does_not_extend_last_step(
    mode: str, monkeypatch: pytest.MonkeyPatch, screen: bytearray, tmp_path: Path
) -> None:

    clock = SimulatedClock()

    original = bytes(screen)
    playback = Playback()
    display = Display(BorderPainter(screen), RestoreRecord(tmp_path / "record"))
    cadence = Cadence(clock.now, clock.advance)
    status = PrinterStatus("standby", "extruder", 0, ["009639FF"], [True])
    playback.update(status, 0)
    playback.update(replace(status, test_presses=1, test_name=mode + ":thread"), 0)
    clock.advance(2.65)
    cadence.refresh(display, playback, replace(status, test_presses=1))
    assert screen != original
    pending: Future[Reading] = Future()
    deadlines: list[float] = []

    def stall(futures: object, timeout: float) -> SimpleNamespace:
        clock.advance(timeout)
        if clock.now() >= 3:
            deadlines.append(clock.now())
        if clock.now() > 3:
            assert screen == original
            monkeypatch.setattr(pending, "result", lambda: (status, None))
        return SimpleNamespace(done=False)

    monkeypatch.setattr("cadence.wait", stall)
    assert cadence.receive(pending, display, playback) == (None, "stale status")
    assert screen == original
    assert deadlines == pytest.approx([3.0, 3.65])


@pytest.mark.parametrize("ready", [True, False])
def test_expired_result_cannot_relight_the_border(
    ready: bool, screen: bytearray, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = SimulatedClock()
    cadence = Cadence(clock.now, clock.advance)
    playback = Playback()
    display = Display(BorderPainter(screen), RestoreRecord(tmp_path / "record"))
    original = bytes(screen)
    status = PrinterStatus("standby", "extruder", 0, ["009639FF"], [True], mounted="extruder")
    cadence.refresh(display, playback, status)
    assert screen != original
    pending: Future[Reading] = Future()

    def finish(futures: object, timeout: float) -> SimpleNamespace:
        # The wait wakes after the status deadline, even if a repair was scheduled first.
        clock.advance(cadence.valid_until - clock.now() + 0.01)
        pending.set_result((status, None))
        return SimpleNamespace(done=True)

    if ready:
        finish([pending], cadence.valid_until - clock.now())
    monkeypatch.setattr("cadence.wait", finish)
    assert cadence.receive(pending, display, playback) == (None, "stale status")
    assert screen == original
