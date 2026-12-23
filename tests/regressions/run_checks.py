"""Run the kit's kill-test suite against the blast-radius checkout and print
each check's verdict. Every check passes on the current selector and was
shown to fail on the commit before its fix; to see that again, build the old
tree with make_tree.py SHA and pass it to the check as its TREE argument.
Each check's output goes to /tmp/blast-regressions/logs/NAME.log (or the folder after --out).
python tests/regressions/run_checks.py [--out DIR]
The checks read sqlglot at the pinned commit from BLAST_SOURCE (default /tmp/sqlglot;
python tools/fetch_sqlglot.py /tmp/sqlglot). Exit 0 when every check passes."""
import os
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
REPO = KIT.parents[1]
# The suite in the order it grew; check_fresh_plan also takes the checkout.
SUITE = (
    "check_misses", "check_misses2", "check_class_call", "check_unknown_ids", "check_order",
    "check_import_closure", "check_closed_stderr", "check_c7821b1", "check_1e7034e",
    "check_99b1fd1", "check_087d0fa", "check_33211fc", "check_c852e84",
    "check_8084475", "check_fa4ece3", "check_4a99dc7", "check_28eb537",
    "check_2393e98", "check_91a215a", "check_280f4bd", "check_1f6fa9c",
    "check_2993360", "check_large_module", "check_6618f43", "check_e1a184b",
    "check_b1d84f7", "check_cff5d95", "check_repeat_lookup", "check_55ed9d2",
    "check_65f7ab9", "check_65f7ab9_b", "check_b9ce145", "check_9ac090c",
    "check_9ac090c_b", "check_5a7e384", "check_bc1d911", "check_896ad18",
    "check_dcdf22e", "check_dcdf22e_b", "check_cfa81ba", "check_cfa81ba_b",
    "check_1cbccf9", "check_1cbccf9_b", "check_1752c54", "check_1752c54_b",
    "check_fe6eec0", "check_aa45660", "check_9559402", "check_f20bf38",
    "check_bd33111", "check_fresh_plan", "check_2780c08", "check_700bb62",
    "check_1f988da", "check_6754332", "check_6ea5bc7", "check_6ea5bc7_b",
    "check_2c346b9", "check_2c346b9_b", "check_7fc0d77", "check_ef3e8e0",
    "check_719d1c3", "check_62a7c11", "check_62a7c11_b", "check_21b5385",
    "check_837d7a2",
)
TAKES_CHECKOUT = {"check_fresh_plan"}


def main() -> int:
    args = sys.argv[1:]
    out = Path("/tmp/blast-regressions/logs")
    if len(args) == 2 and args[0] == "--out":
        out = Path(args[1])
    elif args:
        print(f"unknown arguments {args}; usage: python run_checks.py [--out DIR]", file=sys.stderr)
        return 2
    missing = [name for name in SUITE if not (KIT / f"{name}.py").is_file()]
    if missing:
        print(f"checks missing from {KIT}: {missing}", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    failed = []
    for name in SUITE:
        command = [sys.executable, "-I", str(KIT / f"{name}.py")]
        if name in TAKES_CHECKOUT:
            command.append(REPO.as_posix())
        with (out / f"{name}.log").open("w", encoding="utf-8") as log:
            code = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, cwd=KIT, creationflags=flags).returncode
        if code != 0:
            failed.append(name)
        print(f"{'PASS' if code == 0 else f'FAIL (exit {code})'} {name}", flush=True)
    print(f"failed checks: {len(failed)} of {len(SUITE)}; logs in {out}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
