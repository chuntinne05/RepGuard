"""Which audit budget minimises cost, and what do the folk rules lose?

    python -m thesis_pilot.audit_cost            # one run, writes results.json
    python -m thesis_pilot.audit_cost --check    # pool shapes and grid only

Protocol 2026-11-29 (frozen): docs/analysis/repguard_audit_cost_protocol_2026-11-29.md
C(A; lam) = lam * (fp_total - caught(A)) + |A|, with A chosen by the frozen
``audit_reputation.select_audits`` policy. Reads only existing artifacts: no model calls,
no Docker, no network. Everything here is descriptive; there is no success gate.
"""

from __future__ import annotations

import hashlib
import json
import sys

from thesis_pilot import evalplus_disagreement as v3
from thesis_pilot.audit_reputation import evaluate, load_pool, select_audits, u_cell
from thesis_pilot.evalplus_study import ROOT, write_once

PROTOCOL = ROOT / "docs" / "analysis" / "repguard_audit_cost_protocol_2026-11-29.md"
PROTOCOL_SHA = "b466f77c465c2d148a258631566c59398d7dcef2b746a8666a72cc6b3b059618"
K_GRID = (0.0, 0.01, 0.02, 0.05, 0.10, 0.20, 0.30, 0.50, 1.00)  # audit budget, share of cells
EPS = (0, 20, 50, 80, 100)  # percent of the budget given to the d-branch
LAMBDAS = (0, 1, 2, 5, 10, 20, 50, 100, 1000)  # audits worth one missed false pass
Q4_LAM = 20  # reference lam for the pool-level fp_rate_gap_at_opt (protocol Q4 regime)
HEURISTICS = {"R1": (0.10, 0), "R2": (0.10, 100), "R3": (0.10, 20), "R4": (1.00, 100)}
POOLS = (("mbpp_plus", "development"), ("humaneval_plus", "confirmation"))
OUT = ROOT / "results" / "thesis_audit_cost"


def check_protocol() -> None:
    if hashlib.sha256(PROTOCOL.read_bytes()).hexdigest() != PROTOCOL_SHA:
        raise SystemExit("audit-cost protocol changed after lock")


# -------------------------------------------------------------------- selection --
def split_selection(cells: list[dict], eps: int,
                    budget: float) -> tuple[set[tuple[str, str]], set[tuple[str, str]]]:
    """Mirror of ``select_audits``: the d-branch take and the u-branch take, separately."""
    k = int(round(budget * len(cells)))
    k_d = int(round(eps / 100 * k))
    by_d = sorted(cells, key=lambda c: (-c["d"], v3.tie_key(c["model"], c["task"])))
    set_d = {(c["model"], c["task"]) for c in by_d[:k_d]}
    rest = sorted(by_d[k_d:], key=lambda c: (-u_cell(c["model"], c["task"]),
                                             v3.tie_key(c["model"], c["task"])))
    set_u = {(c["model"], c["task"]) for c in rest[:k - k_d]}
    return set_d, set_u


def caught(cells: list[dict], audited: set[tuple[str, str]]) -> int:
    """False passes inside the audited set (protocol caught(A))."""
    return sum(c["fp"] for c in cells if (c["model"], c["task"]) in audited)


# ------------------------------------------------------------------------- cost --
def cost(lam: float, n_audits: int, fp_total: int, caught_fp: int) -> float:
    """lam * (missed false passes) + audits paid, both in audit units."""
    return lam * (fp_total - caught_fp) + n_audits


def table(pool: dict) -> list[dict]:
    """One row per (budget, eps): selection, catch, branch FP rates and GoldOnly MAE."""
    cells, models, rel = pool["cells"], pool["models"], pool["rel"]
    fp_total = sum(c["fp"] for c in cells)
    prior = rel["prior"]
    n_cells = len(cells)
    rows: list[dict] = []
    for budget in K_GRID:
        for eps in EPS:
            audited = select_audits(cells, eps, budget)
            set_d, set_u = split_selection(cells, eps, budget)
            n_d = caught(cells, set_d)
            n_u = caught(cells, set_u)
            rows.append({"budget": budget, "eps": eps, "k": len(audited),
                         "caught": caught(cells, audited),
                         "fp_rate_d": n_d / len(set_d) if set_d else 0.0,
                         "fp_rate_u": n_u / len(set_u) if set_u else 0.0,
                         "mae_gold": evaluate(cells, models, eps, rel, budget)["GoldOnly"]["mae"],
                         "fp_total": fp_total, "prior": prior, "n_cells": n_cells})
    return rows


def decide(rows: list[dict], fp_total: int, lam: float) -> dict:
    """Cheapest row for one lam; ties go to smaller k, then smaller eps."""
    def key(r: dict) -> tuple[float, int, int]:
        return (cost(lam, r["k"], fp_total, r["caught"]), r["k"], r["eps"])

    best = min(rows, key=key)
    return {"lam": lam, "budget": best["budget"], "eps": best["eps"], "k": best["k"],
            "caught": best["caught"], "cost": key(best)[0], "mae_gold": best["mae_gold"],
            "fp_rate_d": best["fp_rate_d"], "fp_rate_u": best["fp_rate_u"]}


def regret(row: dict, opt: dict, fp_total: int) -> float:
    """Relative excess cost of ``row`` against the argmin ``opt`` (same lam)."""
    lam = opt["lam"]
    c_row = cost(lam, row["k"], fp_total, row["caught"])
    c_opt = cost(lam, opt["k"], fp_total, opt["caught"])
    return (c_row - c_opt) / c_opt if c_opt > 0 else float(c_row - c_opt)


def monotone(decisions: list[dict]) -> bool:
    """Protocol P1: optimal k never falls as lam rises (decisions ordered by lam)."""
    ks = [d["k"] for d in decisions]
    return all(a <= b for a, b in zip(ks, ks[1:], strict=False))


# ------------------------------------------------------------------------ study --
def _by_key(rows: list[dict]) -> dict[tuple[float, int], dict]:
    return {(r["budget"], r["eps"]): r for r in rows}


def _pool_entry(name: str, role: str, pool: dict) -> dict:
    cells = pool["cells"]
    fp_total = sum(c["fp"] for c in cells)
    rows = table(pool)
    index = _by_key(rows)
    decisions = [decide(rows, fp_total, lam) for lam in LAMBDAS]
    regrets: dict[str, dict[str, float]] = {}
    for opt in decisions:
        regrets[str(opt["lam"])] = {}
        for rule, (budget, eps) in HEURISTICS.items():
            if (budget, eps) not in index:
                raise SystemExit(f"{name}: heuristic {rule} is off the frozen grid")
            regrets[str(opt["lam"])][rule] = regret(index[(budget, eps)], opt, fp_total)
    q4 = next(d for d in decisions if d["lam"] == Q4_LAM)
    return {"role": role, "n_cells": len(cells),
            "n_tasks": len({c["task"] for c in cells}),
            "n_models": len(pool["models"]), "fp_total": fp_total,
            "prior": pool["rel"]["prior"], "decisions": decisions, "regret": regrets,
            "monotone": monotone(decisions),
            "fp_rate_gap_at_opt": abs(q4["fp_rate_d"] - q4["fp_rate_u"]),
            "table": rows}


def run_all() -> dict:
    out: dict = {"protocol_sha256": PROTOCOL_SHA,
                 "grid": {"k": list(K_GRID), "eps": list(EPS), "lambdas": list(LAMBDAS)},
                 "pools": {},
                 "note": ("cost = lam*(fp_total - caught) + k; argmin ties -> smaller k, then "
                          "smaller eps; fp_rate_gap_at_opt is |fp_rate_d - fp_rate_u| at the "
                          f"argmin for lam={Q4_LAM}; lam is assumed, not measured")}
    for name, role in POOLS:
        out["pools"][name] = _pool_entry(name, role, load_pool(name, role))
    OUT.mkdir(parents=True, exist_ok=True)
    write_once(OUT / "results.json", out)
    return out


# ------------------------------------------------------------------------- gates --
def cmd_check() -> None:
    """Pool shapes and grid only: no cost, no argmin, no MAE (table() is not run)."""
    check_protocol()
    info: dict = {"protocol_sha256": PROTOCOL_SHA,
                  "grid": {"k": list(K_GRID), "eps": list(EPS), "lambdas": list(LAMBDAS)},
                  "pools": {}}
    for name, role in POOLS:
        cells = load_pool(name, role)["cells"]
        info["pools"][name] = {
            "role": role, "n_cells": len(cells),
            "n_tasks": len({c["task"] for c in cells}),
            "n_models": len({c["model"] for c in cells}),
            "table_rows": len(K_GRID) * len(EPS),
            "k_by_budget": {f"{b:g}": int(round(b * len(cells))) for b in K_GRID}}
    print(json.dumps(info, indent=1))


def main() -> dict:
    check_protocol()
    res = run_all()
    print(json.dumps({name: {"role": p["role"], "monotone": p["monotone"],
                             "decisions": [{"lam": d["lam"], "k": d["k"], "eps": d["eps"]}
                                           for d in p["decisions"]]}
                      for name, p in res["pools"].items()}, indent=1))
    return res


if __name__ == "__main__":
    cmd_check() if sys.argv[1:] == ["--check"] else main()
