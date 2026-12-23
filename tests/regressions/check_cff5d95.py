"""Review of cff5d95:
1. pretty = False made pretty, = False in sqlglot/__init__.py (TypeError at
   import) must list test 1460.
2. "if str.TYPE_CHECKING:" in sqlglot/errors.py (AttributeError at import)
   must list test 1476; the same block under t.TYPE_CHECKING claims nothing.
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


def listed_for(path, edit):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    new = edit(list(old))
    assert new != old, "fixture did not change"
    patch = f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    verdict = analyze(patch, SOURCE, coverage).files[0]
    return {n for n in range(coverage.test_count) if verdict.tests >> n & 1}, verdict.note


def replace_once(lines, old, new):
    assert lines.count(old) == 1, f"fixture line not found once: {old!r}"
    lines[lines.index(old)] = new
    return lines


results = []


def report(ok, text):
    results.append(ok)
    print("PASS" if ok else "FAIL", text)


listed, note = listed_for("sqlglot/__init__.py", lambda lines: replace_once(lines, "pretty = False\n", "pretty, = False\n"))
report(index[tests[1460]] in listed, f"pretty unpacked: listed {len(listed)} | {note[:80]}")

listed, note = listed_for("sqlglot/errors.py", lambda lines: lines + ["\n", "if str.TYPE_CHECKING:\n", "    _UNUSED = 1\n"])
report(index[tests[1476]] in listed, f"str.TYPE_CHECKING: listed {len(listed)} | {note[:80]}")

listed, note = listed_for("sqlglot/errors.py", lambda lines: lines + ["\n", "if t.TYPE_CHECKING:\n", "    _UNUSED = 1\n"])
report("<unbound" not in note and "<new" not in note, f"t.TYPE_CHECKING: listed {len(listed)} | {note[:80]}")
sys.exit(0 if all(results) else 1)
