"""Review of 6ea5bc7. Item 1: to_int changed to read a data file
the same patch adds at the root; a local run sees no such file, so the
commit must plan no run and list test 1233 (test_to_int). Item 6: a comment
added to tests/helpers.py (runner configuration) leaves the syntax tree as
it was and must list nothing; a real change there still lists every test.
python check_6ea5bc7_b.py [TREE]"""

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
target = number_by_id["tests/test_helper.py::TestHelper::test_to_int"]


def unified(path, old, new):
    return f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))


def plan(patch, commit):
    analysis = analyze(patch, SOURCE, coverage)
    jobs = []
    kept, cheap, slow = selector.plan_commit(analysis, translate, unknown, by_number, jobs, commit)
    return [(v.path, v.kind) for v in analysis.files], kept, cheap, [job for job in jobs if job.tests]


results = []
helper = "sqlglot/helper.py"
old = (SOURCE / helper).read_text("utf-8").splitlines(keepends=True)
start = old.index("def to_int(value: str | int | Decimal, max_digits: int = 4300) -> int | None:\n")
anchor = old.index("    ):\n", start) + 1  # inside the branch that refuses huge numbers
assert old[anchor] == "        return None\n"
new = old[:anchor] + ["        if __import__('os').path.exists('limits.json'):\n", "            return 0\n"] + old[anchor:]
data = "diff --git a/limits.json b/limits.json\nnew file mode 100644\n--- /dev/null\n+++ b/limits.json\n@@ -0,0 +1 @@\n+{}\n"
kinds, kept, cheap, runs = plan(unified(helper, old, new) + data, "data")
ok = target in kept and not runs
results.append(ok)
print("PASS" if ok else "FAIL", f"code reading a new data file: {kinds}; {target} {'listed' if target in kept else 'not listed'}, runs planned {len(runs)}, kept {len(kept)} cheap {sorted(cheap)[:5]}")
# Sample bj7g plans a local run; the same code change with an added data
# file must not, and must list what the run would have checked.
base = (SAMPLE / "commits" / "bj7g.patch").read_text("utf-8")
_, _, cheap_alone, runs_alone = plan(base, "bj7g")
kinds, kept, cheap, runs = plan(base + data, "bj7g-data")
ok = bool(runs_alone) and not runs and set(cheap_alone) <= kept
results.append(ok)
print("PASS" if ok else "FAIL", f"bj7g alone plans {len(runs_alone)} run(s) of {sorted(cheap_alone)}; with a new data file {len(runs)} run(s), {sorted(set(cheap_alone) & kept)} listed")

helpers = "tests/helpers.py"
old_h = (SOURCE / helpers).read_text("utf-8").splitlines(keepends=True)
kinds, kept, cheap, runs = plan(unified(helpers, old_h, old_h + ["# a trailing comment\n"]), "comment")
ok = not kept and not cheap
results.append(ok)
print("PASS" if ok else "FAIL", f"comment in tests/helpers.py: {kinds}; {len(kept)} listed")
changed = [line.replace('"fixtures"', '"fixtures2"') for line in old_h]
assert changed != old_h
kinds, kept, cheap, runs = plan(unified(helpers, old_h, changed), "real")
ok = len(kept) == len(tests)
results.append(ok)
print("PASS" if ok else "FAIL", f"real change in tests/helpers.py: {kinds}; {len(kept)} listed")
sys.exit(0 if all(results) else 1)
