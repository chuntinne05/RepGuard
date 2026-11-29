"""Unit tests for the false-pass case packet (rubric 2026-11-29).

Toy pools only: the packet itself is written by
`python -m thesis_pilot.false_pass_cases` (run once, after review).
"""

from __future__ import annotations

import copy
import hashlib
import random
from pathlib import Path

import pytest
from thesis_pilot import false_pass_cases as fpc


def _cell(i: int, d: float, fp: int = 1) -> dict:
    return {"model": f"m{i % 5}", "task": f"HumanEval/{i}", "fp": fp, "d": d,
            "frac": 1.0, "n_base": 5, "loglen": 1.0}


def _pool() -> list[dict]:
    """40 false-pass cells: 20 with d > 0 (largest is 0.50) and 20 with d == 0."""
    cells = [_cell(i, (i + 1) / 40 if i < 20 else 0.0) for i in range(40)]
    return cells + [_cell(40, 0.9, fp=0)]  # non-false-pass: must never be selected


def test_rubric_hash_is_locked() -> None:
    fpc.check_rubric()  # raises SystemExit if the rubric changed after lock


def test_case_key_is_deterministic_and_distinct() -> None:
    assert fpc.case_key("codegen-2b", "HumanEval/12") == fpc.case_key("codegen-2b", "HumanEval/12")
    assert fpc.case_key("a", "T/1") != fpc.case_key("b", "T/1")
    assert fpc.case_key("a", "T/1") != fpc.case_key("a", "T/2")
    assert fpc.case_key("a", "T/1") == hashlib.sha256(b"case|a|T/1").hexdigest()
    assert len(fpc.case_key("a", "T/1")) == 64


def test_norm_matches_the_runner_convention() -> None:
    assert fpc.norm(1) == "1"
    assert fpc.norm(1.0) == "1.0"  # runner keeps repr(round(x, 6)) for floats
    assert fpc.norm(2.0000004) == "2.0" == fpc.norm(2.0)  # rounded at 6 dp
    assert fpc.norm(0.1 + 0.2) == "0.3"
    assert fpc.norm(float("nan")) == "nan" and fpc.norm(float("inf")) == "inf"
    assert fpc.norm([1.0, 2]) == "[1.0,2]"  # list order is semantic
    assert fpc.norm((1, "x")) == "(1,'x')"
    assert fpc.norm({3, 1, 2}) == "{1,2,3}"
    assert fpc.norm({"b": 1, "a": [2.0]}) == fpc.norm({"a": [2.0], "b": 1})
    assert fpc.norm({"b": 1, "a": [2.0]}) == "{'a':[2.0],'b':1}"
    assert fpc.norm({"k": {"y": 1, "x": 2}}) == "{'k':{'x':2,'y':1}}"
    assert len(fpc.norm("x" * 6000)) == 5000  # runner caps repr at 5000


def test_select_cases_group_rules() -> None:
    sel = fpc.select_cases(_pool())
    assert {g: len(sel[g]) for g in fpc.GROUPS} == {"G1": 12, "G2": 7, "G3": 6}
    keys = {g: {(c["model"], c["task"]) for c in sel[g]} for g in fpc.GROUPS}
    assert not keys["G1"] & keys["G2"]
    assert not keys["G1"] & keys["G3"]
    assert not keys["G2"] & keys["G3"]
    assert all(c["fp"] == 1 for g in fpc.GROUPS for c in sel[g])
    assert all(c["d"] > 0 for c in sel["G2"])
    assert all(c["d"] == 0 for c in sel["G3"])
    ds = [c["d"] for c in sel["G1"]]
    assert ds == sorted(ds, reverse=True)
    # G1 is exactly the 12 largest d values of the false-pass pool
    fp = [c for c in _pool() if c["fp"] == 1]
    top = sorted((c for c in fp), key=lambda c: -c["d"])[:12]
    assert {c["task"] for c in sel["G1"]} == {c["task"] for c in top}
    # G2/G3 are hash-ordered
    for g in ("G2", "G3"):
        hs = [fpc.case_key(c["model"], c["task"]) for c in sel[g]]
        assert hs == sorted(hs)


def test_select_cases_is_stable_under_shuffling() -> None:
    cells = _pool()
    shuffled = copy.deepcopy(cells)
    random.Random(7).shuffle(shuffled)
    a, b = fpc.select_cases(cells), fpc.select_cases(shuffled)
    for g in fpc.GROUPS:
        assert [(c["model"], c["task"]) for c in a[g]] == [(c["model"], c["task"]) for c in b[g]]


def test_select_cases_reports_shortfall_without_inventing_cases() -> None:
    sel = fpc.select_cases([_cell(i, 0.1) for i in range(5)])
    assert len(sel["G1"]) == 5 and sel["G2"] == [] and sel["G3"] == []


def test_differences_only_differing_indices_and_capped() -> None:
    own = ["1", "2", "3", "4", "5", "6"]
    plural = ["1", "X", "3", "Y", "Z", "W"]
    outs = {("m0", "T/0"): own}
    cell = {"model": "m0", "task": "T/0", "inputs": [10, 11, 12, 13, 14, 15]}
    diffs = fpc.differences(cell, outs, plural)
    assert [d[0] for d in diffs] == [1, 3, 4]  # index 5 is the 4th difference -> dropped
    assert diffs[0] == (1, 11, "2", "X")
    assert all(i < len(own) for i, *_ in diffs)
    assert fpc.differences(cell, outs, own) == []


def test_differences_truncates_outputs_and_inputs() -> None:
    own = ["a" * 300, "keep"]
    plural = ["b" * 300, "keep"]
    cell = {"model": "m", "task": "T", "inputs": [[1] * 400, 0]}
    diffs = fpc.differences(cell, {("m", "T"): own}, plural)
    assert len(diffs) == 1
    idx, value, o, p = diffs[0]
    assert idx == 0 and len(o) == fpc.OUT_CHARS == len(p)
    assert len(str(value)[:fpc.OUT_CHARS]) == fpc.OUT_CHARS


def test_plural_vector_uses_min_on_ties() -> None:
    outs = {"a": ["z", "x"], "b": ["y", "x"], "c": ["z", "q"]}
    # position 0: z appears twice -> z; position 1: x twice -> x
    assert fpc.plural_vector(outs) == ["z", "x"]
    assert fpc.plural_vector({}) == []


def test_render_has_one_heading_per_case_and_the_tally_table() -> None:
    cell = {"model": "codegen-2b", "task": "HumanEval/12", "fp": 1, "d": 0.63,
            "n_base": 7, "prompt": "def f():\n    pass", "solution": "def f():\n    return 1",
            "diff_indices": [17, 23], "diffs": [(17, [1, 2], "1", "None")]}
    cases = {"G1": [cell], "G2": [dict(cell, task="HumanEval/3", d=0.1)],
             "G3": [dict(cell, task="HumanEval/4", d=0.0, diffs=[], diff_indices=[])]}
    text = fpc.render(cases, ["codegen-2b"])
    assert text.count("### Case ") == 3
    assert [line.split("·")[0].strip() for line in text.splitlines()
            if line.startswith("### Case ")] == [
        "### Case 1 — G1", "### Case 2 — G2", "### Case 3 — G3"]
    assert "| | A | B | C | D | E | F |" in text
    assert "| G1 |  |  |  |  |  |  |" in text
    assert "| G3 |  |  |  |  |  |  |" in text
    assert fpc.RUBRIC_SHA in text
    assert "**G1 — `d` high**: 1 case(s)" in text
    assert "**Inputs where this solution differs from the plurality**: 17, 23" in text
    assert "none (`d = 0`)" in text  # the G3 control case
    assert "```python" in text and "def f():" in text


def test_render_truncates_prompt_and_solution() -> None:
    cell = {"model": "m", "task": "T", "fp": 1, "d": 0.5, "n_base": 1,
            "prompt": "p" * (fpc.PROMPT_CHARS + 500),
            "solution": "s" * (fpc.SOLUTION_CHARS + 500), "diffs": [], "diff_indices": []}
    text = fpc.render({"G1": [cell], "G2": [], "G3": []}, ["m"])
    assert "p" * fpc.PROMPT_CHARS in text and "p" * (fpc.PROMPT_CHARS + 1) not in text
    assert "s" * fpc.SOLUTION_CHARS in text and "s" * (fpc.SOLUTION_CHARS + 1) not in text


def test_check_rubric_rejects_a_changed_rubric(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(fpc, "RUBRIC_SHA", "0" * 64)
    with pytest.raises(SystemExit):
        fpc.check_rubric()


def test_write_once_text_refuses_to_change_a_frozen_packet(tmp_path: Path) -> None:
    target = tmp_path / "packet.md"
    fpc.write_once_text(target, "a\n")
    fpc.write_once_text(target, "a\n")  # identical content is a no-op
    assert target.read_text(encoding="utf-8") == "a\n"
    with pytest.raises(SystemExit):
        fpc.write_once_text(target, "b\n")


def test_main_writes_the_packet_and_prints_group_sizes(
        monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
        capsys: pytest.CaptureFixture[str]) -> None:
    target = tmp_path / "packet.md"
    monkeypatch.setattr(fpc, "PACKET", target)
    text = "# x\n### Case 1 — G1 · `T/1` · model `m`\n### Case 2 — G3 · `T/2`\n"
    monkeypatch.setattr(fpc, "build", lambda: text)
    assert fpc.main([]) == 0
    assert target.read_text(encoding="utf-8").startswith("# x")
    out = capsys.readouterr().out
    assert str(target) in out
    assert '{"G1": 1, "G2": 0, "G3": 1}' in out
