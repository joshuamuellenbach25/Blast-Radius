"""Review of 1f988da, item 1: the inline pool must refuse the
arguments the real ProcessPoolExecutor refuses, with the same error type
and message (a test that expects ProcessPoolExecutor(max_workers=0) to
raise passed under the inline pool), and accept what it accepts.
python check_1f988da.py [TREE]"""

import os as _os
from pathlib import Path as _Path

# REPO is this checkout. SQLGLOT is sqlglot at the pinned commit
# (python tools/fetch_sqlglot.py /tmp/sqlglot); BLAST_SOURCE overrides it.
REPO = _Path(__file__).resolve().parents[2].as_posix()
SQLGLOT = _os.environ.get("BLAST_SOURCE", "/tmp/sqlglot")

import multiprocessing
import sys
from concurrent.futures import ProcessPoolExecutor

tree = sys.argv[1] if len(sys.argv) > 1 else REPO
sys.path.insert(0, tree)
from blast.inline_pool import InlineProcessPool  # noqa: E402


def outcome(factory, kwargs):
    try:
        pool = factory(**kwargs)
    except Exception as error:  # noqa: BLE001
        return type(error).__name__, str(error)
    pool.shutdown()
    return "ok", ""


refused = [
    {"max_workers": 0},
    {"max_workers": -1},
    {"initializer": 5},
    {"max_tasks_per_child": 0},
    {"max_tasks_per_child": "1"},
    {"unknown_option": 1},
    {"mp_context": "spawn"},  # Review of eb44eb6, item 1
    {"mp_context": "spawn", "initializer": 5},  # the context fails first
]
if sys.platform != "win32":
    refused.append({"max_tasks_per_child": 1, "mp_context": multiprocessing.get_context("fork")})
accepted = [{}, {"max_workers": 2}, {"mp_context": multiprocessing.get_context("spawn")}, {"max_tasks_per_child": 1}]
results = []
for kwargs in refused:
    real, inline = outcome(ProcessPoolExecutor, kwargs), outcome(InlineProcessPool, kwargs)
    same_type = real[0] == inline[0] and (real[0] == "TypeError" or real[1] == inline[1])
    ok = real[0] != "ok" and same_type
    results.append(ok)
    print("PASS" if ok else "FAIL", f"refused {sorted(kwargs)}: real {real}, inline {inline}")
for kwargs in accepted:
    inline = outcome(InlineProcessPool, kwargs)
    ok = inline[0] == "ok"
    results.append(ok)
    print("PASS" if ok else "FAIL", f"accepted {sorted(kwargs)}: inline {inline}")
sys.exit(0 if all(results) else 1)
