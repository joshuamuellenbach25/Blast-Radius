"""Review of 9ac090c, item 2: in_trie's return annotation made
int('bad') in sqlglot/trie.py, which evaluates annotations (ValueError at
import), must list tests/dialects/test_athena.py::TestAthena::test_athena.
Guard: the same edit where annotations are not evaluated (tokens.py has the
future import) claims no call."""

import os as _os
from pathlib import Path as _Path

# REPO is this checkout. SQLGLOT is sqlglot at the pinned commit
# (python tools/fetch_sqlglot.py /tmp/sqlglot); BLAST_SOURCE overrides it.
REPO = _Path(__file__).resolve().parents[2].as_posix()
SQLGLOT = _os.environ.get("BLAST_SOURCE", "/tmp/sqlglot")

import difflib
import re
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else REPO)
from blast.analysis import CoverageMap, analyze  # noqa: E402

SOURCE = Path(SQLGLOT)
coverage = CoverageMap(Path(REPO + "/data/map.json"))
index = {test_id: n for n, test_id in enumerate(coverage.test_ids)}
WANT = "tests/dialects/test_athena.py::TestAthena::test_athena"


def listed_for(path, marker):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    i = next(k for k, line in enumerate(old) if line.lstrip().startswith(marker) and re.search(r"\) -> [^:]+:$", line.rstrip("\n")))
    new = list(old)
    new[i] = re.sub(r"\) -> [^:]+:$", ") -> int('bad'):", old[i].rstrip("\n")) + "\n"
    assert new != old, "fixture did not change"
    patch = f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    verdict = analyze(patch, SOURCE, coverage).files[0]
    return {n for n in range(coverage.test_count) if verdict.tests >> n & 1}, verdict.note


results = []
listed, note = listed_for("sqlglot/trie.py", "def in_trie(")
ok = index[WANT] in listed
results.append(ok)
print("PASS" if ok else "FAIL", f"in_trie -> int('bad'): listed {len(listed)}, test_athena {'in' if ok else 'missing'} | {note[:80]}")

listed, note = listed_for("sqlglot/tokens.py", "def ")
ok = "<call>" not in note
results.append(ok)
print("PASS" if ok else "FAIL", f"same edit with the future import: listed {len(listed)} | {note[:80]}")
sys.exit(0 if all(results) else 1)
