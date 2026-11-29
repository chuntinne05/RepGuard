"""Human-annotatable case packet for HumanEval+ false passes (rubric 2026-11-29).

    python -m thesis_pilot.false_pass_cases           # write the packet once
    python -m thesis_pilot.false_pass_cases --check   # counts only

Reads existing artifacts only (eval.jsonl, exec_cache, downloads, mutated_inputs.pkl).
No inference, no Docker, no model calls; no endpoint is computed here.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import pickle
import sys
from collections import Counter
from pathlib import Path

from thesis_pilot import evalplus_disagreement as v3
from thesis_pilot.audit_budget import HE_CACHE, he_evals, load_outs
from thesis_pilot.ecrt_v2_study import HE, he_load_all, he_rows
from thesis_pilot.evalplus_study import ROOT

RUBRIC = ROOT / "docs" / "analysis" / "repguard_false_pass_cause_rubric_2026-11-29.md"
RUBRIC_SHA = "2ce8164303a371a2eede50fd562513275f37ed19fe91093333a994c1963e75dc"
PACKET = ROOT / "docs" / "analysis" / "false_pass_case_packet_2026-11-29.md"
GROUPS = ("G1", "G2", "G3")
SIZES = {"G1": 12, "G2": 7, "G3": 6}
TITLES = {"G1": "`d` high", "G2": "`d` middle (`0 < d`)", "G3": "`d = 0` (control)"}
LABELS = ("A", "B", "C", "D", "E", "F")
PROMPT_CHARS = 2000
SOLUTION_CHARS = 2000
OUT_CHARS = 120
MAX_DIFFS = 3


def check_rubric() -> None:
    """Refuse to run if the rubric changed after lock (it must not be edited)."""
    if hashlib.sha256(RUBRIC.read_bytes()).hexdigest() != RUBRIC_SHA:
        raise SystemExit("false-pass rubric changed after lock")


def write_once_text(path: Path, text: str) -> None:
    """Write markdown once; same contract as ``evalplus_study.write_once`` (which JSON-encodes)."""
    if path.exists():
        if path.read_text(encoding="utf-8") != text:
            raise SystemExit(f"Refusing to change frozen artifact {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def case_key(model: str, task: str) -> str:
    """Deterministic tie-break/order key: sha256("case|<model>|<task>")."""
    return hashlib.sha256(f"case|{model}|{task}".encode()).hexdigest()


def norm(x: object) -> str:
    """Stable string form of an output.

    Mirrors ``evalplus_docker/disagree_runner.py:norm`` exactly: floats rounded to 6 decimals,
    sets/dicts order-free, list/tuple order preserved, everything else ``repr`` capped at 5000.
    """
    if isinstance(x, float):
        return repr(round(x, 6)) if math.isfinite(x) else repr(x)
    if isinstance(x, (list, tuple)):
        o, c = ("[", "]") if isinstance(x, list) else ("(", ")")
        return o + ",".join(norm(i) for i in x) + c
    if isinstance(x, (set, frozenset)):
        return "{" + ",".join(sorted(norm(i) for i in x)) + "}"
    if isinstance(x, dict):
        return "{" + ",".join(sorted(norm(k) + ":" + norm(v) for k, v in x.items())) + "}"
    return repr(x)[:5000]


def plural_vector(outputs: dict[str, list[str]]) -> list[str]:
    """Per-position plurality of normalised output vectors (same rule as v3.disagreement)."""
    if not outputs:
        return []
    n = len(next(iter(outputs.values())))
    plur = []
    for i in range(n):
        c = Counter(o[i] for o in outputs.values())
        top = max(c.values())
        plur.append(min(k for k, v in c.items() if v == top))  # deterministic tie break
    return plur


def select_cases(cells: list[dict]) -> dict[str, list[dict]]:
    """G1: top 12 by (-d, hash); G2: 7 smallest hash with d > 0; G3: 6 smallest hash with d == 0."""
    pool: dict[tuple[str, str], dict] = {}
    for c in cells:
        pool.setdefault((c["model"], c["task"]), c)  # order-independent, duplicate-free
    fps = [c for c in pool.values() if c["fp"] == 1]
    g1 = sorted(fps, key=lambda c: (-c["d"], case_key(c["model"], c["task"])))[:SIZES["G1"]]
    taken = {(c["model"], c["task"]) for c in g1}
    rest = [c for c in fps if (c["model"], c["task"]) not in taken]

    def hkey(c: dict) -> str:
        return case_key(c["model"], c["task"])

    g2 = sorted((c for c in rest if c["d"] > 0), key=hkey)[:SIZES["G2"]]
    taken |= {(c["model"], c["task"]) for c in g2}
    g3 = sorted((c for c in rest if c["d"] == 0 and (c["model"], c["task"]) not in taken),
                key=hkey)[:SIZES["G3"]]
    return {"G1": g1, "G2": g2, "G3": g3}


def diff_indices(own: list[str], plural: list[str]) -> list[int]:
    """Indices where this solution's normalised outputs differ from the plurality vector."""
    return [i for i in range(min(len(own), len(plural))) if own[i] != plural[i]]


def differences(cell: dict, outs: dict, plural: list[str]) -> list[tuple[int, object, str, str]]:
    """First 3 differing indices as (idx, mutation input, solution output, plurality output)."""
    own = outs[(cell["model"], cell["task"])]
    inputs = cell.get("inputs") or []
    out: list[tuple[int, object, str, str]] = []
    for i in diff_indices(own, plural):
        value = inputs[i] if i < len(inputs) else None
        out.append((i, value, own[i][:OUT_CHARS], plural[i][:OUT_CHARS]))
        if len(out) == MAX_DIFFS:
            break
    return out


# --------------------------------------------------------------------- build --
def _annotate(cell: dict, plur: list[str], outs: dict, rows: dict, code: dict,
              mutated: dict) -> dict:
    """Copy of a pool cell plus everything the annotator needs to read it."""
    task, model = cell["task"], cell["model"]
    own = outs[(model, task)]
    out = {**cell, "prompt": json.loads(rows[task])["prompt"], "solution": code[model][task],
           "inputs": mutated[task], "diff_indices": diff_indices(own, plur)}
    out["diffs"] = differences(out, outs, plur)
    return out


def collect() -> tuple[dict[str, list[dict]], list[str], dict]:
    """Load the pool, select the groups, annotate the chosen cells; verify `d` reproduces v3."""
    evals = he_evals()
    models = sorted({r["model"] for r in evals["conf"]})
    outs, lens = load_outs(HE_CACHE)
    cells = v3.build_pool(models, evals, outs, lens)["conf"]
    by_task: dict[str, dict[str, list[str]]] = {}
    for c in cells:
        by_task.setdefault(c["task"], {})[c["model"]] = outs[(c["model"], c["task"])]
    plurals = {t: plural_vector(o) for t, o in by_task.items()}
    for c in cells:  # the pluralities used here must reproduce v3's d exactly
        own = outs[(c["model"], c["task"])]
        mine = len(diff_indices(own, plurals[c["task"]])) / len(own) if own else 0.0
        if mine != c["d"]:
            raise ValueError(f"d mismatch for {c['model']}|{c['task']}: {mine} != {c['d']}")
    groups = select_cases(cells)
    for name, want in SIZES.items():
        if len(groups[name]) != want:
            print(f"warning: {name} has {len(groups[name])} of {want} cases available",
                  file=sys.stderr)
    rows, code = he_rows(), he_load_all()
    mutated = pickle.loads((HE / "mutated_inputs.pkl").read_bytes())
    annotated = {g: [_annotate(c, plurals[c["task"]], outs, rows, code, mutated)
                     for c in groups[g]] for g in GROUPS}
    stats = {"models": len(models), "pool": len(cells),
             "fp": sum(c["fp"] for c in cells),
             "fp_d_pos": sum(1 for c in cells if c["fp"] and c["d"] > 0),
             "fp_d_zero": sum(1 for c in cells if c["fp"] and c["d"] == 0),
             "tasks": len({c["task"] for c in cells})}
    return annotated, models, stats


# -------------------------------------------------------------------- render --
def _case_lines(n: int, group: str, c: dict) -> list[str]:
    """One case section (heading + bullets)."""
    diffs = c.get("diffs") or []
    idxs = c.get("diff_indices", [d[0] for d in diffs])
    shown = ", ".join(str(i) for i in idxs) if idxs else "none (`d = 0`)"
    lines = [f"### Case {n} — {group} · `{c['task']}` · model `{c['model']}` · "
             f"d = {c['d']:.2f} · n_base = {c['n_base']}",
             f"- **Inputs where this solution differs from the plurality**: {shown}",
             f"- **Docstring / prompt** (verbatim, truncated to {PROMPT_CHARS} chars):", "",
             "```python", str(c.get("prompt", ""))[:PROMPT_CHARS], "```", "",
             f"- **Solution** (truncated to {SOLUTION_CHARS} chars):", "",
             "```python", str(c.get("solution", ""))[:SOLUTION_CHARS], "```", "",
             f"- **Differences** (max {MAX_DIFFS}; index, mutation input, solution output, "
             "plurality output):"]
    if diffs:
        for i, value, own, plural in diffs:
            lines.append(f"  - `#{i}` input `{str(value)[:OUT_CHARS]}` → "
                         f"solution `{own}` · plurality `{plural}`")
    else:
        lines.append("  - none (solution matches the plurality on every input)")
    lines += ["", "- **Cause**: `___`   **Deciding input**: `___`   **Notes**: `___`", ""]
    return lines


def _group_summary(group: str, cases: list[dict]) -> str:
    if cases:
        lo, hi = min(c["d"] for c in cases), max(c["d"] for c in cases)
        span = f"d in [{lo:.2f}, {hi:.2f}]"
    else:
        span = "no cases available"
    return f"**{group} — {TITLES[group]}**: {len(cases)} case(s), {span}."


def render(cases: dict[str, list[dict]], models: list[str], stats: dict | None = None) -> str:
    """Full markdown packet: groups in order G1, G2, G3, case numbering continuous."""
    st = stats or {}
    total = sum(len(cases.get(g, [])) for g in GROUPS)
    n_tasks = len({c["task"] for g in GROUPS for c in cases.get(g, [])})
    pool = (f"{st['pool']} B=1 cells, {st['fp']} false passes (`fp == 1`: "
            f"{st.get('fp_d_pos', '?')} with `d > 0`, {st.get('fp_d_zero', '?')} with `d = 0`), "
            f"{st.get('models', len(models))} models, {st.get('tasks', '?')} tasks"
            if "pool" in st else
            f"HumanEval+ confirmation split, B=1 cells, false passes only; {len(models)} models")
    lines = [
        "# Case packet — HumanEval+ false passes (2026-11-29)",
        "",
        f"- Rubric: `docs/analysis/{RUBRIC.name}`",
        f"- Rubric SHA-256: `{RUBRIC_SHA}`",
        f"- Pool: HumanEval+ confirmation split — {pool}.",
        f"- Sample: {total} cells in 3 groups ("
        + ", ".join(f"{g} {len(cases.get(g, []))}" for g in GROUPS)
        + f"); {n_tasks} distinct tasks.",
        "",
        "> **Annotator note.** Read the prompt, the solution and the differing inputs first and "
        "decide the cause label from the rubric. The group, `d` and `n_base` in each heading and "
        "the selection order are recorded for the reviewer's traceability only — do not look at "
        "`fp`/`d` before reading the code, and do not let them influence the label.",
        "",
        "---",
        "",
    ]
    n = 0
    for group in GROUPS:
        group_cases = cases.get(group, [])
        lines += [f"## {group} — {TITLES[group]}", ""]
        for c in group_cases:
            n += 1
            lines += _case_lines(n, group, c)
        lines += ["", _group_summary(group, group_cases), "", "---", ""]
    lines += ["## Tally (fill after reading, rubric §2 codes)", "",
              "| | " + " | ".join(LABELS) + " |",
              "|" + "---|" * (len(LABELS) + 1)]
    lines += [f"| {g} | " + " | ".join("" for _ in LABELS) + " |" for g in GROUPS]
    lines += ["", "`κ` (Cohen, after both annotators are done): `___`", ""]
    return "\n".join(lines)


def build() -> str:
    """Load pool + outputs + tasks + solutions + mutated inputs, select, render."""
    check_rubric()
    groups, models, stats = collect()
    return render(groups, models, stats)


# ---------------------------------------------------------------------- cli --
def cmd_check() -> None:
    """Counts only: pool, false passes, group sizes, tasks, solutions differing from plurality."""
    check_rubric()
    groups, models, stats = collect()
    print(json.dumps({**stats, "n_selected": {g: len(groups[g]) for g in GROUPS},
                      "selected_tasks": len({c["task"] for g in GROUPS for c in groups[g]})},
                     indent=1))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Emit the false-pass case packet (rubric 2026-11-29).")
    p.add_argument("--check", action="store_true", help="print counts only, write nothing")
    a = p.parse_args(argv)
    if a.check:
        cmd_check()
        return 0
    check_rubric()
    text = build()
    write_once_text(PACKET, text)
    sizes = {g: sum(1 for line in text.splitlines()
                    if line.startswith("### Case ") and f" — {g} ·" in line) for g in GROUPS}
    print(PACKET)
    print(json.dumps(sizes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
