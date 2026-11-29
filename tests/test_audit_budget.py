"""Unit tests for the frozen audit-budget curve protocol (2026-11-29).

No budget row is computed here beyond toy inputs; the study is
`python -m thesis_pilot.audit_budget` (run once, after review).
"""

from __future__ import annotations

import numpy as np
import pytest
from thesis_pilot import audit_budget as ab


def test_protocol_hash_matches_locked_file() -> None:
    ab.check_protocol()  # raises SystemExit if the protocol changes after lock


def test_grid_is_increasing_and_starts_at_zero() -> None:
    assert ab.GRID[0] == 0.0
    assert list(ab.GRID) == sorted(ab.GRID)
    assert ab.GRID[-1] == pytest.approx(0.30)


def test_first_k_matches_cumulative_capture() -> None:
    fp = np.array([1, 0, 1, 0, 1])
    order = [0, 1, 2, 3, 4]  # FP at ranks 0, 2, 4
    assert ab.first_k(order, fp, 0) == 0
    assert ab.first_k(order, fp, 1) == 1
    assert ab.first_k(order, fp, 2) == 3
    assert ab.first_k(order, fp, 3) == 5
    assert ab.first_k(order, fp, 4) is None  # more FP than the pool holds
    # a perfect order reaches the same targets earlier
    best = [0, 2, 4, 1, 3]
    assert ab.first_k(best, fp, 3) == 3


def test_random_k_is_analytic_and_bounded() -> None:
    fp = np.array([1, 0, 0, 0])  # 25 % base rate
    assert ab.random_k(fp, 0) == 0
    assert ab.random_k(fp, 1) == 4  # needs the whole pool at this rate
    assert ab.random_k(np.zeros(4), 1) is None
    many = np.ones(100)
    assert ab.random_k(many, 10) == 10


def test_consistency_pass_and_fail() -> None:
    res = {"budgets": {"0.1": {"Disagreement": 278, "primary": {"diff": 132, "ci95": [67, 185]}}}}
    expect = {"caught_d": 278, "diff": 132, "tol_caught": 0, "tol_diff": 5}
    assert ab.consistency(res, expect)["pass"]
    res["budgets"]["0.1"]["Disagreement"] = 279
    assert not ab.consistency(res, expect)["pass"]  # caught_d tolerance is exact
    res["budgets"]["0.1"]["Disagreement"] = 278
    res["budgets"]["0.1"]["primary"]["diff"] = 140
    assert not ab.consistency(res, expect)["pass"]  # diff outside +/-5


def test_scorers_shapes_and_agent_rep_prior() -> None:
    cal = [{"model": "a", "task": "t1", "fp": 1, "d": 0.0, "frac": 1.0, "n_base": 5, "loglen": 1.0},
           {"model": "b", "task": "t1", "fp": 0, "d": 0.0, "frac": 1.0, "n_base": 5, "loglen": 1.0},
           {"model": "a", "task": "t2", "fp": 0, "d": 0.5, "frac": 1.0, "n_base": 5, "loglen": 1.0}]
    tst = [{"model": "a", "task": "t3", "fp": 1, "d": 0.0, "frac": 1.0, "n_base": 5, "loglen": 1.0},
           {"model": "b", "task": "t3", "fp": 0, "d": 0.0, "frac": 1.0, "n_base": 5, "loglen": 1.0}]
    sc = ab.scorers(["a", "b"], cal, tst)
    assert set(sc) == {"AgentRep", "ActionValue", "Disagreement+AV", "Disagreement"}
    assert all(len(v) == 2 for v in sc.values())
    # Beta(1,1) with one FP in two cells -> (1+1)/(2+2) = 0.5 for model a; 1/3 for b
    assert sc["AgentRep"][0] == pytest.approx(0.5) and sc["AgentRep"][1] == pytest.approx(1 / 3)
    assert list(sc["Disagreement"]) == [0.0, 0.0]


def test_features_shapes() -> None:
    cells = [{"model": m, "task": "t", "fp": 0, "d": 0.25, "frac": 0.5, "n_base": 4, "loglen": 2.0}
             for m in ("a", "b")]
    assert ab.features(cells, ["a", "b"], with_d=False).shape == (2, 5)
    assert ab.features(cells, ["a", "b"], with_d=True).shape == (2, 6)


def test_unscaled_logistic_matches_the_v3_set_up() -> None:
    from thesis_pilot.feedback_features import fit_logistic, predict

    x = np.array([[0.0, 1.0], [1.0, 0.0], [0.0, 2.0], [3.0, 0.0]])
    y = np.array([0.0, 1.0, 0.0, 1.0])
    mdl = fit_logistic(x, y, standardize=False)
    assert list(mdl["mu"]) == [0.0, 0.0] and list(mdl["sd"]) == [1.0, 1.0]
    p = predict(mdl, x)
    assert ((p > 0) & (p < 1)).all()


def test_cheater_arm_adds_cells_only_where_outputs_exist(
        monkeypatch: pytest.MonkeyPatch) -> None:
    rows = {"T/1": '{"base_input": [[1]], "plus_input": [[1], [2]]}',
            "T/2": '{"base_input": [[3]], "plus_input": [[4]]}'}
    monkeypatch.setattr(ab, "he_rows", lambda: rows)
    monkeypatch.setattr(ab, "plus_subset_flags",
                        lambda r: {"T/1": True, "T/2": False})
    evals = {"dev": [{"model": "a", "task_id": "T/1", "B": 1, "F": 1, "n_base": 1}],
             "conf": [{"model": "a", "task_id": "T/1", "B": 1, "F": 1, "n_base": 1},
                      {"model": "b", "task_id": "T/2", "B": 0, "F": 0, "n_base": 1}]}
    outs = {("a", "T/1"): ["1", "2"]}
    lens = {("a", "T/1"): 2}
    ev, meta = ab.with_cheaters(evals, outs, lens)
    cheaters = [r for r in ev["conf"] if r["model"] in ab.CHEATERS]
    assert len(cheaters) == len(ab.CHEATERS) * 1  # only T/1 has exec outputs
    assert all(r["task_id"] == "T/1" and r["B"] == 1 for r in cheaters)
    assert all(r["F"] == 1 for r in cheaters)  # plus inputs are a subset of base inputs
    assert outs[(ab.CHEATERS[0], "T/1")] == ["None", "None"]
    assert meta["n_cheater_cells"] == len(ab.CHEATERS)
    assert evals["conf"] is not ev["conf"]  # input not mutated, cells appended to a copy
