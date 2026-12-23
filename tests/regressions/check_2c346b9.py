"""Review of 2c346b9, item 1: "assert converted" appended after the
blank lines that end _qualify_comprehensions belongs to that function, yet
lies past its old last line; test 1548 (TestSchema.test_ref_type) fails on
it and must be a candidate. A change inside the function keeps its usual,
narrower candidates. python check_2c346b9.py [TREE]"""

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

tree = sys.argv[1] if len(sys.argv) > 1 else REPO
sys.path.insert(0, tree)
import selector  # noqa: E402
from blast.analysis import CoverageMap, analyze  # noqa: E402

# Scratch folder for files a check writes (BLAST_SCRATCH overrides it).
KIT = Path(_os.environ.get("BLAST_SCRATCH", "/tmp/blast-regressions"))
KIT.mkdir(parents=True, exist_ok=True)
SOURCE = Path(SQLGLOT)
SAMPLE = Path(REPO + "/sample")
coverage = CoverageMap(Path(REPO + "/data/map.json"))
tests = json.loads((SAMPLE / "tests.json").read_text("utf-8"))["tests"]
by_number = {t["number"]: t for t in tests}
number_by_id = {t["id"]: t["number"] for t in tests}
translate = [number_by_id.get(i) for i in coverage.test_ids]
unknown = [t["number"] for t in tests if t["id"] not in set(coverage.test_ids)]
target = number_by_id["tests/test_schema.py::TestSchema::test_ref_type"]


def unified(path, old, new):
    return f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))


def chosen(patch):
    analysis = analyze(patch, SOURCE, coverage)
    kept, cheap, slow = selector.plan_commit(analysis, translate, unknown, by_number, [], "c")
    return [(v.path, v.kind) for v in analysis.files], kept | cheap | slow


path = "sqlglot/optimizer/qualify_columns.py"
old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
last = old.index("        scope.clear_cache()\n", old.index("def _qualify_comprehensions(scope: Scope, resolver: Resolver) -> None:\n"))
assert old[last + 1] == "\n" and old[last + 2] == "\n" and old[last + 3].startswith("def ")
appended = old[: last + 3] + ["    assert converted\n", "\n"] + old[last + 3:]
kinds, picked = chosen(unified(path, old, appended))
ok = target in picked
results = [ok]
print("PASS" if ok else "FAIL", f"assert appended after the blank lines: {kinds}; {len(picked)} candidates, {target} {'in' if ok else 'missing'}")
sys.exit(0 if all(results) else 1)
