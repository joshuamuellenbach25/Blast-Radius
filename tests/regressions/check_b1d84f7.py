"""Review of b1d84f7:
1. StarRocks COMMENTS pair ("/*", "*/") cut to ("/*",) (IndexError at
   import) must list test 184.
2. "SELECT": TokenType.SELECT reversed to TokenType.SELECT: "SELECT" in the
   core tokenizer (TypeError at import) must list test 1.
A new keyword entry of the kinds already there must not count as a new
element kind.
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


def listed_for(path, old_line, new_lines):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    assert old.count(old_line) == 1, f"fixture line not found once: {old_line!r}"
    i = old.index(old_line)
    new = old[:i] + new_lines + old[i + 1:]
    patch = f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    verdict = analyze(patch, SOURCE, coverage).files[0]
    return {n for n in range(coverage.test_count) if verdict.tests >> n & 1}, verdict.note


results = []


def report(ok, text):
    results.append(ok)
    print("PASS" if ok else "FAIL", text)


listed, note = listed_for("sqlglot/dialects/starrocks.py", '        COMMENTS = ["--", ("/*", "*/")]\n', ['        COMMENTS = ["--", ("/*",)]\n'])
report(index[tests[184]] in listed, f"comment pair cut to one: listed {len(listed)}, 184 {'in' if index[tests[184]] in listed else 'missing'} | {note[:80]}")

SELECT = '        "SELECT": TokenType.SELECT,\n'
listed, note = listed_for("sqlglot/tokens.py", SELECT, ['        TokenType.SELECT: "SELECT",\n'])
report(index[tests[1]] in listed, f"keyword entry reversed: listed {len(listed)}, 1 {'in' if index[tests[1]] in listed else 'missing'} | {note[:80]}")

listed, note = listed_for("sqlglot/tokens.py", SELECT, [SELECT, '        "SELECTX": TokenType.SELECT,\n'])
report("<new element kind" not in note, f"one more keyword entry: listed {len(listed)} | {note[:80]}")
sys.exit(0 if all(results) else 1)
