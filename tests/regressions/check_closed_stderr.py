"""Review of 3d87b39, finding 4: with descriptor 2 closed after the
interpreter started, the selector must still print one JSON line per commit
and nothing else on stdout."""

import os as _os
from pathlib import Path as _Path

# REPO is this checkout. SQLGLOT is sqlglot at the pinned commit
# (python tools/fetch_sqlglot.py /tmp/sqlglot); BLAST_SOURCE overrides it.
REPO = _Path(__file__).resolve().parents[2].as_posix()
SQLGLOT = _os.environ.get("BLAST_SOURCE", "/tmp/sqlglot")

import io
import json
import os
import sys
import tempfile

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else REPO)
os.environ["BLAST_DATA"] = REPO + "/sample"
os.environ["BLAST_SOURCE"] = SQLGLOT
import selector  # noqa: E402

out = tempfile.TemporaryFile()
saved_stdout = os.dup(1)
os.dup2(out.fileno(), 1)
os.close(2)  # sys.stderr still wraps descriptor 2, as in the review's probe
try:
    selector.main()
finally:
    os.dup2(saved_stdout, 1)
    sys.stdout = io.TextIOWrapper(os.fdopen(os.dup(1), "wb"), encoding="utf-8")
out.seek(0)
lines = out.read().decode("utf-8").splitlines()
commits = [json.loads(line)["commit"] for line in lines]
ok = len(lines) == 30 and len(set(commits)) == 30
print("PASS" if ok else "FAIL", f"{len(lines)} stdout lines, {len(set(commits))} commits")
sys.stdout.flush()
sys.exit(0 if ok else 1)
