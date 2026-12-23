"""Review of 33211fc, findings 1 to 3:
1. serde.dump's `elif type(node) is exp.DType:` made an `if` must list test 1558
   (test_serde::test_custom_expression).
2. subsecond_precision's `return 0` made `yield 0` (a generator) must list
   test 1571 (test_time::test_subsecond_precision_python311).
3. MINIMUM_RATIO = 1 / 0 added to the Drill dialect module must list
   test_drill::test_ilike.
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


def replace_first(fragment, replacement, after=None):
    def edit(lines):
        start = next(k for k, line in enumerate(lines) if after in line) if after else 0
        i = next(k for k in range(start, len(lines)) if fragment in lines[k])
        lines[i] = lines[i].replace(fragment, replacement, 1)
        return lines
    return edit


cases = [
    ("elif made an if", "sqlglot/serde.py", replace_first("elif type(node) is exp.DType:", "if type(node) is exp.DType:"),
     "tests/test_serde.py::TestSerde::test_custom_expression"),
    ("return made a yield", "sqlglot/time.py", replace_first("        return 0", "        yield 0", after="def subsecond_precision"),
     "tests/test_time.py::TestTime::test_subsecond_precision_python311"),
    ("1 / 0 at import", "sqlglot/dialects/drill.py", lambda ls: ls + ["\n", "MINIMUM_RATIO = 1 / 0\n"],
     "tests/dialects/test_drill.py::TestDrill::test_ilike"),
]
results = []
for label, path, edit, must in cases:
    verdict = analyze(patch_for(path, edit), SOURCE, coverage).files[0]
    listed = {n for n in range(coverage.test_count) if verdict.tests >> n & 1}
    ok = index[must] in listed
    results.append(ok)
    print("PASS" if ok else "FAIL", f"{label}: {verdict.kind}, listed {len(listed)}, {must.rsplit('::', 1)[-1]} {'in' if ok else 'missing'} | {verdict.note[:90]}")
sys.exit(0 if all(results) else 1)
