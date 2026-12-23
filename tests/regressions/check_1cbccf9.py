"""Review of 1cbccf9, item 2: FORMAT_LABEL = f"{1:q}" added to the
Exasol generator class raises ValueError at import and must list test 394.
Guard: the same line with a valid spec, f"{1:d}", is still an added
binding that nothing reads (no claim on its list)."""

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
path = "sqlglot/generators/exasol.py"
old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
i = next(k for k, line in enumerate(old) if line.startswith("class ExasolGenerator("))
results = []
for label, new in (
    ("module level", old[:i] + ['FORMAT_LABEL = f"{1:q}"\n', "\n", "\n"] + old[i:]),
    ("class body", old[: i + 1] + ['    FORMAT_LABEL = f"{1:q}"\n'] + old[i + 1:]),
):
    patch = f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    verdict = analyze(patch, SOURCE, coverage).files[0]
    listed = {n for n in range(coverage.test_count) if verdict.tests >> n & 1}
    ok = index[tests[394]] in listed
    results.append(ok)
    print("PASS" if ok else "FAIL", f"f-string spec q, {label}: listed {len(listed)}, test 394 {'in' if ok else 'missing'} | {verdict.kind} {verdict.note[:60]}")
sys.exit(0 if all(results) else 1)
