"""Input-level audit cost: how many of the 30 inputs are enough (protocol 2026-11-30, frozen).

    python -m thesis_pilot.input_audit canonical   # Docker once; writes canonical_outs.json
    python -m thesis_pilot.input_audit score       # reads canonical + exec_cache; writes results
    python -m thesis_pilot.input_audit --check     # counts only; prints no catch rate

No model calls and no network. The canonical phase executes code only inside
``docker run --network none`` through the existing ``ecrt_v2_study.drun`` helper.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from thesis_pilot import evalplus_disagreement as v3
from thesis_pilot import evalplus_published
from thesis_pilot.audit_budget import HE_CACHE, MBPP_CACHE, he_evals, load_outs
from thesis_pilot.ecrt_v2_study import HE, drun, he_rows, he_subset
from thesis_pilot.evalplus_study import ROOT, write_once
from thesis_pilot.false_pass_cases import norm

PROTOCOL = ROOT / "docs" / "analysis" / "repguard_input_audit_protocol_2026-11-30.md"
PROTOCOL_SHA = "70eed4c6772ffc067e43bd2c9f8654e60bb0c99a75d4cd431bcccf79d5d137f3"
OUT = ROOT / "results" / "thesis_input_audit"
CANON = OUT / "canonical_outs.json"
RESULTS = OUT / "results.json"
RULES = ("random", "disagree_global", "disagree_percell")
KS = (1, 2, 3, 6, 10, 15, 30)
K_MAX = 30
BOOT_K = 6
N_BOOT = 2000
BOOT_SEED = 20261130
TIMEOUT = "TIMEOUT"
EXC_PREFIX = "EXC:"
CANON_TIMEOUT = 4 * 3600
K95_TARGET = 0.95


def check_protocol() -> None:
    """Refuse to run if the frozen protocol changed after lock (it must not be edited)."""
    if hashlib.sha256(PROTOCOL.read_bytes()).hexdigest() != PROTOCOL_SHA:
        raise SystemExit("input-audit protocol changed after lock")


# ------------------------------------------------------------------ pool specs --
@dataclass(frozen=True)
class PoolSpec:
    """Everything one pool needs: canonical inputs (rows/subset/pkl) and exec cells (cache)."""

    name: str
    dataset: str
    role: str
    tasks: tuple[str, ...]
    rows: dict[str, str]
    subset: str
    pkl: Path
    cache: Path
    evals: dict[str, list[dict]]


def load_pools() -> dict[str, PoolSpec]:
    """The two frozen pools: MBPP+ (development) and HumanEval+ (confirmation)."""
    mb_rows = evalplus_published.mbpp_rows()
    mb_tasks = tuple(sorted(mb_rows))
    he_all = he_rows()
    he_tasks = tuple(sorted(he_all))
    return {
        "mbpp_plus": PoolSpec(name="mbpp_plus", dataset="mbpp", role="development",
                              tasks=mb_tasks, rows=mb_rows,
                              subset=evalplus_published.subset(mb_tasks),
                              pkl=v3.RUN / "mutated_inputs.pkl", cache=MBPP_CACHE,
                              evals=v3.load_evals()),
        "humaneval_plus": PoolSpec(name="humaneval_plus", dataset="humaneval",
                                   role="confirmation", tasks=he_tasks, rows=he_all,
                                   subset=he_subset(he_tasks),
                                   pkl=HE / "mutated_inputs.pkl", cache=HE_CACHE,
                                   evals=he_evals()),
    }


# ------------------------------------------------------------------- canonical --
def canonical_pool(spec: PoolSpec) -> dict[str, dict]:
    """Run every task's canonical solution on its mutated inputs once; never fabricate outputs.

    A failed container call (or a task missing from its result) marks the affected tasks
    ``crashed`` with empty ``outs``; the caller continues with the other pool.
    """
    samples = []
    for t in spec.tasks:
        row = json.loads(spec.rows[t])
        # HumanEval's canonical_solution is only the body: prefix it with the prompt.
        if spec.dataset == "mbpp":
            raw = row["canonical_solution"]
        else:
            raw = row["prompt"] + row["canonical_solution"]
        samples.append({"key": f"canonical|{t}", "task_id": t, "raw": raw})
    got: dict[str, dict] = {}
    error: str | None = None
    try:
        res = drun({"subset.jsonl": spec.subset, "inputs.pkl": spec.pkl.read_bytes(),
                    "samples.json": json.dumps(samples)},
                   ["/in/disagree_runner.py", "exec"], CANON_TIMEOUT, "inputaudit",
                   env=("-e", f"EP_DATASET={spec.dataset}"))
        got = {r["key"]: r for r in res["results"]}
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        error = f"{type(exc).__name__}: {exc}"
        print(f"{spec.name}: exec failed ({error}); recording tasks as crashed", flush=True)
    out: dict[str, dict] = {}
    for task in spec.tasks:
        key = f"canonical|{task}"
        row = got.get(key)
        entry = {"key": key, "outs": [], "len": 0, "crashed": True}
        if row is not None:
            entry = {"key": key, "outs": row["outs"], "len": row["len"], "crashed": False}
        if error is not None:
            entry["error"] = error
        out[task] = entry
    return out


def run_canonical() -> dict:
    """One container call per pool; returns the frozen ``canonical_outs.json`` payload."""
    check_protocol()
    pools: dict[str, dict] = {}
    for name, spec in load_pools().items():
        pools[name] = canonical_pool(spec)
        ok = sum(1 for v in pools[name].values() if not v["crashed"])
        print(f"{name}: {ok}/{len(spec.tasks)} tasks with canonical outputs", flush=True)
    return {"protocol_sha256": PROTOCOL_SHA, **pools}


# --------------------------------------------------------------- normal / fails --
def is_normal(x: object) -> bool:
    """An input is usable when the canonical output there is an ordinary result (protocol s3)."""
    if x is None or x == TIMEOUT:
        return False
    return not (isinstance(x, str) and x.startswith(EXC_PREFIX))


def kind_of(x: object) -> str:
    """``null`` / ``TIMEOUT`` / ``EXC:<Name>`` / ``ok``, tested before ``norm`` is applied."""
    if x is None:
        return "null"
    if isinstance(x, str) and x.startswith(EXC_PREFIX):
        return x
    if x == TIMEOUT:
        return TIMEOUT
    return "ok"


def fails(canonical_out: object, cell_out: object) -> bool:
    """Cell wrong at one input (protocol s3); canonical-unusable inputs never count as failures."""
    if not is_normal(canonical_out):
        return False
    if not is_normal(cell_out):
        return True
    return norm(cell_out) != norm(canonical_out)


# ------------------------------------------------------- plurality and selection --
def plurality(vectors: list[list[object]]) -> list[str]:
    """Per-input plurality of normalised outputs over one task's B=1 cells (min tie-break)."""
    if not vectors:
        return []
    n = min(len(v) for v in vectors)
    out: list[str] = []
    for j in range(n):
        counts = Counter(norm(v[j]) for v in vectors)
        top = max(counts.values())
        out.append(min(k for k, c in counts.items() if c == top))
    return out


def deviation_rates(vectors: list[list[object]], plural: list[str]) -> list[float]:
    """rate[j] = share of cells whose normalised output differs from the plurality at j."""
    if not vectors or not plural:
        return []
    n = len(plural)
    return [sum(norm(v[j]) != plural[j] for v in vectors) / len(vectors) for j in range(n)]


def is_deviant(own: list[object], plural: list[str]) -> list[bool]:
    """For one cell: does it differ from the plurality at each input?"""
    return [norm(own[j]) != plural[j] for j in range(len(plural))]


def input_hash(task: str, j: int) -> str:
    """Deterministic free ordering key: sha256("input|<task>|<j>")."""
    return hashlib.sha256(f"input|{task}|{j}".encode()).hexdigest()


def order_random(task: str, usable: list[int]) -> list[int]:
    """Rule ``random``: usable inputs in hash order (same for every cell of the task)."""
    return sorted(usable, key=lambda j: input_hash(task, j))


def order_global(task: str, usable: list[int], rate: list[float]) -> list[int]:
    """Rule ``disagree_global``: highest deviate-rate inputs first (hash tie-break)."""
    return sorted(usable, key=lambda j: (-rate[j], input_hash(task, j)))


def order_percell(task: str, usable: list[int], deviant: list[bool]) -> list[int]:
    """Rule ``disagree_percell``: the cell's own deviant inputs first (hash tie-break)."""
    return sorted(usable, key=lambda j: (-int(deviant[j]), input_hash(task, j)))


@dataclass(frozen=True)
class FpCell:
    """One false-pass cell: its usable failing inputs and the three free input orders."""

    task: str
    model: str
    mask: tuple[int, ...]
    orders: dict[str, tuple[int, ...]]


def hits(cell: FpCell, rule: str, k: int) -> bool:
    """Was the cell wrong at one of the first ``k`` inputs this rule selects?"""
    return bool(set(cell.orders[rule][:k]).intersection(cell.mask))


def catch_rate(cells: list[FpCell], rule: str, k: int) -> float:
    """E2: share of false-pass cells whose failing inputs intersect the selected k."""
    if not cells:
        return 0.0
    return sum(hits(c, rule, k) for c in cells) / len(cells)


def k95(cells: list[FpCell], rule: str, k_max: int = K_MAX) -> int | None:
    """E4: smallest k in 1..k_max reaching >=95% of catch(k_max); None if catch is 0."""
    full = catch_rate(cells, rule, k_max)
    if full <= 0.0:
        return None
    target = K95_TARGET * full
    for k in range(1, k_max + 1):
        if catch_rate(cells, rule, k) >= target:
            return k
    return None


def bootstrap_diff(cells: list[FpCell], k: int = BOOT_K, n_boot: int = N_BOOT,
                   seed: int = BOOT_SEED) -> dict:
    """E3: resample FP-bearing tasks with replacement; catch(percell) - catch(random) at k."""
    out = {"k": k, "diff": catch_rate(cells, "disagree_percell", k)
           - catch_rate(cells, "random", k),
           "ci95": [None, None], "success": False, "n_boot": n_boot, "seed": seed,
           "n_tasks": 0, "n_fp": len(cells), "resample": "tasks_with_fp"}
    if not cells:
        return out
    tasks = sorted({c.task for c in cells})
    tix = {t: i for i, t in enumerate(tasks)}
    idx = np.array([tix[c.task] for c in cells])
    hit_p = np.array([1.0 if hits(c, "disagree_percell", k) else 0.0 for c in cells])
    hit_r = np.array([1.0 if hits(c, "random", k) else 0.0 for c in cells])
    n = len(tasks)
    rng = np.random.default_rng(seed)
    diffs = np.empty(n_boot)
    for b in range(n_boot):
        w = np.bincount(rng.integers(0, n, n), minlength=n).astype(float)[idx]
        diffs[b] = float((w * (hit_p - hit_r)).sum() / w.sum())
    lo, hi = (float(x) for x in np.percentile(diffs, [2.5, 97.5]))
    out.update({"ci95": [lo, hi], "success": bool(lo > 0.0), "n_tasks": n})
    return out


# ------------------------------------------------------------------- scoring --
def data_check(canon: dict[str, dict]) -> dict:
    """E5 / --check: usable-input histogram and every canonical input that is not normal."""
    not_normal: list[list[object]] = []
    failures: list[list[object]] = []
    hist: Counter[int] = Counter()
    total_inputs = 0
    for task in sorted(canon):
        entry = canon[task]
        if entry.get("crashed"):
            continue
        outs = entry["outs"]
        total_inputs += len(outs)
        normal = sum(1 for v in outs if is_normal(v))
        hist[normal] += 1
        for j, value in enumerate(outs):
            kind = kind_of(value)
            if kind == "ok":
                continue
            not_normal.append([task, j, kind])
            if kind != "null":
                failures.append([task, j, kind])
    return {"canonical_tasks": sum(1 for v in canon.values() if not v.get("crashed")),
            "canonical_inputs": total_inputs,
            "not_normal": {"count": len(not_normal), "pairs": not_normal},
            "failures": {"count": len(failures), "pairs": failures},
            "usable_hist": {str(k): hist[k] for k in sorted(hist)}}


def distribution(values: list[int]) -> dict:
    """E1: min / 25% / median / 75% / max and the small histogram of FP fail counts."""
    if not values:
        return {"n": 0, "min": None, "q25": None, "median": None, "q75": None, "max": None,
                "hist": {}}
    arr = np.array(values, dtype=float)
    hist = Counter(values)
    return {"n": len(values), "min": int(arr.min()), "q25": float(np.percentile(arr, 25)),
            "median": float(np.percentile(arr, 50)),
            "q75": float(np.percentile(arr, 75)), "max": int(arr.max()),
            "hist": {str(k): hist[k] for k in sorted(hist)}}


def evaluate_pool(spec: PoolSpec, canon: dict[str, dict]) -> dict:
    """All endpoints for one pool; only inputs whose canonical output is normal are scored."""
    outs, lens = load_outs(spec.cache)
    models = sorted({r["model"] for r in spec.evals.get("conf", [])})
    cells = v3.build_pool(models, spec.evals, outs, lens)["conf"]
    by_task: dict[str, list[dict]] = {}
    for cell in cells:
        by_task.setdefault(cell["task"], []).append(cell)
    fps: list[FpCell] = []
    inconsistent: list[list[str]] = []
    usable_hist: Counter[int] = Counter()
    scored: list[str] = []
    scope_excluded = 0
    scope_tasks_excluded = 0
    for task in sorted(by_task):
        entry = canon.get(task)
        if entry is None or entry.get("crashed"):
            continue
        task_cells = by_task[task]
        vectors = [outs[(c["model"], task)] for c in task_cells]
        plural = plurality(vectors)
        n = min(len(plural), len(entry["outs"]))
        if n == 0:  # no mutated inputs for this task (3 MBPP+ tasks): nothing to score
            usable_hist[0] += 1
            continue
        plural = plural[:n]
        rate = deviation_rates([v[:n] for v in vectors], plural)
        usable = [j for j in range(n) if is_normal(entry["outs"][j])]
        usable_hist[len(usable)] += 1
        scope_excluded += n - len(usable)
        scope_tasks_excluded += int(len(usable) < n)
        if not usable:
            continue
        scored.append(task)
        for cell in task_cells:
            if not cell["fp"]:
                continue
            own = outs[(cell["model"], task)]
            mask = tuple(j for j in usable if fails(entry["outs"][j], own[j]))
            if not mask:  # protocol s3: every FP must fail at >=1 usable input
                inconsistent.append([task, cell["model"]])
                continue
            deviant = is_deviant(own[:n], plural)
            fps.append(FpCell(task=task, model=cell["model"], mask=mask,
                              orders={"random": tuple(order_random(task, usable)),
                                      "disagree_global": tuple(order_global(task, usable,
                                                                            rate)),
                                      "disagree_percell": tuple(order_percell(task, usable,
                                                                              deviant))}))
    kk = {rule: k95(fps, rule) for rule in RULES}
    e5 = data_check(canon)
    e5["excluded_in_scope"] = {"count": scope_excluded,
                               "tasks_with_excluded_inputs": scope_tasks_excluded}
    e5["usable_hist_in_scope"] = {str(k): usable_hist[k] for k in sorted(usable_hist)}
    return {
        "role": spec.role,
        "dataset": spec.dataset,
        "tasks": len(spec.tasks),
        "tasks_with_canonical": sum(1 for v in canon.values() if not v.get("crashed")),
        "crashed_tasks": sorted(t for t, v in canon.items() if v.get("crashed")),
        "tasks_missing_canonical": sorted(set(by_task) - set(canon)),
        "tasks_scored": len(scored),
        "cells_b1": len(cells),
        "fp_cells": sum(1 for c in cells if c["fp"]),
        "fp_cells_scored": len(fps),
        "inconsistent_fp": {"count": len(inconsistent), "cells": inconsistent},
        "E1": distribution([len(c.mask) for c in fps]),
        "catch": {rule: {str(k): catch_rate(fps, rule, k) for k in KS} for rule in RULES},
        "k95": kk,
        "saving_30_over_k95": {rule: (K_MAX / kk[rule] if kk[rule] else None)
                               for rule in RULES},
        "E3": bootstrap_diff(fps),
        "E5": e5,
    }


def score(canon_path: Path = CANON, pools: dict[str, PoolSpec] | None = None) -> dict:
    """Score both pools from the frozen canonical outputs and the existing exec caches."""
    if not canon_path.exists():
        raise SystemExit(f"missing {canon_path}: run "
                         "`python -m thesis_pilot.input_audit canonical` first")
    canon = json.loads(canon_path.read_text(encoding="utf-8"))
    recorded = canon.get("protocol_sha256")
    if recorded is not None and recorded != PROTOCOL_SHA:
        raise SystemExit(f"{canon_path} was produced under a different protocol")
    specs = load_pools() if pools is None else pools
    return {"protocol_sha256": PROTOCOL_SHA, "seed": BOOT_SEED, "k_max": K_MAX,
            "k_grid": list(KS), "rules": list(RULES),
            "note": "catch = E2, k95 = E4, saving_30_over_k95 = E6; E1/E3/E5 named as in "
                    "the protocol; E3 resamples tasks that carry at least one FP cell",
            "pools": {name: evaluate_pool(spec, canon.get(name, {}))
                      for name, spec in specs.items()}}


# ----------------------------------------------------------------------- cli --
def cmd_canonical() -> None:
    """Run the canonical phase exactly once; refuse when the artifact already exists."""
    check_protocol()
    if CANON.exists():
        raise SystemExit(f"refusing to overwrite frozen artifact {CANON}")
    write_once(CANON, run_canonical())


def cmd_score() -> None:
    """Score once and write ``results.json`` (write_once)."""
    check_protocol()
    res = score()
    write_once(RESULTS, res)
    print(json.dumps({name: {"tasks_scored": p["tasks_scored"],
                             "fp_cells": p["fp_cells_scored"],
                             "k95": p["k95"], "ci95_E3": p["E3"]["ci95"]}
                      for name, p in res["pools"].items()}, indent=1))


def cmd_check() -> None:
    """Shapes and canonical data check only: no catch rate, no k95."""
    check_protocol()
    canon = None
    if CANON.exists():
        canon = json.loads(CANON.read_text(encoding="utf-8"))
    info = {}
    for name, spec in load_pools().items():
        outs, lens = load_outs(spec.cache)
        models = sorted({r["model"] for r in spec.evals.get("conf", [])})
        cells = v3.build_pool(models, spec.evals, outs, lens)["conf"]
        row = {"tasks": len(spec.tasks), "cells_b1": len(cells),
               "fp_cells": sum(1 for c in cells if c["fp"])}
        if canon is None:
            row |= {"canonical_outs": f"missing ({CANON})", "tasks_with_canonical": 0,
                    "usable_inputs_hist": {}, "canonical_not_normal": None}
        else:
            chk = data_check(canon.get(name, {}))
            row |= {"tasks_with_canonical": chk["canonical_tasks"],
                    "usable_inputs_hist": chk["usable_hist"],
                    "canonical_not_normal": chk["not_normal"]["count"]}
        info[name] = row
    print(json.dumps(info, indent=1))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Input-level audit cost (protocol 2026-11-30).")
    parser.add_argument("phase", nargs="?", choices=("canonical", "score"))
    parser.add_argument("--check", action="store_true", help="print counts only, write nothing")
    args = parser.parse_args(argv)
    if args.check:
        cmd_check()
        return 0
    if args.phase == "canonical":
        cmd_canonical()
        return 0
    if args.phase == "score":
        cmd_score()
        return 0
    parser.error("choose `canonical`, `score` or `--check`")
    return 2


if __name__ == "__main__":
    import sys

    sys.exit(main())
