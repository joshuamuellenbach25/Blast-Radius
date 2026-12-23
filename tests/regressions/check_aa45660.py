"""Review of aa45660, item 1 (plan side): Snowflake's escape table with
an empty first key gives a module verdict that lists 358 tests and leaves
out 1053; plan_commit must add an import-check job carrying the patched
snowflake module, and none for a commit that already lists every test.
The worker side runs under WSL in check_import_check.py."""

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

SAMPLE = Path(REPO + "/sample")
SOURCE = Path(SQLGLOT)
coverage = CoverageMap(Path(REPO + "/data/map.json"))
tests = json.loads((SAMPLE / "tests.json").read_text("utf-8"))["tests"]
by_number = {t["number"]: t for t in tests}
number_by_id = {t["id"]: t["number"] for t in tests}
translate = [number_by_id.get(i) for i in coverage.test_ids]
unknown = [t["number"] for t in tests if t["id"] not in set(coverage.test_ids)]
path = "sqlglot/dialects/snowflake.py"
old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
line = r'    UNESCAPED_SEQUENCES = {"\\a": "a", "\\v": "v"}' + "\n"
i = old.index(line)
results = []
added = "diff --git a/sqlglot/new_module.py b/sqlglot/new_module.py\nnew file mode 100644\n--- /dev/null\n+++ b/sqlglot/new_module.py\n@@ -0,0 +1 @@\n+X = 1\n"
empty_key = r'    UNESCAPED_SEQUENCES = {"": "a", "\\v": "v"}' + "\n"
tsql = "sqlglot/dialects/tsql.py"
tsql_old = (SOURCE / tsql).read_text("utf-8").splitlines(keepends=True)
k = next(n for n, text in enumerate(tsql_old) if text.startswith("class TSQL("))
second_module = (
    f"diff --git a/{tsql} b/{tsql}\n--- a/{tsql}\n+++ b/{tsql}\n@@ -{k + 1},1 +{k + 1},2 @@\n {tsql_old[k]}+    EXTRA_SETTING = 1\n"
)
for label, new_line, extra, want in (
    ("empty first key", empty_key, "", ["sqlglot.dialects.snowflake"]),
    ("every test already listed (a file added in the package too)", empty_key, added, []),
    ("a second package module changed too (review of 64d45e8 item 2)", empty_key, second_module, ["sqlglot.dialects.snowflake", "sqlglot.dialects.tsql"]),
):
    patch = f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n@@ -{i + 1},1 +{i + 1},1 @@\n-{line}+{new_line}" + extra
    jobs = []
    kept, cheap, slow = selector.plan_commit(analyze(patch, SOURCE, coverage), translate, unknown, by_number, jobs, "c")
    sources = sorted(name for job in jobs for name, _, _ in getattr(job, "sources", []))
    ok = sources == want and not cheap
    results.append(ok)
    print("PASS" if ok else "FAIL", f"{label}: listed {len(kept | cheap | slow)}, 1053 {'in' if 1053 in kept else 'missing'}, import checks {sources}")
sys.exit(0 if all(results) else 1)
