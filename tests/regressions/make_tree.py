"""Build an old tree of the selector for a kill test: the files of commit SHA
in this checkout, extracted to /tmp/blast-regressions/tree-SHORT (replaced
when it exists; it is a copy of a commit). Prints the tree's path.
python tests/regressions/make_tree.py SHA
Then run a check against it: python tests/regressions/check_SHA.py TREE"""
import io
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

KIT = Path(__file__).resolve().parent
REPO = KIT.parents[1]


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: python make_tree.py SHA", file=sys.stderr)
        return 2
    sha = sys.argv[1]
    done = subprocess.run(
        ["git", "-C", str(REPO), "archive", sha], capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if done.returncode != 0:
        print(done.stderr.decode("utf-8", errors="replace").strip(), file=sys.stderr)
        return 1
    target = Path("/tmp/blast-regressions") / f"tree-{sha[:7]}"
    if target.exists():
        shutil.rmtree(target)
    with tarfile.open(fileobj=io.BytesIO(done.stdout)) as archive:
        archive.extractall(target, filter="data")
    print(target.as_posix())
    return 0


if __name__ == "__main__":
    sys.exit(main())
