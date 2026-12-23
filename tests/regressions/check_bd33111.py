"""Review of bd33111, item 1 (plan side): parse_one's docstring
reworded plus an assertion on the old wording in test_parse_empty. The warm
run cannot apply a docstring, so the commit must run fresh (sources carry
both patched files) or list test_parse_empty. Writes docstring_job.json for
check_fresh_wsl.py, which runs it fresh under WSL."""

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
target = number_by_id["tests/test_parser.py::TestParser::test_parse_empty"]


def unified(path, old, new):
    return f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))


init = "sqlglot/__init__.py"
init_old = (SOURCE / init).read_text("utf-8").splitlines(keepends=True)
doc = "    Parses the given SQL string and returns a syntax tree.\n"
assert init_old.count(doc) == 1
init_new = [("    Parses the given SQL string and returns one syntax tree.\n" if line == doc else line) for line in init_old]
test = "tests/test_parser.py"
test_old = (SOURCE / test).read_text("utf-8").splitlines(keepends=True)
anchor = test_old.index("    def test_parse_empty(self):\n")
test_new = test_old[: anchor + 3] + ['        self.assertIn("returns a syntax tree", parse_one.__doc__)\n'] + test_old[anchor + 3:]
patch = unified(init, init_old, init_new) + unified(test, test_old, test_new)
analysis = analyze(patch, SOURCE, coverage)
jobs = []
kept, cheap, slow = selector.plan_commit(analysis, translate, unknown, by_number, jobs, "doc")
fresh_jobs = [job for job in jobs if getattr(job, "fresh", False)]
kinds = [(v.path, v.kind) for v in analysis.files]
ok = target in kept or any(target in {t["number"] for t in job.tests} for job in fresh_jobs)
print("PASS" if ok else "FAIL", f"docstring plus asserting test: {kinds}; kept {len(kept)} cheap {len(cheap)}; fresh jobs {len(fresh_jobs)}; {target} {'listed or run fresh' if ok else 'only in a warm run'}")
if fresh_jobs:
    job = fresh_jobs[0]
    (KIT / "docstring_job.json").write_text(json.dumps([{"commit": "docstring", "kinds": [k for _, k in kinds], "sources": [list(s) for s in job.sources], "tests": job.tests, "expect_failed": [target]}]), "utf-8")
sys.exit(0 if ok else 1)
