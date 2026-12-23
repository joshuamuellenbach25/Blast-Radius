"""Review of 91a215a:
1. TokenType.BEGIN made [TokenType.BEGIN] in Tokenizer.COMMAND_PREFIX_TOKENS
   (an unhashable set member: TypeError at import) must list test 1460.
2. __all__ = ['Abs'] added to sqlglot/expressions/math.py (star importers
   lose names) must list test 1460.
4. TSQL.WEEK_OFFSET -1 made 0 (same kind of value) must stay narrow: under 100
   tests, not every loader.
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
    body = "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
    return f"diff --git a/{path} b/{path}\n" + body


def wrap_begin(lines):
    start = next(k for k, line in enumerate(lines) if "COMMAND_PREFIX_TOKENS" in line and "=" in line)
    i = next(k for k in range(start, start + 6) if "TokenType.BEGIN" in lines[k])
    lines[i] = lines[i].replace("TokenType.BEGIN", "[TokenType.BEGIN]", 1)
    return lines


def add_all(lines):
    i = next(k for k, line in enumerate(lines) if line.startswith("class "))
    return lines[:i] + ["__all__ = ['Abs']\n", "\n", "\n"] + lines[i:]


def week_offset(lines):
    i = next(k for k, line in enumerate(lines) if "WEEK_OFFSET = -1" in line)
    lines[i] = lines[i].replace("WEEK_OFFSET = -1", "WEEK_OFFSET = 0", 1)
    return lines


tokens = next(p for p in ("sqlglot/tokens.py", "sqlglot/tokenizer_core.py") if "COMMAND_PREFIX_TOKENS" in (SOURCE / p).read_text("utf-8"))
tsql = next(p for p in ("sqlglot/dialects/tsql.py", "sqlglot/parsers/tsql.py", "sqlglot/generators/tsql.py") if "WEEK_OFFSET = -1" in (SOURCE / p).read_text("utf-8"))
results = []
for label, path, edit, must in (("[TokenType.BEGIN] in a set", tokens, wrap_begin, tests[1460]),
                                ("__all__ added to expressions/math.py", "sqlglot/expressions/math.py", add_all, tests[1460])):
    verdict = analyze(patch_for(path, edit), SOURCE, coverage).files[0]
    listed = {n for n in range(coverage.test_count) if verdict.tests >> n & 1}
    ok = index[must] in listed
    results.append(ok)
    print("PASS" if ok else "FAIL", f"{label}: listed {len(listed)}, test 1460 {'in' if ok else 'missing'} | {verdict.note[:90]}")
verdict = analyze(patch_for(tsql, week_offset), SOURCE, coverage).files[0]
listed = bits = {n for n in range(coverage.test_count) if verdict.tests >> n & 1}
ok = len(listed) < 100
results.append(ok)
print("PASS" if ok else "FAIL", f"WEEK_OFFSET -1 made 0: listed {len(listed)} | {verdict.note[:90]}")
sys.exit(0 if all(results) else 1)
