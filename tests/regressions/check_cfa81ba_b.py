"""Review of cfa81ba, item 1: a commit that deletes MANIFEST.in and
changes a library function cannot be checked by a local run, which still
sees the file: no job, and the function's candidates stay listed. Guard:
the same function change alone still gets a job."""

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

manifest = (SOURCE / "MANIFEST.in").read_text("utf-8").splitlines(keepends=True)
deletion = (
    "diff --git a/MANIFEST.in b/MANIFEST.in\ndeleted file mode 100644\n--- a/MANIFEST.in\n+++ /dev/null\n"
    f"@@ -1,{len(manifest)} +0,0 @@\n" + "".join("-" + line for line in manifest)
)
module = "sqlglot/time.py"
old = (SOURCE / module).read_text("utf-8").splitlines(keepends=True)
i = next(k for k, line in enumerate(old) if line.startswith("def subsecond_precision("))
j = next(k for k in range(i + 1, len(old)) if old[k].strip().startswith("return"))
indent = old[j][: len(old[j]) - len(old[j].lstrip())]
new = old[:j] + [indent + "_ = 0\n"] + old[j:]
change = f"diff --git a/{module} b/{module}\n" + "".join(difflib.unified_diff(old, new, f"a/{module}", f"b/{module}"))

results = []
cases = (("MANIFEST.in deleted plus subsecond_precision changed", deletion + change, False), ("subsecond_precision changed alone", change, True))
for label, text, want_job in cases:
    jobs = []
    kept, cheap, slow = selector.plan_commit(analyze(text, SOURCE, coverage), translate, unknown, by_number, jobs, "c")
    ok = bool(jobs) and 1570 in cheap if want_job else not jobs and 1570 in kept
    results.append(ok)
    print("PASS" if ok else "FAIL", f"{label}: job {bool(jobs)}, kept {len(kept)}, cheap {len(cheap)}, 1570 kept {1570 in kept}, run {1570 in cheap}")
sys.exit(0 if all(results) else 1)
