"""Review of dcdf22e, item 1: sample 2vdj's patch with a plain unified
README diff (a ---/+++ pair, no git header) appended must still list its
labeled failure 1377, and the parser must see two files."""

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
from blast.patch import parse_patch  # noqa: E402

SAMPLE = Path(REPO + "/sample")
SOURCE = Path(SQLGLOT)
coverage = CoverageMap(Path(REPO + "/data/map.json"))
tests = json.loads((SAMPLE / "tests.json").read_text("utf-8"))["tests"]
by_number = {t["number"]: t for t in tests}
number_by_id = {t["id"]: t["number"] for t in tests}
translate = [number_by_id.get(i) for i in coverage.test_ids]
unknown = [t["number"] for t in tests if t["id"] not in set(coverage.test_ids)]
first = (SOURCE / "README.md").read_text("utf-8").splitlines()[0]
readme = f"--- a/README.md\n+++ b/README.md\n@@ -1,1 +1,2 @@\n {first}\n+A new line.\n"
text = (SAMPLE / "commits" / "2vdj.patch").read_bytes().decode("utf-8")
text = text if text.endswith("\n") else text + "\n"
combined = text + readme
files = parse_patch(combined)
jobs = []
kept, cheap, slow = selector.plan_commit(analyze(combined, SOURCE, coverage), translate, unknown, by_number, jobs, "2vdj")
listed = kept | cheap | slow
ok = len(files) == 2 and 1377 in listed
print("PASS" if ok else "FAIL", f"files {[f.path for f in files]}, listed {len(listed)}, 1377 {'in' if 1377 in listed else 'missing'}")
sys.exit(0 if ok else 1)
