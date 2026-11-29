"""Unit tests for the frozen audit-cost protocol (2026-11-29).

The study itself is `python -m thesis_pilot.audit_cost` (run once, after review); only toy
pools are scored here.
"""

from __future__ import annotations

import pytest
from thesis_pilot import audit_cost as ac
from thesis_pilot import audit_reputation as ar


def _cell(model: str, task: str, fp: int = 0, d: float = 0.0) -> dict:
    return {"model": model, "task": task, "fp": fp, "d": d, "frac": 1.0,
            "n_base": 5, "loglen": 1.0}


def _pool(n_tasks: int = 20) -> dict:
    models = ["a", "b", "c"]
    cells = [_cell(m, f"T{i:02d}", fp=int((i + len(m)) % 3 == 0),
                   d=((i * 7 + len(m) * 3) % 11) / 10)
             for m in models for i in range(n_tasks)]
    return {"role": "synthetic", "evals": {"dev": [], "conf": []}, "cells": cells,
            "models": models,
            "rel": {"sens": 0.9, "spec": 0.95, "prior": 0.49, "p_correct": 0.94,
                    "p_fp_unaudited": 0.06}}


def _row(budget: float, eps: int, k: int, n_caught: int, mae: float = 0.1) -> dict:
    return {"budget": budget, "eps": eps, "k": k, "caught": n_caught,
            "fp_rate_d": 0.0, "fp_rate_u": 0.0, "mae_gold": mae,
            "fp_total": 100, "prior": 0.5, "n_cells": 60}


def test_cost_arithmetic() -> None:
    assert ac.cost(0, 10, 100, 40) == 10.0        # lam=0: audits only
    assert ac.cost(0, 0, 100, 0) == 0.0           # nothing audited, nothing cared about
    assert ac.cost(5, 10, 100, 40) == 5 * 60 + 10
    assert ac.cost(1, 0, 100, 100) == 0.0         # everything caught for free
    assert ac.cost(1000, 1, 100, 40) == 1000 * 60 + 1
    # one more audit that catches one more FP is worth it iff lam > 1
    assert ac.cost(2, 11, 100, 41) < ac.cost(2, 10, 100, 40)
    assert ac.cost(0.5, 11, 100, 41) > ac.cost(0.5, 10, 100, 40)


def test_decide_picks_true_argmin() -> None:
    rows = [_row(0.10, 0, 6, 20), _row(0.20, 20, 12, 55), _row(0.30, 100, 18, 70)]
    got = ac.decide(rows, 100, 10)
    # costs: 10*80+6=806 ; 10*45+12=462 ; 10*30+18=318 -> the last row wins
    assert (got["budget"], got["eps"], got["k"]) == (0.30, 100, 18)
    assert got["cost"] == 10 * 30 + 18
    assert got["lam"] == 10 and got["caught"] == 70
    assert got["mae_gold"] == pytest.approx(0.1)
    # a lam of zero can only care about audit spend
    cheap = ac.decide(rows, 100, 0)
    assert cheap["k"] == 6


def test_decide_tie_break_smaller_k_then_eps() -> None:
    same_cost = [
        _row(0.50, 100, 10, 40),
        _row(0.20, 0, 10, 40),
        _row(0.20, 20, 20, 50),
    ]
    got = ac.decide(same_cost, 100, 1)  # every row costs 1*60+10 or 1*50+20 = 70
    assert (got["budget"], got["eps"], got["k"]) == (0.20, 0, 10)
    only_eps = [_row(0.50, 100, 10, 40), _row(0.30, 50, 10, 40)]
    assert ac.decide(only_eps, 100, 1)["eps"] == 50


def test_regret_zero_at_optimum_and_sign() -> None:
    rows = [_row(0.10, 0, 10, 30), _row(0.20, 0, 10, 40), _row(1.00, 100, 60, 100)]
    opt = ac.decide(rows, 100, 2)  # 2*70+10=150 ; 2*60+10=130 ; 2*0+60=60
    assert opt["k"] == 60
    assert ac.regret(rows[2], opt, 100) == 0.0
    assert ac.regret(rows[1], opt, 100) == pytest.approx((130 - 60) / 60)
    assert ac.regret(rows[0], opt, 100) == pytest.approx((150 - 60) / 60)
    worse = {"lam": 2, "k": 60, "caught": 100}  # C=60
    better = {"lam": 2, "k": 10, "caught": 30}  # C=150
    assert ac.regret(rows[1], worse, 100) > 0.0   # 130 vs 60
    assert ac.regret(rows[1], better, 100) < 0.0  # 130 vs 150
    assert ac.regret({"lam": 2, "k": 10, "caught": 30}, better, 100) == 0.0


def test_split_selection_union_matches_select_audits() -> None:
    cells = _pool()["cells"]
    assert len(cells) == 60
    for budget in ac.K_GRID:
        for eps in ac.EPS:
            set_d, set_u = ac.split_selection(cells, eps, budget)
            assert not set_d & set_u
            assert set_d | set_u == ar.select_audits(cells, eps, budget)
            assert len(set_d) == int(round(eps / 100 * int(round(budget * len(cells)))))


def test_caught_counts_only_audited_fp_cells() -> None:
    cells = [_cell("a", "t1", fp=1), _cell("a", "t2", fp=0), _cell("b", "t1", fp=1)]
    assert ac.caught(cells, {("a", "t1"), ("a", "t2")}) == 1
    assert ac.caught(cells, {("b", "t1")}) == 1
    assert ac.caught(cells, set()) == 0


def test_monotone_hand_made_decisions() -> None:
    good = [{"lam": 0, "k": 0}, {"lam": 1, "k": 2}, {"lam": 5, "k": 2}, {"lam": 20, "k": 12}]
    bad = [{"lam": 0, "k": 0}, {"lam": 1, "k": 12}, {"lam": 5, "k": 6}]
    assert ac.monotone(good)
    assert not ac.monotone(bad)
    assert ac.monotone([]) and ac.monotone([{"lam": 0, "k": 3}])


def test_table_on_sixty_cells() -> None:
    pool = _pool()
    rows = ac.table(pool)
    assert len(rows) == len(ac.K_GRID) * len(ac.EPS) == 45
    models = pool["models"]
    fp_total = sum(c["fp"] for c in pool["cells"])
    for row in rows:
        assert set(row) == {"budget", "eps", "k", "caught", "fp_rate_d", "fp_rate_u",
                            "mae_gold", "fp_total", "prior", "n_cells"}
        assert row["fp_total"] == fp_total and row["n_cells"] == 60
        assert row["prior"] == pytest.approx(0.49)
        assert 0 <= row["k"] <= 60 and 0 <= row["caught"] <= row["k"]
        assert row["k"] == len(ar.select_audits(pool["cells"], row["eps"], row["budget"]))
        assert 0.0 <= row["mae_gold"] <= 1.0
        assert 0.0 <= row["fp_rate_d"] <= 1.0 and 0.0 <= row["fp_rate_u"] <= 1.0
        assert row["mae_gold"] == pytest.approx(
            ar.evaluate(pool["cells"], models, row["eps"], pool["rel"],
                        row["budget"])["GoldOnly"]["mae"])
    assert {(r["budget"], r["eps"]) for r in rows} == {(b, e) for b in ac.K_GRID
                                                       for e in ac.EPS}
    # eps=100 puts the whole budget on the d-branch
    assert all(r["fp_rate_u"] == 0.0 for r in rows if r["eps"] == 100)
