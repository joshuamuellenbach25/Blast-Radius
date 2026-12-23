"""Review of 99b1fd1:
1. The blank line after Parser._match_l_paren's error branch replaced by
   self._advance() must list test 525 (test_oracle::test_listagg).
2. pretty = False changed to pretty = false in sqlglot/__init__.py (NameError
   at import) must list every test.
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
tests = json.loads(Path(REPO + "/sample/tests.json").read_text("utf-8"))["tests"]
map_index = {test_id: n for n, test_id in enumerate(coverage.test_ids)}
test_525 = map_index[next(t["id"] for t in tests if t["number"] == 525)]


def patch_for(path, edit):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    new = edit(list(old))
    assert new != old, f"fixture did not change {path}"
    body = "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    return f"diff --git a/{path} b/{path}\n" + body


def blank_to_advance(lines):
    i = next(k for k, line in enumerate(lines) if "def _match_l_paren" in line)
    assert lines[i + 3].strip() == "", "fixture: no blank line after the error branch"
    lines[i + 3] = "        self._advance()\n"
    return lines


def pretty_false(lines):
    i = next(k for k, line in enumerate(lines) if line.startswith("pretty = False"))
    lines[i] = lines[i].replace("pretty = False", "pretty = false")
    return lines


results = []
verdict = analyze(patch_for("sqlglot/parser.py", blank_to_advance), SOURCE, coverage).files[0]
chosen = {n for n in range(coverage.test_count) if verdict.tests >> n & 1}
ok = test_525 in chosen
results.append(ok)
print("PASS" if ok else "FAIL", f"blank line to self._advance(): listed {len(chosen)}, test 525 {'in' if ok else 'missing'} | {verdict.note[:90]}")

verdict = analyze(patch_for("sqlglot/__init__.py", pretty_false), SOURCE, coverage).files[0]
chosen = {n for n in range(coverage.test_count) if verdict.tests >> n & 1}
ok = len(chosen) == coverage.test_count
results.append(ok)
print("PASS" if ok else "FAIL", f"pretty = false: listed {len(chosen)} of {coverage.test_count} | {verdict.note[:90]}")
sys.exit(0 if all(results) else 1)
