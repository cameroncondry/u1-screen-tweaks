# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Promises that would otherwise only fail after an install on a printer."""

import json
import stat
from pathlib import Path

PLUGIN_DIR = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((PLUGIN_DIR / "manifest.json").read_text())
STRAY_NAMES = {"__pycache__", ".DS_Store"}


def test_the_service_runs_a_shipped_script_on_the_system_python() -> None:
    (service,) = MANIFEST["install"]["service"]
    assert service["command"] == "/usr/bin/python3"
    installed_prefix = f"$BESPOK3D_PLUGINS/{MANIFEST['name']}/"
    script = service["args"][-1].removeprefix(installed_prefix)
    assert (PLUGIN_DIR / script).is_file()


def test_the_manifest_asks_only_for_what_it_uses() -> None:
    assert MANIFEST["name"] == PLUGIN_DIR.name
    assert MANIFEST["permissions"] == ["klipper-config", "managed-service", "restart"]
    assert MANIFEST["install"]["restart"] == ["klipper"]
    assert MANIFEST["publisher"] == "PLACEHOLDER"
    assert MANIFEST["files"] == []
    assert (PLUGIN_DIR / MANIFEST["changelog"]).is_file()


def test_nothing_stray_ships_and_modes_are_allowed() -> None:
    for shipped in (PLUGIN_DIR / "files").rglob("*"):
        assert shipped.name not in STRAY_NAMES and shipped.suffix != ".pyc", shipped
        if shipped.is_file():
            assert stat.S_IMODE(shipped.stat().st_mode) in (0o644, 0o755), shipped
