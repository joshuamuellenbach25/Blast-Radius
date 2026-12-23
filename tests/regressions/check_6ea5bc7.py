"""Review of 6ea5bc7. Item 3: super(__class__, self).g and super().g
differ only in LOAD_SUPER_ATTR's operand flags, and with a module-level
super double they return 2 and 0: the compare must not call them the same.
Item 2: the inline pool's map refuses chunksize=0 as the real pool does,
and submit after shutdown raises. python check_6ea5bc7.py [TREE]"""

import os as _os
from pathlib import Path as _Path

# REPO is this checkout. SQLGLOT is sqlglot at the pinned commit
# (python tools/fetch_sqlglot.py /tmp/sqlglot); BLAST_SOURCE overrides it.
REPO = _Path(__file__).resolve().parents[2].as_posix()
SQLGLOT = _os.environ.get("BLAST_SOURCE", "/tmp/sqlglot")

import sys
from concurrent.futures import ProcessPoolExecutor

tree = sys.argv[1] if len(sys.argv) > 1 else REPO
sys.path.insert(0, tree)
from blast.codediff import diff_python  # noqa: E402
from blast.inline_pool import InlineProcessPool  # noqa: E402

head = (
    "class _Double:\n    def __init__(self, n):\n        self.n = n\n"
    "    def __getattr__(self, name):\n        return self.n\n\n"
    "def _double_super(*args):\n    return _Double(len(args))\n\n"
    # Installed at run time: the compiler still emits LOAD_SUPER_ATTR, whose
    # operand alone tells the two forms apart.
    "globals()['super'] = _double_super\n\n"
    "class Owner:\n    def f(self):\n"
)
implicit, explicit = head + "        return super().g\n", head + "        return super(__class__, self).g\n"
results = []
values = []
for text in (implicit, explicit):
    space = {}
    exec(compile(text, "m.py", "exec"), space)
    values.append(space["Owner"]().f())
same = diff_python(implicit, explicit, "/sqlglot/sqlglot/m.py").same_behavior
ok = values == [0, 2] and not same
results.append(ok)
print("PASS" if ok else "FAIL", f"implicit vs explicit super: values {values}, same_behavior {same}")
unchanged = diff_python(implicit, implicit + "\n# a comment\n", "/sqlglot/sqlglot/m.py").same_behavior
results.append(unchanged)
print("PASS" if unchanged else "FAIL", f"a comment added: same_behavior {unchanged}")


def outcome(call):
    try:
        list(call())
    except Exception as error:  # noqa: BLE001
        return type(error).__name__, str(error)
    return "ok", ""


real = ProcessPoolExecutor(max_workers=1)
try:
    want = outcome(lambda: real.map(abs, [-1], chunksize=0))
finally:
    real.shutdown()
got = outcome(lambda: InlineProcessPool().map(abs, [-1], chunksize=0))
ok = want == got and want[0] == "ValueError"
results.append(ok)
print("PASS" if ok else "FAIL", f"map chunksize=0: real {want}, inline {got}")
pool = InlineProcessPool()
pool.shutdown()
got = outcome(lambda: [pool.submit(abs, -1)])
ok = got == ("RuntimeError", "cannot schedule new futures after shutdown")
results.append(ok)
print("PASS" if ok else "FAIL", f"submit after shutdown: inline {got}")
sys.exit(0 if all(results) else 1)
