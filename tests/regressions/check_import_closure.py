"""Class-body calls that raise at import:
1. Review of 3d87b39, finding 1: ErrorLevel.IGNORE = int(None) in
   sqlglot/errors.py (loaded with sqlglot) must list every test.
2. A class-body call in sqlglot/generators/bigquery.py must list every test in
   the test files that load BigQuery as they load (test_tokens.py imports it,
   test_dialect.py imports it and 33 dialect test files import test_dialect).
"""

import os as _os
from pathlib import Path as _Path

# REPO is this checkout. SQLGLOT is sqlglot at the pinned commit
# (python tools/fetch_sqlglot.py /tmp/sqlglot); BLAST_SOURCE overrides it.
REPO = _Path(__file__).resolve().parents[2].as_posix()
SQLGLOT = _os.environ.get("BLAST_SOURCE", "/tmp/sqlglot")

import difflib
import sys
import time
from pathlib import Path

sys.path.insert(0, REPO)
from blast import analysis  # noqa: E402
from blast.analysis import CoverageMap, analyze  # noqa: E402

SOURCE = Path(SQLGLOT)
coverage = CoverageMap(Path(REPO + "/data/map.json"))


def patch_for(path, old_fragment, new_fragment):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    hits = [i for i, line in enumerate(old) if old_fragment in line]
    assert hits, f"fixture: {old_fragment!r} not in {path}"
    new = list(old)
    new[hits[0]] = old[hits[0]].replace(old_fragment, new_fragment, 1)
    body = "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    return f"diff --git a/{path} b/{path}\n" + body, old[hits[0]].strip()


def bits(mask):
    return {n for n in range(coverage.test_count) if mask >> n & 1}


results = []
text, line = patch_for("sqlglot/errors.py", "IGNORE = auto()", "IGNORE = int(None)")
verdicts = analyze(text, SOURCE, coverage).files
listed = bits(verdicts[0].tests)
ok = listed == bits(coverage.all_tests)
results.append(ok)
print("PASS" if ok else "FAIL", f"errors.py {line!r}: {verdicts[0].kind}, listed {len(listed)} of {coverage.test_count} | {verdicts[0].note}")

started = time.perf_counter()
loading = analysis._test_files_loading(SOURCE, "sqlglot/generators/bigquery.py")
graph_ms = (time.perf_counter() - started) * 1000
expected_files = {"tests/test_tokens.py", "tests/dialects/test_dialect.py", "tests/dialects/test_bigquery.py"}
ok = expected_files <= set(loading) and len(loading) >= 34
results.append(ok)
print("PASS" if ok else "FAIL", f"bigquery generator is loaded by {len(loading)} test files ({graph_ms:.0f} ms incl. graph)")

source_line = next(l for l in (SOURCE / "sqlglot/generators/bigquery.py").read_text("utf-8").splitlines() if 'rename_func("' in l and l.startswith("        "))
fragment = source_line.strip().split('rename_func("', 1)[0] + 'rename_func("'
text, line = patch_for("sqlglot/generators/bigquery.py", fragment, fragment.replace('rename_func("', 'rename_func(str() + "'))
verdicts = analyze(text, SOURCE, coverage).files
listed = bits(verdicts[0].tests)
needed = set()
for test_file in loading:
    needed |= bits(coverage.tests_in_test_file(test_file))
missing = needed - listed
ok = verdicts[0].kind in ("module", "function") and not missing and "class-body call" in verdicts[0].note
results.append(ok)
print("PASS" if ok else "FAIL", f"bigquery {line[:60]!r}: {verdicts[0].kind}, listed {len(listed)}, importer tests {len(needed)}, missing {len(missing)} | {verdicts[0].note[:120]}")
sys.exit(0 if all(results) else 1)
