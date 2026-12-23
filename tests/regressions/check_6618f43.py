"""Review of 6618f43:
1. 1 put first in SQLite's Tokenizer.HEX_STRINGS, a list of pairs
   (TypeError at import), must list test 1230; one more pair must not count
   as a new element kind.
2. "if ENABLE_STRICT_MODE: strict_mode = True" at SQLite module level
   (NameError at import) must list test 866.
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
path = "sqlglot/dialects/sqlite.py"
OLD = '        HEX_STRINGS = [("x\'", "\'"), ("X\'", "\'"), ("0x", ""), ("0X", "")]\n'


def listed_for(edit):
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


listed, note = listed_for(lambda lines: replace_once(lines, OLD, OLD.replace("[(", "[1, (", 1)))
report(index[tests[1230]] in listed, f"1 first in HEX_STRINGS: listed {len(listed)}, 1230 {'in' if index[tests[1230]] in listed else 'missing'} | {note[:80]}")

listed, note = listed_for(lambda lines: replace_once(lines, OLD, OLD.replace(")]", '), ("0b", "")]', 1)))
report("<new element kind" not in note, f"one more pair in HEX_STRINGS: listed {len(listed)} | {note[:80]}")

listed, note = listed_for(lambda lines: lines + ["\n", "if ENABLE_STRICT_MODE:\n", "    strict_mode = True\n"])
report(index[tests[866]] in listed, f"if on an unbound name: listed {len(listed)}, 866 {'in' if index[tests[866]] in listed else 'missing'} | {note[:80]}")
sys.exit(0 if all(results) else 1)
