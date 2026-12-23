"""Kill tests for the static analysis (blast/analysis.py).

Each test pins one rule the selector depends on. The rule that matters most is
"fail toward listing": when the analysis cannot be sure, it must list every
test, because leaving out a failing test costs 300 s on the board.
"""

from __future__ import annotations

import pytest

from blast.analysis import analyze
from conftest import SAMPLE, bits, make_patch

SQLITE = "sqlglot/generators/sqlite.py"
FUNCTION_LINE = '        if expression.args.get("json_subtype"):\n'


# ---- the 30 published sample commits ----------------------------------

COMMITS = sorted(path.stem for path in (SAMPLE / "commits").glob("*.patch"))


@pytest.mark.parametrize("commit", COMMITS)
def test_sample_commit_has_no_miss(commit, source_root, coverage, answers):
    """Every test the organizers list as failing is among the candidates."""
    patch = (SAMPLE / "commits" / f"{commit}.patch").read_text("utf-8")
    candidates = bits(analyze(patch, source_root, coverage).tests)
    missed = set(answers[commit]["failing"]) - candidates
    assert not missed, f"{commit} leaves out failing tests {sorted(missed)}"


@pytest.mark.parametrize("commit", [c for c in COMMITS if c in {"9u5k", "bap8", "f4xa"}])
def test_comment_only_sample_lists_nothing(commit, source_root, coverage, answers):
    """The three comment-only sample commits change no bytecode, so they run no test."""
    assert answers[commit]["kind"] == "comment"
    patch = (SAMPLE / "commits" / f"{commit}.patch").read_text("utf-8")
    assert analyze(patch, source_root, coverage).tests == 0


# ---- changes that must list nothing --------------------------------------

def test_added_comment_lists_nothing(source_root, coverage):
    patch = make_patch(source_root, SQLITE, FUNCTION_LINE, "        # a comment only\n" + FUNCTION_LINE)
    result = analyze(patch, source_root, coverage)
    assert result.tests == 0
    assert [v.kind for v in result.files] == ["same"]


# ---- changes that must list the tests that ran the code -------------------

def test_changed_function_lists_its_callers(source_root, coverage):
    """A changed function body lists exactly the tests whose coverage ran it."""
    patch = make_patch(source_root, SQLITE, 'return self.func("JSON_EXTRACT"', 'return self.func("JSON_EXTRACT2"')
    result = analyze(patch, source_root, coverage)
    assert [v.kind for v in result.files] == ["function"]
    assert 0 < len(bits(result.tests)) < coverage.test_count


# ---- changes that must list every test (fail toward listing) --------------

def assert_every_test(result, coverage):
    assert result.tests == coverage.all_tests
    assert result.needs_everything


def test_unreadable_patch_lists_every_test(source_root, coverage):
    assert_every_test(analyze("this is not a diff\n", source_root, coverage), coverage)


def test_empty_patch_lists_every_test(source_root, coverage):
    assert_every_test(analyze("", source_root, coverage), coverage)


def test_path_outside_checkout_lists_every_test(source_root, coverage):
    patch = ("diff --git a/nowhere/x.py b/nowhere/x.py\n--- a/nowhere/x.py\n+++ b/nowhere/x.py\n"
             "@@ -1 +1 @@\n-a = 1\n+a = 2\n")
    assert_every_test(analyze(patch, source_root, coverage), coverage)


def test_binary_patch_lists_every_test(source_root, coverage):
    patch = ("diff --git a/sqlglot/__init__.py b/sqlglot/__init__.py\n"
             "Binary files a/sqlglot/__init__.py and b/sqlglot/__init__.py differ\n")
    assert_every_test(analyze(patch, source_root, coverage), coverage)


def test_runner_config_change_lists_every_test(source_root, coverage):
    """pytest reads setup.cfg before any test runs, so a change there can alter every test."""
    text = (source_root / "setup.cfg").read_text("utf-8")
    first = text.splitlines(keepends=True)[0]
    patch = make_patch(source_root, "setup.cfg", first, first + "# changed\n")
    assert_every_test(analyze(patch, source_root, coverage), coverage)


def test_file_that_no_longer_compiles_lists_every_test(source_root, coverage):
    patch = make_patch(source_root, SQLITE, FUNCTION_LINE, '        if expression.args.get("json_subtype")\n')
    assert_every_test(analyze(patch, source_root, coverage), coverage)


def test_patch_that_does_not_apply_lists_every_test(source_root, coverage):
    patch = make_patch(source_root, SQLITE, FUNCTION_LINE, FUNCTION_LINE.replace("json_subtype", "other"))
    broken = patch.replace("json_subtype", "not_in_the_file", 1)  # the removed line no longer matches
    assert_every_test(analyze(broken, source_root, coverage), coverage)
