# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Read printer state independently of the animation cadence. Skip missed frames."""

from collections.abc import Callable

from border import BorderPainter
from filament import Filament
from message_strip import message_visible, visible_frame
from printer_state import TOOL_INDEX, BorderDecision, PrinterStatus
from restore_record import RestoreRecord
from ring import CYCLE_SECONDS
from screen_test import Preview, Step, steps_for
from settings import Settings, load_settings

FRAME_SECONDS = 1 / 30
PRINT_SECONDS = 0.1
STATIC_SECONDS = 0.25
IDLE_SECONDS = 1.0
TRAVEL_HOLD = 0.16
# The longest observed interval from drop to confirmed grip was 2.564 seconds.
SWAP_WINDOW = 3.0
# A stopped U1 reported a residual +8.88e-16 mm/s for several minutes.
FLOW_EPSILON = 1e-6
CHAMBER_PREHEAT = 3
FLOW_CALIBRATION = (320, 321, 322, 323)


class Playback:
    def __init__(self, settings: Callable[[], Settings] = load_settings) -> None:
        self.settings = settings
        self.options = Settings()
        self.preview = Preview()
        self.decision = BorderDecision()
        self.last_flow = float("-inf")
        self.calibrating = False
        self.visible: Step | None = None
        self.swap_until = float("-inf")

    def _stop_motion(self) -> None:
        self.last_flow = float("-inf")
        self.calibrating = False

    def _moving(self, status: PrinterStatus, now: float) -> bool:
        if (
            status.print_state == "paused"
            or self.options.disabled
            or status.action == CHAMBER_PREHEAT
            or status.active_extruder != status.mounted
        ):
            self._stop_motion()
            return False
        calibrating = status.action == FLOW_CALIBRATION[TOOL_INDEX[status.active_extruder]]
        forward = status.extruder_velocity > FLOW_EPSILON
        # Calibration starts with heating. Hold motion across gaps only after flow begins.
        self.calibrating = calibrating and (self.calibrating or forward)
        if forward:
            self.last_flow = now
        return self.calibrating or now - self.last_flow < TRAVEL_HOLD

    def update(self, status: PrinterStatus | None, now: float) -> float:
        previous = self.decision.lit_extruder
        rgb = self.decision.border_rgb(status)
        if status and previous and not status.mounted:
            self.swap_until = now + SWAP_WINDOW
        requested = self.preview.requested(status)
        if status and (requested or (rgb and previous != self.decision.lit_extruder)):
            self.options = self.settings()
        if status and requested:
            self.preview.steps = steps_for(status, self.options)
            self.preview.started = now
        self.visible = self.preview.current(now)
        if self.visible or previous != self.decision.lit_extruder:
            self._stop_motion()
        if not self.visible and status and rgb:
            self.visible = Step(None, rgb, self.options.style, self._moving(status, now))
        return self._poll_interval(now)

    def _poll_interval(self, now: float) -> float:
        if self.visible is None and now < self.swap_until:
            return PRINT_SECONDS
        if self.decision.printing and not self.options.disabled:
            return PRINT_SECONDS
        return STATIC_SECONDS if self.visible or self.decision.printing else IDLE_SECONDS


class Display:
    def __init__(self, painter: BorderPainter, record: RestoreRecord) -> None:
        self.painter = painter
        self.record = record
        self.key: object = None
        self.phase = 0.0
        self.last_frame: float | None = None
        self.pixels: list[bytes] = []
        self.strand: Filament
        self.message = False

    def clear(self) -> None:
        if self.key is not None:
            self.painter.restore()
            self.record.clear()
            self.key = None

    def repair(self, playback: Playback, now: float) -> None:
        # Inspect cached spans only. A quiet screen needs no frame, write or journal update.
        if self.message != message_visible(self.painter.screen) or self.painter.overwritten():
            self.render(playback, now)

    def render(self, playback: Playback, now: float) -> None:
        step = playback.visible
        if not step:
            self.clear()
            return
        size = playback.options.thickness
        run = playback.preview.presses if step.label else None
        key = (step.style, size, step.rgb, step.label, playback.options.disabled, run)
        if self.key != key:
            self.key = key
            self.strand = Filament(step.style, size, step.rgb, step.label)
            self.phase = 0.0
            self.last_frame = None
            self.pixels = []
        if step.moving:
            elapsed = now - self.last_frame if self.last_frame is not None else 0.0
            self.phase = (
                self.phase + elapsed * playback.options.speed / CYCLE_SECONDS[step.style]
            ) % 1
            self.pixels = self.strand.frame(self.phase)
        elif not self.pixels:
            self.pixels = self.strand.frame(None)
        self.last_frame = now if step.moving else None
        message, spans, pixels = visible_frame(self.painter.screen, self.strand, self.pixels)
        self.painter.draw((key, message), spans, pixels)
        self.message = message
