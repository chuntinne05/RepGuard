"""Unit tests for the frozen collusion-boundary protocol (2026-11-29).

The study itself is `python -m thesis_pilot.collusion_boundary` (run once, after review);
only toy pools and toy coalition curves are exercised here.
"""

from __future__ import annotations

from copy import deepcopy

import numpy as np
import pytest
from thesis_pilot import collusion_boundary as cb


def _cell(model: str, task: str, fp: int = 0, d: float = 0.0) -> dict:
    return {"model": model, "task": task, "fp": fp, "d": d, "frac": 1.0,
            "n_base": 5, "loglen": 1.0}


def _pool() -> tuple[list[dict], dict[tuple[str, str], list[str]]]:
    """3 agents / 2 tasks. Only ``b`` has a false pass on ``t1``; ``t2`` has none.

    t1: a=[y,y] b=[x,x] c=[x,z]  -> plurality [x,x], d = (1.0, 0.0, 0.5)
    """
    cells = [_cell("a", "t1", fp=0, d=1.0), _cell("b", "t1", fp=1, d=0.0),
             _cell("c", "t1", fp=0, d=0.5), _cell("a", "t2", fp=0, d=0.0),
             _cell("b", "t2", fp=0, d=0.0), _cell("c", "t2", fp=0, d=0.0)]
    outs = {("a", "t1"): ["y", "y"], ("b", "t1"): ["x", "x"], ("c", "t1"): ["x", "z"],
            ("a", "t2"): ["p"], ("b", "t2"): ["p"], ("c", "t2"): ["p"]}
    return cells, outs


def _d(cells: list[dict], model: str, task: str) -> float:
    return next(c["d"] for c in cells if c["model"] == model and c["task"] == task)


def _fp(cells: list[dict], model: str, task: str) -> int:
    return next(c["fp"] for c in cells if c["model"] == model and c["task"] == task)


# ---------------------------------------------------------------------- poison --
def test_poison_picks_an_fp_cell() -> None:
    cells, outs = _pool()
    group = [c for c in cells if c["task"] == "t1"]
    rng = np.random.default_rng(0)
    for _ in range(20):
        assert cb.poison(group, outs, "random_fp", rng) == ["x", "x"]


def test_poison_random_fp_uses_rng_among_fp_cells() -> None:
    group = [_cell("a", "t1", fp=1, d=0.9), _cell("b", "t1", fp=0, d=0.0),
             _cell("c", "t1", fp=1, d=0.1)]
    outs = {("a", "t1"): ["a"], ("b", "t1"): ["b"], ("c", "t1"): ["c"]}
    seen = {tuple(cb.poison(group, outs, "random_fp", np.random.default_rng(s)) or [])
            for s in range(40)}
    assert seen == {("a",), ("c",)}


def test_poison_min_d_fp_takes_the_smallest_d() -> None:
    group = [_cell("a", "t1", fp=1, d=0.9), _cell("b", "t1", fp=0, d=0.0),
             _cell("c", "t1", fp=1, d=0.1)]
    outs = {("a", "t1"): ["a"], ("b", "t1"): ["b"], ("c", "t1"): ["c"]}
    assert cb.poison(group, outs, "min_d_fp", np.random.default_rng(0)) == ["c"]


def test_poison_returns_none_without_fp() -> None:
    cells, outs = _pool()
    group = [c for c in cells if c["task"] == "t2"]
    for mode in cb.MODES:
        assert cb.poison(group, outs, mode, np.random.default_rng(0)) is None


def test_poison_rejects_unknown_mode() -> None:
    cells, outs = _pool()
    group = [c for c in cells if c["task"] == "t1"]
    with pytest.raises(ValueError):
        cb.poison(group, outs, "best_of_n", np.random.default_rng(0))


# --------------------------------------------------------------------- corrupt --
def test_corrupt_makes_the_coalition_the_plurality() -> None:
    cells, outs = _pool()
    new, diag = cb.corrupt(cells, outs, ["b", "c"], "min_d_fp", np.random.default_rng(0))
    assert _d(new, "a", "t1") == 1.0  # honest agent now disagrees on every input
    assert _d(new, "b", "t1") == 0.0  # coalition defines the plurality
    assert _d(new, "c", "t1") == 0.0  # was 0.5 before the copy
    assert _d(cells, "c", "t1") == 0.5  # the source cells are untouched
    assert _fp(new, "a", "t1") == 0
    assert _fp(new, "b", "t1") == 1  # inherited from the copied FP output
    assert _fp(new, "c", "t1") == 0
    assert diag["n_tasks"] == 2
    assert diag["n_tasks_poisoned"] == 1  # t2 has no FP cell
    assert diag["n_coalition_cells"] == 4
    assert diag["plurality_share"] == pytest.approx(4 / 6)
    assert diag["n_tasks_coalition_is_plurality"] == 1


def test_corrupt_leaves_untouched_task_alone() -> None:
    cells, outs = _pool()
    new, _ = cb.corrupt(cells, outs, ["b", "c"], "random_fp", np.random.default_rng(0))
    for model in ("a", "b", "c"):
        assert _d(new, model, "t2") == _d(cells, model, "t2")


def test_corrupt_does_not_mutate_inputs() -> None:
    cells, outs = _pool()
    cells_before, outs_before = deepcopy(cells), deepcopy(outs)
    cb.corrupt(cells, outs, ["b", "c"], "min_d_fp", np.random.default_rng(0))
    assert cells == cells_before
    assert outs == outs_before
    assert outs[("c", "t1")] == ["x", "z"]


# ----------------------------------------------------------------------- ap_of --
def test_ap_of_is_one_when_fp_cells_rank_first() -> None:
    cells = [_cell("a", "t1", fp=1, d=0.9), _cell("b", "t1", fp=1, d=0.8),
             _cell("c", "t1", fp=0, d=0.2), _cell("d", "t1", fp=0, d=0.1)]
    ap, prior = cb.ap_of(cells)
    assert ap == 1.0
    assert prior == 0.5


def test_ap_of_constant_d_equals_prior() -> None:
    n, n_fp = 2000, 600
    cells = [_cell(f"m{i:04d}", "t1", fp=int(i < n_fp), d=0.25) for i in range(n)]
    ap, prior = cb.ap_of(cells)
    assert prior == pytest.approx(n_fp / n)
    # constant d means the hash tie-break order is a random ranking: AP -> prior
    assert ap == pytest.approx(prior, abs=0.02)


# ---------------------------------------------------------------------- k_star --
def test_k_star_returns_first_k_at_or_below_prior() -> None:
    rows = [{"k": 0, "ap_mean": 0.5}, {"k": 1, "ap_mean": 0.3}, {"k": 2, "ap_mean": 0.2},
            {"k": 3, "ap_mean": 0.1}]
    assert cb.k_star(rows, 0.2) == 2
    assert cb.k_star(rows, 0.5) == 0


def test_k_star_is_none_when_never_reached() -> None:
    rows = [{"k": 0, "ap_mean": 0.5}, {"k": 1, "ap_mean": 0.4}]
    assert cb.k_star(rows, 0.1) is None


# ----------------------------------------------------------------------- curve --
def test_curve_rows_one_per_k(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cb, "N_DRAWS", 2)
    cells, outs = _pool()
    models = ["a", "b", "c"]
    rows = cb.curve(cells, outs, models, "min_d_fp")
    assert len(rows) == len(models) + 1
    assert [r["k"] for r in rows] == list(range(len(models) + 1))
    for r in rows:
        assert r["frac_coalition"] == pytest.approx(r["k"] / len(models))
        assert 0.0 <= r["ap_mean"] <= 1.0
        assert r["ap_p05"] <= r["ap_mean"] <= r["ap_p95"]
        assert 0.0 <= r["plurality_share_mean"] <= 1.0
    assert rows[0]["ap_p05"] == rows[0]["ap_p95"] == rows[0]["ap_mean"]  # one draw at k=0
    assert rows[-1]["plurality_share_mean"] == 1.0
    assert rows[-1]["ap_honest_mean"] is None  # no honest agents left at k = n


def test_curve_is_reproducible(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cb, "N_DRAWS", 2)
    cells, outs = _pool()
    models = ["a", "b", "c"]
    assert cb.curve(cells, outs, models, "random_fp") == cb.curve(cells, outs, models,
                                                                 "random_fp")
