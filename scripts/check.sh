#!/usr/bin/env bash
# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
# This repo's gate: it must pass from the repo root with only the lib_bespok3d submodule checked out.
# Exits non-zero on any failure. Each plugin directory gets the same Python checks.
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# The shared gate helpers and detectors live in lib_bespok3d. This is the only line that knows where.
B3D_TOOLING="${B3D_TOOLING:-$REPO_ROOT/lib_bespok3d/tooling}"
if [ ! -f "$B3D_TOOLING/gate-lib.sh" ]; then
    echo "The lib_bespok3d submodule is not checked out. Run this once from the repo root:" >&2
    echo "  git submodule sync --recursive && git submodule update --init --recursive" >&2
    exit 1
fi

# shellcheck source=/dev/null
. "$B3D_TOOLING/gate-lib.sh"

cd "$REPO_ROOT" || exit 1

echo ""
echo "u1-screen-tweaks gate"

b3d_python_tools

# Scope every detector to what this repo authors. The submodule gates itself, and the dev branch of
# lib_bespok3d (2026-12-07) no longer prunes itself from a shellcheck walk of the repo root.
authored_dirs=("$REPO_ROOT/scripts")
for plugin_dir in "$REPO_ROOT"/*/; do
    [ -f "$plugin_dir/manifest.json" ] || continue
    plugin_name="$(basename "$plugin_dir")"
    authored_dirs+=("$plugin_dir")
    run_check "$plugin_name pytest" pytest_in_dir "$plugin_dir" tests
    run_check "$plugin_name ruff" ruff_in_dir "$plugin_dir" files/bin tests
    run_check "$plugin_name mypy" mypy_in_dir "$plugin_dir" files/bin tests
done

release_trigger_check "$REPO_ROOT"
manifest_origin_check "$REPO_ROOT"
workflow_pinning_check "$REPO_ROOT"
em_dash_check "$REPO_ROOT" --suffix .yml --suffix .conf --suffix .tmpl
shellcheck_repo "${authored_dirs[@]}"

gate_summary || exit 1
