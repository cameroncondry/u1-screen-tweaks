"""Status checks must not introduce a long frame every quarter second."""

from pathlib import Path

import pytest
from border import BorderPainter
from playback import Display, Playback
from printer_state import PrinterStatus
from restore_record import RestoreRecord
from tool_color_border import serve


def test_motion_preview_keeps_one_clock_across_polls(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, screen: bytearray
) -> None:
    stamp = 0.0
    frames: list[float] = []
    reads = 0

    def sleep(delay: float) -> None:
        nonlocal stamp
        stamp += delay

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
        serve(BorderPainter(screen), RestoreRecord(tmp_path / "record"), read, sleep, lambda: stamp)
    assert len(frames) in (37, 38)
    assert max(after - before for before, after in zip(frames, frames[1:])) < 0.034
