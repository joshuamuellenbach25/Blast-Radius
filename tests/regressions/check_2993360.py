"""Review of 2993360:
1. AthenaGenerator.__slots__ entry "_trino_generator" made "trino-generator"
   (TypeError when the class is built) must list test 10.
2. "if FEATURE_ENABLED: FEATURE_DEFAULT = False" added to the Exasol dialect
   (NameError at import) must list test 394; the same block under a bound
   name must claim no unbound name.
4. "MIDDLE" added to Parser.TRIM_TYPES imports fine and must not list
   every test.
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


def patch_for(path, edit):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    new = edit(list(old))
    assert new != old, f"fixture did not change {path}"
    return f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))


def replace_once(lines, old, new):
    assert lines.count(old) == 1, f"fixture line not found once: {old!r}"
    lines[lines.index(old)] = new
    return lines


def listed_for(path, edit):
    verdict = analyze(patch_for(path, edit), SOURCE, coverage).files[0]
    return {n for n in range(coverage.test_count) if verdict.tests >> n & 1}, verdict.note


results = []


def report(ok, text):
    results.append(ok)
    print("PASS" if ok else "FAIL", text)


listed, note = listed_for("sqlglot/generators/athena.py", lambda lines: replace_once(
    lines, '    __slots__ = ("_hive_generator", "_trino_generator")\n', '    __slots__ = ("_hive_generator", "trino-generator")\n'))
report(index[tests[10]] in listed, f"slot name made trino-generator: listed {len(listed)}, test 10 {'in' if index[tests[10]] in listed else 'missing'} | {note[:80]}")

listed, note = listed_for("sqlglot/dialects/exasol.py", lambda lines: lines + ["\n", "if FEATURE_ENABLED:\n", "    FEATURE_DEFAULT = False\n"])
report(index[tests[394]] in listed, f"if on an unbound name: listed {len(listed)}, test 394 {'in' if index[tests[394]] in listed else 'missing'} | {note[:80]}")

listed, note = listed_for("sqlglot/dialects/exasol.py", lambda lines: lines + ["\n", "if Exasol:\n", "    FEATURE_DEFAULT = False\n"])
report("<unbound" not in note, f"if on a bound name: listed {len(listed)} | {note[:80]}")

listed, note = listed_for("sqlglot/parser.py", lambda lines: replace_once(
    lines, '    TRIM_TYPES: t.ClassVar = {"LEADING", "TRAILING", "BOTH"}\n', '    TRIM_TYPES: t.ClassVar = {"LEADING", "TRAILING", "BOTH", "MIDDLE"}\n'))
report(len(listed) < coverage.test_count, f"MIDDLE added to TRIM_TYPES: listed {len(listed)} of {coverage.test_count} | {note[:80]}")
sys.exit(0 if all(results) else 1)
