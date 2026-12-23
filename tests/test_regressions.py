"""Run the 66 regression checks from the event (tests/regressions/) under pytest.

Each check is a script that exits 0 when it passes. They were written during the
Buildathon, one or more per fix, and each failed on the code before its fix.
"""

from __future__ import annotations

import os
import subprocess
import sys

import pytest

from conftest import REPO

sys.path.insert(0, str(REPO / "tests" / "regressions"))
from run_checks import SUITE, TAKES_CHECKOUT  # noqa: E402


@pytest.mark.parametrize("name", SUITE)
def test_regression_check(name, source_root):
    command = [sys.executable, "-I", str(REPO / "tests" / "regressions" / f"{name}.py")]
    if name in TAKES_CHECKOUT:
        command.append(REPO.as_posix())
    done = subprocess.run(command, capture_output=True, text=True, cwd=REPO / "tests" / "regressions",
                          env={**os.environ, "BLAST_SOURCE": str(source_root)}, timeout=300)
    assert done.returncode == 0, (done.stdout + done.stderr)[-3000:]
