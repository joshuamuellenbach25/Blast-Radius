"""Review of ef3e8e0. Item 1: add_table's depth message reworded and
"assert normalized_column_mapping" appended after its last line; test 1553
fails and must be a candidate. The same shape with two blank lines before the
appended statement and an inner edit (_qualify_comprehensions) must list the
function's callers, 1548 among them (structural, the test was not run). Item 2:
merge_ranges([]) made None while
test_merge_ranges moves that assertion into a child interpreter, which a
local run cannot patch: test 1231 must be listed, not run here.
python check_ef3e8e0.py [TREE]"""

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

# Scratch folder for files a check writes (BLAST_SCRATCH overrides it).
KIT = Path(_os.environ.get("BLAST_SCRATCH", "/tmp/blast-regressions"))
KIT.mkdir(parents=True, exist_ok=True)
SOURCE = Path(SQLGLOT)
SAMPLE = Path(REPO + "/sample")
coverage = CoverageMap(Path(REPO + "/data/map.json"))
tests = json.loads((SAMPLE / "tests.json").read_text("utf-8"))["tests"]
by_number = {t["number"]: t for t in tests}
number_by_id = {t["id"]: t["number"] for t in tests}
translate = [number_by_id.get(i) for i in coverage.test_ids]
unknown = [t["number"] for t in tests if t["id"] not in set(coverage.test_ids)]


def unified(path, old, new):
    return f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))


def plan(patch):
    analysis = analyze(patch, SOURCE, coverage)
    kept, cheap, slow = selector.plan_commit(analysis, translate, unknown, by_number, [], "c")
    return [(v.path, v.kind) for v in analysis.files], kept, cheap, slow


results = []
schema = "sqlglot/schema.py"
old = (SOURCE / schema).read_text("utf-8").splitlines(keepends=True)
message = old.index('                f"Table {table.sql(dialect=self.dialect)} must match the "\n')
last = old.index("        self._find_cache.clear()\n", message)
assert old[last + 1] == "\n" and old[last + 2].startswith("    def column_names(")
new = list(old)
new[message] = '                f"Table {table.sql(dialect=self.dialect)} has to match the "\n'
new = new[: last + 2] + ["        assert normalized_column_mapping\n", "\n"] + new[last + 2:]
kinds, kept, cheap, slow = plan(unified(schema, old, new))
picked = kept | cheap | slow
ok = 1553 in picked
results.append(ok)
print("PASS" if ok else "FAIL", f"message reworded plus assert appended: {kinds}; {len(picked)} candidates, 1553 {'in' if ok else 'missing'}")

qualify = "sqlglot/optimizer/qualify_columns.py"
old_q = (SOURCE / qualify).read_text("utf-8").splitlines(keepends=True)
start = old_q.index("def _qualify_comprehensions(scope: Scope, resolver: Resolver) -> None:\n")
inner = old_q.index("                column.replace(column.to_dot(include_dots=False))\n", start)
end = old_q.index("        scope.clear_cache()\n", start)
assert old_q[end + 1] == "\n" and old_q[end + 2] == "\n" and old_q[end + 3].startswith("def ")
new_q = list(old_q)
new_q[inner] = "                column.replace(column.to_dot(include_dots=True))\n"
new_q = new_q[: end + 3] + ["    assert converted\n", "\n"] + new_q[end + 3:]
kinds, kept, cheap, slow = plan(unified(qualify, old_q, new_q))
picked = kept | cheap | slow
ok = 1548 in picked
results.append(ok)
print("PASS" if ok else "FAIL", f"inner edit plus assert appended: {kinds}; {len(picked)} candidates, 1548 {'in' if ok else 'missing'}")

helper = "sqlglot/helper.py"
old_h = (SOURCE / helper).read_text("utf-8").splitlines(keepends=True)
empty = old_h.index("        return []\n", old_h.index("def merge_ranges(ranges: list[tuple[t.Any, t.Any]]) -> list[tuple[t.Any, t.Any]]:\n"))
new_h = list(old_h)
new_h[empty] = "        return None\n"
test = "tests/test_helper.py"
old_t = (SOURCE / test).read_text("utf-8").splitlines(keepends=True)
first = old_t.index("        self.assertEqual([], merge_ranges([]))\n")
new_t = list(old_t)
new_t[first] = (
    "        __import__('subprocess').run([__import__('sys').executable, '-c', "
    "'from sqlglot.helper import merge_ranges; assert merge_ranges([]) == []'], check=True)\n"
)
kinds, kept, cheap, slow = plan(unified(helper, old_h, new_h) + unified(test, old_t, new_t))
ok = 1231 in kept
results.append(ok)
print("PASS" if ok else "FAIL", f"assertion moved into a child interpreter: {kinds}; 1231 {'listed' if ok else 'run here' if 1231 in cheap else 'missing'}")
sys.exit(0 if all(results) else 1)
