"""Review of 28eb537:
1. Snowflake.Tokenizer.NUMERIC_ESCAPES made None (the Dialect metaclass reads
   it at import, so the module fails to load) must list test_dialect's
   test_agg, a test file that imports Snowflake as it loads.
2. Dremio's DATE_DELTA t.Union[...] made int[...] must list test 308.
"""

import os as _os
from pathlib import Path as _Path

# REPO is this checkout. SQLGLOT is sqlglot at the pinned commit
# (python tools/fetch_sqlglot.py /tmp/sqlglot); BLAST_SOURCE overrides it.
REPO = _Path(__file__).resolve().parents[2].as_posix()
SQLGLOT = _os.environ.get("BLAST_SOURCE", "/tmp/sqlglot")

import difflib
import json
import re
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


def escapes_none(lines):
    i = next(k for k, line in enumerate(lines) if line.strip().startswith("NUMERIC_ESCAPES = {"))
    lines[i] = lines[i][: len(lines[i]) - len(lines[i].lstrip())] + "NUMERIC_ESCAPES = None\n"
    return lines


def date_delta_int(lines):
    i = next(k for k, line in enumerate(lines) if "DATE_DELTA" in line and "t.Union[" in line)
    lines[i] = lines[i].replace("t.Union[", "int[", 1)
    return lines


dremio = next(p for p in ("sqlglot/dialects/dremio.py", "sqlglot/parsers/dremio.py", "sqlglot/generators/dremio.py")
              if re.search(r"DATE_DELTA.*t\.Union\[", (SOURCE / p).read_text("utf-8")))
cases = [
    ("NUMERIC_ESCAPES made None", "sqlglot/dialects/snowflake.py", escapes_none, "tests/dialects/test_dialect.py::TestDialect::test_agg"),
    ("DATE_DELTA receiver made int", dremio, date_delta_int, tests[308]),
]
results = []
for label, path, edit, must in cases:
    verdict = analyze(patch_for(path, edit), SOURCE, coverage).files[0]
    listed = {n for n in range(coverage.test_count) if verdict.tests >> n & 1}
    ok = index[must] in listed
    results.append(ok)
    print("PASS" if ok else "FAIL", f"{label}: listed {len(listed)}, {must.rsplit('::', 1)[-1]} {'in' if ok else 'missing'} | {verdict.note[:100]}")
sys.exit(0 if all(results) else 1)
