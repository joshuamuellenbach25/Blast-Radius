"""Review of 8084475, findings 1 and 3:
1. Generator.trim_sql's elif made an if must list test 953 (TestTrino.test_trim).
3. DEFAULT_PRECISION = (3, 6)[2] added to the Athena dialect class must list
   test 1568.
"""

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


def patch_for(path, edit):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    new = edit(list(old))
    assert new != old, f"fixture did not change {path}"
    body = "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    return f"diff --git a/{path} b/{path}\n" + body


def trim_elif(lines):
    start = next(k for k, line in enumerate(lines) if "def trim_sql" in line)
    i = next(k for k in range(start, start + 40) if lines[k].lstrip().startswith("elif "))
    lines[i] = lines[i].replace("elif ", "if ", 1)
    return lines


def athena_subscript(lines):
    i = next(k for k, line in enumerate(lines) if line.startswith("class Athena("))
    return lines[: i + 1] + ["    DEFAULT_PRECISION = (3, 6)[2]\n"] + lines[i + 1:]


generator_file = next(p for p in ("sqlglot/generator.py", "sqlglot/generators/base.py") if (SOURCE / p).is_file()
                      and "def trim_sql" in (SOURCE / p).read_text("utf-8"))
cases = [
    ("trim_sql elif made an if", generator_file, trim_elif, tests[953]),
    ("(3, 6)[2] in Athena", "sqlglot/dialects/athena.py", athena_subscript, tests[1568]),
]
results = []
for label, path, edit, must in cases:
    verdict = analyze(patch_for(path, edit), SOURCE, coverage).files[0]
    listed = {n for n in range(coverage.test_count) if verdict.tests >> n & 1}
    ok = index[must] in listed
    results.append(ok)
    print("PASS" if ok else "FAIL", f"{label}: {verdict.kind}, listed {len(listed)}, {must.rsplit('::', 1)[-1]} {'in' if ok else 'missing'} | {verdict.note[:90]}")
sys.exit(0 if all(results) else 1)
