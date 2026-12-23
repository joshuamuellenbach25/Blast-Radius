"""A keyword entry that repeats a lookup already in the same dict
("SELECTX": TokenType.SELECT) is not an import-time risk; a lookup of a
member that does not exist (TokenType.SELECTX) still is."""

import os as _os
from pathlib import Path as _Path

# REPO is this checkout. SQLGLOT is sqlglot at the pinned commit
# (python tools/fetch_sqlglot.py /tmp/sqlglot); BLAST_SOURCE overrides it.
REPO = _Path(__file__).resolve().parents[2].as_posix()
SQLGLOT = _os.environ.get("BLAST_SOURCE", "/tmp/sqlglot")

import difflib
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else REPO)
from blast.analysis import CoverageMap, analyze  # noqa: E402

SOURCE = Path(SQLGLOT)
coverage = CoverageMap(Path(REPO + "/data/map.json"))
path = "sqlglot/tokens.py"
SELECT = '        "SELECT": TokenType.SELECT,\n'


def listed_for(added_line):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    assert old.count(SELECT) == 1
    i = old.index(SELECT)
    new = old[: i + 1] + [added_line] + old[i + 1:]
    patch = f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    verdict = analyze(patch, SOURCE, coverage).files[0]
    return bin(verdict.tests).count("1"), verdict.note


results = []
listed, note = listed_for('        "SELECTX": TokenType.SELECT,\n')
ok = listed < coverage.test_count and "<new" not in note
results.append(ok)
print("PASS" if ok else "FAIL", f"repeated lookup: listed {listed} | {note[:90]}")

listed, note = listed_for('        "SELECTX": TokenType.SELECTX,\n')
ok = listed == coverage.test_count and "Attribute.TokenType.SELECTX" in note
results.append(ok)
print("PASS" if ok else "FAIL", f"new lookup: listed {listed} | {note[:90]}")
sys.exit(0 if all(results) else 1)
