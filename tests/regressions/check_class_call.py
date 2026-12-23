"""Review finding: a class-body statement that raises at import (535z with
WEEK_OFFSET = int(None)) must list test 957 (TestTSQL); the real 535z stays cheap."""

import os as _os
from pathlib import Path as _Path

# REPO is this checkout. SQLGLOT is sqlglot at the pinned commit
# (python tools/fetch_sqlglot.py /tmp/sqlglot); BLAST_SOURCE overrides it.
REPO = _Path(__file__).resolve().parents[2].as_posix()
SQLGLOT = _os.environ.get("BLAST_SOURCE", "/tmp/sqlglot")

import json
import sys
from pathlib import Path

sys.path.insert(0, REPO)
from blast.analysis import CoverageMap, analyze  # noqa: E402

SOURCE = Path(SQLGLOT)
coverage = CoverageMap(Path(REPO + "/data/map.json"))
tests = json.loads(Path(REPO + "/sample/tests.json").read_text("utf-8"))["tests"]
index_of = {test_id: i for i, test_id in enumerate(coverage.test_ids)}
target = index_of[next(t["id"] for t in tests if t["number"] == 957)]
real = Path(REPO + "/sample/commits/535z.patch").read_text("utf-8")
broken = real.replace("+    WEEK_OFFSET = -2", "+    WEEK_OFFSET = int(None)")
assert broken != real, "fixture edit did not apply"
results = []
for name, text, want in (("int(None) variant lists 957", broken, True), ("real 535z", real, None)):
    verdicts = analyze(text, SOURCE, coverage).files
    mask = 0
    for verdict in verdicts:
        mask |= verdict.tests
    has = bool(mask >> target & 1)
    count = bin(mask).count("1")
    ok = has if want else True
    results.append(ok)
    print("PASS" if ok else "FAIL", name, f"| {count} tests, 957 listed: {has} | {[v.note[:70] for v in verdicts]}")
sys.exit(0 if all(results) else 1)
