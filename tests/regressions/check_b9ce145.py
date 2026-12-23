"""Review of b9ce145, item 1: deleting Tokenizer.QUOTES in the core
tokenizer (AttributeError when the tokenizer classes are built) must list
test 1. Guard: changing the value keeps the old verdict path."""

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
QUOTES = "    QUOTES: t.ClassVar[list[tuple[str, str] | str]] = [\"'\"]\n"


def listed_for(replacement):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    assert old.count(QUOTES) == 1, "fixture line not found once"
    i = old.index(QUOTES)
    new = old[:i] + replacement + old[i + 1:]
    patch = f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    verdict = analyze(patch, SOURCE, coverage).files[0]
    return {n for n in range(coverage.test_count) if verdict.tests >> n & 1}, verdict.note


results = []
listed, note = listed_for([])
ok = index[tests[1]] in listed
results.append(ok)
print("PASS" if ok else "FAIL", f"QUOTES deleted: listed {len(listed)}, test 1 {'in' if ok else 'missing'} | {note[:80]}")

listed, note = listed_for([QUOTES.replace("[\"'\"]", "[\"'\", '\"']")])
ok = "<removed" not in note
results.append(ok)
print("PASS" if ok else "FAIL", f"QUOTES value changed: listed {len(listed)} | {note[:80]}")
sys.exit(0 if all(results) else 1)
