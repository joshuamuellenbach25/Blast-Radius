"""Review of c852e84, findings 1 and 2:
1a. to_int's exception-path `return None` made `yield None` must list
    test_duckdb::test_time.
1b. ... made `return (int := None)` (int becomes a local, so earlier reads
    raise UnboundLocalError) must list test_duckdb::test_time.
2.  DEFAULT_STRATEGY = NormalizationStrategy.DEFAULT added to the Exasol
    dialect class must list test_exasol::test_exasol_keywords.
"""

import os as _os
from pathlib import Path as _Path

# REPO is this checkout. SQLGLOT is sqlglot at the pinned commit
# (python tools/fetch_sqlglot.py /tmp/sqlglot); BLAST_SOURCE overrides it.
REPO = _Path(__file__).resolve().parents[2].as_posix()
SQLGLOT = _os.environ.get("BLAST_SOURCE", "/tmp/sqlglot")

import difflib
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else REPO)
from blast.analysis import CoverageMap, analyze  # noqa: E402

SOURCE = Path(SQLGLOT)
coverage = CoverageMap(Path(REPO + "/data/map.json"))
index = {test_id: n for n, test_id in enumerate(coverage.test_ids)}


def patch_for(path, edit):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    new = edit(list(old))
    assert new != old, f"fixture did not change {path}"
    body = "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    return f"diff --git a/{path} b/{path}\n" + body


def in_to_int(fragment, replacement):
    def edit(lines):
        start = next(k for k, line in enumerate(lines) if line.startswith("def to_int("))
        i = next(k for k in range(start, start + 40) if lines[k].strip() == fragment)
        lines[i] = lines[i].replace(fragment, replacement, 1)
        return lines
    return edit


def exasol_attribute(lines):
    i = next(k for k, line in enumerate(lines) if line.startswith("class Exasol("))
    return lines[: i + 1] + ["    DEFAULT_STRATEGY = NormalizationStrategy.DEFAULT\n"] + lines[i + 1:]


must = "tests/dialects/test_duckdb.py::TestDuckDB::test_time"
cases = [
    ("return None made yield None", "sqlglot/helper.py", in_to_int("return None", "yield None"), must),
    ("return (int := None)", "sqlglot/helper.py", in_to_int("return None", "return (int := None)"), must),
    ("NormalizationStrategy.DEFAULT", "sqlglot/dialects/exasol.py", exasol_attribute,
     "tests/dialects/test_exasol.py::TestExasol::test_exasol_keywords"),
]
results = []
for label, path, edit, test in cases:
    verdict = analyze(patch_for(path, edit), SOURCE, coverage).files[0]
    listed = {n for n in range(coverage.test_count) if verdict.tests >> n & 1}
    ok = index[test] in listed
    results.append(ok)
    print("PASS" if ok else "FAIL", f"{label}: {verdict.kind}, listed {len(listed)}, {test.rsplit('::', 1)[-1]} {'in' if ok else 'missing'} | {verdict.note[:90]}")
sys.exit(0 if all(results) else 1)
