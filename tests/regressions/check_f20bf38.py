"""Review of f20bf38, item 1: EXPORTED_TYPE = DataTypeArgs added to
sqlglot/expressions/__init__.py reads a name that datatypes.py imports only
under t.TYPE_CHECKING, a NameError at import; test 1619 must be listed.
Guard: a class the star imports bind at run time (DataType) claims nothing."""

import os as _os
from pathlib import Path as _Path

# REPO is this checkout. SQLGLOT is sqlglot at the pinned commit
# (python tools/fetch_sqlglot.py /tmp/sqlglot); BLAST_SOURCE overrides it.
REPO = _Path(__file__).resolve().parents[2].as_posix()
SQLGLOT = _os.environ.get("BLAST_SOURCE", "/tmp/sqlglot")

import difflib
import json
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else REPO)
from blast.analysis import CoverageMap, analyze  # noqa: E402

SOURCE = Path(SQLGLOT)
coverage = CoverageMap(Path(REPO + "/data/map.json"))
index = {test_id: n for n, test_id in enumerate(coverage.test_ids)}
tests = {t["number"]: t["id"] for t in json.loads(Path(REPO + "/sample/tests.json").read_text("utf-8"))["tests"]}
path = "sqlglot/expressions/__init__.py"
old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
results = []
for label, line, want in (
    ("name bound only under TYPE_CHECKING", "EXPORTED_TYPE = DataTypeArgs\n", True),
    ("class bound at run time", "EXPORTED_TYPE = DataType\n", False),
):
    new = old + [line]
    patch = f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    verdict = analyze(patch, SOURCE, coverage).files[0]
    listed = {n for n in range(coverage.test_count) if verdict.tests >> n & 1}
    claim = "<unbound" in verdict.note or "<read before bound" in verdict.note
    ok = (claim and index[tests[1619]] in listed) if want else not claim
    results.append(ok)
    print("PASS" if ok else "FAIL", f"{label}: listed {len(listed)}, 1619 {'in' if index[tests[1619]] in listed else 'missing'}, claim {claim} | {verdict.note[:60]}")
sys.exit(0 if all(results) else 1)
