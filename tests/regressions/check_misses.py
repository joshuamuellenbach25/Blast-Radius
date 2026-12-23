"""Regression checks for the two misses a review reproduced at 2950e8e."""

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
from blast.analysis import CoverageMap, FileVerdict, analyze  # noqa: E402

SOURCE = Path(SQLGLOT)
coverage = CoverageMap(Path(REPO + "/data/map.json"))
tests = json.loads(Path(REPO + "/sample/tests.json").read_text("utf-8"))["tests"]
by_number = {t["number"]: t for t in tests}
number_by_id = {t["id"]: t["number"] for t in tests}
translate = [number_by_id.get(i) for i in coverage.test_ids]
results = []

# Miss 1: a new module-level assignment that calls code at import.
relative = "sqlglot/__init__.py"
text = (SOURCE / relative).read_text("utf-8")
new_text = text.rstrip("\n") + "\ndefault_mysql_dialect = Dialect.get_or_raise('mysql')\n"
patch = f"diff --git a/{relative} b/{relative}\n" + "".join(difflib.unified_diff(
    text.splitlines(True), new_text.splitlines(True), f"a/{relative}", f"b/{relative}"))
verdicts = analyze(patch, SOURCE, coverage).files
listed = bin(verdicts[0].tests).count("1")
results.append(("module-level call lists every test", listed == coverage.test_count, f"{verdicts[0].kind} {listed} tests"))

# Miss 2: a subprocess test among the candidates is listed even when the cheap run passes.
index_of = {test_id: index for index, test_id in enumerate(coverage.test_ids)}
mask = (1 << index_of[by_number[214]["id"]]) | (1 << index_of[by_number[172]["id"]])


class Analysis:
    files = [FileVerdict("sqlglot/dialects/dialect.py", "function", mask)]


jobs = []
kept, cheap, slow = selector.plan_commit(Analysis(), translate, [], by_number, jobs, "fake")
results.append(("test_lazy_load is kept, not left to the local run", 214 in kept and 214 not in cheap | slow,
                f"kept={sorted(kept)} cheap={sorted(cheap)} slow={sorted(slow)}"))
for name, ok, detail in results:
    print("PASS" if ok else "FAIL", name, "|", detail)
sys.exit(0 if all(ok for _, ok, _ in results) else 1)
