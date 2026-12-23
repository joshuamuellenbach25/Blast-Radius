"""Two misses a review reproduced at 788fca1: a statement inserted after an error
branch, and a patch that edits a slow test's own assertions."""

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

sys.path.insert(0, REPO)
import selector  # noqa: E402
from blast.analysis import CoverageMap, analyze  # noqa: E402

SOURCE = Path(SQLGLOT)
coverage = CoverageMap(Path(REPO + "/data/map.json"))
tests = json.loads(Path(REPO + "/sample/tests.json").read_text("utf-8"))["tests"]
by_number = {t["number"]: t for t in tests}
number_by_id = {t["id"]: t["number"] for t in tests}
translate = [number_by_id.get(i) for i in coverage.test_ids]
index_of = {test_id: i for i, test_id in enumerate(coverage.test_ids)}


def patch_of(relative, old, new):
    text = (SOURCE / relative).read_text("utf-8")
    assert text.count(old) == 1, f"anchor not unique in {relative}"
    new_text = text.replace(old, new)
    return f"diff --git a/{relative} b/{relative}\n" + "".join(difflib.unified_diff(
        text.splitlines(True), new_text.splitlines(True), f"a/{relative}", f"b/{relative}"))


results = []
# 1: a trailing statement after the error branch of Parser._match_l_paren.
old = '            self.raise_error("Expecting (")\n\n    def _match_r_paren'
new = '            self.raise_error("Expecting (")\n        self._advance()\n\n    def _match_r_paren'
mask = 0
for verdict in analyze(patch_of("sqlglot/parser.py", old, new), SOURCE, coverage).files:
    mask |= verdict.tests
listagg = index_of["tests/dialects/test_oracle.py::TestOracle::test_listagg"]
results.append(("insertion after an error branch lists TestOracle.test_listagg", bool(mask >> listagg & 1),
                f"{bin(mask).count('1')} tests"))

# 2: the patch edits the slow test test_max_nodes and the cheap test_conditionless_join.
old = "    def test_max_nodes(self):\n        self.assertIsInstance(parse_one(\"SELECT 1\", max_nodes=1_000_000), exp.Select)\n"
new = "    def test_max_nodes(self):\n        self.assertIsInstance(parse_one(\"SELECT 1\", max_nodes=1_000_000), exp.Join)\n"
analysis = analyze(patch_of("tests/test_parser.py", old, new), SOURCE, coverage)
jobs = []
kept, cheap, slow = selector.plan_commit(analysis, translate, [], by_number, jobs, "edited-slow")
results.append(("edited slow test 1490 is listed, not left to the local run", 1490 in kept,
                f"kinds={[v.kind for v in analysis.files]} kept={sorted(kept)[:6]} cheap={len(cheap)} slow={sorted(slow)}"))
for name, ok, detail in results:
    print("PASS" if ok else "FAIL", name, "|", detail)
sys.exit(0 if all(ok for _, ok, _ in results) else 1)
