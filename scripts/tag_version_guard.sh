#!/bin/sh
# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
# Passes only when the tag is plugin-<name>-v<version> for a plugin in this repo, at the exact
# version its manifest declares. The release is named from the manifest, so a mismatched tag would lie.
set -eu

release_tag="${1:-}"

for manifest in */manifest.json; do
    expected_tag="$(jq -r '"plugin-\(.name)-v\(.version)"' "$manifest")"
    if [ "$release_tag" = "$expected_tag" ]; then
        echo "'$release_tag' matches $manifest"
        exit 0
    fi
    echo "$manifest expects the tag '$expected_tag'" >&2
done

echo "'$release_tag' matches no plugin manifest in this repo" >&2
exit 1
