"""Review of 087d0fa:
1. to_int's docstring replaced by `return None` must list test 1233
   (test_helper::test_to_int), which fails after the edit.
2. TestHelper.tearDown = unittest.TestCase.fail appended to tests/test_helper.py
   must list every test in that file.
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
map_index = {test_id: n for n, test_id in enumerate(coverage.test_ids)}
test_1233 = map_index["tests/test_helper.py::TestHelper::test_to_int"]


def patch_for(path, edit):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    new = edit(list(old))
    assert new != old, f"fixture did not change {path}"
    body = "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    return f"diff --git a/{path} b/{path}\n" + body


def docstring_to_return(lines):
    i = next(k for k, line in enumerate(lines) if line.startswith("def to_int("))
    j = next(k for k in range(i, i + 6) if lines[k].strip().startswith('"""'))
    end = j if lines[j].strip().count('"""') == 2 else next(k for k in range(j + 1, j + 40) if '"""' in lines[k])
    indent = lines[j][: len(lines[j]) - len(lines[j].lstrip())]
    return lines[:j] + [f"{indent}return None\n"] + lines[end + 1:]


def chosen(text):
    verdict = analyze(text, SOURCE, coverage).files[0]
    return {n for n in range(coverage.test_count) if verdict.tests >> n & 1}, verdict


results = []
listed, verdict = chosen(patch_for("sqlglot/helper.py", docstring_to_return))
ok = test_1233 in listed
results.append(ok)
print("PASS" if ok else "FAIL", f"to_int docstring to return None: listed {len(listed)}, test 1233 {'in' if ok else 'missing'} | {verdict.note[:90]}")

listed, verdict = chosen(patch_for("tests/test_helper.py", lambda ls: ls + ["\n", "TestHelper.tearDown = unittest.TestCase.fail\n"]))
file_tests = {n for n in range(coverage.test_count) if coverage.tests_in_test_file("tests/test_helper.py") >> n & 1}
ok = bool(file_tests) and file_tests <= listed
results.append(ok)
print("PASS" if ok else "FAIL", f"TestHelper.tearDown reassigned: listed {len(listed)}, file tests {len(file_tests)}, missing {len(file_tests - listed)} | {verdict.note[:90]}")
sys.exit(0 if all(results) else 1)
