"""Native messages take precedence over both test and print frames."""

from pathlib import Path
from typing import Any

import pytest
from border import BorderPainter
from framebuffer import ROW_STRIDE, SCREEN_HEIGHT
from playback import Display, Playback
from restore_record import RestoreRecord
from screen_test import Step

MESSAGE_START = 295 * ROW_STRIDE


@pytest.mark.parametrize(
    ("gray", "label", "moving", "style", "color"),
    [
        (14, "T0", True, "thread", "009639"),
        (8, None, False, "thread", "009639"),
        (8, None, True, "smooth", "000000"),
        (14, None, True, "smooth", "000000"),
        (8, "T0", False, "loop", "080808"),
        (14, None, False, "thread", "0e0e0e"),
    ],
)
def test_message_interrupts_and_releases_only_the_lower_edge(
    tmp_path: Path, gray: int, label: str | None, moving: bool, style: str, color: str
) -> None:
    screen = bytearray(ROW_STRIDE * SCREEN_HEIGHT)
    display = Display(BorderPainter(screen), RestoreRecord(tmp_path / "record"))
    playback = Playback()
    playback.visible = Step(label, bytes.fromhex(color), style, moving)
    display.render(playback, 0.0)
    assert any(screen[MESSAGE_START:])

    message = bytes([gray, gray, gray, 255]) * (480 * 25)
    screen[MESSAGE_START:] = message
    display.render(playback, 0.1)
    assert screen[MESSAGE_START:] == message
    for (start, end), pixels in zip(display.strand.spans, display.pixels, strict=True):
        if end <= MESSAGE_START:
            assert screen[start:end:4] == pixels[::4]

    screen[MESSAGE_START:] = bytes(len(message))
    display.render(playback, 0.2)
    assert any(screen[MESSAGE_START:])
    display.clear()
    assert not any(screen)


@pytest.mark.parametrize(
    ("colors", "active"),
    [
        (["000000", "000000", "000000"], False),
        (["080808", "000000", "080808"], True),
        (["000000", "0E0E0E", "000000"], False),
        (["009639", "009639", "009639"], False),
        (["020202", "030303", "040404"], False),
    ],
)
def test_probe_ignores_alpha_and_unrelated_colors(colors: list[str], active: bool) -> None:
    from message_strip import message_visible

    screen = bytearray(ROW_STRIDE * SCREEN_HEIGHT)
    for row, color in zip((295, 307, 319), colors, strict=True):
        start = (row + 1) * ROW_STRIDE - 4
        screen[start : start + 4] = bytes.fromhex(color) + bytes([row % 256])
    assert message_visible(screen) is active


class TracedScreen(bytearray):
    top_writes = 0

    def __setitem__(self, key: Any, value: Any) -> None:
        if key.start < MESSAGE_START:
            self.top_writes += 1
        super().__setitem__(key, value)


@pytest.mark.parametrize("restart", ["during takeover", "message up", "message gone"])
def test_strip_changes_keep_static_edge_and_badge(tmp_path: Path, restart: str) -> None:
    screen = TracedScreen(ROW_STRIDE * SCREEN_HEIGHT)
    record = RestoreRecord(tmp_path / "restore")
    display = Display(BorderPainter(screen, record.save), record)
    playback = Playback()
    playback.visible = Step("T0", bytes.fromhex("080808"), "loop", False)
    display.render(playback, 0.0)
    assert screen.top_writes > 0
    screen.top_writes = 0
    # Even a partial native redraw can trigger the top and middle probes.
    message = bytes([8, 8, 8, 213]) * (480 * 23)
    screen[MESSAGE_START : MESSAGE_START + len(message)] = message
    if restart != "during takeover":
        display.render(playback, 0.1)
    if restart == "message gone":
        message = bytes(ROW_STRIDE * 23)
        screen[MESSAGE_START : MESSAGE_START + len(message)] = message
        display.render(playback, 0.2)
    assert screen.top_writes == 0
    assert record.recover(BorderPainter(screen))
    assert not any(screen[:MESSAGE_START])
    assert screen[MESSAGE_START:] == message + bytes(ROW_STRIDE * 2)
