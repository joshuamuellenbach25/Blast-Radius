"""Review of cfa81ba, item 2: del HINT_START right after its class
assignment in sqlglot/tokens.py (NameError when KEYWORDS reads it) must
list test 1."""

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
path = "sqlglot/tokens.py"
HINT = "    HINT_START = \"/*+\"\n"
old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
assert old.count(HINT) == 1
i = old.index(HINT)
new = old[: i + 1] + ["    del HINT_START\n"] + old[i + 1:]
patch = f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
verdict = analyze(patch, SOURCE, coverage).files[0]
listed = {n for n in range(coverage.test_count) if verdict.tests >> n & 1}
ok = index[tests[1]] in listed
print("PASS" if ok else "FAIL", f"del HINT_START: listed {len(listed)}, test 1 {'in' if ok else 'missing'} | {verdict.note[:80]}")
sys.exit(0 if ok else 1)
