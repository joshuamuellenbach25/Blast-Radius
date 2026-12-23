"""End-to-end kill tests: run selector.py the way the container does."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys

from conftest import REPO, SAMPLE


def run_selector(data_dir, source_root):
    env = {**os.environ, "BLAST_DATA": str(data_dir), "BLAST_SOURCE": str(source_root), "PYTHONPATH": str(source_root)}
    done = subprocess.run([sys.executable, str(REPO / "selector.py")], env=env, capture_output=True, timeout=170)
    assert done.returncode == 0, done.stderr.decode()[-2000:]
    return [json.loads(line) for line in done.stdout.decode().splitlines()]


def listed(answer):
    return sorted(n for worker in answer["workers"] for n in worker)


def test_patch_that_is_not_utf8_lists_every_test(tmp_path, source_root, tests_json):
    """A byte that is not UTF-8 makes the patched file fail to import, so the commit runs every test."""
    (tmp_path / "commits").mkdir()
    shutil.copy(SAMPLE / "tests.json", tmp_path / "tests.json")
    (tmp_path / "commits" / "bad1.patch").write_bytes(b"diff --git a/x b/x\n+\xff\xfe\n")
    [answer] = run_selector(tmp_path, source_root)
    assert answer["commit"] == "bad1"
    assert listed(answer) == sorted(t["number"] for t in tests_json)


def test_comment_only_commit_runs_nothing(tmp_path, source_root):
    (tmp_path / "commits").mkdir()
    shutil.copy(SAMPLE / "tests.json", tmp_path / "tests.json")
    shutil.copy(SAMPLE / "commits" / "9u5k.patch", tmp_path / "commits" / "9u5k.patch")
    [answer] = run_selector(tmp_path, source_root)
    assert answer == {"commit": "9u5k", "workers": []}
