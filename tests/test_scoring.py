"""Kill tests for packing (blast/packing.py) and the local scorer (score.py)."""

from __future__ import annotations

import json

from blast.packing import WORKER_COST_MS, pack
from score import MISS_PENALTY_MILLISECONDS, evaluate_run


# ---- packing -------------------------------------------------------------

def test_no_tests_cost_nothing():
    assert pack([], {}) == (0, [])


def test_one_test_uses_one_worker():
    assert pack([7], {7: 1500}) == (1500 + WORKER_COST_MS, [[7]])


def test_packing_never_beats_the_busiest_worker():
    """The cost is the busiest worker plus 2 s a worker, and every test is placed once."""
    durations = {n: (n * 731) % 9000 + 50 for n in range(40)}
    cost, workers = pack(list(durations), durations)
    placed = [n for worker in workers for n in worker]
    assert sorted(placed) == sorted(durations)
    busiest = max(sum(durations[n] for n in worker) for worker in workers)
    assert cost == busiest + WORKER_COST_MS * len(workers)
    assert 1 <= len(workers) <= 8


# ---- scorer --------------------------------------------------------------

def lines(*answers):
    return ("\n".join(json.dumps(a) for a in answers) + "\n").encode()


def test_every_test_listed_has_no_miss(tests_json, answers):
    everything = [t["number"] for t in tests_json]
    out = lines(*({"commit": c, "workers": [everything]} for c in answers))
    result = evaluate_run(out, tests_json, answers)
    assert result["ok"] and result["missed_commits"] == []


def test_empty_answer_for_a_failing_commit_is_a_miss(tests_json, answers):
    failing = next(c for c, a in answers.items() if a["failing"])
    everything = [t["number"] for t in tests_json]
    out = lines(*({"commit": c, "workers": [] if c == failing else [everything]} for c in answers))
    result = evaluate_run(out, tests_json, answers)
    assert result["missed_commits"] == [failing]
    assert result["simulated_milliseconds"] >= MISS_PENALTY_MILLISECONDS


def test_missing_commit_is_rejected(tests_json, answers):
    first = sorted(answers)[0]
    assert evaluate_run(lines({"commit": first, "workers": []}), tests_json, answers)["ok"] is False
