"""Review of 4a99dc7, finding 1: TokenType.BEGIN made str.BEGIN in
Tokenizer.COMMAND_PREFIX_TOKENS raises AttributeError at import and must list
test_parser::test_alter_mixed_actions."""

import os as _os
from pathlib import Path as _Path

# REPO is this checkout. SQLGLOT is sqlglot at the pinned commit
# (python tools/fetch_sqlglot.py /tmp/sqlglot); BLAST_SOURCE overrides it.
REPO = _Path(__file__).resolve().parents[2].as_posix()
SQLGLOT = _os.environ.get("BLAST_SOURCE", "/tmp/sqlglot")

import difflib
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else REPO)
from blast.analysis import CoverageMap, analyze  # noqa: E402

SOURCE = Path(SQLGLOT)
coverage = CoverageMap(Path(REPO + "/data/map.json"))
index = {test_id: n for n, test_id in enumerate(coverage.test_ids)}
must = next(t for t in coverage.test_ids if t.endswith("::test_alter_mixed_actions") and "test_parser" in t)
path = next(p for p in ("sqlglot/tokens.py", "sqlglot/tokenizer_core.py") if "COMMAND_PREFIX_TOKENS" in (SOURCE / p).read_text("utf-8"))
old = (SOURCE / path).read_text("utf-8").splitlines(keepends=True)
start = next(k for k, line in enumerate(old) if "COMMAND_PREFIX_TOKENS" in line and "=" in line)
hit = next(k for k in range(start, start + 6) if "TokenType.BEGIN" in old[k])
new = list(old)
new[hit] = old[hit].replace("TokenType.BEGIN", "str.BEGIN", 1)
text = f"diff --git a/{path} b/{path}\n" + "".join(difflib.unified_diff(old, new, f"a/{path}", f"b/{path}"))
verdict = analyze(text, SOURCE, coverage).files[0]
listed = {n for n in range(coverage.test_count) if verdict.tests >> n & 1}
ok = index[must] in listed
print("PASS" if ok else "FAIL", f"TokenType.BEGIN made str.BEGIN in {path}: listed {len(listed)}, test_alter_mixed_actions {'in' if ok else 'missing'} | {verdict.note[:100]}")
sys.exit(0 if ok else 1)
