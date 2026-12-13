# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Read the choices Bespok3d saves next to the installed manifest."""

import json
from dataclasses import dataclass
from pathlib import Path

USER_VARS = Path(__file__).resolve().parents[2] / "user_vars.json"
STYLES = ("thread", "smooth", "loop", "spool")
SPEEDS = {"0.25x": 0.25, "1x": 1.0, "1.5x": 1.5}
MIN_THICKNESS = 2
MAX_THICKNESS = 6


@dataclass(frozen=True)
class Settings:
    disabled: bool = False
    thickness: int = 4
    style: str = "thread"
    speed: float = 1.0


def thickness_pixels(value: object) -> int:
    """Bespok3d can save numbers as strings. Never round a fraction into a valid size."""
    try:
        pixels = int(str(value))
    except ValueError:
        return Settings.thickness
    return pixels if MIN_THICKNESS <= pixels <= MAX_THICKNESS else Settings.thickness


def load_settings(path: Path = USER_VARS) -> Settings:
    """Use install defaults on first run. If saved choices are damaged, keep motion off."""
    try:
        choices = json.loads(path.read_bytes())
    except FileNotFoundError:
        return Settings()
    except (OSError, ValueError, RecursionError):
        return Settings(disabled=True)
    if not isinstance(choices, dict):
        return Settings(disabled=True)
    style = choices.get("TOOL_COLOR_STYLE")
    if style == "laydown":
        style = "smooth"
    toggle = choices.get("TOOL_COLOR_DISABLE_ANIMATIONS", Settings.disabled)
    return Settings(
        disabled=str(toggle).strip().lower() != "false",
        speed=SPEEDS.get(str(choices.get("TOOL_COLOR_SPEED")), Settings.speed),
        thickness=thickness_pixels(choices.get("TOOL_COLOR_THICKNESS")),
        style=style if style in STYLES else Settings.style,
    )
