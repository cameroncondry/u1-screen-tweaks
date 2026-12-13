# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The desktop app and the screen service must agree on the available choices."""

import json
from pathlib import Path

import pytest
from settings import STYLES, USER_VARS, Settings, load_settings


def test_install_defaults_match_a_printer_without_saved_choices(tmp_path: Path) -> None:
    plugin = Path(__file__).resolve().parents[1]
    assert USER_VARS == plugin / "user_vars.json"
    fields = json.loads((plugin / "manifest.json").read_text())["config"]
    assert all(field["scope"] == "printer" and field["userEditable"] for field in fields)
    assert {field["key"]: field["type"] for field in fields} == {
        "TOOL_COLOR_STYLE": "select",
        "TOOL_COLOR_SPEED": "select",
        "TOOL_COLOR_THICKNESS": "number",
        "TOOL_COLOR_DISABLE_ANIMATIONS": "toggle",
    }
    assert next(field["options"] for field in fields if field["key"] == "TOOL_COLOR_STYLE") == list(
        STYLES
    )
    saved = tmp_path / "user_vars.json"
    assert load_settings(saved) == Settings()
    defaults = {field["key"]: field["default"] for field in fields}
    saved.write_text(json.dumps(defaults))
    assert load_settings(saved) == Settings(False, 4, "thread")


@pytest.mark.parametrize(
    ("toggle", "width", "design", "expected"),
    [
        ("true", "2", "loop", Settings(True, 2, "loop")),
        (True, 6, "thread", Settings(True, 6, "thread")),
        ("false", 1, "spool", Settings(False, 4, "spool")),
        (False, 7, "layers", Settings()),
        (False, 4, "laydown", Settings(style="smooth")),
        (False, 4, "smooth", Settings(style="smooth")),
        (True, 3.5, ["unknown"], Settings(True)),
        ("invalid", None, "missing", Settings(True)),
    ],
)
def test_each_choice_is_checked_separately(
    tmp_path: Path, toggle: object, width: object, design: object, expected: Settings
) -> None:
    saved = tmp_path / "user_vars.json"
    choices = {
        "TOOL_COLOR_DISABLE_ANIMATIONS": toggle,
        "TOOL_COLOR_THICKNESS": width,
        "TOOL_COLOR_STYLE": design,
    }
    saved.write_text(json.dumps(choices))
    assert load_settings(saved) == expected


@pytest.mark.parametrize("broken", [b"{", b"[]", b"\xff"])
def test_unreadable_choices_keep_motion_off(tmp_path: Path, broken: bytes) -> None:
    saved = tmp_path / "user_vars.json"
    saved.write_bytes(broken)
    assert load_settings(saved) == Settings(disabled=True)


@pytest.mark.parametrize(
    "label,speed", [("0.25x", 0.25), ("1x", 1.0), ("1.5x", 1.5), ("unknown", 1.0)]
)
def test_speed_changes_distance_without_changing_poll_rate(
    tmp_path: Path, label: str, speed: float
) -> None:
    from border import BorderPainter
    from playback import Display, Playback
    from printer_state import PrinterStatus
    from restore_record import RestoreRecord

    plugin = Path(__file__).resolve().parents[1]
    fields = json.loads((plugin / "manifest.json").read_text())["config"]
    field = next(field for field in fields if field["key"] == "TOOL_COLOR_SPEED")
    assert field["options"] == ["0.25x", "1x", "1.5x"] and field["default"] == "1x"
    saved = tmp_path / "user_vars.json"
    saved.write_text(json.dumps({field["key"]: label}))
    playback = Playback(lambda: load_settings(saved))
    display = Display(BorderPainter(bytearray(614400)), RestoreRecord(tmp_path / "record"))
    status = PrinterStatus("printing", "extruder", 1, ["009639FF"], [True], mounted="extruder")
    for now in (0.0, 0.1):
        assert playback.update(status, now) == 0.1
        display.render(playback, now)
    assert display.phase == pytest.approx(0.1 * speed / 1.6)
