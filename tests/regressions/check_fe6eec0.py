"""Review of fe6eec0, item 1: ExplodingGenerateSeries misspelled in
SET_RETURNING_FUNCTIONS (sqlglot/expressions/__init__.py, a module of star
imports) is a NameError at import; test 1232 must be listed. Guard: the same
entry made Anonymous, a name the star imports bind, claims no unbound name."""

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
line = "SET_RETURNING_FUNCTIONS = (Anonymous, UDTF, ExplodingGenerateSeries)\n"
assert old.count(line) == 1
results = []
for label, replacement, want in (
    ("typo", "SET_RETURNING_FUNCTIONS = (Anonymous, UDTF, ExplodingGenerateSerie)\n", True),
    ("known name", "SET_RETURNING_FUNCTIONS = (Anonymous, UDTF, Anonymous)\n", False),
):
    new = [replacement if item == line else item for item in old]
    patch = f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    verdict = analyze(patch, SOURCE, coverage).files[0]
    listed = {n for n in range(coverage.test_count) if verdict.tests >> n & 1}
    unbound = "<unbound" in verdict.note or "<read before bound" in verdict.note
    ok = (index[tests[1232]] in listed and unbound) if want else not unbound
    results.append(ok)
    print("PASS" if ok else "FAIL", f"{label}: listed {len(listed)}, 1232 {'in' if index[tests[1232]] in listed else 'missing'}, unbound claim {unbound} | {verdict.note[:70]}")
sys.exit(0 if all(results) else 1)
