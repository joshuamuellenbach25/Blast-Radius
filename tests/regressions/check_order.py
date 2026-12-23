"""Check the local-run order: cheapest class setup first, classes kept together."""

import os as _os
from pathlib import Path as _Path

# REPO is this checkout. SQLGLOT is sqlglot at the pinned commit
# (python tools/fetch_sqlglot.py /tmp/sqlglot); BLAST_SOURCE overrides it.
REPO = _Path(__file__).resolve().parents[2].as_posix()
SQLGLOT = _os.environ.get("BLAST_SOURCE", "/tmp/sqlglot")

import sys

sys.path.insert(0, REPO)
import selector  # noqa: E402
from blast.runner import order_tests  # noqa: E402


def make(number, test_id, seconds):
    return {"number": number, "id": test_id, "seconds": seconds, "file": test_id.split("::")[0]}


tests = [
    make(1, "tests/test_executor.py::TestExecutor::test_a", 0.2),
    make(2, "tests/test_optimizer.py::TestOptimizer::test_b", 0.9),
    make(3, "tests/test_parser.py::TestParser::test_c", 0.3),
    make(4, "tests/test_executor.py::TestExecutor::test_d", 0.1),
    make(5, "tests/test_parser.py::TestParser::test_e", 0.05),
    make(6, "tests/dialects/test_duckdb.py::TestDuckDB::test_f", 1.5),
]
by_number = {test["number"]: test for test in tests}
planned = selector.run_order({1, 2, 3, 4, 5, 6}, by_number)
ran = order_tests(planned)
classes = [test["id"].rsplit("::", 1)[0] for test in ran]
checks = [
    ("cheap setups before TestOptimizer before TestExecutor",
     classes.index("tests/test_optimizer.py::TestOptimizer") > classes.index("tests/test_parser.py::TestParser")
     and classes[-1] == "tests/test_executor.py::TestExecutor"),
    ("each class contiguous", all(classes.index(name) + classes.count(name) - 1 == len(classes) - 1 - classes[::-1].index(name) for name in set(classes))),
    ("shortest test first inside a class", [t["number"] for t in ran if "TestExecutor" in t["id"]] == [4, 1]),
    ("lighter class first among equal setups", classes[0] == "tests/test_parser.py::TestParser"),
    ("runner keeps the planned class order", [c for i, c in enumerate(classes) if i == 0 or classes[i - 1] != c]
     == list(dict.fromkeys(t["id"].rsplit("::", 1)[0] for t in planned))),
]
for name, ok in checks:
    print("PASS" if ok else "FAIL", name)
print([t["number"] for t in ran])
sys.exit(0 if all(ok for _, ok in checks) else 1)
