"""Tests for the receipt-ceiling study (protocol 2026-11-30)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest
from thesis_pilot import receipt_ceiling as rc


def _program(
    outputs: list[Any], plus: str = "pass", mismatches: list[bool] | None = None
) -> dict[str, Any]:
    return {"outputs": outputs, "mismatches": mismatches or [], "plus": plus}


def _toy() -> dict[str, dict[str, Any]]:
    return {
        "a": _program([1, 2, 3, 4], "fail", [True, True, False, False]),
        "b": _program([1, 5, 3, "TIMEOUT"], "fail", [False, True, True, False]),
        "c": _program([1, 2, 9, 4]),
        "d": _program([1, 5, 4, 4]),
    }


def _write_dataset(
    root: Path, name: str, tasks: dict[str, tuple[tuple[int, ...], dict[str, dict[str, Any]]]]
) -> tuple[int, str, str]:
    protocol = "protocol-test"
    arm = "typed"
    directory = root / name
    directory.mkdir(parents=True)
    entries = {}
    for task, (slots, programs) in tasks.items():
        payload = {
            "version": {"task": task, "protocol": protocol},
            "receipt": {
                "arms": {arm: {"input_indices": list(slots)}},
                "programs": programs,
            },
        }
        raw = json.dumps(payload).encode()
        filename = f"{hashlib.sha256(task.encode()).hexdigest()[:20]}.json"
        (directory / filename).write_bytes(raw)
        entries[task] = {"file": filename, "sha256": hashlib.sha256(raw).hexdigest()}
    manifest = json.dumps(
        {"dataset": name, "protocol": protocol, "trial": False, "tasks": entries}
    ).encode()
    (directory / "manifest.json").write_bytes(manifest)
    return len(tasks), arm, hashlib.sha256(manifest).hexdigest()


def _synthetic_root(tmp_path: Path) -> tuple[Path, tuple[int, str, str]]:
    root = tmp_path / "receipts"
    tasks = {
        "Task/A": (
            (0, 1),
            {
                "p1": _program([1, 2], "fail", [True, True]),
                "p2": _program([1, 3]),
            },
        ),
        "Task/B": (
            (0, 1),
            {
                "q1": _program([4, 5], "fail", [False, True]),
                "q2": _program([4, 6]),
                "q3": _program([7, 6]),
            },
        ),
    }
    return root, _write_dataset(root, "toy", tasks)


def test_normal() -> None:
    assert not rc.normal(None)
    assert not rc.normal("TIMEOUT")
    assert not rc.normal("EXC: RuntimeError('boom')")
    assert rc.normal("0")
    assert rc.normal(0)
    assert rc.normal([1, 2])


def test_visible_one_and_consensus() -> None:
    out = {"a": (1, 2), "b": (1, 3), "c": (1, 3)}
    assert not rc.visible_one(out, "a", 0)
    assert rc.visible_one(out, "a", 1)
    assert not rc.visible_consensus(out, "a", 0)
    assert rc.visible_consensus(out, "a", 1)
    # b is the lone deviant against an agreeing pair only at slot 1.
    assert rc.visible_one(out, "b", 1)
    assert not rc.visible_consensus(out, "b", 1)


def test_visibility_ignores_abnormal_outputs() -> None:
    out = {"d": ("EXC: boom", None), "e": (1, 2), "f": (2, 1)}
    assert not rc.visible_one(out, "d", 0)
    assert rc.visible_one(out, "e", 0)
    assert not rc.visible_consensus(out, "e", 0)
    assert rc.visible_one(out, "e", 1)
    assert not rc.visible_consensus(out, "e", 1)


def test_task_stats_hand_computed() -> None:
    stats = rc.task_stats(_toy(), (0, 1, 2, 3))
    assert stats == {
        "faults": 4,
        "vis1": 3,
        "vis2": 2,
        "targets_with_faults": 2,
        "targets_vis1": 2,
        "faults_on_pass_observers_only": 3,
    }
    restricted = rc.task_stats(_toy(), (0, 1, 2, 3), observers={"c"})
    assert restricted["vis1"] == 2
    assert restricted["targets_vis1"] == 1


def test_splits_deterministic_and_disjoint() -> None:
    programs = {f"p{i}": _program([i]) for i in range(9)}
    first = rc.splits(programs, "Task/X")
    second = rc.splits(programs, "Task/X")
    assert first == second
    assert len(first) == rc.SPLITS
    for split in first:
        observers = split["observers"]
        targets = split["targets"]
        assert isinstance(observers, frozenset)
        assert not set(observers) & set(targets)
        assert set(observers) | set(targets) == set(programs)
        assert len(observers) == (len(programs) + 1) // 2
        assert targets
    # A pool too small to give two observers yields no split.
    assert rc.splits({"x": _program([1]), "y": _program([2])}, "Task/Small") == []


def test_dataset_stats_synthetic(tmp_path: Path) -> None:
    root, spec = _synthetic_root(tmp_path)
    stats = rc.dataset_stats("toy", root, spec=spec)
    assert stats["tasks"] == 2
    assert stats["programs"] == 5
    assert stats["tasks_with_faults"] == 2
    assert stats["fault_slots"] == 3
    assert stats["targets_with_faults"] == 2
    assert stats["faults_per_target"] == {"min": 1, "median": 1.5, "max": 2}
    assert set(stats["per_task"]) == {"Task/A", "Task/B"}
    for key in (
        "visible_one_pct",
        "visible_consensus_pct",
        "targets_visible_one_pct",
        "pass_observer_visible_pct",
    ):
        value = stats[key]
        assert value is not None
        assert 0.0 <= value <= 100.0
    assert abs(stats["visible_one_pct"] - 200 / 3) < 1e-9
    assert abs(stats["visible_consensus_pct"] - 100 / 3) < 1e-9
    assert stats["targets_visible_one_pct"] == 100.0
    assert abs(stats["pass_observer_visible_pct"] - 200 / 3) < 1e-9
    weighted = stats["program_weighted"]
    assert weighted["targets"] == 2
    assert 0.0 <= weighted["visible_one_pct"] <= 100.0
    split = stats["split_average"]
    assert 0 < split["splits"] <= rc.SPLITS
    assert split["targets_with_faults"] == split["splits"]
    assert split["visible_one_pct"] == 100.0
    assert split["targets_visible_one_pct"] == 100.0


def test_verifier_rejects_tampered_receipt(tmp_path: Path) -> None:
    root, spec = _synthetic_root(tmp_path)
    assert [task for task, _, _ in rc.load_dataset("toy", root, spec=spec)] == [
        "Task/A",
        "Task/B",
    ]
    manifest = json.loads((root / "toy" / "manifest.json").read_text())
    receipt = root / "toy" / manifest["tasks"]["Task/A"]["file"]
    receipt.write_bytes(receipt.read_bytes() + b" ")
    with pytest.raises(ValueError, match="Changed receipt for Task/A"):
        list(rc.load_dataset("toy", root, spec=spec))
