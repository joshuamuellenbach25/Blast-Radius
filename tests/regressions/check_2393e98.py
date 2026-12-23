"""Review of 2393e98:
1. Dune's `HEX_STRINGS = ...` made `HEX_STRINGS += ...` in a class body (an
   inherited name the class namespace lacks: NameError at import) must list
   test 1568.
2. Athena's `Hive.Tokenizer.IDENTIFIERS` misspelled must list test 1054, which
   imports Athena inside its own body.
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


def first_file(candidates, needle):
    return next(p for p in candidates if (SOURCE / p).is_file() and needle in (SOURCE / p).read_text("utf-8"))


def replace_first(needle, old, new):
    def edit(lines):
        i = next(k for k, line in enumerate(lines) if needle in line)
        lines[i] = lines[i].replace(old, new, 1)
        return lines
    return edit


dune = first_file(["sqlglot/dialects/dune.py", "sqlglot/tokenizers/dune.py"], "HEX_STRINGS")
athena = first_file(["sqlglot/dialects/athena.py"], "Hive.Tokenizer.IDENTIFIERS")
cases = [
    ("HEX_STRINGS = made +=", dune, replace_first("HEX_STRINGS =", "HEX_STRINGS =", "HEX_STRINGS +="), tests[1568]),
    ("Hive.Tokenizer.IDENTIFIERS misspelled", athena, replace_first("Hive.Tokenizer.IDENTIFIERS", "Hive.Tokenizer.IDENTIFIERS", "Hive.Tokenizer.IDENTIFEIRS"), tests[1054]),
]
results = []
for label, path, edit, must in cases:
    verdict = analyze(patch_for(path, edit), SOURCE, coverage).files[0]
    listed = {n for n in range(coverage.test_count) if verdict.tests >> n & 1}
    ok = index[must] in listed
    results.append(ok)
    print("PASS" if ok else "FAIL", f"{label}: listed {len(listed)}, {must.rsplit('::', 1)[-1]} {'in' if ok else 'missing'} | {verdict.note[:100]}")
sys.exit(0 if all(results) else 1)
