#!/usr/bin/env bash
# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
# The gate uses the shared npm tooling and builder pinned in package.json.
# Exits non-zero on any failure. Each plugin directory gets the same Python checks.
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT" || exit 1

# The upstream helper rejects an installation that predates a pin change.
if ! B3D_TOOLING="$(node_modules/.bin/b3d-tooling-path)" || [ ! -f "$B3D_TOOLING/gate-lib.sh" ]; then
    echo "Run npm ci --ignore-scripts from the repository root, then try again." >&2
    exit 1
fi

# shellcheck source=/dev/null
. "$B3D_TOOLING/gate-lib.sh"

echo ""
echo "u1-screen-tweaks gate"

b3d_python_tools

# Keep scratch, notes and the shared tooling out of the authored file checks.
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
em_dash_check "${authored_dirs[@]}" .github ./*.md .gitignore LICENSE package*.json \
    --suffix .cfg --suffix .yml --suffix .yaml --suffix .conf --suffix .tmpl
shellcheck_repo "${authored_dirs[@]}"

gate_summary || exit 1
