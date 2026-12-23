"""Review of 55ed9d2: DAX.Tokenizer.QUOTES emptied (IndexError at
import) must list test 184; one more quote character is not a new element
kind."""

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
path = "sqlglot/dialects/dax.py"
OLD = "        QUOTES = ['\"']\n"


def listed_for(new_line):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    assert old.count(OLD) == 1, "fixture line not found once"
    new = [new_line if line == OLD else line for line in old]
    patch = f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    verdict = analyze(patch, SOURCE, coverage).files[0]
    return {n for n in range(coverage.test_count) if verdict.tests >> n & 1}, verdict.note


results = []
listed, note = listed_for("        QUOTES = []\n")
ok = index[tests[184]] in listed
results.append(ok)
print("PASS" if ok else "FAIL", f"QUOTES emptied: listed {len(listed)}, 184 {'in' if ok else 'missing'} | {note[:80]}")

listed, note = listed_for("        QUOTES = ['\"', \"'\"]\n")
ok = "<new element kind" not in note
results.append(ok)
print("PASS" if ok else "FAIL", f"one more quote: listed {len(listed)} | {note[:80]}")
sys.exit(0 if all(results) else 1)
