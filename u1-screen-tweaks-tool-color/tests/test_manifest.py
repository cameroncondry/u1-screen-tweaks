# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Promises that would otherwise only fail after an install on a printer."""

import json
import os
import re
import stat
import subprocess
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

PLUGIN_DIR = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((PLUGIN_DIR / "manifest.json").read_text())
REPO_ROOT = PLUGIN_DIR.parent
BUILDER = REPO_ROOT / "node_modules/.bin/b3-builder"
PAYLOAD_PATTERNS = ("files/bin/*.py", "files/cfg/klipper/*.cfg", "doc/*.md")


def test_the_service_runs_a_shipped_script_on_the_system_python() -> None:
    (service,) = MANIFEST["install"]["service"]
    assert service["command"] == "/usr/bin/python3"
    assert service["name"] == MANIFEST["name"]
    assert service["autostart"] is True
    assert service["runas"] == "root"
    script = "files/bin/tool_color_border.py"
    assert service["args"] == ["-u", f"$BESPOK3D_PLUGINS/{MANIFEST['name']}/{script}"]
    assert (PLUGIN_DIR / script).is_file()


def test_the_manifest_asks_only_for_what_it_uses() -> None:
    assert MANIFEST["name"] == PLUGIN_DIR.name
    assert MANIFEST["permissions"] == ["klipper-config", "managed-service", "restart"]
    assert MANIFEST["install"]["restart"] == ["klipper"]
    assert MANIFEST["publisher"] == "PLACEHOLDER"
    assert MANIFEST["files"] == []
    assert (PLUGIN_DIR / MANIFEST["changelog"]).is_file()


def build_unsigned(output: Path) -> Path:
    assert BUILDER.is_file(), "Run npm ci --ignore-scripts from the repository root"
    pins = json.loads((REPO_ROOT / "package.json").read_text())["devDependencies"]
    package = json.loads((REPO_ROOT / "node_modules/@bespok3d/builder/package.json").read_text())
    assert package["version"] == pins["@bespok3d/builder"], "Run npm ci --ignore-scripts"
    version = MANIFEST["version"]
    kind = "prerelease" if version.endswith("-pre") or "-pre." in version else "live"
    # Pass only the executable search path. The builder must never inherit signing credentials.
    subprocess.run(
        [
            BUILDER,
            "build",
            "--source",
            PLUGIN_DIR,
            "--out",
            output,
            "--atom-repo",
            "cameroncondry/u1-screen-tweaks",
            "--release-kind",
            kind,
        ],
        env={"PATH": os.environ["PATH"]},
        check=True,
    )
    return output / f"{MANIFEST['name']}-{version}.b3"


def test_unsigned_archive_matches_the_reviewed_plugin(tmp_path: Path) -> None:
    expected = {
        path.relative_to(PLUGIN_DIR).as_posix(): path
        for pattern in PAYLOAD_PATTERNS
        for path in PLUGIN_DIR.glob(pattern)
    }
    package = build_unsigned(tmp_path)
    (registration,) = tmp_path.glob("*.atom.json")
    atom = json.loads(registration.read_text())
    assert atom["declares_root"] is True and atom["runas_classes"] == ["root"]
    assert atom["min_daemon_version"] == MANIFEST["min_daemon_version"] == "0.16.0"
    assert atom["channel"] == MANIFEST["channel"] == "experiment"
    assert atom["version"] == MANIFEST["version"]
    assert atom["name"] == MANIFEST["name"]
    assert atom["download_url"] == package.name
    with ZipFile(package) as archive:
        assert sorted(archive.namelist()) == sorted([*expected, "manifest.json"])
        packed = json.loads(archive.read("manifest.json"))
        assert re.fullmatch("[0-9a-f]{64}", packed.pop("fingerprint"))
        entries = packed.pop("files")
        assert {**packed, "files": []} == MANIFEST
        assert sorted(entry["path"] for entry in entries) == sorted(expected)
        for entry in entries:
            source = expected[entry["path"]]
            mode = stat.S_IMODE(source.stat().st_mode)
            assert mode in (0o644, 0o755) and entry["mode"] == format(mode, "o")
            payload = archive.read(entry["path"])
            assert payload == source.read_bytes()
            assert sha256(payload).hexdigest() == entry["sha256"]
