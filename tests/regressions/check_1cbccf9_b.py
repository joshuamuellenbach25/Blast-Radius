"""Review of 1cbccf9, items 1 and 3: the same patch with old/ and new/
path prefixes must plan exactly as with a/ and b/. Sample 6ze8 as a plain
unified diff (no git header) lost its failing test 302; sample 9u5k with
diff --git old/... new/... headers listed all tests."""

import os as _os
from pathlib import Path as _Path

# REPO is this checkout. SQLGLOT is sqlglot at the pinned commit
# (python tools/fetch_sqlglot.py /tmp/sqlglot); BLAST_SOURCE overrides it.
REPO = _Path(__file__).resolve().parents[2].as_posix()
SQLGLOT = _os.environ.get("BLAST_SOURCE", "/tmp/sqlglot")

import json
import re
import sys
from pathlib import Path

tree = sys.argv[1] if len(sys.argv) > 1 else REPO
sys.path.insert(0, tree)
import selector  # noqa: E402
from blast.analysis import CoverageMap, analyze  # noqa: E402

SAMPLE = Path(REPO + "/sample")
SOURCE = Path(SQLGLOT)
coverage = CoverageMap(Path(REPO + "/data/map.json"))
tests = json.loads((SAMPLE / "tests.json").read_text("utf-8"))["tests"]
by_number = {t["number"]: t for t in tests}
number_by_id = {t["id"]: t["number"] for t in tests}
translate = [number_by_id.get(i) for i in coverage.test_ids]
unknown = [t["number"] for t in tests if t["id"] not in set(coverage.test_ids)]


def plan(text: str):
    jobs = []
    kept, cheap, slow = selector.plan_commit(analyze(text, SOURCE, coverage), translate, unknown, by_number, jobs, "c")
    return sorted(kept), sorted(cheap), sorted(slow)


def plain(text: str) -> str:
    lines = [line for line in text.split("\n") if not line.startswith(("diff --git ", "index "))]
    return "\n".join(re.sub(r"^--- a/", "--- old/", re.sub(r"^\+\+\+ b/", "+++ new/", line)) for line in lines)


def git_prefixes(text: str, old: str = "old", new: str = "new") -> str:
    out = []
    for line in text.split("\n"):
        line = re.sub(r"^diff --git a/(\S+) b/(\S+)$", rf"diff --git {old}/\1 {new}/\2", line)
        out.append(re.sub(r"^--- a/", f"--- {old}/", re.sub(r"^\+\+\+ b/", f"+++ {new}/", line)))
    return "\n".join(out)


def before_after(text: str) -> str:
    return git_prefixes(text, "before", "after")


results = []
for commit, rewrite, label in (
    ("6ze8", plain, "plain old/ new/ headers"),
    ("9u5k", git_prefixes, "git old/ new/ headers"),
    ("2vdj", before_after, "git before/ after/ headers"),
):
    text = (SAMPLE / "commits" / f"{commit}.patch").read_bytes().decode("utf-8")
    rewritten = rewrite(text)
    assert rewritten != text and ("old/" in rewritten or "before/" in rewritten)
    base, other = plan(text), plan(rewritten)
    ok = base == other
    results.append(ok)
    sizes = lambda p: "/".join(str(len(part)) for part in p)  # noqa: E731
    print("PASS" if ok else "FAIL", f"{commit} {label}: kept/cheap/slow {sizes(other)} against {sizes(base)} with a/ b/")
sys.exit(0 if all(results) else 1)
