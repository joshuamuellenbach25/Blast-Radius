"""Review of 2780c08. Item 1: a docstring added to Expr.type's getter
(its setter shares the name) plus an assertion in test_is_type that the
property has no docstring. The package file must not read "same": test 1176
must be listed or run fresh. Item 4: a nested helper with no docstring added
to that getter leaves the docstrings unchanged.
python check_2780c08.py [TREE]"""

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
from blast import analysis as analysis_module  # noqa: E402
from blast.analysis import CoverageMap, analyze  # noqa: E402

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
target = number_by_id["tests/test_expressions.py::TestExprs::test_is_type"]


def unified(path, old, new):
    return f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))


def docs(text, pristine):
    try:
        return analysis_module._docstrings(text, pristine)
    except TypeError:  # 2780c08 takes the text alone
        return analysis_module._docstrings(text)


core = "sqlglot/expressions/core.py"
core_old = (SOURCE / core).read_text("utf-8").splitlines(keepends=True)
getter = "    def type(self) -> DataType | None:\n"
first = core_old.index(getter)
assert core_old[first - 1] == "    @property\n" and core_old[first + 1] == "        raise NotImplementedError\n"
assert core_old[first + 3] == "    @type.setter\n"
core_new = core_old[: first + 1] + ['        """The data type of this node, once annotated."""\n'] + core_old[first + 1:]
test = "tests/test_expressions.py"
test_old = (SOURCE / test).read_text("utf-8").splitlines(keepends=True)
anchor = test_old.index("    def test_is_type(self):\n")
test_new = test_old[: anchor + 1] + ["        self.assertIsNone(exp.Expr.type.__doc__)\n"] + test_old[anchor + 1:]
patch = unified(core, core_old, core_new) + unified(test, test_old, test_new)
analysis = analyze(patch, SOURCE, coverage)
jobs = []
kept, cheap, slow = selector.plan_commit(analysis, translate, unknown, by_number, jobs, "prop")
fresh_jobs = [job for job in jobs if getattr(job, "fresh", False)]
kinds = [(v.path, v.kind) for v in analysis.files]
ok1 = target in kept or any(target in {t["number"] for t in job.tests} for job in fresh_jobs)
print("PASS" if ok1 else "FAIL", f"getter docstring plus asserting test: {kinds}; kept {len(kept)} cheap {len(cheap)}; fresh jobs {len(fresh_jobs)}; {target} {'listed or run fresh' if ok1 else 'only in a warm run'}")

nested_new = core_old[: first + 1] + ["        def _local(value):\n", "            return value\n", "\n"] + core_old[first + 1:]
ok4 = docs("".join(core_old), True) == docs("".join(nested_new), False)
nested = analyze(unified(core, core_old, nested_new), SOURCE, coverage)
print("PASS" if ok4 else "FAIL", f"nested helper with no docstring: docstrings {'unchanged' if ok4 else 'changed'}; verdict {[(v.path, v.kind) for v in nested.files]}")
sys.exit(0 if ok1 and ok4 else 1)
