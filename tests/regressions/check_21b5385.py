"""Review of 21b5385. Item 1: return made yield in
_literal_sql_with_ws_chr (duckdb generator) breaks tests 198 and 424; the
entry line it shares with a generator expression must keep both. Item 2:
test_name_sequence (1232) edited to read its own file with pkgutil.get_data
must be listed, not run here. Item 3: a patched text whose parse the
position rule needs is not kept in the parse cache. Item 4: an assertion of
test_name_sequence rewritten as a match statement is read, not left to the
fallback that lists every test.
python check_21b5385.py [TREE]"""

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
from blast import codediff  # noqa: E402
from blast.analysis import CoverageMap, analyze  # noqa: E402

SOURCE = Path(SQLGLOT)
coverage = CoverageMap(Path(REPO + "/data/map.json"))
tests = json.loads(Path(REPO + "/sample/tests.json").read_text("utf-8"))["tests"]
by_number = {t["number"]: t for t in tests}
number_by_id = {t["id"]: t["number"] for t in tests}
translate = [number_by_id.get(i) for i in coverage.test_ids]
unknown = [t["number"] for t in tests if t["id"] not in set(coverage.test_ids)]


def lines(rel):
    return (SOURCE / rel).read_text("utf-8").splitlines(keepends=True)


def plan(edits):
    patch = "".join(
        f"diff --git a/{rel} b/{rel}\n" + "".join(difflib.unified_diff(old, new, f"a/{rel}", f"b/{rel}"))
        for rel, old, new in edits
    )
    try:
        analysis = analyze(patch, SOURCE, coverage)
        kept, cheap, slow = selector.plan_commit(analysis, translate, unknown, by_number, [], "c")
    except Exception as error:  # the selector lists every test for such a commit
        return set(by_number), set(), f"raised {error!r}"[:70]
    return kept | cheap | slow, kept, analysis.files[0].note[:70]


results = []
rel = "sqlglot/generators/duckdb.py"
old = lines(rel)
at = old.index("        return self.sql(exp.Literal.string(literal))\n", old.index("def _literal_sql_with_ws_chr(self: DuckDBGenerator, literal: str) -> str:\n"))
new = list(old)
new[at] = "        yield self.sql(exp.Literal.string(literal))\n"
picked, _, note = plan([(rel, old, new)])
ok = {198, 424} <= picked
results.append(ok)
print("PASS" if ok else "FAIL", f"return made yield: {len(picked)} candidates, 198 {'in' if 198 in picked else 'missing'}, 424 {'in' if 424 in picked else 'missing'} | {note}")

helper = "tests/test_helper.py"
old_t = lines(helper)
body = old_t.index("    def test_name_sequence(self):\n") + 1
reader = [
    "        import pkgutil\n",
    '        assert b"\\t" not in pkgutil.get_data("tests", "test_helper.py")\n',
]
new_t = old_t[:body] + reader + old_t[body:]
new_t[0] = "import unittest  # \tchecked\n"
picked, kept, note = plan([(helper, old_t, new_t)])
ok = 1232 in kept
results.append(ok)
print("PASS" if ok else "FAIL", f"edited test reads its file with get_data: 1232 {'listed' if ok else 'not listed'} | {note}")

dialect = "sqlglot/dialects/dialect.py"
old_d = lines(dialect)
raise_at = old_d.index("        raise ValueError(f\"Unexpected argument for identify: '{identify}'\")\n")
wrapped = old_d[:raise_at] + [
    "        raise ValueError(\n",
    "            f\"Unexpected value for identify: '{identify}'\"\n",
    "        )\n",
] + old_d[raise_at + 1:]
plan([(dialect, old_d, wrapped)])
kept_texts = set(codediff._parsed)
ok = "".join(wrapped) not in kept_texts and "".join(old_d) in kept_texts
results.append(ok)
print("PASS" if ok else "FAIL", f"patched text kept in the parse cache: {''.join(wrapped) in kept_texts} (pristine kept: {''.join(old_d) in kept_texts})")

first = old_t.index('        self.assertEqual(s1(), "a0")\n')
matched = old_t[:first] + [
    "        match s1():\n",
    '            case "a0":\n',
    "                pass\n",
    "            case _:\n",
    '                self.fail("a0")\n',
] + old_t[first + 1:]
picked, _, note = plan([(helper, old_t, matched)])
ok = len(picked) < len(by_number) and "raised" not in note
results.append(ok)
print("PASS" if ok else "FAIL", f"assertion rewritten as match: {len(picked)} candidates of {len(by_number)} | {note}")
sys.exit(0 if all(results) else 1)
