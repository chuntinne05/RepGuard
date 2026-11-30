"""Structural ceiling of disagreement-based selection on the frozen receipt corpus.

    python -m thesis_pilot.receipt_ceiling          # verify, compute, freeze results.json
    python -m thesis_pilot.receipt_ceiling --check  # archive counts only (no rates)

Reads the 2026-11-28 receipts archive exactly as ``replay.py`` does: no program is
executed, no Docker, no network. Protocol: ``docs/analysis/
repguard_receipt_ceiling_protocol_2026-11-30.md`` (hash checked before use).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import tempfile
import zipfile
from collections.abc import Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from thesis_pilot.evalplus_study import ROOT, write_once

OUT = ROOT / "results" / "thesis_receipt_ceiling"
PROTOCOL = ROOT / "docs" / "analysis" / "repguard_receipt_ceiling_protocol_2026-11-30.md"
PROTOCOL_SHA = "95e22f285b61643ee06c174eb2c1295771d815251ba033a3ab09602ba0188d02"
ARCHIVE = (
    ROOT / "output" / "reports" / "repguard_patch_audit_2026-11-28"
    / "RepGuard-tai-lap-2026-11-28.zip"
)
DATASETS = {
    "mbpp": (
        327,
        "typed",
        "8c4fab85c078c8aee63dc2949893873c11994a22e7a72305c06446b8d06b5ded",
    ),
    "contests": (
        42,
        "scaffold",
        "71c5379ddc47943bd8291ac58c001bada9ed43d596bf2c0132a9b511c635ab5d",
    ),
    "humaneval": (
        150,
        "typed",
        "d223a44e7cd1ec8cc29f7960ae0eeb755c5e6482a299ac42080c13fff0324f7b",
    ),
}
SEED = 20261127
SPLITS = 16
SLOTS = 6
NOTE = (
    "Slot-weighted structural ceiling over the frozen 2026-11-28 receipts; "
    "no program execution, Docker, or network. E1=visible by >=1 observer, "
    "E2=visible by an agreeing observer pair, E3=share of faulty targets with any "
    "visible fault, E4=16 replay-style half splits, E5=pass-only observers."
)

Programs = Mapping[str, Mapping[str, Any]]
Spec = tuple[int, str, str]


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check_protocol() -> None:
    if sha256_hex(PROTOCOL.read_bytes()) != PROTOCOL_SHA:
        raise SystemExit("receipt-ceiling protocol changed after lock")


def normal(value: object) -> bool:
    return value is not None and value != "TIMEOUT" and not str(value).startswith("EXC:")


# ---------------------------------------------------------------- visibility --
def _visible_one(
    out: Mapping[str, Sequence[Any]], target: str, k: int, observers: Iterable[str]
) -> bool:
    value = out[target][k]
    if not normal(value):
        return False
    return any(normal(out[o][k]) and out[o][k] != value for o in observers if o != target)


def _visible_consensus(
    out: Mapping[str, Sequence[Any]], target: str, k: int, observers: Iterable[str]
) -> bool:
    value = out[target][k]
    if not normal(value):
        return False
    values = []
    for o in observers:
        other = out[o][k]
        if o != target and normal(other) and other != value:
            values.append(other)
    return any(a == b for i, a in enumerate(values) for b in values[:i])


def visible_one(out: Mapping[str, Sequence[Any]], target: str, k: int) -> bool:
    return _visible_one(out, target, k, out)


def visible_consensus(out: Mapping[str, Sequence[Any]], target: str, k: int) -> bool:
    return _visible_consensus(out, target, k, out)


# ----------------------------------------------------------------- per task --
def _pool(programs: Programs, slots: Sequence[int]) -> dict[str, tuple[Any, ...]]:
    return {key: tuple(row["outputs"][j] for j in slots) for key, row in programs.items()}


def _fault_slots(programs: Programs, slots: Sequence[int]) -> dict[str, set[int]]:
    return {
        key: {
            k
            for k, j in enumerate(slots)
            if row["plus"] == "fail" and row["mismatches"][j] is True
        }
        for key, row in programs.items()
    }


def _task_detail(
    programs: Programs,
    slots: Sequence[int],
    observers: Iterable[str] | None = None,
    targets: Iterable[str] | None = None,
) -> tuple[dict[str, int], dict[str, dict[str, int]]]:
    out = _pool(programs, slots)
    faults = _fault_slots(programs, slots)
    obs = tuple(out) if observers is None else tuple(k for k in observers if k in out)
    pass_obs = tuple(k for k in obs if programs[k]["plus"] == "pass")
    target_keys = sorted(faults) if targets is None else [k for k in targets if k in faults]
    stats = {
        "faults": 0,
        "vis1": 0,
        "vis2": 0,
        "targets_with_faults": 0,
        "targets_vis1": 0,
        "faults_on_pass_observers_only": 0,
    }
    detail: dict[str, dict[str, int]] = {}
    for target in target_keys:
        slots_faulty = sorted(faults[target])
        if not slots_faulty:
            continue
        vis1 = sum(_visible_one(out, target, k, obs) for k in slots_faulty)
        vis2 = sum(_visible_consensus(out, target, k, obs) for k in slots_faulty)
        detail[target] = {"faults": len(slots_faulty), "vis1": vis1, "vis2": vis2}
        stats["faults"] += len(slots_faulty)
        stats["vis1"] += vis1
        stats["vis2"] += vis2
        stats["targets_with_faults"] += 1
        stats["targets_vis1"] += int(vis1 > 0)
        stats["faults_on_pass_observers_only"] += sum(
            _visible_one(out, target, k, pass_obs) for k in slots_faulty
        )
    return stats, detail


def task_stats(
    programs: Programs, slots: Sequence[int], observers: Iterable[str] | None = None
) -> dict[str, int]:
    return _task_detail(programs, slots, observers)[0]


def splits(
    programs: Programs, task: str, seed: int = SEED, n: int = SPLITS
) -> list[dict[str, Any]]:
    """Replay-style hash halves: observers = first half, targets = second half."""
    keys = sorted(programs)
    result = []
    for split in range(n):
        order = sorted(
            keys,
            key=lambda key: hashlib.sha256(
                f"{seed}|fixed-target|{task}|{split}|{key}".encode()
            ).digest(),
        )
        cut = (len(order) + 1) // 2
        targets = tuple(order[cut:])
        if cut < 2 or not targets:
            continue
        result.append(
            {"split": split, "observers": frozenset(order[:cut]), "targets": targets}
        )
    return result


# ----------------------------------------------------------------- verifier --
def load_dataset(
    name: str, root: Path, spec: Spec | None = None
) -> Iterator[tuple[str, tuple[int, ...], Programs]]:
    size, arm, digest = spec or DATASETS[name]
    directory = root / name
    raw_manifest = (directory / "manifest.json").read_bytes()
    if sha256_hex(raw_manifest) != digest:
        raise ValueError(f"Unexpected manifest for {name}")
    manifest = json.loads(raw_manifest)
    if manifest["dataset"] != name or manifest["trial"] or len(manifest["tasks"]) != size:
        raise ValueError(f"Incomplete archive for {name}")
    for task, entry in sorted(manifest["tasks"].items()):
        raw_receipt = (directory / entry["file"]).read_bytes()
        if sha256_hex(raw_receipt) != entry["sha256"]:
            raise ValueError(f"Changed receipt for {task}")
        decoded = json.loads(raw_receipt)
        if (
            decoded["version"]["task"] != task
            or decoded["version"]["protocol"] != manifest["protocol"]
        ):
            raise ValueError(f"Unexpected receipt metadata for {task}")
        receipt = decoded["receipt"]
        slots = tuple(receipt["arms"][arm]["input_indices"])
        if len(slots) > SLOTS or len(set(slots)) != len(slots):
            raise ValueError(f"Unexpected probe slots for {task}")
        yield task, slots, receipt["programs"]


# -------------------------------------------------------------- per dataset --
def _pct(num: int, den: int) -> float | None:
    return 100.0 * num / den if den else None


def _mean(values: Sequence[float | None]) -> float | None:
    kept = [value for value in values if value is not None]
    return sum(kept) / len(kept) if kept else None


def dataset_stats(name: str, root: Path, spec: Spec | None = None) -> dict[str, Any]:
    tasks = programs_total = 0
    fault_slots = vis1 = vis2 = 0
    targets_with_faults = targets_vis1 = pass_visible = 0
    per_task: dict[str, dict[str, int]] = {}
    per_target: list[dict[str, int]] = []
    split_faults = [0] * SPLITS
    split_vis1 = [0] * SPLITS
    split_vis2 = [0] * SPLITS
    split_targets = [0] * SPLITS
    split_targets_vis1 = [0] * SPLITS
    for task, slots, programs in load_dataset(name, root, spec):
        tasks += 1
        programs_total += len(programs)
        stats, detail = _task_detail(programs, slots)
        per_task[task] = stats
        per_target.extend(detail.values())
        fault_slots += stats["faults"]
        vis1 += stats["vis1"]
        vis2 += stats["vis2"]
        targets_with_faults += stats["targets_with_faults"]
        targets_vis1 += stats["targets_vis1"]
        pass_visible += stats["faults_on_pass_observers_only"]
        for split in splits(programs, task):
            idx = split["split"]
            part, _ = _task_detail(
                programs, slots, split["observers"], split["targets"]
            )
            split_faults[idx] += part["faults"]
            split_vis1[idx] += part["vis1"]
            split_vis2[idx] += part["vis2"]
            split_targets[idx] += part["targets_with_faults"]
            split_targets_vis1[idx] += part["targets_vis1"]
    counts = [row["faults"] for row in per_target]
    return {
        "tasks": tasks,
        "programs": programs_total,
        "tasks_with_faults": sum(1 for stats in per_task.values() if stats["faults"]),
        "fault_slots": fault_slots,
        "visible_one_pct": _pct(vis1, fault_slots),
        "visible_consensus_pct": _pct(vis2, fault_slots),
        "targets_with_faults": targets_with_faults,
        "targets_visible_one_pct": _pct(targets_vis1, targets_with_faults),
        "pass_observer_visible_pct": _pct(pass_visible, fault_slots),
        "program_weighted": {
            "targets": len(per_target),
            "visible_one_pct": _mean([_pct(row["vis1"], row["faults"]) for row in per_target]),
            "visible_consensus_pct": _mean(
                [_pct(row["vis2"], row["faults"]) for row in per_target]
            ),
        },
        "split_average": {
            "splits": sum(1 for value in split_faults if value),
            "fault_slots": sum(split_faults),
            "targets_with_faults": sum(split_targets),
            "visible_one_pct": _mean(
                [_pct(num, den) for num, den in zip(split_vis1, split_faults, strict=True)]
            ),
            "visible_consensus_pct": _mean(
                [_pct(num, den) for num, den in zip(split_vis2, split_faults, strict=True)]
            ),
            "targets_visible_one_pct": _mean(
                [_pct(num, den) for num, den in zip(split_targets_vis1, split_targets, strict=True)]
            ),
        },
        "faults_per_target": {
            "min": min(counts) if counts else None,
            "median": statistics.median(counts) if counts else None,
            "max": max(counts) if counts else None,
        },
        "per_task": per_task,
    }


# -------------------------------------------------------------------- entry --
@contextmanager
def extracted_archive() -> Iterator[Path]:
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(ARCHIVE) as archive:
            archive.extractall(tmp)
        yield Path(tmp) / "receipts"


def run_all() -> dict[str, Any]:
    check_protocol()
    with extracted_archive() as root:
        out = {
            "protocol_sha256": PROTOCOL_SHA,
            "datasets": {name: dataset_stats(name, root) for name in DATASETS},
            "note": NOTE,
        }
    write_once(OUT / "results.json", out)
    return out


def cmd_check() -> None:
    with extracted_archive() as root:
        print(f"{'dataset':<12}{'tasks':>7}{'programs':>10}{'fault_slots':>13}"
              f"{'targets_with_faults':>22}")
        for name in DATASETS:
            stats = dataset_stats(name, root)
            print(f"{name:<12}{stats['tasks']:>7}{stats['programs']:>10}"
                  f"{stats['fault_slots']:>13}{stats['targets_with_faults']:>22}")


def _show(value: float | None) -> str:
    return "    n/a" if value is None else f"{value:7.2f}"


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Receipt-ceiling study")
    parser.add_argument("--check", action="store_true", help="counts only; print no rates")
    args = parser.parse_args(argv)
    if args.check:
        cmd_check()
        return
    result = run_all()
    print(f"{'dataset':<12}{'E1':>7}{'E2':>7}{'E3':>7}{'E5':>7}")
    for name, stats in result["datasets"].items():
        print(f"{name:<12}{_show(stats['visible_one_pct'])}"
              f"{_show(stats['visible_consensus_pct'])}"
              f"{_show(stats['targets_visible_one_pct'])}"
              f"{_show(stats['pass_observer_visible_pct'])}")


if __name__ == "__main__":
    main()
