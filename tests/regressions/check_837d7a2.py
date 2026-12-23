"""Review of 837d7a2. Item 1: `fallback =
SnowflakeParser.FUNCTIONS.pop("ARRAY_CONSTRUCT", None)` added to the
TestGenerator class body (tests/test_generator.py) runs while the tests are
collected and breaks test_semi_structured_types (752) in another file; 752
must be planned. Item 2: the same pop added to the cleanup of
test_patch_dialect_parser (232) breaks 752 when it runs later in the
process; 752 must be listed. Guard: the same pop on the FUNCTIONS that
SnowflakeParser's own body binds lists the parser's loaders, not every test.
python check_837d7a2.py [TREE]"""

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
POP = 'SnowflakeParser.FUNCTIONS.pop("ARRAY_CONSTRUCT", None)\n'


def lines(rel):
    return (SOURCE / rel).read_text("utf-8").splitlines(keepends=True)


def plan(rel, old, new):
    patch = f"diff --git a/{rel} b/{rel}\n" + "".join(difflib.unified_diff(old, new, f"a/{rel}", f"b/{rel}"))
    analysis = analyze(patch, SOURCE, coverage)
    kept, cheap, slow = selector.plan_commit(analysis, translate, unknown, by_number, [], "c")
    return kept | cheap | slow, kept, analysis.files[0].note[:70]


results = []
rel = "tests/test_generator.py"
old = lines(rel)
body = old.index("class TestGenerator(unittest.TestCase):\n") + 1
picked, _, note = plan(rel, old, old[:body] + ["    fallback = " + POP] + old[body:])
ok = 752 in picked
results.append(ok)
print("PASS" if ok else "FAIL", f"pop in the TestGenerator class body: {len(picked)} planned, 752 {'in' if ok else 'missing'} | {note}")

rel = "tests/dialects/test_dialect.py"
old = lines(rel)
cleanup = old.index("            Snowflake.parser_class = original\n") + 1
picked, kept, note = plan(rel, old, old[:cleanup] + ["            " + POP] + old[cleanup:])
ok = 752 in kept
results.append(ok)
print("PASS" if ok else "FAIL", f"pop in the test's cleanup: {len(kept)} listed, 752 {'listed' if ok else 'not listed'} | {note}")

rel = "sqlglot/parsers/snowflake.py"
old = lines(rel)
own = old.index('    FUNCTIONS = {k: v for k, v in FUNCTIONS.items() if k != "PREDICT"}\n') + 1
picked, _, note = plan(rel, old, old[:own] + ['    FUNCTIONS.pop("ARRAY_CONSTRUCT", None)\n'] + old[own:])
ok = len(picked) < len(by_number) and 752 in picked
results.append(ok)
print("PASS" if ok else "FAIL", f"pop on the parser's own FUNCTIONS: {len(picked)} planned of {len(by_number)}, 752 {'in' if 752 in picked else 'missing'} | {note}")
sys.exit(0 if all(results) else 1)
