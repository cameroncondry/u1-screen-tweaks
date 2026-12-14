"""Replay startup signals and exercise calibration transitions without printer access."""

from dataclasses import replace

from playback import Playback
from printer_state import PrinterStatus
from screen_test import Step
from settings import Settings

MOUNTED = PrinterStatus(
    "printing", "extruder", 0, ["009639FF", "000000FF"], [True] * 2, mounted="extruder"
)
RESIDUE = 8.881784197001252e-16


def test_mount_flow_pause_and_dock() -> None:
    playback = Playback()
    for now, (status, expected) in enumerate(
        [
            (MOUNTED, "steady"),
            (replace(MOUNTED, action=134, extruder_velocity=6), "moving"),
            (replace(MOUNTED, action=3, extruder_velocity=RESIDUE), "steady"),
            (replace(MOUNTED, action=257, extruder_velocity=RESIDUE), "steady"),
            (replace(MOUNTED, print_state="paused", extruder_velocity=1), "steady"),
            (replace(MOUNTED, mounted=None, extruder_velocity=2), "off"),
            (replace(MOUNTED, mounted="extruder1", extruder_velocity=3), "steady"),
            (replace(MOUNTED, print_state="complete"), "steady"),
            (replace(MOUNTED, print_state="complete", mounted=None), "off"),
            (None, "off"),
        ]
    ):
        playback.update(status, now)
        step = playback.visible
        assert ("off" if not step else "moving" if step.moving else "steady") == expected
        if status and status.mounted == "extruder1":
            assert step and step.rgb == bytes(3)


def test_calibration_holds_across_strokes_only_after_real_flow() -> None:
    for disabled in (True, False):
        playback = Playback(lambda: Settings(disabled=disabled))
        for now, (action, flow, moving) in enumerate(
            [
                (320, 0, False),
                (320, 1, True),
                (320, RESIDUE, True),
                (320, -2, True),
                (321, 0, False),
                (320, 0, False),
                (320, 1, True),
                (0, 0, False),
            ]
        ):
            playback.update(replace(MOUNTED, action=action, extruder_velocity=flow), now)
            assert playback.visible and playback.visible.moving == (moving and not disabled)


def test_manual_cleaning_and_feed_then_return_from_preview() -> None:
    playback = Playback()
    idle = replace(MOUNTED, print_state="standby", mounted="extruder1", active_extruder="extruder1")
    pressed = replace(idle, test_name="motion:thread", test_presses=1)
    steady = Step(None, bytes(3), "thread", False)
    for now, reading, expected in [
        (0, idle, steady),
        (1, replace(idle, extruder_velocity=0.5), steady._replace(moving=True)),
        (1.25, replace(idle, extruder_velocity=RESIDUE), steady),
        (2, pressed, Step("T0", bytes.fromhex("009639"), "thread", True)),
        (8, pressed, steady),
        (9, replace(pressed, mounted=None), None),
    ]:
        playback.update(reading, now)
        assert playback.visible == expected
