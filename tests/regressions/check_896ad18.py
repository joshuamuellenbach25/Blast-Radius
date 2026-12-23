"""Review of 896ad18:
2. Tokenizer.HINT_START moved below the KEYWORDS dict that reads it
   (NameError when the class is built) must list test 1.
1. A README change plus an edit to TestDiff.test_simple that reads the
   README: the local run sees the old README, so test_simple stays listed
   even when the run comes back clean.
Guard: FIRST = 0 and LAST = 1 swapped (no read between) still lists few.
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

tree = sys.argv[1] if len(sys.argv) > 1 else REPO
sys.path.insert(0, tree)
import selector  # noqa: E402
from blast.analysis import CoverageMap, analyze  # noqa: E402

SOURCE = Path(SQLGLOT)
coverage = CoverageMap(Path(REPO + "/data/map.json"))
index = {test_id: n for n, test_id in enumerate(coverage.test_ids)}
tests = json.loads(Path(REPO + "/sample/tests.json").read_text("utf-8"))["tests"]
by_number = {t["number"]: t for t in tests}
number_by_id = {t["id"]: t["number"] for t in tests}
translate = [number_by_id.get(i) for i in coverage.test_ids]
unknown = [t["number"] for t in tests if t["id"] not in set(coverage.test_ids)]


def diff(path, edit):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    new = edit(list(old))
    assert new != old, f"fixture did not change {path}"
    return f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))


def move_hint(lines):
    hint = "    HINT_START = \"/*+\"\n"
    assert lines.count(hint) == 1
    i = lines.index(hint)
    start = next(k for k in range(i, len(lines)) if lines[k].startswith("    KEYWORDS"))
    end = next(k for k in range(start, len(lines)) if lines[k] == "    }\n")
    assert any("HINT_START" in line for line in lines[start:end]), "KEYWORDS must read HINT_START"
    del lines[i]
    lines.insert(end, hint)  # end shifted up by one: lands right after the closing brace
    return lines


results = []


def report(ok, text):
    results.append(ok)
    print("PASS" if ok else "FAIL", text)


verdict = analyze(diff("sqlglot/tokens.py", move_hint), SOURCE, coverage).files[0]
listed = {n for n in range(coverage.test_count) if verdict.tests >> n & 1}
report(index["tests/dialects/test_athena.py::TestAthena::test_create_table"] in listed, f"HINT_START moved below KEYWORDS: listed {len(listed)} | {verdict.note[:70]}")


def edit_test(lines):
    i = next(k for k, line in enumerate(lines) if "def test_simple(self):" in line)
    return lines[: i + 1] + ['        open("README.md").read()\n'] + lines[i + 1:]


patch = diff("README.md", lambda lines: lines + ["\n", "A new line.\n"]) + diff("tests/test_diff.py", edit_test)
result = analyze(patch, SOURCE, coverage)
jobs = []
kept, cheap, slow = selector.plan_commit(result, translate, unknown, by_number, jobs, "mixed")
simple = number_by_id["tests/test_diff.py::TestDiff::test_simple"]
report(simple in kept, f"README plus edited test: test_simple {'kept' if simple in kept else 'not kept'} (kept {len(kept)}, cheap {len(cheap)}) | {[v.kind for v in result.files]}")


def swap(lines):
    i = lines.index("FIRST = 0\n")
    lines[i], lines[i + 1] = lines[i + 1], lines[i]
    return lines


verdict = analyze(diff("sqlglot/executor/env.py", swap), SOURCE, coverage).files[0]
report(bin(verdict.tests).count("1") < 100 and "<read before" not in verdict.note, f"FIRST and LAST swapped: listed {bin(verdict.tests).count('1')} | {verdict.note[:70]}")
sys.exit(0 if all(results) else 1)
