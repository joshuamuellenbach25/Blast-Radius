"""Review of 1752c54, item 2: a new .pytest.ini (usefixtures =
absent_fixture) makes test 1231 error; pytest 9 also reads pytest.toml and
.pytest.toml. Each added file must list test 1231."""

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
results = []
for name, body in ((".pytest.ini", ["[pytest]", "usefixtures = absent_fixture"]), ("pytest.toml", ["[pytest]", 'usefixtures = ["absent_fixture"]']), (".pytest.toml", ["[pytest]", 'usefixtures = ["absent_fixture"]'])):
    patch = (
        f"diff --git a/{name} b/{name}\nnew file mode 100644\n--- /dev/null\n+++ b/{name}\n"
        f"@@ -0,0 +1,{len(body)} @@\n" + "".join(f"+{line}\n" for line in body)
    )
    jobs = []
    kept, cheap, slow = selector.plan_commit(analyze(patch, SOURCE, coverage), translate, unknown, by_number, jobs, "c")
    listed = kept | cheap | slow
    ok = 1231 in listed
    results.append(ok)
    print("PASS" if ok else "FAIL", f"new {name}: listed {len(listed)}, 1231 {'in' if ok else 'missing'}")
sys.exit(0 if all(results) else 1)
