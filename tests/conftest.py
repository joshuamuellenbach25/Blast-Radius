"""Shared setup for the tests.

The analysis tests read sqlglot at the pinned commit. Fetch it once with
    python tools/fetch_sqlglot.py /tmp/sqlglot
and point BLAST_SOURCE at it (the default is /tmp/sqlglot).
"""

from __future__ import annotations

import difflib
import json
import os
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from blast.analysis import CoverageMap  # noqa: E402

SAMPLE = REPO / "sample"


@pytest.fixture(scope="session")
def source_root() -> Path:
    """The sqlglot checkout the patches apply to."""
    root = Path(os.environ.get("BLAST_SOURCE", "/tmp/sqlglot"))
    if not (root / "sqlglot" / "__init__.py").is_file():
        pytest.skip(f"sqlglot checkout missing at {root}: run tools/fetch_sqlglot.py {root}")
    return root


@pytest.fixture(scope="session")
def coverage() -> CoverageMap:
    """The coverage map that ships in the image (data/map.json)."""
    return CoverageMap(REPO / "data" / "map.json")


@pytest.fixture(scope="session")
def answers() -> dict:
    """The organizers' published answers for the 30 sample commits."""
    return json.loads((SAMPLE / "answers.json").read_text("utf-8"))["commits"]


@pytest.fixture(scope="session")
def tests_json() -> list[dict]:
    return json.loads((SAMPLE / "tests.json").read_text("utf-8"))["tests"]


def make_patch(source_root: Path, path: str, old: str, new: str) -> str:
    """Build a git-style unified diff that replaces the first `old` in a real
    sqlglot file with `new`. Fails loudly if `old` is not in the file, so a
    test never passes on a patch that changes nothing."""
    text = (source_root / path).read_text("utf-8")
    assert old in text, f"{old!r} not found in {path}"
    changed = text.replace(old, new, 1)
    diff = difflib.unified_diff(
        text.splitlines(keepends=True), changed.splitlines(keepends=True),
        fromfile=f"a/{path}", tofile=f"b/{path}",
    )
    return f"diff --git a/{path} b/{path}\n" + "".join(diff)


def bits(mask: int) -> set[int]:
    """Test numbers in a bitmask."""
    numbers = set()
    while mask:
        low = mask & -mask
        numbers.add(low.bit_length() - 1)
        mask ^= low
    return numbers
