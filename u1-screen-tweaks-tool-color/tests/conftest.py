# SPDX-FileCopyrightText: Copyright (C) 2026 Cameron Condry
# SPDX-License-Identifier: AGPL-3.0-or-later
import sys
from pathlib import Path

import pytest

BIN_DIR = Path(__file__).resolve().parent.parent / "files" / "bin"
sys.path.append(str(BIN_DIR))

from framebuffer import ROW_STRIDE, SCREEN_HEIGHT  # noqa: E402


@pytest.fixture
def screen() -> bytearray:
    """A fake framebuffer whose bytes differ from their neighbors, so a misplaced write shows."""
    return bytearray(index % 251 for index in range(SCREEN_HEIGHT * ROW_STRIDE))
