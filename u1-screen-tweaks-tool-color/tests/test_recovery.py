from pathlib import Path

import pytest
from border import BorderPainter
from restore_record import RestoreRecord


@pytest.mark.parametrize("repaint", [True, False])
def test_native_alpha_survives_restore(screen: bytearray, repaint: bool) -> None:
    expected = screen.copy()
    painter = BorderPainter(screen)
    painter.draw("test", [(0, 4)], [bytes.fromhex("399600ff")])
    screen[3] = expected[3] = 100
    if repaint:
        painter.draw("test", [(0, 4)], [bytes.fromhex("399600ff")])
    painter.restore()
    assert screen[:4] == expected[:4]


@pytest.mark.parametrize("ranges", [b"[[1,5]]", b"[[0,1e999]]", b"[[0.0,4.0]]"])
def test_invalid_spans_cannot_touch_the_display(
    tmp_path: Path, screen: bytearray, ranges: bytes
) -> None:
    expected = screen.copy()
    record = RestoreRecord(tmp_path / "restore")
    start = 1 if ranges == b"[[1,5]]" else 0
    record.path.write_bytes(ranges + b"\n" + bytes(4) + screen[start : start + 4])
    assert record.recover(BorderPainter(screen))
    assert screen[:8] == expected[:8]


@pytest.mark.parametrize("written", [0, 4, 8])
def test_interrupted_frame_restores_both_generations(tmp_path: Path, written: int) -> None:
    screen = bytearray(range(12))
    record = RestoreRecord(tmp_path / "restore")
    painter = BorderPainter(screen, record.save)
    spans = [(0, 12)]
    painter.draw("print", spans, [b"blue" * 3])
    screen[4:8] = b"back"
    painter.draw("print", spans, [b"lime" * 3])
    previous = screen.copy()
    painter.draw("print", spans, [b"teal" * 3])
    screen[written:] = previous[written:]
    screen[8:] = b"last"
    assert record.recover(BorderPainter(screen))
    assert screen == bytes(range(4)) + b"backlast"


def test_torn_next_slot_still_recovers_the_last_frame(tmp_path: Path) -> None:
    screen = bytearray(range(8))
    record = RestoreRecord(tmp_path / "restore")
    painter = BorderPainter(screen, record.save)
    painter.draw("print", [(0, 8)], [b"blue" * 2])
    with record.path.open("r+b") as journal:
        journal.seek(record.first_slot)
        journal.write(b"torn")
    assert record.recover(BorderPainter(screen))
    assert screen == bytes(range(8))


def test_quiet_frame_needs_no_new_record() -> None:
    saves = []
    screen = bytearray(range(8))
    painter = BorderPainter(screen, lambda _: saves.append(bytes(screen)))
    painter.draw("print", [(0, 8)], [b"blue" * 2])
    painter.draw("print", [(0, 8)], [b"blue" * 2])
    assert saves == [bytes(range(8))]


@pytest.mark.parametrize("spans", [[(0, 8), (4, 8)], [(0, 6)], [(0, 12)]])
def test_invalid_geometry_is_rejected_before_paint(spans: list[tuple[int, int]]) -> None:
    screen = bytearray(range(8))
    with pytest.raises(ValueError):
        BorderPainter(screen).draw("test", spans, [bytes(8)])
    assert screen == bytes(range(8))


def test_native_redraw_during_journal_write_is_not_overwritten() -> None:
    screen = bytearray(range(8))

    def redraw(painter: BorderPainter) -> None:
        screen[:4] = b"menu"
        screen[7] = 200

    painter = BorderPainter(screen, redraw)
    painter.draw("print", [(0, 8)], [b"blue" * 2])
    assert screen == b"menublu\xc8"
    painter.restore()
    assert screen == b"menu\x04\x05\x06\xc8"
