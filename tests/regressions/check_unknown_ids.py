"""Fail-open check: when no tests.json id matches the map, a commit that
reaches tests must list every test, never answer nothing."""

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
import selector  # noqa: E402
from blast.analysis import CoverageMap, analyze  # noqa: E402

SOURCE = Path(SQLGLOT)
coverage = CoverageMap(Path(REPO + "/data/map.json"))
tests = json.loads(Path(REPO + "/sample/tests.json").read_text("utf-8"))["tests"]
renamed = [dict(t, id="renamed::" + t["id"]) for t in tests]
by_number = {t["number"]: t for t in renamed}
number_by_id = {t["id"]: t["number"] for t in renamed}
translate = [number_by_id.get(i) for i in coverage.test_ids]
unknown = [t["number"] for t in renamed if t["id"] not in set(coverage.test_ids)]
assert len(unknown) == len(renamed), "fixture: every id should be unknown"
results = []
for commit in ("2haz", "4d63", "f4xa"):
    analysis = analyze(Path(f"{REPO}/sample/commits/{commit}.patch").read_text("utf-8"), SOURCE, coverage)
    kept, cheap, slow = selector.plan_commit(analysis, translate, unknown, by_number, [], commit)
    reaches = any(v.tests for v in analysis.files)
    listed = len(kept | cheap | slow)
    ok = listed == len(renamed) if reaches else listed == 0
    results.append(ok)
    print("PASS" if ok else "FAIL", commit, f"reaches tests={reaches}, listed {listed} of {len(renamed)}")
sys.exit(0 if all(results) else 1)
