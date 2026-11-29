"""Cheap features predicting false passes on B=1 cells (protocol 2026-11-29, frozen).

    python -m thesis_pilot.feedback_features            # one run, writes results.json
    python -m thesis_pilot.feedback_features --check    # preflight only: shapes and timing

Reads only existing artifacts (eval.jsonl + exec_cache). No model calls, no Docker, no network.
Primary endpoint: AP(F3) - AP(F2) on HumanEval+, task-clustered bootstrap lower bound > 0.
"""

from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

import numpy as np

from thesis_pilot.ecrt_v2_study import HE
from thesis_pilot.evalplus_disagreement import (
    RUN as MBPP_RUN,
)
from thesis_pilot.evalplus_disagreement import (
    avg_precision,
    disagreement,
    rank,
    tie_key,
)
from thesis_pilot.evalplus_study import ROOT, load_jsonl, write_once

PROTOCOL = ROOT / "docs" / "analysis" / "repguard_false_pass_feature_protocol_2026-11-29.md"
PROTOCOL_SHA = "2371a2a34d4e493de2ab6a296756054c8786178f0fdfc6c9b7cdca272c6511f2"
SEED = 20261129
N_FOLDS = 5
N_BOOT = 2000
LAM = 1.0
SETS = ("F0", "F1", "F2", "F3", "Fd")
OUT = ROOT / "results" / "thesis_feedback_features"
HE_EVAL = HE / "eval.jsonl"
HE_CACHE = HE / "exec_cache"
MBPP_EVAL = MBPP_RUN / "eval_confirmation.jsonl"
MBPP_CACHE = MBPP_RUN / "exec_cache"


def check_protocol() -> None:
    if hashlib.sha256(PROTOCOL.read_bytes()).hexdigest() != PROTOCOL_SHA:
        raise SystemExit("feature protocol changed after lock")


# ------------------------------------------------------------------- dataset --
def load_dataset(ev_path: Path, cache_dir: Path) -> dict:
    """B=1 cells with d, frac, n_base, loglen. Only the official evaluator labels are read (B/F)."""
    ev = load_jsonl(ev_path)
    outs, lens = {}, {}
    for f in sorted(cache_dir.glob("*.json")):
        for r in json.loads(f.read_text(encoding="utf-8")):
            m, t = r["key"].split("|")
            outs[(m, t)], lens[(m, t)] = r["outs"], r["len"]
    models = sorted({r["model"] for r in ev})
    tasks = sorted({r["task_id"] for r in ev})
    b1: dict[str, dict[str, list]] = {}
    for r in ev:
        if r["B"]:
            b1.setdefault(r["task_id"], {})[r["model"]] = outs[(r["model"], r["task_id"])]
    d = {}
    for t, o in b1.items():
        for m, v in disagreement(o).items():
            d[(m, t)] = v
    cells = []
    for r in ev:
        if not r["B"]:
            continue
        k = (r["model"], r["task_id"])
        cells.append({"model": r["model"], "task": r["task_id"], "fp": int(r["F"] == 0),
                      "d": d[k], "d0": 1.0 if d[k] == 0.0 else 0.0,
                      "frac": len(b1[r["task_id"]]) / len(models),
                      "n_base": r["n_base"], "loglen": math.log(max(lens[k], 1))})
    return {"cells": cells, "models": models, "tasks": tasks}


# ------------------------------------------------------------------ features --
def design(cells: list[dict], models: list[str], name: str) -> np.ndarray:
    """F0 intercept-only, F1 model one-hot, F2 +metadata, F3 +d, Fd pool-agnostic +d."""
    if name not in SETS:
        raise ValueError(name)
    has_model = name in ("F1", "F2", "F3")
    rows = []
    for c in cells:
        row = [1.0 if c["model"] == m else 0.0 for m in models] if has_model else []
        if name in ("F2", "F3", "Fd"):
            row += [c["frac"], math.log(max(c["n_base"], 1)), c["loglen"]]
        if name in ("F3", "Fd"):
            row += [c["d"], c["d0"]]
        rows.append(row)
    return np.array(rows, dtype=float) if rows else np.zeros((0, 0))


def fit_logistic(x: np.ndarray, y: np.ndarray, lam: float = LAM, iters: int = 50,
                 standardize: bool = True) -> dict:
    """L2 logistic regression by Newton/IRLS; standardisation from this (training) fold only.

    ``standardize=False`` mirrors v3's sklearn ``C=1.0`` set-up (no scaling), used to reproduce
    the frozen ActionValue baseline in the audit-budget study.
    """
    n, p = x.shape
    if standardize:
        mu = x.mean(0) if p else np.zeros(0)
        sd = x.std(0) if p else np.zeros(0)
        sd = np.where(sd > 0, sd, 1.0)
    else:
        mu = np.zeros(p)
        sd = np.ones(p)
    z = (x - mu) / sd if p else np.zeros((n, 0))
    z = np.column_stack([np.ones(n), z])
    w = np.zeros(z.shape[1])
    reg = lam * np.eye(z.shape[1])
    reg[0, 0] = 0.0
    for _ in range(iters):
        pr = 1.0 / (1.0 + np.exp(-np.clip(z @ w, -30, 30)))
        v = np.clip(pr * (1.0 - pr), 1e-9, None)
        g = z.T @ (y - pr) - reg @ w
        h = (z * v[:, None]).T @ z + reg + 1e-9 * np.eye(z.shape[1])
        step = np.linalg.solve(h, g)
        w = w + step
        if np.max(np.abs(step)) < 1e-8:
            break
    return {"w": w, "mu": mu, "sd": sd}


def predict(model: dict, x: np.ndarray) -> np.ndarray:
    p = x.shape[1]
    z = (x - model["mu"]) / model["sd"] if p else np.zeros((x.shape[0], 0))
    z = np.column_stack([np.ones(x.shape[0]), z])
    return 1.0 / (1.0 + np.exp(-np.clip(z @ model["w"], -30, 30)))


def folds(tasks: list[str], k: int = N_FOLDS) -> dict[str, int]:
    ordered = sorted(tasks, key=lambda t: hashlib.sha256(t.encode()).hexdigest())
    return {t: i % k for i, t in enumerate(ordered)}


def oof(cells: list[dict], models: list[str], name: str) -> np.ndarray:
    """Out-of-fold P(F=0); no cell is scored by a model that saw its task's label."""
    x = design(cells, models, name)
    y = np.array([c["fp"] for c in cells], dtype=float)
    fold = folds([c["task"] for c in cells])
    f = np.array([fold[c["task"]] for c in cells])
    score = np.zeros(len(cells))
    for k in range(N_FOLDS):
        tr, te = f != k, f == k
        if not te.any():
            continue
        if not tr.any() or x.shape[1] == 0:
            score[te] = float(y[tr].mean()) if tr.any() else float(y.mean())
            continue
        score[te] = predict(fit_logistic(x[tr], y[tr]), x[te])
    return score


# ------------------------------------------------------------------- metrics --
def keys_of(cells: list[dict]) -> list[str]:
    return [tie_key(c["model"], c["task"]) for c in cells]


def ap(score: np.ndarray, keys: list[str], fp: np.ndarray) -> float:
    return avg_precision(rank(score, keys), fp)


def auc(y: np.ndarray, s: np.ndarray) -> float | None:
    pos = y == 1
    n1, n0 = int(pos.sum()), int((~pos).sum())
    if n1 == 0 or n0 == 0:
        return None
    order = np.argsort(s, kind="mergesort")
    r = np.empty(len(s))
    r[order] = np.arange(1, len(s) + 1)
    ss, i = s[order], 0
    while i < len(s):  # average ranks over ties
        j = i
        while j + 1 < len(s) and ss[j + 1] == ss[i]:
            j += 1
        if j > i:
            r[order[i:j + 1]] = (i + j + 2) / 2.0
        i = j + 1
    return float((r[pos].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def lift10(score: np.ndarray, keys: list[str], fp: np.ndarray) -> float | None:
    n = len(score)
    k = int(math.ceil(0.1 * n))
    if k == 0 or fp.sum() == 0:
        return None
    order = rank(score, keys)
    return float(fp[order[:k]].sum() / k / (fp.sum() / n))


def boot_delta(cells: list[dict], keys: list[str], fp: np.ndarray, a: np.ndarray, b: np.ndarray,
               n_boot: int = N_BOOT) -> list[float]:
    """Task-clustered bootstrap of AP(a) - AP(b); resamples tasks with replacement."""
    tasks = sorted({c["task"] for c in cells})
    tix = {t: i for i, t in enumerate(tasks)}
    ct = np.array([tix[c["task"]] for c in cells])
    per_task = {t: np.nonzero(ct == i)[0] for t, i in tix.items()}
    key_arr = np.array(keys)
    rng = np.random.default_rng(SEED)
    deltas = []
    for _ in range(n_boot):
        mult = np.bincount(rng.integers(0, len(tasks), len(tasks)), minlength=len(tasks))
        idx = np.concatenate([per_task[tasks[i]] for i in np.nonzero(mult)[0]])
        kw = [key_arr[i] for i in idx]
        deltas.append(ap(a[idx], kw, fp[idx]) - ap(b[idx], kw, fp[idx]))
    return [float(np.percentile(deltas, 2.5)), float(np.percentile(deltas, 97.5))]


def agent_rep(cells: list[dict], models: list[str]) -> np.ndarray:
    """Mốc v3: Beta(1,1) P(F=0|B=1,model) estimated on the training folds only."""
    y = np.array([c["fp"] for c in cells], dtype=float)
    fold = folds([c["task"] for c in cells])
    f = np.array([fold[c["task"]] for c in cells])
    out = np.zeros(len(cells))
    for k in range(N_FOLDS):
        tr, te = f != k, f == k
        if not te.any():
            continue
        for m in models:
            hit = np.array([c["model"] == m for c in cells])
            num = float(y[tr & hit].sum()) + 1.0
            den = float((tr & hit).sum()) + 2.0
            out[te & hit] = num / den
    return out


def evaluate(name: str, ds: dict, role: str) -> dict:
    cells, models = ds["cells"], ds["models"]
    fp = np.array([c["fp"] for c in cells])
    y = fp.astype(float)
    keys = keys_of(cells)
    scores = {s: oof(cells, models, s) for s in SETS}
    scores["d"] = np.array([c["d"] for c in cells])
    scores["AgentRep"] = agent_rep(cells, models)
    prior = float(fp.mean())
    res = {"name": name, "role": role, "n_tasks": len(ds["tasks"]), "n_models": len(models),
           "n_cells": len(cells), "fp": int(fp.sum()), "prior": prior, "AP": {}, "AUC": {},
           "Brier": {}, "lift10": {}}
    for k, s in scores.items():
        res["AP"][k] = ap(s, keys, fp)
        res["AUC"][k] = auc(y, s)
        res["Brier"][k] = float(np.mean((s - y) ** 2))
        res["lift10"][k] = lift10(s, keys, fp)
    res["delta"] = {}
    for a, b in (("F3", "F2"), ("F3", "F1"), ("F3", "F0"), ("Fd", "F2"), ("Fd", "F0")):
        res["delta"][f"{a}-{b}"] = {"diff": float(res["AP"][a] - res["AP"][b]),
                                    "ci95": boot_delta(cells, keys, fp, scores[a], scores[b])}
    res["delta"]["d-AgentRep"] = {
        "diff": float(res["AP"]["d"] - res["AP"]["AgentRep"]),
        "ci95": boot_delta(cells, keys, fp, scores["d"], scores["AgentRep"])}
    return res


def transfer(dev: dict, conf: dict) -> dict:
    """Ft: fit Fd on MBPP+ (all cells), predict HumanEval+; pool-agnostic features only."""
    xtr = design(dev["cells"], dev["models"], "Fd")
    ytr = np.array([c["fp"] for c in dev["cells"]], dtype=float)
    xte = design(conf["cells"], conf["models"], "Fd")
    fp = np.array([c["fp"] for c in conf["cells"]])
    keys = keys_of(conf["cells"])
    s = predict(fit_logistic(xtr, ytr), xte)
    return {"fit_on": "mbpp_plus", "score_on": "humaneval_plus", "AP": ap(s, keys, fp),
            "prior": float(fp.mean()), "lift10": lift10(s, keys, fp),
            "Brier": float(np.mean((s - fp) ** 2)),
            "note": "descriptive: model identity cannot transfer between pools"}


def main() -> dict:
    check_protocol()
    he = load_dataset(HE_EVAL, HE_CACHE)
    mbpp = load_dataset(MBPP_EVAL, MBPP_CACHE)
    assert (len(he["tasks"]), len(he["models"])) == (164, 12), (len(he["tasks"]), len(he["models"]))
    assert (len(mbpp["tasks"]), len(mbpp["models"])) == (339, 22)
    conf = evaluate("humaneval_plus", he, "confirmation")
    dev = evaluate("mbpp_plus", mbpp, "development")
    p = conf["delta"]["F3-F2"]
    out = {"protocol_sha256": PROTOCOL_SHA, "seed": SEED, "n_folds": N_FOLDS, "lambda": LAM,
           "note": "no sklearn; Newton/IRLS L2 logistic in numpy; CPU only; one run",
           "datasets": {"humaneval_plus": conf, "mbpp_plus": dev},
           "transfer_mbpp_to_he": transfer(mbpp, he),
           "primary": {"metric": "AP(F3)-AP(F2) on humaneval_plus", "diff": p["diff"],
                       "ci95": p["ci95"], "success": p["ci95"][0] > 0}}
    OUT.mkdir(parents=True, exist_ok=True)
    write_once(OUT / "results.json", out)
    print(json.dumps({"primary": out["primary"],
                      "he": {"prior": conf["prior"], "AP": conf["AP"], "lift10": conf["lift10"]},
                      "mbpp": {"prior": dev["prior"], "AP": dev["AP"]},
                      "transfer": out["transfer_mbpp_to_he"]}, indent=1))
    return out


def cmd_check() -> None:
    """Preflight: shapes, labels and timing only. Prints no endpoint value, writes nothing."""
    check_protocol()
    t0 = time.time()
    he = load_dataset(HE_EVAL, HE_CACHE)
    mbpp = load_dataset(MBPP_EVAL, MBPP_CACHE)
    info = {}
    for name, ds, want_t, want_m in (("humaneval_plus", he, 164, 12),
                                     ("mbpp_plus", mbpp, 339, 22)):
        assert (len(ds["tasks"]), len(ds["models"])) == (want_t, want_m), name
        d = np.array([c["d"] for c in ds["cells"]])
        fold = folds([c["task"] for c in ds["cells"]])
        info[name] = {"n_cells": len(ds["cells"]),
                      "n_fp": int(sum(c["fp"] for c in ds["cells"])),
                      "d_in_range": bool((d >= 0).all() and (d <= 1).all()),
                      "share_d_zero": float((d == 0).mean()),
                      "fold_sizes": np.bincount(list(fold.values()), minlength=N_FOLDS).tolist(),
                      "design": {s: list(design(ds["cells"], ds["models"], s).shape) for s in SETS},
                      "f3_predictions_finite": True}
        x = design(ds["cells"], ds["models"], "F3")
        y = np.array([c["fp"] for c in ds["cells"]], dtype=float)
        f = np.array([fold[c["task"]] for c in ds["cells"]])
        p = predict(fit_logistic(x[f != 0], y[f != 0]), x[f == 0])
        info[name]["f3_predictions_finite"] = bool(
            np.isfinite(p).all() and ((p > 0) & (p < 1)).all())
    t1 = time.time()
    dev_cells = mbpp["cells"]
    fp = np.array([c["fp"] for c in dev_cells])
    s = np.array([c["d"] for c in dev_cells])
    t2 = time.time()
    boot_delta(dev_cells, keys_of(dev_cells), fp, s, agent_rep(dev_cells, mbpp["models"]),
               n_boot=20)
    per_draw = (time.time() - t2) / 20
    print(json.dumps({
        "datasets": info, "load_seconds": round(t1 - t0, 2),
        "bootstrap_seconds_2000_mbpp": round(per_draw * N_BOOT, 1),
        "bootstrap_seconds_2000_he_estimate": round(per_draw * N_BOOT * 748 / 4723, 1)}, indent=1))


if __name__ == "__main__":
    import sys

    cmd_check() if sys.argv[1:] == ["--check"] else main()
