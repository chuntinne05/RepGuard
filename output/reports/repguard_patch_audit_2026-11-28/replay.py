"""Replay one reference query per candidate on frozen RepGuard receipts."""

import argparse
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from random import Random
from statistics import mean


DATASETS = {
    "mbpp": (327, "typed", "8c4fab85c078c8aee63dc2949893873c11994a22e7a72305c06446b8d06b5ded"),
    "contests": (42, "scaffold", "71c5379ddc47943bd8291ac58c001bada9ed43d596bf2c0132a9b511c635ab5d"),
    "humaneval": (150, "typed", "d223a44e7cd1ec8cc29f7960ae0eeb755c5e6482a299ac42080c13fff0324f7b"),
}
SEED = 20261127
SLOTS = 6
SPLITS = 16
ALL_SLOTS = (1 << SLOTS) - 1
POLICIES = ("uniform", "observer_pair", "target_one", "target_either", "target_consensus",
            "target_ordered_consensus", "target_tie_cascade", "strict_consensus",
            "consensus_or_uniform")
COMPARISONS = (
    ("observer_pair", "uniform"),
    ("target_one", "observer_pair"),
    ("target_either", "target_one"),
    ("target_consensus", "target_one"),
    ("target_consensus", "target_either"),
    ("target_tie_cascade", "target_one"),
    ("target_tie_cascade", "target_ordered_consensus"),
    ("target_tie_cascade", "target_consensus"),
    ("target_consensus", "strict_consensus"),
    ("target_consensus", "consensus_or_uniform"),
)


def load_receipts(root, dataset):
    size, arm, digest = DATASETS[dataset]
    directory = root / dataset
    raw_manifest = (directory / "manifest.json").read_bytes()
    if sha256(raw_manifest).hexdigest() != digest:
        raise ValueError(f"Unexpected manifest for {dataset}")
    manifest = json.loads(raw_manifest)
    if manifest["dataset"] != dataset or manifest["trial"] or len(manifest["tasks"]) != size:
        raise ValueError(f"Incomplete archive for {dataset}")
    for task, entry in sorted(manifest["tasks"].items()):
        raw_receipt = (directory / entry["file"]).read_bytes()
        if sha256(raw_receipt).hexdigest() != entry["sha256"]:
            raise ValueError(f"Changed receipt for {task}")
        decoded = json.loads(raw_receipt)
        if decoded["version"]["task"] != task or decoded["version"]["protocol"] != manifest["protocol"]:
            raise ValueError(f"Unexpected receipt metadata for {task}")
        receipt = decoded["receipt"]
        slots = tuple(receipt["arms"][arm]["input_indices"])
        if len(slots) > SLOTS or len(set(slots)) != len(slots):
            raise ValueError(f"Unexpected probe slots for {task}")
        yield task, slots, receipt["programs"]


def slot_mask(values):
    return sum(1 << j for j, value in enumerate(values) if value)


def normal(value):
    return value is not None and value != "TIMEOUT" and not value.startswith("EXC:")


def hits(selected, faults):
    return (selected & faults).bit_count() / selected.bit_count()


def selected_slots(ab, xa, xb, consensus):
    # Each mask is a set of tied candidates. An empty mask triggers a declared fallback.
    either = xa | xb
    return (ALL_SLOTS, ab or ALL_SLOTS, (xa or ALL_SLOTS, xb or ALL_SLOTS),
            either or ALL_SLOTS, (consensus & either) or either or ALL_SLOTS)


def corroborated(primary, agreement, *, require_tie):
    if require_tie and primary.bit_count() < 2:
        return primary or ALL_SLOTS
    return (primary & agreement) or primary or ALL_SLOTS


def evaluate_task(task, slots, programs):
    outputs = {key: tuple(row["outputs"][j] for j in slots) for key, row in programs.items()}
    known_faults = {key: slot_mask(row["mismatches"][j] is True for j in slots)
                    for key, row in programs.items() if row["plus"] == "fail"}
    different = {}
    equal = {}
    for a, b in combinations(sorted(outputs), 2):
        comparable = [normal(x) and normal(y) for x, y in zip(outputs[a], outputs[b], strict=True)]
        same = slot_mask(x == y and valid for x, y, valid in zip(outputs[a], outputs[b], comparable, strict=True))
        observed = slot_mask(comparable)
        different[a, b] = different[b, a] = observed ^ same
        equal[a, b] = equal[b, a] = same

    by_split = []
    escalation_rates = []
    strict_query_rates = []
    for seed in range(SPLITS):
        order = sorted(programs, key=lambda key: sha256(f"{SEED}|fixed-target|{task}|{seed}|{key}".encode()).digest())
        cut = (len(order) + 1) // 2
        targets = order[cut:]
        if cut < 2 or not targets:
            continue
        totals = [0.0] * len(POLICIES)
        rows = 0
        escalations = opportunities = strict_queries = 0
        for a, b in combinations(order[:cut], 2):
            for target in targets:
                xa, xb = different[target, a], different[target, b]
                agreement = equal[a, b]
                strict = agreement & (xa | xb)
                strict_queries += bool(strict)
                escalations += (xa.bit_count() >= 2) + (xb.bit_count() >= 2)
                opportunities += 2
                if target not in known_faults:
                    continue
                faults = known_faults[target]
                uniform, observer, single, joint, agree = selected_slots(different[a, b], xa, xb, agreement)
                ordered = (hits(corroborated(xa, agreement, require_tie=False), faults)
                           + hits(corroborated(xb, agreement, require_tie=False), faults)) / 2
                cascade = (hits(corroborated(xa, agreement, require_tie=True), faults)
                           + hits(corroborated(xb, agreement, require_tie=True), faults)) / 2
                result = (hits(uniform, faults), hits(observer, faults),
                          (hits(single[0], faults) + hits(single[1], faults)) / 2,
                          hits(joint, faults), hits(agree, faults), ordered, cascade,
                          hits(strict, faults) if strict else 0.0, hits(strict or ALL_SLOTS, faults))
                for j, value in enumerate(result):
                    totals[j] += value
                rows += 1
        escalation_rates.append(escalations / opportunities)
        strict_query_rates.append(strict_queries / (opportunities // 2))
        if rows:
            by_split.append([value / rows for value in totals])
    if by_split:
        result = dict(zip(POLICIES, map(mean, zip(*by_split, strict=True)), strict=True))
    else:
        result = None
    return (result, mean(escalation_rates) if escalation_rates else None,
            mean(strict_query_rates) if strict_query_rates else None)


def paired_estimate(values):
    random = Random(SEED)
    count = len(values)
    draws = sorted(sum(random.choices(values, k=count)) / count for _ in range(10_000))
    return {"difference_pp": 100 * mean(values),
            "ci95_pp": [100 * draws[249], 100 * draws[9749]]}


def evaluate_dataset(root, dataset):
    per_task = {}
    escalation = {}
    strict_queries = {}
    for task, slots, programs in load_receipts(root, dataset):
        result, escalation_rate, strict_query_rate = evaluate_task(task, slots, programs)
        if result is not None:
            per_task[task] = result
        if escalation_rate is not None:
            escalation[task] = escalation_rate
            strict_queries[task] = strict_query_rate
    rows = tuple(per_task.values())
    return {
        "tasks_archived": DATASETS[dataset][0],
        "tasks_with_known_target_faults": len(rows),
        "tasks_with_at_least_one_observer_pair_and_target": len(escalation),
        "second_observer_requested_percent": 100 * mean(escalation.values()),
        "strict_consensus_reference_requested_percent": 100 * mean(strict_queries.values()),
        "mean_detection_percent": {name: 100 * mean(row[name] for row in rows) for name in POLICIES},
        "paired_differences": {
            f"{a}_minus_{b}": paired_estimate([row[a] - row[b] for row in rows]) for a, b in COMPARISONS
        },
        "per_task_probability": per_task,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipts", type=Path, help="Directory containing the three original manifests and receipts")
    args = parser.parse_args()
    result = {name: evaluate_dataset(args.receipts, name) for name in DATASETS}
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
