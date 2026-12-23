"""Review of 65f7ab9:
1. pretty = False made pretty[0] = False in sqlglot/__init__.py (NameError
   at import) must list test 1079.
2. new_trie's return annotation dict made Dict in sqlglot/trie.py, which
   evaluates annotations (NameError at import), must list test 1079.
Guard: the same kind of annotation edit in a module with
"from __future__ import annotations" claims no unbound name.
"""

import os as _os
from pathlib import Path as _Path

# REPO is this checkout. SQLGLOT is sqlglot at the pinned commit
# (python tools/fetch_sqlglot.py /tmp/sqlglot); BLAST_SOURCE overrides it.
REPO = _Path(__file__).resolve().parents[2].as_posix()
SQLGLOT = _os.environ.get("BLAST_SOURCE", "/tmp/sqlglot")

import difflib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else REPO)
from blast.analysis import CoverageMap, analyze  # noqa: E402

SOURCE = Path(SQLGLOT)
coverage = CoverageMap(Path(REPO + "/data/map.json"))
index = {test_id: n for n, test_id in enumerate(coverage.test_ids)}
tests = {t["number"]: t["id"] for t in json.loads(Path(REPO + "/sample/tests.json").read_text("utf-8"))["tests"]}


def listed_for(path, edit):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    new = edit(list(old))
    assert new != old, f"fixture did not change {path}"
    patch = f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    verdict = analyze(patch, SOURCE, coverage).files[0]
    return {n for n in range(coverage.test_count) if verdict.tests >> n & 1}, verdict.note


def replace_once(lines, old, new):
    assert lines.count(old) == 1, f"fixture line not found once: {old!r}"
    lines[lines.index(old)] = new
    return lines


results = []


def report(ok, text):
    results.append(ok)
    print("PASS" if ok else "FAIL", text)


listed, note = listed_for("sqlglot/__init__.py", lambda lines: replace_once(lines, "pretty = False\n", "pretty[0] = False\n"))
report(index[tests[1079]] in listed, f"pretty[0] = False: listed {len(listed)} | {note[:80]}")

TRIE = "def new_trie(keywords: Iterable[key], trie: t.Optional[dict] = None) -> dict:\n"
listed, note = listed_for("sqlglot/trie.py", lambda lines: replace_once(lines, TRIE, TRIE.replace("-> dict:", "-> Dict:")))
report(index[tests[1079]] in listed, f"trie annotation Dict: listed {len(listed)} | {note[:80]}")


def lazy_annotation(lines):
    i = next(k for k, line in enumerate(lines) if re.search(r"\) -> \w+:$", line.rstrip("\n")))
    lines[i] = re.sub(r"-> \w+:$", "-> Undefined123:", lines[i].rstrip("\n")) + "\n"
    return lines


assert "from __future__ import annotations\n" in (SOURCE / "sqlglot/tokens.py").read_text("utf-8")
listed, note = listed_for("sqlglot/tokens.py", lazy_annotation)
report("<unbound" not in note, f"annotation in a module with the future import: listed {len(listed)} | {note[:80]}")
sys.exit(0 if all(results) else 1)
