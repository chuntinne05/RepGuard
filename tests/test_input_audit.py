"""Unit tests for the input-level audit cost protocol (2026-11-30).

Toy pools only: the canonical phase is run once by the reviewer inside Docker and the
endpoints are computed by `python -m thesis_pilot.input_audit score` after that.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pytest
from thesis_pilot import input_audit as ia


def test_protocol_hash_is_locked() -> None:
    ia.check_protocol()  # raises SystemExit if the protocol changed after lock


# ------------------------------------------------------------------ usability --
def test_is_normal_rejects_null_timeout_and_exceptions() -> None:
    assert ia.is_normal(0) and ia.is_normal([]) and ia.is_normal({"a": 1})
    assert ia.is_normal("None")  # a solution returning None is a value here, not a null
    assert not ia.is_normal(None)
    assert not ia.is_normal("TIMEOUT")
    assert not ia.is_normal("EXC:ZeroDivisionError")
    assert ia.kind_of(None) == "null"
    assert ia.kind_of("TIMEOUT") == "TIMEOUT"
    assert ia.kind_of("EXC:ValueError") == "EXC:ValueError"
    assert ia.kind_of([1]) == "ok"


def test_cell_exception_against_a_normal_canonical_is_a_failure() -> None:
    assert ia.fails("3", "EXC:ZeroDivisionError")
    assert ia.fails("3", "TIMEOUT")
    assert not ia.fails("EXC:KeyError", "3")  # unusable canonical input: excluded, not a failure
    assert not ia.fails("3", "3")


def test_fails_ignores_float_rounding() -> None:
    assert not ia.fails(1.0000001, 1.0000002)  # both normalise to 1.0
    assert not ia.fails([1.0, 2.0], [1.0000004, 2.0])  # rounding applies within floats
    assert not ia.fails({"a": 1.0}, {"a": 1.0000001})
    assert ia.fails([1.0, 2.0], [1.0, 2.5])


# ---------------------------------------------------------- plurality / rules --
def test_plurality_and_deviation_rates_on_three_cells() -> None:
    vectors = [[1, 2, 1], [1, 2, 1], [1, 3, 1]]
    plural = ia.plurality(vectors)
    assert plural == ["1", "2", "1"]
    assert ia.deviation_rates(vectors, plural) == [0.0, 1 / 3, 0.0]
    assert ia.plurality([[2], [1]]) == ["1"]  # tie -> min of the normalised strings
    assert ia.deviation_rates([], ["1"]) == [] and ia.plurality([]) == []


def _toy_vectors() -> list[list[object]]:
    """Four cells / four inputs: input 1 has the highest deviate rate, cell 4 owns input 0."""
    return [[1, 1, 1, 1], [1, 2, 1, 1], [1, 3, 3, 1], [2, 1, 1, 1]]


def test_random_order_is_deterministic_and_hash_ordered() -> None:
    usable = [0, 1, 2, 3]
    first = ia.order_random("T/1", usable)
    assert first == ia.order_random("T/1", usable)
    assert first == sorted(usable, key=lambda j: ia.input_hash("T/1", j))
    assert ia.order_random("T/1", [1, 3]) == sorted([1, 3], key=lambda j: ia.input_hash("T/1", j))
    assert ia.input_hash("T/1", 2) == hashlib.sha256(b"input|T/1|2").hexdigest()


def test_global_rule_picks_the_highest_rate_input() -> None:
    vectors = _toy_vectors()
    rate = ia.deviation_rates(vectors, ia.plurality(vectors))
    assert max(range(4), key=lambda j: rate[j]) == 1
    assert ia.order_global("T/1", [0, 1, 2, 3], rate)[0] == 1


def test_percell_rule_picks_the_cells_own_deviant_input() -> None:
    vectors = _toy_vectors()
    plural = ia.plurality(vectors)
    deviant = ia.is_deviant(vectors[3], plural)
    assert deviant == [True, False, False, False]
    assert ia.order_percell("T/1", [0, 1, 2, 3], deviant)[0] == 0
    rate = ia.deviation_rates(vectors, plural)
    assert ia.order_global("T/1", [0, 1, 2, 3], rate)[0] != 0  # the global rule misses it


# -------------------------------------------------------------- catch and k95 --
def _fp(mask: tuple[int, ...], order: tuple[int, ...], task: str = "T/1") -> ia.FpCell:
    return ia.FpCell(task=task, model="m", mask=mask,
                     orders={rule: order for rule in ia.RULES})


def test_catch_is_monotone_and_k95_is_one_when_one_input_catches() -> None:
    cells = [_fp((0,), (0, 1, 2)), _fp((1,), (1, 0, 2))]
    rates = [ia.catch_rate(cells, "random", k) for k in range(0, ia.K_MAX + 1)]
    assert rates == sorted(rates)
    assert ia.catch_rate(cells, "random", 0) == 0.0
    assert ia.catch_rate(cells, "random", ia.K_MAX) == 1.0
    assert ia.k95(cells, "random") == 1
    assert ia.k95(cells, "disagree_percell") == 1


def test_k95_waits_for_the_second_input_when_the_first_misses() -> None:
    cells = [_fp((0,), (1, 0)), _fp((1,), (0, 1))]
    assert ia.catch_rate(cells, "random", 1) == 0.0
    assert ia.catch_rate(cells, "random", 2) == 1.0
    assert ia.k95(cells, "random") == 2
    assert ia.k95([_fp((), (0,))], "random") is None  # nothing to catch


# ------------------------------------------------------------ end-to-end score --
def _tiny_pool(tmp_path: Path) -> ia.PoolSpec:
    """Two tasks, three models, four inputs; three false-pass cells with distinct failures."""
    cache = tmp_path / "exec"
    cache.mkdir(parents=True)
    data = {("a", "T/1"): [2, 1, 1, 1], ("b", "T/1"): [1, 2, 1, 1],
            ("c", "T/1"): [1, 1, 3, 1], ("a", "T/2"): [5, 5, 5, 6],
            ("b", "T/2"): [5, 5, 5, 5], ("c", "T/2"): [5, 5, 5, 5]}
    rows = [{"key": f"{m}|{t}", "len": 10, "outs": outs} for (m, t), outs in data.items()]
    (cache / "models.json").write_text(json.dumps(rows), encoding="utf-8")

    def row(model: str, task: str, f: int) -> dict:
        return {"model": model, "task_id": task, "B": 1, "F": f, "n_base": 4}

    evals = {"dev": [], "conf": [row("a", "T/1", 0), row("b", "T/1", 1), row("c", "T/1", 0),
                                 row("a", "T/2", 0), row("b", "T/2", 1), row("c", "T/2", 1)]}
    return ia.PoolSpec(name="tiny", dataset="mbpp", role="test", tasks=("T/1", "T/2"),
                       rows={}, subset="", pkl=tmp_path / "unused.pkl", cache=cache,
                       evals=evals)


def test_score_end_to_end_on_a_tiny_pool(tmp_path: Path) -> None:
    spec = _tiny_pool(tmp_path)
    canon = {"protocol_sha256": ia.PROTOCOL_SHA,
             "tiny": {"T/1": {"key": "canonical|T/1", "outs": [1, 1, 1, 1], "len": 5,
                              "crashed": False},
                      "T/2": {"key": "canonical|T/2", "outs": ["EXC:ZeroDivisionError", 5, 5, 5],
                              "len": 5, "crashed": False}}}
    path = tmp_path / "canonical_outs.json"
    path.write_text(json.dumps(canon), encoding="utf-8")
    res = ia.score(canon_path=path, pools={"tiny": spec})
    pool = res["pools"]["tiny"]
    assert set(res) == {"protocol_sha256", "seed", "k_max", "k_grid", "rules", "note", "pools"}
    assert {"catch", "k95", "E1", "E3", "E5", "inconsistent_fp"} <= set(pool)
    assert pool["tasks_with_canonical"] == 2 and pool["tasks_scored"] == 2
    assert pool["cells_b1"] == 6 and pool["fp_cells"] == 3 and pool["fp_cells_scored"] == 3
    assert pool["inconsistent_fp"]["count"] == 0
    assert pool["E1"]["n"] == 3 and pool["E1"]["hist"] == {"1": 3}
    assert pool["E5"]["not_normal"]["count"] == 1
    assert pool["E5"]["excluded_in_scope"]["count"] == 1
    assert pool["E5"]["usable_hist"] == {"3": 1, "4": 1}
    for rule in ia.RULES:
        assert pool["catch"][rule][str(ia.K_MAX)] == 1.0
    assert pool["k95"]["disagree_percell"] == 1


def test_score_refuses_without_canonical(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        ia.score(canon_path=tmp_path / "missing.json")


def test_canonical_records_crashes_and_never_fabricates(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    rows = {t: json.dumps({"canonical_solution": "def f(): return 1"}) for t in ("T/1", "T/2")}
    pkl = tmp_path / "inputs.pkl"
    pkl.write_bytes(b"unused")
    spec = ia.PoolSpec(name="tiny", dataset="mbpp", role="test", tasks=("T/1", "T/2"),
                       rows=rows, subset="", pkl=pkl,
                       cache=tmp_path / "exec", evals={"dev": [], "conf": []})

    def boom(*args: object, **kwargs: object) -> dict:
        raise subprocess.CalledProcessError(124, "docker")

    monkeypatch.setattr(ia, "drun", boom)
    out = ia.canonical_pool(spec)
    assert all(entry["crashed"] and entry["outs"] == [] for entry in out.values())

    def partial(*args: object, **kwargs: object) -> dict:
        return {"results": [{"key": "canonical|T/1", "len": 7, "outs": [1, 1]}]}

    monkeypatch.setattr(ia, "drun", partial)
    out = ia.canonical_pool(spec)
    assert not out["T/1"]["crashed"] and out["T/1"]["outs"] == [1, 1]
    assert out["T/2"]["crashed"] and out["T/2"]["outs"] == []


def test_canonical_refuses_an_existing_output(tmp_path: Path,
                                              monkeypatch: pytest.MonkeyPatch) -> None:
    out = tmp_path / "canonical_outs.json"
    out.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(ia, "CANON", out)
    with pytest.raises(SystemExit):
        ia.cmd_canonical()
