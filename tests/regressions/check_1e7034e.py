"""Review of 1e7034e, findings 2, 3 and 5:
2. Dropping exp.Binary from PythonGenerator's subclasses() call breaks the
   import of sqlglot.executor: every test in tests/test_executor.py.
3. Renaming "col" in Token._attrs (read at import by __slots__) lists every test.
5. With no analysis time left, every commit lists every test and the run
   still answers all 30 commits.
"""

import os as _os
from pathlib import Path as _Path

# REPO is this checkout. SQLGLOT is sqlglot at the pinned commit
# (python tools/fetch_sqlglot.py /tmp/sqlglot); BLAST_SOURCE overrides it.
REPO = _Path(__file__).resolve().parents[2].as_posix()
SQLGLOT = _os.environ.get("BLAST_SOURCE", "/tmp/sqlglot")

import difflib
import io
import json
import os
import sys
import tempfile
from pathlib import Path

TREE = sys.argv[1] if len(sys.argv) > 1 else REPO
sys.path.insert(0, TREE)
os.environ["BLAST_DATA"] = REPO + "/sample"
os.environ["BLAST_SOURCE"] = SQLGLOT
import selector  # noqa: E402
from blast.analysis import CoverageMap, analyze  # noqa: E402

SOURCE = Path(SQLGLOT)
coverage = CoverageMap(Path(TREE) / "data" / "map.json")


def patch_for(path, old_fragment, new_fragment):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    hits = [i for i, line in enumerate(old) if old_fragment in line]
    assert hits, f"fixture: {old_fragment!r} not in {path}"
    new = list(old)
    new[hits[0]] = old[hits[0]].replace(old_fragment, new_fragment, 1)
    body = "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    return f"diff --git a/{path} b/{path}\n" + body


def bits(mask):
    return {n for n in range(coverage.test_count) if mask >> n & 1}


results = []
verdict = analyze(patch_for("sqlglot/generators/python.py", "subclasses(exp.__name__, exp.Binary)", "subclasses(exp.__name__)"), SOURCE, coverage).files[0]
executor = bits(coverage.tests_in_test_file("tests/test_executor.py"))
missing = executor - bits(verdict.tests)
ok = bool(executor) and not missing
results.append(ok)
print("PASS" if ok else "FAIL", f"PythonGenerator subclasses: listed {len(bits(verdict.tests))}, executor tests {len(executor)}, missing {len(missing)} | {verdict.note[:100]}")

attrs_line = next(line for line in (SOURCE / "sqlglot/tokenizer_core.py").read_text("utf-8").splitlines() if '"col"' in line)
verdict = analyze(patch_for("sqlglot/tokenizer_core.py", '"col"', '"column"'), SOURCE, coverage).files[0]
ok = len(bits(verdict.tests)) == coverage.test_count
results.append(ok)
print("PASS" if ok else "FAIL", f"Token._attrs {attrs_line.strip()!r}: listed {len(bits(verdict.tests))} | {verdict.note[:100]}")

selector.time_budget = lambda count: 0.0
out = tempfile.TemporaryFile()
saved = os.dup(1)
os.dup2(out.fileno(), 1)
try:
    selector.main()
finally:
    os.dup2(saved, 1)
    sys.stdout = io.TextIOWrapper(os.fdopen(os.dup(1), "wb"), encoding="utf-8")
out.seek(0)
answers = [json.loads(line) for line in out.read().decode("utf-8").splitlines()]
full = sum(1 for a in answers if sum(len(w) for w in a["workers"]) == 1620)
ok = len(answers) == 30 and full == 30
results.append(ok)
print("PASS" if ok else "FAIL", f"no analysis time: {len(answers)} answers, {full} list all 1620 tests")
sys.stdout.flush()
sys.exit(0 if all(results) else 1)
