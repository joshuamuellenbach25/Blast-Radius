"""Review of 719d1c3. Item 1: an unconditional raise appended to
extend_props, whose first statement is `nonlocal properties` (no code), must
list its callers, test 1498 among them. Item 2: a comment added to
sqlglot/helper.py while test_to_int (1233) is edited to read that file must
list 1233, since a local run reads the pristine file. Item 4: rewording
can_quote's final raise and wrapping it over three lines must list the same
tests as rewording it on one line.
python check_719d1c3.py [TREE]"""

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


def lines(path):
    return (SOURCE / path).read_text("utf-8").splitlines(keepends=True)


results = []
parser = "sqlglot/parser.py"
old = lines(parser)
first = old.index("            nonlocal properties\n")
last = old.index("                properties = temp_props\n", first)
assert old[last + 1] == "\n" and old[first - 1].startswith("        def extend_props(")
new = old[: last + 1] + ['            raise ValueError("extend_props")\n'] + old[last + 1:]
kinds, kept, cheap, slow = plan(unified(parser, old, new))
picked = kept | cheap | slow
ok = 1498 in picked
results.append(ok)
print("PASS" if ok else "FAIL", f"raise appended to extend_props: {kinds}; {len(picked)} candidates, 1498 {'in' if ok else 'missing'}")

helper, test = "sqlglot/helper.py", "tests/test_helper.py"
old_h, old_t = lines(helper), lines(test)
new_h = old_h + ["# blast radius check\n"]
body = old_t.index("    def test_to_int(self):\n") + 1
new_t = old_t[:body] + ['        assert "blast radius check" not in open("sqlglot/helper.py").read()\n'] + old_t[body:]
kinds, kept, cheap, slow = plan(unified(helper, old_h, new_h) + unified(test, old_t, new_t))
ok = 1233 in kept
results.append(ok)
print("PASS" if ok else "FAIL", f"edited test reads a file whose comment changed: {kinds}; 1233 {'listed' if ok else 'run here' if 1233 in cheap else 'missing'}")

dialect = "sqlglot/dialects/dialect.py"
old_d = lines(dialect)
raise_at = old_d.index("        raise ValueError(f\"Unexpected argument for identify: '{identify}'\")\n")
one = list(old_d)
one[raise_at] = "        raise ValueError(f\"Unexpected value for identify: '{identify}'\")\n"
wrapped = old_d[:raise_at] + [
    "        raise ValueError(\n",
    "            f\"Unexpected value for identify: '{identify}'\"\n",
    "        )\n",
] + old_d[raise_at + 1:]
_, kept1, cheap1, slow1 = plan(unified(dialect, old_d, one))
_, kept3, cheap3, slow3 = plan(unified(dialect, old_d, wrapped))
one_line, three = kept1 | cheap1 | slow1, kept3 | cheap3 | slow3
ok = three == one_line
results.append(ok)
print("PASS" if ok else "FAIL", f"final raise reworded and wrapped: {len(three)} candidates against {len(one_line)} on one line")
sys.exit(0 if all(results) else 1)
