"""Review of 9559402, item 1: appending review_alias = arg_types to
sqlglot/expressions/functions.py reads a class attribute name at module
level, a NameError at import; test 1147 must be listed. Guard: a real
module-level name of a star-imported module (Acos, a class of
sqlglot/expressions/math.py) still counts as bound."""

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
path = "sqlglot/expressions/functions.py"
old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
results = []
for label, line, want in (
    ("class attribute read at module level", "review_alias = arg_types\n", True),
    ("module-level name of a star-imported module", "review_alias = Acos\n", False),
):
    new = old + [line]
    patch = f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    verdict = analyze(patch, SOURCE, coverage).files[0]
    listed = {n for n in range(coverage.test_count) if verdict.tests >> n & 1}
    claim = "<unbound" in verdict.note or "<read before bound" in verdict.note
    ok = (claim and index[tests[1147]] in listed) if want else not claim
    results.append(ok)
    print("PASS" if ok else "FAIL", f"{label}: listed {len(listed)}, 1147 {'in' if index[tests[1147]] in listed else 'missing'}, claim {claim} | {verdict.note[:60]}")
sys.exit(0 if all(results) else 1)
