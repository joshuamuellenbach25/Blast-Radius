"""Review of fa4ece3:
1. TokenType.BEGIN made TokenType.BEIGN in TSQLParser.UPDATE_ALIAS_TOKENS must
   list test 1568 (AttributeError at import).
2. Path.stat() raising for one patch must not stop the run: every commit is
   still answered, that one listing every test.
"""

import os as _os
from pathlib import Path as _Path

# REPO is this checkout. SQLGLOT is sqlglot at the pinned commit
# (python tools/fetch_sqlglot.py /tmp/sqlglot); BLAST_SOURCE overrides it.
REPO = _Path(__file__).resolve().parents[2].as_posix()
SQLGLOT = _os.environ.get("BLAST_SOURCE", "/tmp/sqlglot")

import difflib
import io
import json
import os
import pathlib
import sys
import tempfile
from pathlib import Path

TREE = sys.argv[1] if len(sys.argv) > 1 else REPO
sys.path.insert(0, TREE)
os.environ["BLAST_DATA"] = REPO + "/sample"
os.environ["BLAST_SOURCE"] = SQLGLOT
import selector  # noqa: E402
from blast.analysis import CoverageMap, analyze  # noqa: E402

SOURCE = Path(SQLGLOT)
coverage = CoverageMap(Path(TREE) / "data" / "map.json")
index = {test_id: n for n, test_id in enumerate(coverage.test_ids)}
tests = {t["number"]: t["id"] for t in json.loads(Path(REPO + "/sample/tests.json").read_text("utf-8"))["tests"]}
results = []

path = next(p for p in ("sqlglot/parsers/tsql.py", "sqlglot/dialects/tsql.py") if "UPDATE_ALIAS_TOKENS" in (SOURCE / p).read_text("utf-8"))
old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
start = next(k for k, line in enumerate(old) if "UPDATE_ALIAS_TOKENS" in line)
hit = next(k for k in range(start, start + 12) if "TokenType.BEGIN" in old[k])
new = list(old)
new[hit] = old[hit].replace("TokenType.BEGIN", "TokenType.BEIGN", 1)
text = f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
verdict = analyze(text, SOURCE, coverage).files[0]
listed = {n for n in range(coverage.test_count) if verdict.tests >> n & 1}
ok = index[tests[1568]] in listed
results.append(ok)
print("PASS" if ok else "FAIL", f"BEGIN made BEIGN: listed {len(listed)}, test 1568 {'in' if ok else 'missing'} | {verdict.note[:100]}")

real_stat = pathlib.Path.stat


def failing_stat(self, *args, **kwargs):
    if self.name == "2haz.patch":
        raise OSError("injected stat failure")
    return real_stat(self, *args, **kwargs)


pathlib.Path.stat = failing_stat
out = tempfile.TemporaryFile()
saved = os.dup(1)
os.dup2(out.fileno(), 1)
try:
    selector.main()
except BaseException as error:  # the run died: report it as a failure
    print(f"main raised {error!r}", file=sys.stderr)
finally:
    os.dup2(saved, 1)
    pathlib.Path.stat = real_stat
    sys.stdout = io.TextIOWrapper(os.fdopen(os.dup(1), "wb"), encoding="utf-8")
out.seek(0)
answers = {json.loads(line)["commit"]: json.loads(line) for line in out.read().decode("utf-8").splitlines()}
ok = len(answers) == 30 and sum(len(w) for w in answers.get("2haz", {}).get("workers", [])) == 1620
results.append(ok)
print("PASS" if ok else "FAIL", f"stat failure on 2haz: {len(answers)} answers, 2haz lists {sum(len(w) for w in answers.get('2haz', {}).get('workers', []))} tests")
sys.stdout.flush()
sys.exit(0 if all(results) else 1)
