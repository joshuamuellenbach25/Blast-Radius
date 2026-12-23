"""Review of bc1d911:
1. @seq_get added to _build_date_trunc in sqlglot/parsers/doris.py
   (TypeError when the module runs) must list test 275.
2. "for token_index in 1: pass" appended to the same module (TypeError at
   import) must list test 275.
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
path = "sqlglot/parsers/doris.py"
text = (SOURCE / path).read_text("utf-8")
assert "seq_get" in text.split("def _build_date_trunc")[0], "seq_get must be imported, or the case is a NameError"


def listed_for(edit):
    old = text.splitlines(keepends=True)
    new = edit(list(old))
    assert new != old, "fixture did not change"
    patch = f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    verdict = analyze(patch, SOURCE, coverage).files[0]
    return {n for n in range(coverage.test_count) if verdict.tests >> n & 1}, verdict.note


def decorate(lines):
    i = next(k for k, line in enumerate(lines) if line.startswith("def _build_date_trunc("))
    return lines[:i] + ["@seq_get\n"] + lines[i:]


results = []
for label, edit in (("bare @seq_get", decorate), ("for over an int", lambda lines: lines + ["\n", "for token_index in 1:\n", "    pass\n"])):
    listed, note = listed_for(edit)
    ok = index[tests[275]] in listed
    results.append(ok)
    print("PASS" if ok else "FAIL", f"{label}: listed {len(listed)}, 275 {'in' if ok else 'missing'} | {note[:80]}")
sys.exit(0 if all(results) else 1)
