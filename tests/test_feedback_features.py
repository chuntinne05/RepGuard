"""Unit tests for the frozen false-pass feature protocol (2026-11-29).

No data is scored here: only pure functions and a synthetic two-task directory.
The study itself is `python -m thesis_pilot.feedback_features` (run once, after review).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
from thesis_pilot import feedback_features as ff


def _row(model: str, task: str, b: int, f: int, n_base: int = 3) -> dict:
    return {"model": model, "task_id": task, "B": b, "F": f, "n_base": n_base}


def test_protocol_hash_matches_locked_file() -> None:
    ff.check_protocol()  # raises SystemExit if the protocol changes after lock


def test_design_shapes() -> None:
    cells = [{"model": m, "task": "t1", "fp": 0, "d": 0.0, "d0": 1.0, "frac": 1.0,
              "n_base": 5, "loglen": 3.0} for m in ("a", "b", "c")]
    models = ["a", "b", "c"]
    assert ff.design(cells, models, "F0").shape == (3, 0)
    assert ff.design(cells, models, "F1").shape == (3, 3)
    assert ff.design(cells, models, "F2").shape == (3, 6)
    assert ff.design(cells, models, "F3").shape == (3, 8)
    assert ff.design(cells, models, "Fd").shape == (3, 5)
    with pytest.raises(ValueError):
        ff.design(cells, models, "F9")


def test_folds_are_deterministic_and_cover_all_tasks() -> None:
    tasks = [f"Mbpp/{i}" for i in range(37)]
    f1, f2 = ff.folds(tasks), ff.folds(list(reversed(tasks)))
    assert f1 == f2
    assert set(f1) == set(tasks)
    counts = np.bincount(list(f1.values()), minlength=ff.N_FOLDS)
    assert counts.sum() == len(tasks) and counts.min() >= len(tasks) // ff.N_FOLDS - 1


def test_logistic_learns_direction_and_stays_probability() -> None:
    rng = np.random.default_rng(0)
    x = rng.normal(size=(400, 2))
    y = (x[:, 0] + 0.3 * rng.normal(size=400) > 0).astype(float)  # depends only on column 0
    m = ff.fit_logistic(x, y)
    p = ff.predict(m, x)
    assert ((p > 0) & (p < 1)).all()
    assert ff.auc(y, p) > 0.8
    # standardised coefficient: column 0 clearly positive, column 1 near zero
    assert m["w"][1] > 1.0 and abs(m["w"][2]) < 1.0


def test_oof_prior_only_is_fold_prior() -> None:
    cells = [{"model": "a", "task": f"t{i}", "fp": i % 2, "d": 0.0, "d0": 1.0, "frac": 1.0,
              "n_base": 3, "loglen": 1.0} for i in range(10)]
    s = ff.oof(cells, ["a"], "F0")
    assert s.shape == (10,)
    fold = ff.folds([c["task"] for c in cells])
    y = np.array([c["fp"] for c in cells], dtype=float)
    for k in range(ff.N_FOLDS):  # each fold's score equals the mean of the other folds only
        te = np.array([fold[c["task"]] == k for c in cells])
        assert np.allclose(s[te], y[~te].mean())


def test_average_precision_and_lift_on_known_order() -> None:
    fp = np.array([1, 0, 1, 0])
    score = np.array([0.9, 0.8, 0.7, 0.1])
    keys = ["k0", "k1", "k2", "k3"]
    assert ff.ap(score, keys, fp) == pytest.approx((1 / 1 + 2 / 3) / 2)
    assert ff.lift10(score, keys, fp) == pytest.approx(2.0)  # 1 hit of 1 cell vs 0.5 base rate
    assert ff.auc(fp.astype(float), score) == pytest.approx(0.75)
    assert ff.auc(np.array([1.0, 0.0]), np.array([0.5, 0.5])) == pytest.approx(0.5)
    assert ff.auc(np.array([1.0, 1.0]), np.array([0.5, 0.5])) is None


def test_load_dataset_uses_v3_disagreement(tmp_path: Path) -> None:
    rows = [_row("a", "T/1", 1, 1), _row("b", "T/1", 1, 1), _row("c", "T/1", 1, 0),
            _row("a", "T/2", 0, 0), _row("b", "T/2", 1, 0)]
    ev = tmp_path / "eval.jsonl"
    ev.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    cache = tmp_path / "exec_cache"
    cache.mkdir()
    (cache / "x.json").write_text(json.dumps([
        {"key": "a|T/1", "outs": ["1", "2"], "len": 10},
        {"key": "b|T/1", "outs": ["1", "2"], "len": 20},
        {"key": "c|T/1", "outs": ["1", "9"], "len": 30},
        {"key": "b|T/2", "outs": ["7"], "len": 40},
    ]), encoding="utf-8")
    ds = ff.load_dataset(ev, cache)
    assert ds["tasks"] == ["T/1", "T/2"] and ds["models"] == ["a", "b", "c"]
    by_model = {c["model"]: c for c in ds["cells"] if c["task"] == "T/1"}
    assert len(ds["cells"]) == 4  # B=0 cell of T/2 dropped
    assert by_model["a"]["d"] == 0.0 and by_model["c"]["d"] == 0.5
    assert by_model["c"]["d0"] == 0.0 and by_model["a"]["d0"] == 1.0
    assert by_model["a"]["fp"] == 0 and by_model["c"]["fp"] == 1
    assert by_model["a"]["frac"] == pytest.approx(1.0)
    single = [c for c in ds["cells"] if c["task"] == "T/2"][0]
    assert single["d"] == 0.0 and single["frac"] == pytest.approx(1 / 3)
