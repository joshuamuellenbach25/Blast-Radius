"""Review of 7fc0d77. Item 1: FUNCTIONS = () set after SnowflakeParser
builds its table breaks tests 178 and 232, which copy the table into local
subclasses without creating SnowflakeParser itself: both must be listed.
Item 3: a comment added on line 1 of tests/helpers.py changes nothing; a
coding declaration there still lists every test.
python check_7fc0d77.py [TREE]"""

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


def chosen(patch):
    analysis = analyze(patch, SOURCE, coverage)
    kept, cheap, slow = selector.plan_commit(analysis, translate, unknown, by_number, [], "c")
    return [(v.path, v.kind) for v in analysis.files], kept | cheap | slow


results = []
path = "sqlglot/parsers/snowflake.py"
old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
start = next(i for i, line in enumerate(old) if line.startswith("class SnowflakeParser"))
table = next(i for i in range(start, len(old)) if old[i].startswith("    FUNCTIONS = {"))
close = next(i for i in range(table, len(old)) if old[i] == "    }\n")
new = old[: close + 1] + ["    FUNCTIONS = ()\n"] + old[close + 1:]
kinds, picked = chosen(unified(path, old, new))
ok = {178, 232} <= picked
results.append(ok)
print("PASS" if ok else "FAIL", f"FUNCTIONS = () in SnowflakeParser: {kinds}; {len(picked)} listed, 178 and 232 {'listed' if ok else sorted({178, 232} - picked)}")

helpers = "tests/helpers.py"
old_h = (SOURCE / helpers).read_text("utf-8").splitlines(keepends=True)
for label, first, want_all in (
    ("a comment on line 1", "# test helpers\n", False),
    ("a coding declaration on line 1", "# -*- coding: latin-1 -*-\n", True),
):
    kinds, picked = chosen(unified(helpers, old_h, [first] + old_h))
    ok = (len(picked) == len(tests)) == want_all and (want_all or not picked)
    results.append(ok)
    print("PASS" if ok else "FAIL", f"{label} in tests/helpers.py: {kinds}; {len(picked)} listed")
sys.exit(0 if all(results) else 1)
