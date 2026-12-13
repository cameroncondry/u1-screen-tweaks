"""Native messages take precedence over both test and print frames."""

from pathlib import Path

import pytest
from border import BorderPainter
from framebuffer import ROW_STRIDE, SCREEN_HEIGHT
from playback import Display, Playback
from restore_record import RestoreRecord
from screen_test import Step

MESSAGE_START = 295 * ROW_STRIDE


@pytest.mark.parametrize(("gray", "label", "moving"), [(14, "T0", True), (8, None, False)])
def test_message_interrupts_and_releases_only_the_lower_edge(
    tmp_path: Path, gray: int, label: str | None, moving: bool
) -> None:
    screen = bytearray(ROW_STRIDE * SCREEN_HEIGHT)
    display = Display(BorderPainter(screen), RestoreRecord(tmp_path / "record"))
    playback = Playback()
    playback.visible = Step(label, bytes.fromhex("009639"), "thread", moving)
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
