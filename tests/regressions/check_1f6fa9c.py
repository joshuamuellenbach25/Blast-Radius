"""Review of 1f6fa9c:
1. Tokenizer.__slots__ entry "_core" made "core-state" (TypeError when the
   class is built, so sqlglot fails to import) must list test 1079.
2. Uncache.arg_types made {**True, "exists": False} (TypeError at import)
   must list test 1079.
3. An unused tuple of strings added to sqlglot/__init__.py imports fine and
   must not list every test.
4. A new keyword argument on Tokenizer.__init__ is a method change, not a
   special-name change.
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


def replace_once(lines, old, new, after=None):
    start = 0 if after is None else next(k for k, line in enumerate(lines) if line.startswith(after))
    i = next(k for k in range(start, len(lines)) if lines[k] == old)
    lines[i] = new
    return lines


def slot_name(lines):
    return replace_once(lines, '        "_core",\n', '        "core-state",\n', after="class Tokenizer(")


def unpack_bool(lines):
    return replace_once(lines, '    arg_types = {"this": True, "exists": False}\n', '    arg_types = {**True, "exists": False}\n', after="class Uncache(")


def unused_tuple(lines):
    return lines + ['\n', '_FILE_SUFFIXES = ("sql", "sqlglot")\n']


def init_keyword(lines):
    return replace_once(
        lines,
        "    def __init__(self, dialect: DialectType = None) -> None:\n",
        "    def __init__(self, dialect: DialectType = None, strict: bool = False) -> None:\n",
        after="class Tokenizer(",
    )


def listed_for(path, edit):
    verdict = analyze(patch_for(path, edit), SOURCE, coverage).files[0]
    return {n for n in range(coverage.test_count) if verdict.tests >> n & 1}, verdict.note


results = []
for label, path, edit in (
    ("slot name made core-state", "sqlglot/tokens.py", slot_name),
    ("arg_types unpacks True", "sqlglot/expressions/core.py", unpack_bool),
):
    listed, note = listed_for(path, edit)
    ok = index[tests[1079]] in listed
    results.append(ok)
    print("PASS" if ok else "FAIL", f"{label}: listed {len(listed)}, 1079 {'in' if ok else 'missing'} | {note[:90]}")

listed, note = listed_for("sqlglot/__init__.py", unused_tuple)
ok = len(listed) < coverage.test_count
results.append(ok)
print("PASS" if ok else "FAIL", f"unused tuple: listed {len(listed)} of {coverage.test_count} | {note[:90]}")

listed, note = listed_for("sqlglot/tokens.py", init_keyword)
ok = "<__init__" not in note
results.append(ok)
print("PASS" if ok else "FAIL", f"__init__ keyword: listed {len(listed)} | {note[:90]}")
sys.exit(0 if all(results) else 1)
