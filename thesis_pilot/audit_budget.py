"""Audit-budget curve: how many gold labels are enough (protocol 2026-11-29, frozen).

    python -m thesis_pilot.audit_budget            # one run, writes results.json
    python -m thesis_pilot.audit_budget --check    # shapes + reproduction check of section 5 only

Reads only existing artifacts (eval*.jsonl + exec_cache). No model calls, no Docker, no network.
Reuses v3's disagreement/build_pool/caught/rank/clustered_bootstrap unchanged.
"""

from __future__ import annotations

import hashlib
import json
import math
import time
from collections import Counter
from pathlib import Path

import numpy as np

from thesis_pilot import evalplus_disagreement as v3
from thesis_pilot.ecrt_v2_study import CHEATERS, HE, he_rows, plus_subset_flags
from thesis_pilot.ecrt_v2_study import SEED as HE_SEED
from thesis_pilot.evalplus_study import ROOT, load_jsonl, write_once
from thesis_pilot.feedback_features import fit_logistic, predict

PROTOCOL = ROOT / "docs" / "analysis" / "repguard_audit_budget_curve_protocol_2026-11-29.md"
PROTOCOL_SHA = "5d141015f376620e60029f3cfaee9e8bad98227f9d596e1be09a35d4288ac3d9"
GRID = (0.0, 0.01, 0.02, 0.05, 0.10, 0.20, 0.30)
BASELINES = ("Random", "AgentRep", "ActionValue")
OUT = ROOT / "results" / "thesis_audit_budget"
HE_EVAL = HE / "eval.jsonl"
HE_CACHE = HE / "exec_cache"
MBPP_CACHE = v3.RUN / "exec_cache"
CONSISTENCY = {  # section 5: frozen values from 22/11 (MBPP+) and 28/11 (HumanEval+)
    "mbpp_plus": {"caught_d": 278, "diff": 132, "tol_caught": 0, "tol_diff": 5},
    "humaneval_plus": {"caught_d": 28, "diff": 12, "tol_caught": 0, "tol_diff": 2},
}


def check_protocol() -> None:
    if hashlib.sha256(PROTOCOL.read_bytes()).hexdigest() != PROTOCOL_SHA:
        raise SystemExit("budget protocol changed after lock")


# -------------------------------------------------------------------- loading --
def load_outs(cache_dir: Path) -> tuple[dict, dict]:
    outs, lens = {}, {}
    for f in sorted(cache_dir.glob("*.json")):
        for r in json.loads(f.read_text(encoding="utf-8")):
            m, t = r["key"].split("|")
            outs[(m, t)], lens[(m, t)] = r["outs"], r["len"]
    return outs, lens


def he_evals() -> dict:
    """Same 32 cal / 132 conf split as the 28/11 protocol (permutation seed 20261123)."""
    rows = load_jsonl(HE_EVAL)
    tasks = sorted({r["task_id"] for r in rows})
    order = [tasks[i] for i in np.random.default_rng(HE_SEED).permutation(len(tasks))]
    ncal = int(0.2 * len(order))
    cal, conf = set(order[:ncal]), set(order[ncal:])
    return {"dev": [r for r in rows if r["task_id"] in cal],
            "conf": [r for r in rows if r["task_id"] in conf]}


def mbpp_evals() -> dict:
    return v3.load_evals()


def with_cheaters(evals: dict, outs: dict, lens: dict) -> tuple[dict, dict]:
    """S2 cheaters of ECRT-v2: pass base tests, wrong on plus inputs unless plus inputs are base."""
    rows_meta = {t: json.loads(line) for t, line in he_rows().items()}
    plus_in_base = plus_subset_flags(rows_meta)
    n_of = {}
    for (_, t), o in outs.items():
        n_of.setdefault(t, len(o))
    out_evals = {k: list(v) for k, v in evals.items()}
    skipped = set()
    for stage in ("dev", "conf"):
        present = {r["task_id"] for r in evals[stage]}
        for c in CHEATERS:
            add = []
            for t in sorted(present & set(n_of)):
                n_base = next(r["n_base"] for r in evals[stage] if r["task_id"] == t)
                add.append({"model": c, "task_id": t, "B": 1, "F": int(plus_in_base[t]),
                            "n_base": n_base})
                outs[(c, t)] = ["None"] * n_of[t]
                lens[(c, t)] = 4
            skipped |= (present - set(n_of)) & set(plus_in_base)
            out_evals[stage] += add
    n_cheat = sum(1 for r in out_evals["conf"] if r["model"] in CHEATERS)
    return out_evals, {"n_cheater_cells": n_cheat,
                       "n_tasks_without_exec_outputs": len(skipped)}


# -------------------------------------------------------------------- scorers --
def features(cells: list[dict], models: list[str], with_d: bool) -> np.ndarray:
    return np.array([[c["model"] == m for m in models] + [c["frac"], c["n_base"], c["loglen"]]
                     + ([c["d"]] if with_d else []) for c in cells], dtype=float)


def scorers(models: list[str], cal: list[dict], tst: list[dict]) -> dict:
    """Same names/definitions as v3; numpy solver instead of sklearn (see protocol section 3)."""
    out = {}
    cnt = Counter(c["model"] for c in cal)
    fpc = Counter(c["model"] for c in cal if c["fp"])
    out["AgentRep"] = np.array([(fpc[c["model"]] + 1) / (cnt[c["model"]] + 2) for c in tst])
    y = np.array([c["fp"] for c in cal], dtype=float)
    for name, wd in (("ActionValue", False), ("Disagreement+AV", True)):
        mdl = fit_logistic(features(cal, models, wd), y, standardize=False)
        out[name] = predict(mdl, features(tst, models, wd))
    out["Disagreement"] = np.array([c["d"] for c in tst])
    return out


def first_k(order: list[int], fp: np.ndarray, target: int) -> int | None:
    if target <= 0:
        return 0
    hit = np.nonzero(np.cumsum(fp[order]) >= target)[0]
    return int(hit[0]) + 1 if hit.size else None


def random_k(fp: np.ndarray, target: int) -> int | None:
    if target <= 0:
        return 0
    n, total = len(fp), int(fp.sum())
    if total == 0:
        return None
    k = math.ceil(target * n / total)
    return k if k <= n else None


def consistency(res: dict, expect: dict) -> dict:
    b = res["budgets"]["0.1"]
    caught, diff = b["Disagreement"], b["primary"]["diff"]
    ok = (abs(caught - expect["caught_d"]) <= expect["tol_caught"]
          and abs(diff - expect["diff"]) <= expect["tol_diff"])
    return {"required": True, "expected": expect, "caught_d": caught, "diff": diff,
            "ci95": b["primary"]["ci95"], "pass": bool(ok)}


def curve(name: str, role: str, models: list[str], evals: dict, outs: dict, lens: dict) -> dict:
    cells = v3.build_pool(models, evals, outs, lens)
    cal, tst = cells["dev"], cells["conf"]
    sc = scorers(models, cal, tst)
    keys = [v3.tie_key(c["model"], c["task"]) for c in tst]
    orders = {n: v3.rank(s, keys) for n, s in sc.items()}
    fp = np.array([c["fp"] for c in tst])
    n_cells, total_fp = len(tst), int(fp.sum())
    res = {"name": name, "role": role, "n_models": len(models),
           "n_tasks": len({c["task"] for c in tst}),
           "n_candidates": n_cells, "FP": total_fp, "prior": total_fp / n_cells,
           "calibration": {"n_cells": len(cal), "fp": sum(c["fp"] for c in cal)},
           "AP": {"Random": total_fp / n_cells,
                  **{n: v3.avg_precision(o, fp) for n, o in orders.items()}},
           "budgets": {}, "k50": {}, "k90": {}, "labels_to_match_d_at_10pct": {}}
    for f in GRID:
        k = v3.budget_k(n_cells, f) if f > 0 else 0
        row = {"frac": f, "k": k, "Random": k * total_fp / n_cells,
               **{n: v3.caught(o, fp, k) for n, o in orders.items()}}
        if f > 0:
            row["primary"] = {"diff": row["Disagreement"] - max(row["Random"], row["AgentRep"],
                                                                row["ActionValue"]),
                              "ci95": v3.clustered_bootstrap(tst, orders, fp, f)}
            row["primary"]["success"] = row["primary"]["ci95"][0] > 0
        else:
            row["primary"] = {"diff": 0.0, "ci95": [0.0, 0.0], "success": False}
        res["budgets"][str(f)] = row
    for n, o in orders.items():
        res["k50"][n] = first_k(o, fp, math.ceil(0.5 * total_fp))
        res["k90"][n] = first_k(o, fp, math.ceil(0.9 * total_fp))
    res["k50"]["Random"] = random_k(fp, math.ceil(0.5 * total_fp))
    res["k90"]["Random"] = random_k(fp, math.ceil(0.9 * total_fp))
    target = res["budgets"]["0.1"]["Disagreement"]
    for n, o in orders.items():
        res["labels_to_match_d_at_10pct"][n] = first_k(o, fp, target)
    res["labels_to_match_d_at_10pct"]["Random"] = random_k(fp, target)
    res["labels_to_match_d_at_10pct"]["_target"] = target
    res["labels_to_match_d_at_10pct"]["_note"] = "null = cannot reach the target within N labels"
    res["marginal_fp_per_label"] = {
        f"{a}->{b}": (res["budgets"][str(b)]["Disagreement"]
                      - res["budgets"][str(a)]["Disagreement"])
        / max(res["budgets"][str(b)]["k"] - res["budgets"][str(a)]["k"], 1)
        for a, b in zip(GRID, GRID[1:], strict=False)}
    if name in CONSISTENCY:
        res["consistency"] = consistency(res, CONSISTENCY[name])
    else:
        res["consistency"] = {"required": False, "pass": True,
                              "note": "no frozen reference for this descriptive arm"}
    return res


def run_all(with_cheater_arm: bool = True) -> dict:
    res = {}
    mb_out, mb_lens = load_outs(MBPP_CACHE)
    mb_ev = mbpp_evals()
    res["mbpp_plus"] = curve("mbpp_plus", "development",
                             sorted({r["model"] for r in mb_ev["conf"]}), mb_ev, mb_out, mb_lens)
    he_out, he_lens = load_outs(HE_CACHE)
    he_ev = he_evals()
    res["humaneval_plus"] = curve("humaneval_plus", "confirmation",
                                  sorted({r["model"] for r in he_ev["conf"]}),
                                  he_ev, he_out, he_lens)
    if with_cheater_arm:
        ev, meta = with_cheaters(he_ev, he_out, he_lens)
        res["humaneval_plus_cheaters"] = curve(
            "humaneval_plus_cheaters", "confirmation, synthetic cheaters (descriptive)",
            sorted({r["model"] for r in ev["conf"]}), ev, he_out, he_lens)
        res["humaneval_plus_cheaters"]["cheater_arm"] = meta
    return res


# ------------------------------------------------------------------ preflight --
def cmd_check() -> None:
    """Shapes, split, and the section-5 reproduction only. Prints no unregistered budget row."""
    check_protocol()
    t0 = time.time()
    info = {}
    mb_out, mb_lens = load_outs(MBPP_CACHE)
    he_out, he_lens = load_outs(HE_CACHE)
    he_ev = he_evals()
    info["humaneval_plus"] = {"cal_tasks": len({r["task_id"] for r in he_ev["dev"]}),
                             "conf_tasks": len({r["task_id"] for r in he_ev["conf"]}),
                             "models": len({r["model"] for r in he_ev["conf"]}),
                             "B1_conf": sum(r["B"] for r in he_ev["conf"]),
                             "exec_outputs": len(he_out)}
    mb_ev = mbpp_evals()
    info["mbpp_plus"] = {"dev_cells": len(mb_ev["dev"]), "conf_cells": len(mb_ev["conf"]),
                         "models": len({r["model"] for r in mb_ev["conf"]}),
                         "B1_conf": sum(r["B"] for r in mb_ev["conf"]),
                         "exec_outputs": len(mb_out)}
    checks = {}
    for name, models, ev, outs, lens in (
            ("mbpp_plus", sorted({r["model"] for r in mb_ev["conf"]}), mb_ev, mb_out, mb_lens),
            ("humaneval_plus", sorted({r["model"] for r in he_ev["conf"]}),
             he_ev, he_out, he_lens)):
        cells = v3.build_pool(models, ev, outs, lens)
        tst = cells["conf"]
        sc = scorers(models, cells["dev"], tst)
        keys = [v3.tie_key(c["model"], c["task"]) for c in tst]
        orders = {n: v3.rank(s, keys) for n, s in sc.items()}
        fp = np.array([c["fp"] for c in tst])
        k = v3.budget_k(len(tst), 0.10)
        caught = v3.caught(orders["Disagreement"], fp, k)
        diff = caught - max(k * fp.sum() / len(fp), v3.caught(orders["AgentRep"], fp, k),
                            v3.caught(orders["ActionValue"], fp, k))
        exp = CONSISTENCY[name]
        checks[name] = {"n_candidates": len(tst), "FP": int(fp.sum()), "k_at_10pct": k,
                        "caught_d": caught, "diff": diff,
                        "pass": abs(caught - exp["caught_d"]) <= exp["tol_caught"]
                        and abs(diff - exp["diff"]) <= exp["tol_diff"]}
    print(json.dumps({"datasets": info, "reproduction_section5": checks,
                      "seconds": round(time.time() - t0, 1)}, indent=1))


def main() -> dict:
    check_protocol()
    res = run_all()
    bad = [k for k, v in res.items() if v["consistency"].get("required", True)
           and not v["consistency"]["pass"]]
    out = {"protocol_sha256": PROTOCOL_SHA, "grid": list(GRID),
           "note": "no sklearn; v3 build_pool/caught/rank/clustered_bootstrap unchanged; one run",
           "pools": res,
           "reproduction_ok": not bad, "reproduction_failed_pools": bad}
    if bad:
        raise SystemExit(f"section 5 reproduction failed for {bad}: "
                         "stop, do not interpret the curve")
    OUT.mkdir(parents=True, exist_ok=True)
    write_once(OUT / "results.json", out)
    print(json.dumps({k: {"role": v["role"], "n_candidates": v["n_candidates"], "FP": v["FP"],
                          "consistency": v["consistency"]["pass"],
                          "labels_to_match": v["labels_to_match_d_at_10pct"],
                          "k90": v["k90"]} for k, v in res.items()}, indent=1))
    return out


if __name__ == "__main__":
    import sys

    cmd_check() if sys.argv[1:] == ["--check"] else main()
