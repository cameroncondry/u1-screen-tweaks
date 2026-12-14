"""Simulate the stock controls repainting the panel underneath a steady strand."""

from dataclasses import replace
from unittest.mock import Mock

import pytest
from border import BorderPainter
from cadence import Cadence
from filament import Filament
from framebuffer import ROW_STRIDE
from playback import Display, Playback
from printer_state import PrinterStatus
from screen_test import Step
from settings import Settings

MOUNTED = PrinterStatus(
    "standby", "extruder", 0, ["009639FF", "000000FF"], [True, True], mounted="extruder"
)
BODY = 52 * ROW_STRIDE
EDGE = 160 * ROW_STRIDE


class Controls:
    def __init__(self, screen: bytearray) -> None:
        self.screen = screen
        self.now = 0.0
        self.redraws = [0.003, 0.289, 0.543, 0.773]
        self.erased_at: float | None = None
        self.repairs: list[float] = []

    def advance(self, delay: float) -> None:
        if self.erased_at is not None and self.screen[EDGE : EDGE + 3] != bytes(3):
            self.repairs.append(self.now - self.erased_at)
            self.erased_at = None
        self.now += delay
        if self.redraws and self.redraws[0] <= self.now:
            self.erased_at = self.redraws.pop(0)
            self.screen[BODY:] = bytes(len(self.screen) - BODY)


@pytest.mark.parametrize("disabled", [False, True])
def test_four_body_redraws_recover_between_printer_reads(
    screen: bytearray, disabled: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    stock = Controls(screen)
    record = Mock()
    playback = Playback(lambda: Settings(disabled=disabled))
    display = Display(BorderPainter(screen, record.save), record)
    cadence = Cadence(lambda: stock.now, stock.advance)
    cadence.refresh(display, playback, MOUNTED)
    header = bytes(screen[:BODY])
    # A steady strand must reuse its rendered pixels, even when the UI overwrites it.
    monkeypatch.setattr(Filament, "frame", Mock(side_effect=AssertionError("unexpected animation")))
    for _ in range(4):
        cadence.refresh(display, playback, MOUNTED)
    assert len(stock.repairs) == 4
    assert max(stock.repairs) <= 0.017
    assert header == screen[:BODY]
    assert record.save.call_count == 5
    assert display.last_frame is None


def test_dock_clears_immediately_but_next_pickup_does_not_wait_a_second() -> None:
    playback = Playback()
    docked = replace(MOUNTED, mounted=None)
    assert playback.update(docked, 0) == 1
    playback.update(MOUNTED, 1)
    assert playback.update(docked, 2) == pytest.approx(0.1)
    assert playback.visible is None
    assert playback.update(docked, 4.6) == pytest.approx(0.1)
    assert playback.update(docked, 5.5) == 1
    playback.update(replace(MOUNTED, mounted="extruder1"), 6)
    assert playback.visible == Step(None, bytes(3), "thread", False)


@pytest.mark.parametrize("flow", [0.0, 1.0])
def test_delayed_wake_cannot_repaint_stale_tool(flow: float) -> None:
    panel = bytearray(320 * ROW_STRIDE)
    stamp = 0.0

    def delayed_wake(delay: float) -> None:
        nonlocal stamp
        if delay > 0:
            stamp = 1.01
            panel[:] = bytes(len(panel))

    display = Display(BorderPainter(panel), Mock())
    cadence = Cadence(lambda: stamp, delayed_wake)
    cadence.refresh(display, Playback(), replace(MOUNTED, extruder_velocity=flow))
    assert not any(panel)
    assert display.key is None
    assert not cadence.moving
