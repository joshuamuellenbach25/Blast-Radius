"""Fresh runs, plan side: a package module-level verdict whose tests include
slow test 1106 and a few cheap ones plans a fresh job (sources carry every
changed file's patched text) that leaves 1106 out when its cheap tests pass;
the same verdict with only cheap tests worth less than a fresh start gets
the import check and lists its tests; a module verdict in a test file stays
listed with no fresh job."""

import os as _os
from pathlib import Path as _Path

# REPO is this checkout. SQLGLOT is sqlglot at the pinned commit
# (python tools/fetch_sqlglot.py /tmp/sqlglot); BLAST_SOURCE overrides it.
REPO = _Path(__file__).resolve().parents[2].as_posix()
SQLGLOT = _os.environ.get("BLAST_SOURCE", "/tmp/sqlglot")

import json
import sys
from pathlib import Path
from types import SimpleNamespace

tree = sys.argv[1] if len(sys.argv) > 1 else REPO
sys.path.insert(0, tree)
import selector  # noqa: E402

tests = json.loads(Path(REPO + "/sample/tests.json").read_text("utf-8"))["tests"]
by_number = {t["number"]: t for t in tests}
ids = sorted(by_number)
translate = list(ids)  # map index n is runtime test number ids[n]
index = {number: n for n, number in enumerate(ids)}
cheap_numbers = [n for n in ids if 0.05 < by_number[n]["seconds"] < 0.3 and n not in (1106, 1490)][:6]


def mask(numbers):
    return sum(1 << index[n] for n in numbers)


def verdict(path, kind, numbers):
    return SimpleNamespace(path=path, kind=kind, tests=mask(numbers), swaps=[], new_text="X = 1\n", note="", listed=0)


results = []
cases = (
    ("module change listing 1106", [verdict("sqlglot/optimizer/simplify.py", "module", [1106, *cheap_numbers])], True),
    ("module change listing two cheap tests", [verdict("sqlglot/optimizer/simplify.py", "module", cheap_numbers[:2])], False),
    ("module change in a test file", [verdict("tests/test_optimizer.py", "module", [1106, *cheap_numbers])], False),
)
for label, files, want_fresh in cases:
    jobs = []
    kept, cheap, slow = selector.plan_commit(SimpleNamespace(files=files), translate, [], by_number, jobs, "c")
    fresh_jobs = [job for job in jobs if getattr(job, "fresh", False)]
    if want_fresh:
        ok = len(fresh_jobs) == 1 and 1106 in slow and 1106 not in kept and fresh_jobs[0].sources and fresh_jobs[0].tests
    else:
        ok = not fresh_jobs and not cheap
    results.append(ok)
    print("PASS" if ok else "FAIL", f"{label}: kept {len(kept)} cheap {len(cheap)} slow {sorted(slow)}, fresh jobs {len(fresh_jobs)}, all jobs {len(jobs)}")
sys.exit(0 if all(results) else 1)
