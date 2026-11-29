"""Unit tests for the frozen audit/reputation-quality protocol (2026-11-29).

The study itself is `python -m thesis_pilot.audit_reputation` (run once, after review);
only toy pools are scored here.
"""

from __future__ import annotations

import pytest
from thesis_pilot import audit_reputation as ar
from thesis_pilot import evalplus_disagreement as v3


def _cell(model: str, task: str, fp: int = 0, d: float = 0.0) -> dict:
    return {"model": model, "task": task, "fp": fp, "d": d, "frac": 1.0,
            "n_base": 5, "loglen": 1.0}


def _grid(n: int = 100) -> list[dict]:
    return [_cell("m", f"t{i:03d}", fp=i % 2, d=i / n) for i in range(n)]


def test_protocol_hash_matches_locked_file() -> None:
    ar.check_protocol()  # raises SystemExit if the protocol changes after lock


def test_u_cell_is_deterministic_and_in_unit_interval() -> None:
    first = ar.u_cell("m", "t1")
    assert first == ar.u_cell("m", "t1")
    assert 0.0 <= first < 1.0
    assert ar.u_cell("m", "t2") != first
    assert ar.u_cell("m2", "t1") != first


def test_select_audits_sizes_and_extremes() -> None:
    cells = _grid(100)
    for eps in ar.EPS:
        assert len(ar.select_audits(cells, eps)) == 10
        assert len(ar.select_audits(cells, eps, budget=0.20)) == 20
    by_u = sorted(cells, key=lambda c: (-ar.u_cell(c["model"], c["task"]),
                                        v3.tie_key(c["model"], c["task"])))
    by_d = sorted(cells, key=lambda c: (-c["d"], v3.tie_key(c["model"], c["task"])))
    expect_u = {(c["model"], c["task"]) for c in by_u[:10]}
    assert ar.select_audits(cells, 0) == expect_u
    assert ar.select_audits(cells, 100) == {(c["model"], c["task"]) for c in by_d[:10]}
    top5 = {(c["model"], c["task"]) for c in by_d[:5]}
    expect_mix = top5 | {(c["model"], c["task"]) for c in _top_u_of_rest(by_d[5:], 5)}
    assert ar.select_audits(cells, 50) == expect_mix


def test_select_audits_budget_scales_k() -> None:
    cells = _grid(100)
    assert len(ar.select_audits(cells, 0, budget=0.10)) == 10
    assert len(ar.select_audits(cells, 0, budget=0.20)) == 20
    assert len(ar.select_audits(cells, 100, budget=0.20)) == 20


def _top_u_of_rest(rest: list[dict], n: int) -> list[dict]:
    return sorted(rest, key=lambda c: (-ar.u_cell(c["model"], c["task"]),
                                       v3.tie_key(c["model"], c["task"])))[:n]


def test_estimate_and_truth_on_hand_made_cells() -> None:
    cells = [_cell("a", "t1", fp=1), _cell("a", "t2", fp=1),
             _cell("b", "t1", fp=0), _cell("b", "t2", fp=0)]
    audited = {("a", "t1"), ("b", "t1")}
    models = ["a", "b"]
    # ECRT: a -> (1+1+0.06)/(1+1+0.06+1+0+0.94) = 2.06/4.0 ; b likewise -> 1.06/4.0
    ecrt = ar.estimate(cells, audited, 0.06, models)
    assert ecrt["a"] == pytest.approx(2.06 / 4.0)
    assert ecrt["b"] == pytest.approx(1.06 / 4.0)
    # p_fp=0.0 treats every unaudited cell as a true pass (the old RawRep arm):
    # a -> 2/4, b -> 1/4
    raw = ar.estimate(cells, audited, 0.0, models)
    assert raw["a"] == pytest.approx(0.5)
    assert raw["b"] == pytest.approx(0.25)
    # truth sees every gold fp: a -> (1+1+1)/( (1+1+1)+(1+0+0) ), b -> 1/4
    t = ar.truth(cells, models)
    assert t["a"] == pytest.approx(0.75)
    assert t["b"] == pytest.approx(0.25)


def test_estimate_gold_only_skips_unaudited_cells() -> None:
    cells = [_cell("a", "t1", fp=1), _cell("a", "t2", fp=0),
             _cell("b", "t1", fp=0), _cell("b", "t2", fp=0)]
    models = ["a", "b", "c"]
    audited = {("a", "t1"), ("b", "t1"), ("b", "t2")}
    gold = ar.estimate(cells, audited, None, models)
    assert gold["a"] == pytest.approx(2 / 3)   # alpha=2, beta=1
    assert gold["b"] == pytest.approx(1 / 4)   # alpha=1, beta=3
    assert gold["c"] == pytest.approx(0.5)     # no audited cell: Beta(1,1) untouched
    every = {(c["model"], c["task"]) for c in cells}
    assert ar.estimate(cells, every, None, models) == ar.truth(cells, models)


def test_spearman_extremes_and_mae_zero() -> None:
    a = {"x": 1.0, "y": 2.0, "z": 3.0}
    b = {"x": 0.1, "y": 5.0, "z": 99.0}
    assert ar.spearman(a, b) == pytest.approx(1.0)
    rev = {"x": 99.0, "y": 5.0, "z": 0.1}
    assert ar.spearman(a, rev) == pytest.approx(-1.0)
    assert ar.mae(a, dict(a)) == 0.0


def test_spearman_averages_tied_ranks() -> None:
    a = {"x": 1.0, "y": 1.0, "z": 3.0}
    b = {"x": 1.0, "y": 2.0, "z": 3.0}
    assert -1.0 <= ar.spearman(a, b) <= 1.0


def test_reliability_matches_hand_computed_table() -> None:
    rows = ([{"B": 1, "F": 1}] * 5 + [{"B": 0, "F": 1}] * 1
            + [{"B": 0, "F": 0}] * 3 + [{"B": 1, "F": 0}] * 1)
    rel = ar.reliability(rows)
    assert rel["sens"] == pytest.approx(5 / 6)
    assert rel["spec"] == pytest.approx(3 / 4)
    assert rel["prior"] == pytest.approx(0.6)
    assert rel["p_correct"] == pytest.approx(5 / 6)  # 0.5 / (0.5 + 0.1)
    assert rel["p_fp_unaudited"] == pytest.approx(1 / 6)


def test_reliability_fallbacks_on_empty_table() -> None:
    rel = ar.reliability([])
    assert rel["sens"] == pytest.approx(0.9)
    assert rel["spec"] == pytest.approx(0.9)
    assert rel["prior"] == pytest.approx(0.5)
    assert rel["p_correct"] == pytest.approx(0.9)


def test_evaluate_runs_on_forty_synthetic_cells() -> None:
    models = ["a", "b", "c", "d"]
    bad = {"c", "d"}  # two clean agents, two blind-pass agents: estimates stay ordered
    cells = [_cell(m, f"T{i}", fp=int(m in bad), d=(0.5 if m in bad else 0.0) + i / 100)
             for m in models for i in range(10)]
    rel = {"sens": 0.9, "spec": 0.95, "prior": 0.49, "p_correct": 0.94,
           "p_fp_unaudited": 0.06}
    for eps in (0, 100):
        res = ar.evaluate(cells, models, eps, rel)
        assert res["eps"] == eps and res["n_cells"] == 40 and res["k"] == 4
        assert set(res) == {"eps", "n_cells", "k", "p_correct", "GoldOnly", "ECRT-soft",
                            "diagnostics"}
        for arm in ("GoldOnly", "ECRT-soft"):
            assert 0.0 <= res[arm]["rho"] <= 1.0
            assert res[arm]["mae"] >= 0.0
        diag = res["diagnostics"]
        assert sum(diag["audits_per_agent"].values()) == res["k"]
        assert 0.0 <= diag["sample_fp_rate"] <= 1.0
        assert 0.0 <= diag["base_fp_rate"] <= 1.0
        assert diag["picked_agent"] in models and diag["true_best"] == "a"
        assert -1.0 <= diag["corr_d_vs_audit_count"] <= 1.0
        assert set(diag["per_agent_bias"]) == set(models)
        for bias in diag["per_agent_bias"].values():
            assert bias is None or -1.0 <= bias <= 1.0
        for share in diag["dilution"].values():
            assert 0.0 <= share <= 1.0


def test_evaluate_sensitivity_budget_doubles_k() -> None:
    models = ["a", "b"]
    cells = [_cell(m, f"T{i}", fp=i % 3 == 0, d=i / 20) for m in models for i in range(20)]
    rel = {"sens": 0.9, "spec": 0.95, "prior": 0.49, "p_correct": 0.94,
           "p_fp_unaudited": 0.06}
    res = ar.evaluate(cells, models, 100, rel, budget=0.20)
    assert res["n_cells"] == 40 and res["k"] == 8
    assert set(res) == {"eps", "n_cells", "k", "p_correct", "GoldOnly", "ECRT-soft",
                        "diagnostics"}


def test_boot_delta_gold_only_shape() -> None:
    models = ["a", "b"]
    cells = [_cell(m, f"T{i}", fp=int(m == "b" and i % 2 == 0), d=float(i % 3))
             for m in models for i in range(6)]
    rel = {"sens": 0.9, "spec": 0.95, "prior": 0.49, "p_correct": 0.94,
           "p_fp_unaudited": 0.06}
    out = ar.boot_delta(cells, models, 100, rel, n_boot=20)
    assert set(out) == {"rho", "mae", "rho_ci", "mae_ci"}
    assert set(out["rho"]) == {"diff", "ci95"} and set(out["mae"]) == {"diff", "ci95"}
    for key in ("rho_ci", "mae_ci", "rho", "mae"):
        lo, hi = out[key] if key.endswith("_ci") else out[key]["ci95"]
        assert lo <= hi
