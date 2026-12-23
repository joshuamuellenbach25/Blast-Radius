"""Review of 280f4bd:
1. In Athena, Hive.Tokenizer.IDENTIFIERS replaced by 1 inside a list
   concatenation (TypeError at import) must list tests 184 and 1054.
2. MAX_LEVEL += 1 added right after an annotation with no value
   (MAX_LEVEL: int; NameError at import) must list tests 184 and 1054.
"""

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
tests = {t["number"]: t["id"] for t in json.loads(Path(REPO + "/sample/tests.json").read_text("utf-8"))["tests"]}
path = "sqlglot/dialects/athena.py"


def patch_for(edit):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    new = edit(list(old))
    assert new != old, "fixture did not change"
    return f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))


def operand_one(lines):
    i = next(k for k, line in enumerate(lines) if "Hive.Tokenizer.IDENTIFIERS" in line)
    lines[i] = lines[i].replace("Hive.Tokenizer.IDENTIFIERS", "1", 1)
    return lines


def annotation_then_add(lines):
    i = next(k for k, line in enumerate(lines) if line.startswith("class Athena("))
    return lines[: i + 1] + ["    MAX_LEVEL: int\n", "    MAX_LEVEL += 1\n"] + lines[i + 1:]


results = []
for label, edit in (("IDENTIFIERS made 1", operand_one), ("MAX_LEVEL: int then +=", annotation_then_add)):
    verdict = analyze(patch_for(edit), SOURCE, coverage).files[0]
    listed = {n for n in range(coverage.test_count) if verdict.tests >> n & 1}
    missing = [number for number in (184, 1054) if index[tests[number]] not in listed]
    ok = not missing
    results.append(ok)
    print("PASS" if ok else "FAIL", f"{label}: listed {len(listed)}, missing {missing} | {verdict.note[:90]}")
sys.exit(0 if all(results) else 1)
