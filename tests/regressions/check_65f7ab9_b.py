"""Review of 65f7ab9, item 4: an unused helper nested inside test 1079
runs only when that test runs, so it lists that test, not every test.
Guards: a new method in a class and a new top-level def still take the
module path ("changed code runs at import" or the statement analysis), never
the function path."""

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


def verdict_for(path, edit):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    new = edit(list(old))
    patch = f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    return analyze(patch, SOURCE, coverage).files[0]


def after(marker, added):
    def edit(lines):
        i = next(k for k, line in enumerate(lines) if marker in line)
        return lines[: i + 1] + added + lines[i + 1:]
    return edit


results = []


def report(ok, text):
    results.append(ok)
    print("PASS" if ok else "FAIL", text)


v = verdict_for("tests/test_errors.py", after("def test_highlight_sql_single_character", ["        def unused_helper():\n", "            return 1\n", "\n"]))
listed = bin(v.tests).count("1")
report(v.kind == "test_function" and v.tests >> index[tests[1079]] & 1 and listed < 50, f"nested helper in test 1079: {v.kind}, listed {listed} | {v.note[:70]}")

v = verdict_for("tests/test_errors.py", after("class TestErrors(", ["    def test_brand_new(self):\n", "        pass\n", "\n"]))
report(v.kind == "module", f"new method in a test class: {v.kind}, listed {bin(v.tests).count('1')} | {v.note[:70]}")

v = verdict_for("sqlglot/errors.py", lambda lines: lines + ["\n", "def brand_new_helper():\n", "    return 1\n"])
report(v.kind == "module", f"new top-level def: {v.kind}, listed {bin(v.tests).count('1')} | {v.note[:70]}")
sys.exit(0 if all(results) else 1)
