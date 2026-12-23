"""Review of 62a7c11, item 2: one OSError reading
tests/dialects/test_dialect.py while the test texts are first read must not
leave a cached set without that file. The lookup for
SnowflakeParser.FUNCTIONS has to raise (the commit then lists every test),
and once reads work again it must list 178 and 232.
python check_62a7c11.py [TREE]"""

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
from blast import analysis  # noqa: E402
from blast.analysis import CoverageMap  # noqa: E402

SOURCE = Path(SQLGLOT)
coverage = CoverageMap(Path(REPO + "/data/map.json"))
tests = json.loads(Path(REPO + "/sample/tests.json").read_text("utf-8"))["tests"]
number_by_id = {t["id"]: t["number"] for t in tests}
real_read = Path.read_text
failures = {"left": 1}


def flaky_read(self, *args, **kwargs):
    if self.name == "test_dialect.py" and failures["left"]:
        failures["left"] -= 1
        raise OSError("injected read failure")
    return real_read(self, *args, **kwargs)


Path.read_text = flaky_read
try:
    first = analysis._tests_reading_attribute(SOURCE, ("SnowflakeParser",), "FUNCTIONS", coverage)
    raised = False
except OSError:
    raised = True
Path.read_text = real_read
again = analysis._tests_reading_attribute(SOURCE, ("SnowflakeParser",), "FUNCTIONS", coverage)
listed = {number_by_id.get(coverage.test_ids[n]) for n in range(coverage.test_count) if again >> n & 1}
ok = failures["left"] == 0 and raised and {178, 232} <= listed
print("PASS" if ok else "FAIL", f"read failure raised: {raised}; after recovery {len(listed)} listed, 178 and 232 {'in' if {178, 232} <= listed else 'missing'}")

# Item 1: the cleanup of test_patch_dialect_parser (232) leaves
# Snowflake.parser_class as None, which breaks test_asof_join (687) when it
# runs after it in one process; 687 must be listed, not left to a local run.
import difflib  # noqa: E402

import selector  # noqa: E402
from blast.analysis import analyze  # noqa: E402

by_number = {t["number"]: t for t in tests}
translate = [number_by_id.get(i) for i in coverage.test_ids]
unknown = [t["number"] for t in tests if t["id"] not in set(coverage.test_ids)]
rel = "tests/dialects/test_dialect.py"
old = (SOURCE / rel).read_text("utf-8").splitlines(keepends=True)
assert old.count("            Snowflake.parser_class = original\n") == 1
new = [line.replace("= original", "= None") if line == "            Snowflake.parser_class = original\n" else line for line in old]
patch = f"diff --git a/{rel} b/{rel}\n" + "".join(difflib.unified_diff(old, new, f"a/{rel}", f"b/{rel}"))
kept, cheap, slow = selector.plan_commit(analyze(patch, SOURCE, coverage), translate, unknown, by_number, [], "c")
item1 = 687 in kept
print("PASS" if item1 else "FAIL", f"cleanup leaves parser_class None: {len(kept)} listed, {len(cheap)} run here, 687 {'listed' if item1 else 'not listed'}")
sys.exit(0 if ok and item1 else 1)
