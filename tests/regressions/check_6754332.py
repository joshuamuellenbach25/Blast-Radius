"""Review of 6754332, item 2: a new zoneinfo.py at the checkout's root
(the tests run with the root on sys.path) takes the stdlib name zoneinfo,
which sqlglot imports; test 1155 then fails. The commit must list it. Files
at the root that take no imported name keep their verdicts.
python check_6754332.py [TREE]"""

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


def added(path, line):
    return f"diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n@@ -0,0 +1 @@\n+{line}\n"


def plan(patch):
    analysis = analyze(patch, SOURCE, coverage)
    kept, cheap, slow = selector.plan_commit(analysis, translate, unknown, by_number, [], "c")
    return [(v.path, v.kind) for v in analysis.files], kept | cheap | slow


results = []
kinds, chosen = plan(added("zoneinfo.py", "REGIONS = ()"))
ok = 1155 in chosen
results.append(ok)
print("PASS" if ok else "FAIL", f"root zoneinfo.py: {kinds}; {len(chosen)} tests, 1155 {'listed' if ok else 'left out'}")
for label, patch, want in (
    ("root notes.md", added("notes.md", "text"), "other"),
    ("posts/new.md", added("posts/new.md", "text"), "other"),
    ("benchmarks/extra.py", added("benchmarks/extra.py", "X = 1"), "other"),
    ("root duckdb.backup.py (review of 6e7fa0f item 3: no module duckdb)", added("duckdb.backup.py", "X = 1"), "other"),
    ("root duckdb.py", added("duckdb.py", "X = 1"), "unknown"),
    # The review of 2c346b9 item 3 used duckdb, installed in the image; pandas is
    # imported by the tests and installed on this machine too.
    ("pandas/release-notes.md (installed: a folder cannot become it)", added("pandas/release-notes.md", "text"), "other"),
    ("sqlglotrs/notes.md (imported, not installed here)", added("sqlglotrs/notes.md", "text"), "unknown"),
):
    kinds, chosen = plan(patch)
    ok = [kind for _, kind in kinds] == [want]
    results.append(ok)
    print("PASS" if ok else "FAIL", f"{label}: {kinds}, want {want}; {len(chosen)} tests")
sys.exit(0 if all(results) else 1)
