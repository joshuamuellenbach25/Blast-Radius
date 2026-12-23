"""Review of 62a7c11, item 4: an unused helper method added to
TestHelper listed every test (1620, 36.817 s) through "no creators and no
readers". A test class's names reach only the test files that load its
module, so the plan must list TestHelper's tests and far fewer than every
test. Guard: a call added at a test module's top level (it runs while the
tests are collected, before any test) still lists every test.
python check_62a7c11_b.py [TREE]"""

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
tests = json.loads(Path(REPO + "/sample/tests.json").read_text("utf-8"))["tests"]
by_number = {t["number"]: t for t in tests}
number_by_id = {t["id"]: t["number"] for t in tests}
translate = [number_by_id.get(i) for i in coverage.test_ids]
unknown = [t["number"] for t in tests if t["id"] not in set(coverage.test_ids)]
rel = "tests/test_helper.py"
old = (SOURCE / rel).read_text("utf-8").splitlines(keepends=True)
at = old.index("class TestHelper(unittest.TestCase):\n") + 1


def plan(new):
    patch = f"diff --git a/{rel} b/{rel}\n" + "".join(difflib.unified_diff(old, new, f"a/{rel}", f"b/{rel}"))
    analysis = analyze(patch, SOURCE, coverage)
    kept, cheap, slow = selector.plan_commit(analysis, translate, unknown, by_number, [], "c")
    return kept | cheap | slow, analysis.files[0].note[:70]


helper_tests = {n for n, t in by_number.items() if t["id"].startswith(f"{rel}::TestHelper::")}
listed, note = plan(old[:at] + ["    def _identity(self, value):\n", "        return value\n", "\n"] + old[at:])
ok = helper_tests <= listed and len(listed) < 200
print("PASS" if ok else "FAIL", f"unused helper added to TestHelper: {len(listed)} listed, TestHelper's {len(helper_tests)} {'in' if helper_tests <= listed else 'missing'} | {note}")
end = old.index("class TestHelper(unittest.TestCase):\n")
called, note2 = plan(old[:end] + ["print('collected')\n", "\n"] + old[end:])
guard = len(called) == len(by_number)
print("PASS" if guard else "FAIL", f"call added at the module's top level: {len(called)} listed of {len(by_number)} | {note2}")
dialect, note3 = plan(old[:end] + ["from sqlglot.dialects.dialect import Dialect\n", "\n", "\n", "class _Collected(Dialect):\n", "    pass\n", "\n", "\n"] + old[end:])
guard2 = len(dialect) == len(by_number)
print("PASS" if guard2 else "FAIL", f"Dialect subclass added at the module's top level: {len(dialect)} listed of {len(by_number)} | {note3}")
sys.exit(0 if ok and guard and guard2 else 1)
