"""Review of 5a7e384:
1. Tokenizer.QUOTES left as an annotation with no value (AttributeError when
   the tokenizer classes are built) must list test 1.
4. FIRST = 0 and LAST = 1 swapped in sqlglot/executor/env.py is a move, not
   a removal: no <removed> claim and not every test.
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
    assert new != old, f"fixture did not change {path}"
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


QUOTES = "    QUOTES: t.ClassVar[list[tuple[str, str] | str]] = [\"'\"]\n"
listed, note = listed_for("sqlglot/tokens.py", lambda lines: replace_once(lines, QUOTES, "    QUOTES: t.ClassVar[list[tuple[str, str] | str]]\n"))
report(index[tests[1]] in listed, f"QUOTES value dropped: listed {len(listed)} | {note[:80]}")


def swap(lines):
    i = lines.index("FIRST = 0\n")
    assert lines[i + 1] == "LAST = 1\n"
    lines[i], lines[i + 1] = lines[i + 1], lines[i]
    return lines


listed, note = listed_for("sqlglot/executor/env.py", swap)
report("<removed" not in note and len(listed) < coverage.test_count, f"FIRST and LAST swapped: listed {len(listed)} | {note[:80]}")
sys.exit(0 if all(results) else 1)
