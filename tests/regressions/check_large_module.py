"""Review of 2993360, item 3: a patch that grows an existing module
past the parse cap must list every test without parsing it; a module under
the cap still reaches the parser. The parser entry point is replaced by a
recorder that stops at once, so the check does not wait on a slow parse."""

import os as _os
from pathlib import Path as _Path

# REPO is this checkout. SQLGLOT is sqlglot at the pinned commit
# (python tools/fetch_sqlglot.py /tmp/sqlglot); BLAST_SOURCE overrides it.
REPO = _Path(__file__).resolve().parents[2].as_posix()
SQLGLOT = _os.environ.get("BLAST_SOURCE", "/tmp/sqlglot")

import difflib
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else REPO)
import blast.analysis as analysis  # noqa: E402

SOURCE = Path(SQLGLOT)
coverage = analysis.CoverageMap(Path(REPO + "/data/map.json"))
path = "sqlglot/dialects/exasol.py"
parsed: list[int] = []


class Reached(Exception):
    pass


def recorder(path, old_text, new_text, *rest):
    parsed.append(len(new_text))
    raise Reached


analysis.analyze_python = recorder


def grown_by(chars):
    old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
    new = old + [f"_FILLER_{n} = {n}\n" for n in range(chars // 20)]
    return f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}")), len("".join(new))


results = []
for target, want_parse in ((2_600_000, False), (100_000, True)):
    patch, size = grown_by(target)
    parsed.clear()
    try:
        verdict = analysis.analyze(patch, SOURCE, coverage).files[0]
        note, listed = verdict.note, bin(verdict.tests).count("1")
    except Reached:
        note, listed = "reached the parser", None
    ok = bool(parsed) == want_parse and (want_parse or listed == coverage.test_count)
    results.append(ok)
    print("PASS" if ok else "FAIL", f"module of {size} characters: parser {'called' if parsed else 'not called'}, listed {listed} | {note[:70]}")
sys.exit(0 if all(results) else 1)
