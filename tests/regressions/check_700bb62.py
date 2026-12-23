"""Review of 700bb62, item 1: a patch that only drops identity.sql's
final newline (marked "\\ No newline at end of file") plus an edit to test
1232 that requires it. The fixture must not read "same": tests 1232, 1561
and 1599 must be listed. Also apply_file_patch on the four marker cases.
python check_700bb62.py [TREE]"""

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

tree = sys.argv[1] if len(sys.argv) > 1 else REPO
sys.path.insert(0, tree)
import selector  # noqa: E402
from blast.analysis import CoverageMap, analyze  # noqa: E402
from blast.patch import apply_file_patch, parse_patch  # noqa: E402

# Scratch folder for files a check writes (BLAST_SCRATCH overrides it).
KIT = Path(_os.environ.get("BLAST_SCRATCH", "/tmp/blast-regressions"))
KIT.mkdir(parents=True, exist_ok=True)
SOURCE = Path(SQLGLOT)
SAMPLE = Path(REPO + "/sample")
coverage = CoverageMap(Path(REPO + "/data/map.json"))
tests = json.loads((SAMPLE / "tests.json").read_text("utf-8"))["tests"]
by_number = {t["number"]: t for t in tests}
number_by_id = {t["id"]: t["number"] for t in tests}
translate = [number_by_id.get(i) for i in coverage.test_ids]
unknown = [t["number"] for t in tests if t["id"] not in set(coverage.test_ids)]
results = []

fixture = "tests/fixtures/identity.sql"
fixture_lines = (SOURCE / fixture).read_text("utf-8").split("\n")
assert fixture_lines[-1] == "" and len(fixture_lines) == 981
last, count = fixture_lines[-2], len(fixture_lines) - 1
fixture_diff = (
    f"diff --git a/{fixture} b/{fixture}\n--- a/{fixture}\n+++ b/{fixture}\n"
    f"@@ -{count} +{count} @@\n-{last}\n+{last}\n\\ No newline at end of file\n"
)
test = "tests/test_helper.py"
test_old = (SOURCE / test).read_text("utf-8").splitlines(keepends=True)
anchor = test_old.index("    def test_name_sequence(self):\n")
test_new = test_old[: anchor + 1] + ['        self.assertTrue(open("tests/fixtures/identity.sql").read().endswith("\\n"))\n'] + test_old[anchor + 1:]
test_diff = f"diff --git a/{test} b/{test}\n" + "".join(difflib.unified_diff(test_old, test_new, f"a/{test}", f"b/{test}"))
analysis = analyze(fixture_diff + test_diff, SOURCE, coverage)
jobs = []
kept, cheap, slow = selector.plan_commit(analysis, translate, unknown, by_number, jobs, "nl")
need = {1232, 1561, 1599}
ok = need <= kept
results.append(ok)
print("PASS" if ok else "FAIL", f"final newline dropped plus test requiring it: {[(v.path, v.kind) for v in analysis.files]}; kept {sorted(need & kept)} of {sorted(need)}; cheap {sorted(need & cheap)}")


def applied(old, diff):
    (file_patch,) = parse_patch(diff)
    return apply_file_patch(old, file_patch)


head = "diff --git a/f.txt b/f.txt\n--- a/f.txt\n+++ b/f.txt\n"
cases = (
    ("newline dropped", "a\nb\n", head + "@@ -2 +2 @@\n-b\n+b\n\\ No newline at end of file\n", "a\nb"),
    ("newline added", "a\nb", head + "@@ -2 +2 @@\n-b\n\\ No newline at end of file\n+b\n", "a\nb\n"),
    ("both sides without", "a\nb", head + "@@ -1,2 +1,2 @@\n-a\n+c\n b\n\\ No newline at end of file\n", "c\nb"),
    ("new file without", None, "diff --git a/f.txt b/f.txt\nnew file mode 100644\n--- /dev/null\n+++ b/f.txt\n@@ -0,0 +1 @@\n+x\n\\ No newline at end of file\n", "x"),
    ("unmarked middle edit keeps the newline", "a\nb\nc\n", head + "@@ -1 +1 @@\n-a\n+z\n", "z\nb\nc\n"),
)
for label, old, diff, want in cases:
    got = applied(old, diff)
    ok = got == want
    results.append(ok)
    print("PASS" if ok else "FAIL", f"{label}: {got!r}, want {want!r}")
sys.exit(0 if all(results) else 1)
