"""Review of e1a184b:
1. A name bound only under a false inner if, read later in the outer block
   (NameError at import), must list test 850.
2. "if True:" around probe_value = (2,)[1] (IndexError at import) must list
   test 850.
5. An unresolved name under "if t.TYPE_CHECKING:" never runs: no unbound
   claim. A new TYPE_CHECKING import block adds no import-time operation.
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


def appended(path, lines_to_add):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    new = old + lines_to_add
    patch = f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    verdict = analyze(patch, SOURCE, coverage).files[0]
    return {n for n in range(coverage.test_count) if verdict.tests >> n & 1}, verdict.note


results = []


def report(ok, text):
    results.append(ok)
    print("PASS" if ok else "FAIL", text)


sqlite = "sqlglot/dialects/sqlite.py"
listed, note = appended(sqlite, ["\n", "if True:\n", "    if False:\n", "        _PROBE = 1\n", "    _PROBE_COPY = _PROBE\n"])
report(index[tests[850]] in listed, f"name bound under a false inner if: listed {len(listed)} | {note[:80]}")

listed, note = appended(sqlite, ["\n", "if True:\n", "    probe_value = (2,)[1]\n"])
report(index[tests[850]] in listed, f"subscript under if True: listed {len(listed)} | {note[:80]}")

oracle = "sqlglot/dialects/oracle.py"
listed, note = appended(oracle, ["\n", "if t.TYPE_CHECKING:\n", "    _ALIAS = _UNRESOLVED\n"])
report("<unbound" not in note, f"unresolved name under TYPE_CHECKING: listed {len(listed)} | {note[:80]}")

listed, note = appended(oracle, ["\n", "if t.TYPE_CHECKING:\n", "    from sqlglot.expressions import Expression\n"])
report("<new" not in note, f"new TYPE_CHECKING import block: listed {len(listed)} | {note[:80]}")
sys.exit(0 if all(results) else 1)
