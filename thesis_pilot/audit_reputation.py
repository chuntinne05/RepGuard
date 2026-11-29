"""Does an audit policy chosen for detection damage the reputation estimate?

    python -m thesis_pilot.audit_reputation            # one run, writes results.json
    python -m thesis_pilot.audit_reputation --check    # shapes, ledger and p_correct only

Protocol 2026-11-29 (frozen): docs/analysis/repguard_audit_reputation_quality_protocol_2026-11-29.md
Reads only existing artifacts (eval*.jsonl + exec_cache). No model calls, no Docker, no network.
Pool construction, ``d`` and tie-breaking are v3's; only the audit policy and the Beta
estimator are new here.
"""

from __future__ import annotations

import functools
import hashlib
import json
import sys
from collections import Counter

import numpy as np

from thesis_pilot import evalplus_disagreement as v3
from thesis_pilot.audit_budget import HE_CACHE, MBPP_CACHE, he_evals, load_outs
from thesis_pilot.evalplus_study import ROOT, write_once

PROTOCOL = ROOT / "docs" / "analysis" / "repguard_audit_reputation_quality_protocol_2026-11-29.md"
PROTOCOL_SHA = "f3d9cfcb641b5a27f6e4f41db6beafef56418f4f6af7cf67ae64a72f312d7a62"
EPS = (0, 20, 50, 80, 100)  # percent of the audit budget given to d
BUDGETS = (0.10, 0.20)  # 0.10 primary, 0.20 sensitivity (P1b)
SEED = 20261129
N_BOOT = 2000
OUT = ROOT / "results" / "thesis_audit_reputation"


def check_protocol() -> None:
    if hashlib.sha256(PROTOCOL.read_bytes()).hexdigest() != PROTOCOL_SHA:
        raise SystemExit("reputation protocol changed after lock")


# ------------------------------------------------------------------- selection --
@functools.cache  # deterministic per cell; caching only buys bootstrap speed
def u_cell(model: str, task: str) -> float:
    """Pseudo-random cell value in [0,1). Deterministic in (model, task) so bootstraps resample."""
    return int(hashlib.sha256(f"q4|{model}|{task}".encode()).hexdigest()[:16], 16) / 2**64


_tie = functools.cache(v3.tie_key)


def select_audits(cells: list[dict], eps: int,
                  budget: float = BUDGETS[0]) -> set[tuple[str, str]]:
    """Take eps% of the budget by highest d, the rest by highest u among the leftovers."""
    k = int(round(budget * len(cells)))
    k_d = int(round(eps / 100 * k))
    by_d = sorted(cells, key=lambda c: (-c["d"], _tie(c["model"], c["task"])))
    chosen = by_d[:k_d]
    rest = sorted(by_d[k_d:], key=lambda c: (-u_cell(c["model"], c["task"]),
                                             _tie(c["model"], c["task"])))
    chosen += rest[:k - k_d]
    return {(c["model"], c["task"]) for c in chosen}


# ------------------------------------------------------------------ estimators --
def reliability(cal_rows: list[dict]) -> dict:
    """sens/spec/prior from gold calibration rows (B and F known), then P(F=1|B=1)."""
    tp = sum(1 for r in cal_rows if r["B"] == 1 and r["F"] == 1)
    fn = sum(1 for r in cal_rows if r["B"] == 0 and r["F"] == 1)
    tn = sum(1 for r in cal_rows if r["B"] == 0 and r["F"] == 0)
    fp = sum(1 for r in cal_rows if r["B"] == 1 and r["F"] == 0)
    sens = tp / (tp + fn) if tp + fn else 0.9
    spec = tn / (tn + fp) if tn + fp else 0.9
    prior = (tp + fn) / (tp + fn + tn + fp) if tp + fn + tn + fp else 0.5
    den = sens * prior + (1 - spec) * (1 - prior)
    p_correct = sens * prior / den if den else 0.5
    return {"sens": sens, "spec": spec, "prior": prior, "p_correct": p_correct,
            "p_fp_unaudited": 1 - p_correct}


def _accum(cells: list[dict], audited: set[tuple[str, str]], p_fp: float | None,
           models: list[str]) -> dict[str, list[float]]:
    """Beta(1,1) alpha/beta per agent; p_fp=None means only audited cells contribute."""
    acc = {a: [1.0, 1.0] for a in models}
    for c in cells:
        a = c["model"]
        if a not in acc:
            acc[a] = [1.0, 1.0]
        if (a, c["task"]) in audited:
            gold = c["fp"]
            acc[a][0] += gold
            acc[a][1] += 1 - gold
        elif p_fp is not None:
            acc[a][0] += p_fp
            acc[a][1] += 1 - p_fp
    return acc


def estimate(cells: list[dict], audited: set[tuple[str, str]], p_fp: float | None,
             models: list[str]) -> dict[str, float]:
    """Beta(1,1) on P(F=0|B=1, agent).

    p_fp=None is GoldOnly: unaudited cells contribute nothing. Otherwise gold where audited
    and the assumed p_fp elsewhere (ECRT-soft).
    """
    return {a: al / (al + be) for a, (al, be) in _accum(cells, audited, p_fp, models).items()}


def truth(cells: list[dict], models: list[str]) -> dict[str, float]:
    """EVALUATION-ONLY: gold fp of every cell. Used to score, never fed to a selector."""
    every = {(c["model"], c["task"]) for c in cells}
    return estimate(cells, every, 0.0, models)


def budget_key(budget: float) -> str:
    """Budgets as the JSON keys used in results/bootstrap/ledger ("10", "20")."""
    return f"{int(round(100 * budget))}"


# ---------------------------------------------------------------------- metrics --
def _pearson(x: list[float] | np.ndarray, y: list[float] | np.ndarray) -> float:
    a = np.asarray(x, dtype=float) - np.mean(x)
    b = np.asarray(y, dtype=float) - np.mean(y)
    den = float(np.sqrt((a * a).sum() * (b * b).sum()))
    return float((a * b).sum() / den) if den > 0 else 0.0


def _ranks(values: list[float]) -> np.ndarray:
    """1-based ranks, ties get the average rank."""
    arr = np.asarray(values, dtype=float)
    order = np.argsort(arr, kind="mergesort")
    ranks = np.empty(len(arr), dtype=float)
    i = 0
    while i < len(arr):
        j = i
        while j + 1 < len(arr) and arr[order[j + 1]] == arr[order[i]]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    return ranks


def spearman(a: dict[str, float], b: dict[str, float]) -> float:
    """Spearman rho over the same sorted agent list (Pearson on average ranks, no scipy)."""
    agents = sorted(a)
    return _pearson(_ranks([a[k] for k in agents]), _ranks([b[k] for k in agents]))


def mae(a: dict[str, float], b: dict[str, float]) -> float:
    agents = sorted(a)
    return float(np.mean([abs(a[k] - b[k]) for k in agents]))


# ------------------------------------------------------------------- evaluation --
def evaluate(cells: list[dict], models: list[str], eps: int, rel: dict,
             budget: float = BUDGETS[0]) -> dict:
    """One audit arm on one pool: GoldOnly (primary) and ECRT-soft (mechanism) rho/MAE."""
    k = int(round(budget * len(cells)))
    audited = select_audits(cells, eps, budget)
    p_fp = rel["p_fp_unaudited"]
    e_gold = estimate(cells, audited, None, models)
    e_soft = estimate(cells, audited, p_fp, models)
    e_true = truth(cells, models)
    out: dict = {"eps": eps, "n_cells": len(cells), "k": k, "p_correct": rel["p_correct"],
                 "GoldOnly": {"rho": spearman(e_gold, e_true), "mae": mae(e_gold, e_true)},
                 "ECRT-soft": {"rho": spearman(e_soft, e_true), "mae": mae(e_soft, e_true)}}
    fp_aud = np.array([c["fp"] for c in cells if (c["model"], c["task"]) in audited], dtype=float)
    fp_all = np.array([c["fp"] for c in cells], dtype=float)
    n_by_agent = Counter(c["model"] for c in cells)
    audits = Counter(c["model"] for c in cells if (c["model"], c["task"]) in audited)
    dsum: dict[str, float] = {}
    for c in cells:
        dsum[c["model"]] = dsum.get(c["model"], 0.0) + c["d"]
    mean_d = {a: dsum.get(a, 0.0) / n_by_agent[a] if n_by_agent[a] else 0.0 for a in models}
    fp_aud_by_agent: dict[str, list[int]] = {a: [] for a in models}
    fp_every_by_agent: dict[str, list[int]] = {a: [] for a in models}
    for c in cells:
        a = c["model"]
        fp_every_by_agent.setdefault(a, []).append(c["fp"])
        if (a, c["task"]) in audited:
            fp_aud_by_agent.setdefault(a, []).append(c["fp"])
    per_agent_bias = {a: (float(np.mean(fp_aud_by_agent[a])) - float(np.mean(fp_every_by_agent[a]))
                          if fp_aud_by_agent.get(a) else None)
                      for a in models}
    acc_soft = _accum(cells, audited, p_fp, models)
    alpha_tot = sum(al for al, _ in acc_soft.values())
    beta_tot = sum(be for _, be in acc_soft.values())
    n_unaudited = sum(1 for c in cells if (c["model"], c["task"]) not in audited)
    # Share of ECRT-soft posterior mass (Beta(1,1) prior included) from unaudited cells.
    dilution = {"alpha_share_unaudited": p_fp * n_unaudited / alpha_tot if alpha_tot else 0.0,
                "beta_share_unaudited": (1 - p_fp) * n_unaudited / beta_tot if beta_tot else 0.0}
    out["diagnostics"] = {
        "sample_fp_rate": float(fp_aud.mean()) if len(fp_aud) else 0.0,
        "base_fp_rate": float(fp_all.mean()) if len(fp_all) else 0.0,
        "audits_per_agent": {a: audits[a] for a in models},
        "mean_d_per_agent": mean_d,
        "corr_d_vs_audit_count": _pearson([mean_d[a] for a in models],
                                          [float(audits[a]) for a in models]),
        "per_agent_bias": per_agent_bias,
        "dilution": dilution,
        "picked_agent": min(models, key=lambda a: e_gold[a]) if models else None,
        "true_best": min(models, key=lambda a: e_true[a]) if models else None,
    }
    return out


def boot_delta(cells: list[dict], models: list[str], eps: int, rel: dict,
               baseline_eps: int = 0, budget: float = BUDGETS[0],
               n_boot: int = N_BOOT) -> dict:
    """Task-clustered bootstrap for GoldOnly: resample tasks, re-select audits, refit."""
    tasks = sorted({c["task"] for c in cells})
    pos: dict[str, list[int]] = {t: [] for t in tasks}
    for i, c in enumerate(cells):
        pos[c["task"]].append(i)
    rng = np.random.default_rng(SEED)
    arm_rho: list[float] = []
    arm_mae: list[float] = []
    base_rho: list[float] = []
    base_mae: list[float] = []
    for _ in range(n_boot):
        draw = rng.integers(0, len(tasks), size=len(tasks))
        idx = np.concatenate([np.asarray(pos[tasks[j]], dtype=int) for j in draw])
        sub = [cells[i] for i in idx]
        for e, rhos, maes in ((eps, arm_rho, arm_mae), (baseline_eps, base_rho, base_mae)):
            aud = select_audits(sub, e, budget)
            est = estimate(sub, aud, None, models)  # GoldOnly: rel is not used here
            ref = truth(sub, models)
            rhos.append(spearman(est, ref))
            maes.append(mae(est, ref))

    def ci(v: list[float] | np.ndarray) -> list[float]:
        return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]

    point = evaluate(cells, models, eps, rel, budget)["GoldOnly"]
    base = evaluate(cells, models, baseline_eps, rel, budget)["GoldOnly"]
    return {"rho": {"diff": point["rho"] - base["rho"],
                    "ci95": ci(np.asarray(arm_rho) - np.asarray(base_rho))},
            "mae": {"diff": point["mae"] - base["mae"],
                    "ci95": ci(np.asarray(arm_mae) - np.asarray(base_mae))},
            "rho_ci": ci(arm_rho), "mae_ci": ci(arm_mae)}


# ------------------------------------------------------------------------ pools --
POOLS = (("mbpp_plus", "development"), ("humaneval_plus", "confirmation"))


def load_pool(name: str, role: str) -> dict:
    """Evaluation cells, agents and calibration reliability for one pool."""
    evals = v3.load_evals() if name == "mbpp_plus" else he_evals()
    outs, lens = load_outs(MBPP_CACHE if name == "mbpp_plus" else HE_CACHE)
    models = sorted({r["model"] for r in evals["conf"]})
    cells = v3.build_pool(models, evals, outs, lens)["conf"]
    return {"role": role, "evals": evals, "cells": cells, "models": models,
            "rel": reliability(evals["dev"])}


def run_all() -> dict:
    out: dict = {"protocol_sha256": PROTOCOL_SHA, "eps": list(EPS), "budgets": list(BUDGETS),
                 "seed": SEED, "n_boot": N_BOOT, "pools": {},
                 "note": "no sklearn/scipy; detection numbers come from #2 (audit_budget)"}
    for name, role in POOLS:
        pool = load_pool(name, role)
        cells, models, rel = pool["cells"], pool["models"], pool["rel"]
        tasks = sorted({c["task"] for c in cells})
        res: dict = {"role": role, "n_cells": len(cells), "n_tasks": len(tasks),
                     "n_models": len(models), "models": models,
                     "p_correct": rel["p_correct"], "results": {}, "bootstrap": {},
                     "prefixes": {}}
        for budget in BUDGETS:
            res["results"][budget_key(budget)] = {
                str(eps): evaluate(cells, models, eps, rel, budget) for eps in EPS}
        res["bootstrap"][budget_key(BUDGETS[0])] = {
            str(eps): boot_delta(cells, models, eps, rel) for eps in EPS if eps > 0}
        # P1b only needs eps=100 at the sensitivity budget.
        res["bootstrap"][budget_key(BUDGETS[1])] = {
            "100": boot_delta(cells, models, 100, rel, budget=BUDGETS[1])}
        for n in (20, 50, 100):
            if n > len(tasks):
                continue
            keep = set(tasks[:n])
            pref = [c for c in cells if c["task"] in keep]
            res["prefixes"][str(n)] = {"n_tasks": n, "n_cells": len(pref),
                                       "results": {str(e): evaluate(pref, models, e, rel)
                                                   for e in EPS}}
        res["ledger"] = {"calibration_cells": len(pool["evals"]["dev"]),
                         "eval_cells": len(cells),
                         "budget_k_10": int(round(BUDGETS[0] * len(cells))),
                         "budget_k_20": int(round(BUDGETS[1] * len(cells))),
                         "note": "calibration gold identical for every arm"}
        out["pools"][name] = res
    OUT.mkdir(parents=True, exist_ok=True)
    write_once(OUT / "results.json", out)
    return out


# ------------------------------------------------------------------------- gates --
def cmd_check() -> None:
    """Shapes, label ledger, k per budget and GoldOnly audit-sample FP rates. Prints no rho/MAE."""
    check_protocol()
    info: dict = {}
    for name, role in POOLS:
        pool = load_pool(name, role)
        cells, rel = pool["cells"], pool["rel"]
        aud = {eps: select_audits(cells, eps) for eps in (0, 100)}
        info[name] = {"n_cells": len(cells),
                      "n_tasks": len({c["task"] for c in cells}),
                      "n_models": len(pool["models"]),
                      "k": {budget_key(b): int(round(b * len(cells))) for b in BUDGETS},
                      "calibration_cells": len(pool["evals"]["dev"]),
                      "eval_cells": len(cells), "p_correct": rel["p_correct"],
                      "audits_eps0": len(aud[0]), "audits_eps100": len(aud[100]),
                      "gold_only_sample_fp_rate": {
                          f"eps{eps}": float(np.mean(
                              [c["fp"] for c in cells
                               if (c["model"], c["task"]) in aud[eps]]))
                          for eps in (0, 100)}}
    he = info["humaneval_plus"]["p_correct"]
    if not 0.90 < he < 0.98:
        raise SystemExit(f"HumanEval+ p_correct off calibration: {he}")
    print(json.dumps(info, indent=1))


def _summary_rows(pool: dict) -> list[dict]:
    rows: list[dict] = []
    for budget in BUDGETS:
        for eps in EPS:
            r = pool["results"][budget_key(budget)][str(eps)]
            rows.append({"budget": budget, "eps": eps,
                         "GoldOnly": {"rho": r["GoldOnly"]["rho"],
                                      "mae": r["GoldOnly"]["mae"]},
                         "ECRT-soft": {"rho": r["ECRT-soft"]["rho"]}})
    return rows


def main() -> dict:
    check_protocol()
    res = run_all()
    print(json.dumps({name: {"role": p["role"], "rows": _summary_rows(p)}
                      for name, p in res["pools"].items()}, separators=(",", ":")))
    return res


if __name__ == "__main__":
    cmd_check() if sys.argv[1:] == ["--check"] else main()
