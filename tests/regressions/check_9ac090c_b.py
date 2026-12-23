"""Review of 9ac090c, item 1: _rename's except clause made finally in
sqlglot/generators/python.py runs the raise on every call, so the callers
that never raised (test_length) must be listed. Guard: a changed line inside
the handler body keeps the narrow selection."""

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

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else REPO)
from blast.analysis import CoverageMap, analyze  # noqa: E402

SOURCE = Path(SQLGLOT)
coverage = CoverageMap(Path(REPO + "/data/map.json"))
index = {test_id: n for n, test_id in enumerate(coverage.test_ids)}
ids = [t["id"] for t in json.loads(Path(REPO + "/sample/tests.json").read_text("utf-8"))["tests"]]
want = [test_id for test_id in ids if test_id.endswith("::test_length") and test_id.startswith("tests/test_executor.py")]
assert len(want) == 1, want
path = "sqlglot/generators/python.py"
EXCEPT = "    except Exception as ex:\n"
RAISE = '        raise Exception(f"Could not rename {repr(e)}") from ex\n'


def listed_for(old_line, new_line):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    assert old.count(old_line) == 1, f"fixture line not found once: {old_line!r}"
    new = [new_line if line == old_line else line for line in old]
    patch = f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    verdict = analyze(patch, SOURCE, coverage).files[0]
    return {n for n in range(coverage.test_count) if verdict.tests >> n & 1}, verdict.note


results = []
listed, note = listed_for(EXCEPT, "    finally:\n")
ok = index[want[0]] in listed
results.append(ok)
print("PASS" if ok else "FAIL", f"except made finally: listed {len(listed)}, test_length {'in' if ok else 'missing'} | {note[:80]}")

narrow, note2 = listed_for(RAISE, RAISE.replace("Could not rename", "Cannot rename"))
ok = len(narrow) < len(listed)
results.append(ok)
print("PASS" if ok else "FAIL", f"message changed inside the handler: listed {len(narrow)} | {note2[:80]}")
sys.exit(0 if all(results) else 1)
