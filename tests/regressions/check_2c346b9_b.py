"""Review of 2c346b9, item 4: deleting tests/fixtures/optimizer/simplify.sql
must list the tests that open it (1434 among them), not every test. A new
fixture no test edits lists nothing; a new test module, a pytest.ini or a
.pyc under tests/ still lists every test.
python check_2c346b9_b.py [TREE]"""

import os as _os
from pathlib import Path as _Path

# REPO is this checkout. SQLGLOT is sqlglot at the pinned commit
# (python tools/fetch_sqlglot.py /tmp/sqlglot); BLAST_SOURCE overrides it.
REPO = _Path(__file__).resolve().parents[2].as_posix()
SQLGLOT = _os.environ.get("BLAST_SOURCE", "/tmp/sqlglot")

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


def chosen(patch):
    analysis = analyze(patch, SOURCE, coverage)
    kept, cheap, slow = selector.plan_commit(analysis, translate, unknown, by_number, [], "c")
    return [(v.path, v.kind) for v in analysis.files], kept | cheap | slow


def added(path, line):
    return f"diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n@@ -0,0 +1 @@\n+{line}\n"


fixture = "tests/fixtures/optimizer/simplify.sql"
lines = (SOURCE / fixture).read_text("utf-8").split("\n")
assert lines[-1] == ""
body = "".join(f"-{line}\n" for line in lines[:-1])
deleted = f"diff --git a/{fixture} b/{fixture}\ndeleted file mode 100644\n--- a/{fixture}\n+++ /dev/null\n@@ -1,{len(lines) - 1} +0,0 @@\n{body}"
results = []
kinds, picked = chosen(deleted)
ok = 1434 in picked and len(picked) < len(tests)
results.append(ok)
print("PASS" if ok else "FAIL", f"deleted fixture: {kinds}; {len(picked)} listed, 1434 {'in' if 1434 in picked else 'missing'}")
for label, patch, want_all in (
    ("new fixture no test edits", added("tests/fixtures/new_case.sql", "SELECT 1"), False),
    ("new test module", added("tests/test_new_case.py", "X = 1"), True),
    ("new tests/pytest.ini", added("tests/pytest.ini", "[pytest]"), True),
    ("new .pyc under tests", added("tests/__pycache__/helpers.cpython-313.pyc", "x"), True),
):
    kinds, picked = chosen(patch)
    ok = (len(picked) == len(tests)) == want_all and (want_all or not picked)
    results.append(ok)
    print("PASS" if ok else "FAIL", f"{label}: {kinds}; {len(picked)} listed")
sys.exit(0 if all(results) else 1)
