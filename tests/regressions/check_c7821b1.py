"""Review of c7821b1, findings 1 and 2, plus a control:
1. Parser._match_l_paren's error moved out of its guard must list test 525
   (test_oracle::test_listagg), which errors after the edit.
2. DEFAULT_DIALECT = Dremoi (an unbound name) in the Dremio module must list
   test 308 (test_dremio::test_type_mappings): at module level every test,
   in the class body every test that loads the class.
3. Control: DEFAULT_DIALECT = Dremio at the end of the module (bound) is not
   treated as an import failure.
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
tests = json.loads(Path(REPO + "/sample/tests.json").read_text("utf-8"))["tests"]
map_index = {test_id: n for n, test_id in enumerate(coverage.test_ids)}
by_number = {t["number"]: t["id"] for t in tests}


def patch_for(path, edit):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    new = edit(list(old))
    assert new != old, f"fixture did not change {path}"
    body = "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    return f"diff --git a/{path} b/{path}\n" + body


def listed(text):
    verdict = analyze(text, SOURCE, coverage).files[0]
    return {n for n in range(coverage.test_count) if verdict.tests >> n & 1}, verdict


def move_error_out(lines):
    i = next(k for k, line in enumerate(lines) if "def _match_l_paren" in line)
    assert 'raise_error("Expecting (")' in lines[i + 2]
    raise_line = lines[i + 2]
    return lines[: i + 2] + [raise_line.replace('self.raise_error("Expecting (")', "pass"), raise_line[4:]] + lines[i + 3:]


def class_body(statement):
    def edit(lines):
        i = next(k for k, line in enumerate(lines) if "SUPPORTS_VALUES_DEFAULT = False" in line)
        return lines[: i + 1] + [f"    {statement}\n"] + lines[i + 1:]
    return edit


results = []
cases = [
    ("moved error", "sqlglot/parser.py", move_error_out, 525, None),
    # 9c2388f listed every test here; since the 33211fc review fixes, a dialect
    # module that fails to import lists every test that loads it.
    ("module unbound", "sqlglot/dialects/dremio.py", lambda ls: ls + ["DEFAULT_DIALECT = Dremoi\n"], 308, None),
    ("class unbound", "sqlglot/dialects/dremio.py", class_body("DEFAULT_DIALECT = Dremoi"), 308, None),
    ("module bound", "sqlglot/dialects/dremio.py", lambda ls: ls + ["DEFAULT_DIALECT = Dremio\n"], None, "not all"),
]
for label, path, edit, must_list, size in cases:
    chosen, verdict = listed(patch_for(path, edit))
    ok = True
    if must_list is not None:
        ok &= map_index[by_number[must_list]] in chosen
    if size == "all":
        ok &= len(chosen) == coverage.test_count
    if size == "not all":
        ok &= len(chosen) < coverage.test_count
    results.append(ok)
    print("PASS" if ok else "FAIL", f"{label}: {verdict.kind}, listed {len(chosen)} | {verdict.note[:110]}")
sys.exit(0 if all(results) else 1)
