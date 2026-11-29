"""Collusion boundary of the disagreement signal (protocol 2026-11-29, frozen).

    python -m thesis_pilot.collusion_boundary            # one run, writes results.json
    python -m thesis_pilot.collusion_boundary --check    # shapes only, prints no AP

Reads only existing artifacts (eval*.jsonl + exec_cache): no model calls, no Docker, no network.
Pool construction, ``d`` (``disagreement``) and AP (``rank``/``avg_precision``/``tie_key``) are
v3's; this module only adds the coalition corruption and the ``k`` sweep.
"""

from __future__ import annotations

import hashlib
import json
import sys

import numpy as np

from thesis_pilot import evalplus_disagreement as v3
from thesis_pilot.audit_budget import HE_CACHE, MBPP_CACHE, he_evals, load_outs
from thesis_pilot.evalplus_study import ROOT, write_once

PROTOCOL = ROOT / "docs" / "analysis" / "repguard_collusion_boundary_protocol_2026-11-29.md"
PROTOCOL_SHA = "47623ec07486c3d05029f07e2539fe2d9e23e94935a3a3951636be44757cc16e"
SEED = 20261129
N_DRAWS = 200
MODES = ("random_fp", "min_d_fp")
OUT = ROOT / "results" / "thesis_collusion_boundary"
POOLS = (("mbpp_plus", "development"), ("humaneval_plus", "confirmation"))


def check_protocol() -> None:
    if hashlib.sha256(PROTOCOL.read_bytes()).hexdigest() != PROTOCOL_SHA:
        raise SystemExit("collusion-boundary protocol changed after lock")


# ------------------------------------------------------------------ corruption --
def poison(cells_of_task: list[dict], outs: dict[tuple[str, str], list[str]], mode: str,
           rng: np.random.Generator) -> list[str] | None:
    """Output vector the coalition copies on one task, or None if the task has no false pass.

    ``random_fp`` draws a false-pass cell uniformly; ``min_d_fp`` takes the smallest ``d``
    false-pass cell (i.e. the wrong output that looks most like the plurality).
    """
    fps = [c for c in cells_of_task if c["fp"]]
    if not fps:
        return None
    if mode == "random_fp":
        chosen = fps[int(rng.integers(len(fps)))]
    elif mode == "min_d_fp":
        chosen = min(fps, key=lambda c: (c["d"], v3.tie_key(c["model"], c["task"])))
    else:
        raise ValueError(f"unknown mode {mode!r}")
    return outs[(chosen["model"], chosen["task"])]


def _groups(cells: list[dict]) -> dict[str, list[int]]:
    groups: dict[str, list[int]] = {}
    for i, c in enumerate(cells):
        groups.setdefault(c["task"], []).append(i)
    return groups


def _corrupt(cells: list[dict], groups: dict[str, list[int]],
             outs: dict[tuple[str, str], list[str]], coalition: set[str], mode: str,
             rng: np.random.Generator) -> tuple[list[dict], dict]:
    work = {k: list(v) for k, v in outs.items()}  # never mutate the caller's outputs
    out_cells = [dict(c) for c in cells]
    n_poisoned = 0
    n_plurality = 0
    for task, idx in groups.items():
        group = [cells[i] for i in idx]
        source = poison(group, work, mode, rng)
        members = [c for c in group if c["model"] in coalition]
        poisoned = False
        if source is not None and members:
            poisoned = True
            n_poisoned += 1
            for c in members:  # fp is inherited from the copied FP output, never set by hand
                work[(c["model"], task)] = list(source)
        d = v3.disagreement({c["model"]: work[(c["model"], task)] for c in group})
        for i in idx:
            out_cells[i]["d"] = d[cells[i]["model"]]
        if poisoned and d[members[0]["model"]] == 0.0:  # coalition now defines the plurality
            n_plurality += 1
    n_coalition_cells = sum(1 for c in cells if c["model"] in coalition)
    diagnostics = {"n_tasks": len(groups), "n_tasks_poisoned": n_poisoned,
                   "n_coalition_cells": n_coalition_cells,
                   "plurality_share": n_coalition_cells / len(cells) if cells else 0.0,
                   "n_tasks_coalition_is_plurality": n_plurality}
    return out_cells, diagnostics


def corrupt(cells: list[dict], outs: dict[tuple[str, str], list[str]], coalition: list[str],
            mode: str, rng: np.random.Generator) -> tuple[list[dict], dict]:
    """Copy a task's poison vector into every coalition cell of that task, then recompute ``d``."""
    return _corrupt(cells, _groups(cells), outs, set(coalition), mode, rng)


# ----------------------------------------------------------------------- curves --
def ap_of(cells: list[dict]) -> tuple[float, float]:
    """Average precision of ``d`` on these cells and the random-ranking baseline (mean fp)."""
    keys = [v3.tie_key(c["model"], c["task"]) for c in cells]
    fp = np.array([c["fp"] for c in cells])
    ap = v3.avg_precision(v3.rank([c["d"] for c in cells], keys), fp)
    prior = float(fp.mean()) if len(fp) else 0.0
    return ap, prior


def _mean(values: list[float | None]) -> float | None:
    kept = [v for v in values if v is not None]
    return float(np.mean(kept)) if kept else None


def prior_of(cells: list[dict]) -> float:
    """Random-ranking baseline: the false-pass rate of the pool."""
    return float(np.mean([c["fp"] for c in cells])) if cells else 0.0


def curve(cells: list[dict], outs: dict[tuple[str, str], list[str]], models: list[str],
          mode: str) -> list[dict]:
    """AP(k) over N_DRAWS coalitions per coalition size, plus the diagnostics of section 3."""
    n = len(models)
    groups = _groups(cells)
    rows: list[dict] = []
    for k in range(n + 1):
        rng = np.random.default_rng(SEED + k)
        aps, honest, shares, plurality = [], [], [], []
        for _ in range(1 if k == 0 else N_DRAWS):
            pick = rng.choice(n, k, replace=False)
            coalition = {models[int(i)] for i in pick}
            new_cells, diag = _corrupt(cells, groups, outs, coalition, mode, rng)
            honest_cells = [c for c in new_cells if c["model"] not in coalition]
            aps.append(ap_of(new_cells)[0])
            honest.append(ap_of(honest_cells)[0] if honest_cells else None)
            shares.append(diag["plurality_share"])
            plurality.append(float(diag["n_tasks_coalition_is_plurality"]))
        rows.append({"k": k, "frac_coalition": k / n if n else 0.0,
                     "ap_mean": float(np.mean(aps)),
                     "ap_p05": float(np.percentile(aps, 5)),
                     "ap_p95": float(np.percentile(aps, 95)),
                     "ap_honest_mean": _mean(honest),
                     "plurality_share_mean": float(np.mean(shares)),
                     "n_tasks_coalition_plurality_mean": float(np.mean(plurality))})
    return rows


def k_star(rows: list[dict], prior: float) -> int | None:
    """Smallest coalition size whose mean AP is at or below the random-ranking prior."""
    hits = [r["k"] for r in rows if r["ap_mean"] <= prior]
    return min(hits) if hits else None


# ------------------------------------------------------------------------ pools --
def load_pool(name: str, role: str) -> dict:
    """Evaluation cells (``conf``), raw outputs and agents for one pool."""
    evals = v3.load_evals() if name == "mbpp_plus" else he_evals()
    outs, lens = load_outs(MBPP_CACHE if name == "mbpp_plus" else HE_CACHE)
    models = sorted({r["model"] for r in evals["conf"]})
    return {"role": role, "models": models, "outs": outs,
            "cells": v3.build_pool(models, evals, outs, lens)["conf"]}


def shapes(cells: list[dict], models: list[str]) -> dict:
    """Pool size, agents and how many tasks carry no false pass at all."""
    tasks = {c["task"] for c in cells}
    return {"n_cells": len(cells), "n_tasks": len(tasks), "n_models": len(models),
            "n_fp": sum(c["fp"] for c in cells),
            "n_tasks_without_fp": len(tasks - {c["task"] for c in cells if c["fp"]})}


def run_all() -> dict:
    out: dict = {
        "protocol_sha256": PROTOCOL_SHA, "seed": SEED, "n_draws": N_DRAWS,
        "modes": list(MODES), "pools": {},
        "note": "recombination of exec_cache outputs only; v3 build_pool/disagreement/"
                "rank/avg_precision unchanged; coalition fp inherited from the source cell"}
    for name, role in POOLS:
        pool = load_pool(name, role)
        cells, models, outs = pool["cells"], pool["models"], pool["outs"]
        prior = prior_of(cells)
        res: dict = {"role": role, **shapes(cells, models), "prior": prior, "modes": {}}
        for mode in MODES:
            rows = curve(cells, outs, models, mode)
            star = k_star(rows, prior)
            res["modes"][mode] = {
                "curve": rows, "k_star": star,
                "k_star_over_n": (star / len(models)) if star is not None and models else None}
        out["pools"][name] = res
    return out


# ------------------------------------------------------------------------- gates --
def cmd_check() -> None:
    """Shapes only: cells, tasks, agents, tasks without a false pass. Prints no AP."""
    check_protocol()
    info: dict = {}
    for name, role in POOLS:
        pool = load_pool(name, role)
        info[name] = {"role": role, **shapes(pool["cells"], pool["models"])}
    print(json.dumps(info, indent=1))


def main() -> dict:
    check_protocol()
    res = run_all()
    OUT.mkdir(parents=True, exist_ok=True)
    write_once(OUT / "results.json", res)
    print(json.dumps({name: {mode: {"k_star": p["modes"][mode]["k_star"],
                                    "k_star_over_n": p["modes"][mode]["k_star_over_n"]}
                              for mode in MODES} for name, p in res["pools"].items()},
                     indent=1))
    return res


if __name__ == "__main__":
    cmd_check() if sys.argv[1:] == ["--check"] else main()
