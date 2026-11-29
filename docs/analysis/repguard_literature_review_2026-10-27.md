# RepGuard — Literature Review

**Status:** working draft for the thesis chapter *Related Work*, 27 October 2026.
**Scope of the search:** papers from August 2023 to 26 October 2026.
**Sources used:** the eight papers stored as full text in `docs/paper/`, the prior-art screens already recorded in `docs/analysis/` (`repguard_6_week_research_plan.md` §2 and §21, `repguard_a_conference_strategy_2026-10-07.md`, `repguard_research_gap_2026-10-19.md`, `repguard_method_candidate_2026-10-19.md`), and five fresh arXiv API queries run on 27.10.2026 (reputation/trust in multi-agent systems; LLM-judge reliability; unit-test feedback for code models; label acquisition and selective audit; agent routing and cost).

**Evidence markers used throughout.** Every claim about a cited paper is graded so that a reader can tell how far it can be trusted:

| Marker | Meaning |
|---|---|
| **[FT]** | Full text is in `docs/paper/`; the claim was checked against the PDF. |
| **[AX]** | Bibliographic metadata and abstract retrieved from the arXiv API on 27.10.2026; the claim is restricted to what the abstract states. |
| **[PR]** | Recorded in the project's own prior-art screens but **not** re-verified externally in this pass; must be checked before submission. |

**Queries actually executed on 27.10.2026** (arXiv API, sorted by submission date):
`all:"multi-agent" AND (all:reputation OR all:trust)`,
`all:"LLM-as-a-judge" OR all:"judge reliability"`,
`all:"unit test" AND all:"code generation" AND all:feedback`,
`all:"label acquisition" OR all:"selective audit" OR all:"value of information"`,
`all:routing AND all:"language model" AND all:cost`.
Each returned eight results; the sixteen identifiers already cited by the project were resolved
individually, and one batch of identifiers returned HTTP 400 and is carried as **[PR]**.

> This review exists to protect the thesis, not to decorate it. Its most important output is §6: the list of things this project is **not** allowed to claim.

---

## 1. What problem the literature is being asked about

The thesis studies a narrow object: **how a multi-agent LLM system should turn an imperfect record of past teammate performance into influence over a present decision**. Four quantities recur in every thread below.

- A **history** is a set of episodes `h = (q, y, x, F)`: question, answer, task metadata, observed feedback.
- **True correctness** `z` is never observed; only `F` is. This is the origin of every difficulty.
- **Reputation** is the belief `P(z = 1 | F, x, q*)` for agent `i` on the *current* question `q*` — a posterior, not a single number.
- **Transferability** `τ(h, q*) ∈ [0,1]` states how much an old episode is evidence about the present task.

Two distinctions organise the whole review, and both are frequently collapsed in prior work:

1. **Reliability vs relevance.** Whether the old outcome was judged correctly (Q) is a different question from whether that outcome is evidence about *this* task (T). This project calls the pair the Q×T grid.
2. **Credential vs evidence.** A label such as "tests passed" is a *credential*: it rules some failures out and says little about success. Treating it as *evidence* of correctness is the error that §4.5 calls **censored feedback**.

---

## 2. Thread A — Expertise present is not expertise used

**Established.** Multi-agent LLM teams do not automatically exploit a competent member. Pappu et al. **[FT]** show that freely interacting teams can under-perform their best member, because coordination dynamics decide whose answer survives, not capability alone. The failure is in aggregation, not in any single agent.

**Recent additions.** Sarker et al. **[AX]** report a *trust–agreement gap* in repeated multi-party negotiation: LLM agents can form reasonable trust estimates from prior interactions and still fail to convert them into better agreements. Tritthart & Zehle **[AX]** attack the same wedge from the credit side — a single task score cannot reveal which agents helped, so they attribute credit across execution traces to search team topologies.

**What remains open.** Both papers measure trust or credit at the level of *the team*, and neither reports a controlled manipulation of *feedback quality*: what happens to the trust–decision link when the historical labels themselves are wrong, partial, or merely credentialised. Our 18,064-answer grid is built to answer exactly that, and it finds the same asymmetry they describe: calibration moves, decisions do not (`+0.02 pp`, CI [−0.04, +0.10]; identical agent ranking in 129 of 129 cells).

---

## 3. Thread B — Historical credibility and reputation scoring

**Established.** Aggregating historical credibility is a well-formed problem with published solutions. Ebrahimi et al. **[FT]** weight agent contributions by a credibility score learned from past agreement with the majority, and show it degrades gracefully under adversarial peers. MiniRep **[AX]** fuses history with present-risk signals and limits the influence of correlated agreement. DREvo **[AX]** treats historical experience itself as something to be *recalibrated* before it is distilled into a harness.

**What these works assume.** That the feedback attached to a historical episode is a usable observation of correctness. Credibility scoring in particular relies on *agreement*, which is a proxy for correctness that fails precisely when the majority is confidently wrong — a case our judge experiments reproduce (§4.5).

**What remains open.** None of them models the case where the label is informative only in one direction, nor separates "the evaluator was unreliable" from "the episode is irrelevant". The measurement contribution of this project (HistRepEval) exists because that separation has no standard evaluation protocol.

---

## 4. Thread C — Skill conditioning and cross-skill transfer

**Established.** Xia & Wang **[FT]** characterise skill-conditional reputation in agent swarms: reputation per skill, evidence borrowing when a skill is data-poor, and the corresponding **laundering attack** — farm evidence in a cheap skill, spend it in an expensive one. They also motivate the zero-evidence gate, which is the baseline our ECRT ablation is measured against.

**What this thread settles for us.** Skill conditioning and laundering are **not** novelties. Any contribution must be narrower than "reputation per skill".

**What remains open.** The paper's transfer model is a *taxonomy*, not an estimate: skills are related or not, by construction. The empirical question — how much of the observed transfer is real, and how much is the taxonomy's assumption — is untested there and is what our `same / related / unrelated` strata were designed to expose. On our data the answer was sobering: only one specialist survived a paired confirmation gate (Qwen3 8B on physics, +13.39 pp, CI [+7.48, +19.29]).

---

## 5. Thread D — When the channel itself lies

**Established.** Tool and judge feedback is untrusted infrastructure, not ground truth. Trust No Tool **[FT]** shows that an agent's trajectory trust must be maintained under adversarial tool responses; SentinelNet **[FT]** detects malicious agents dynamically through credit-based threat detection; CogTrust **[PR]** adds time-decayed trust. On the evaluator side, Choi et al. **[AX]** show LLM judges are systematically too generous when no reference answer exists — the false-positive regime our own judge pilot hit.

**Where this leaves us.** Reliability estimation is well studied *as a defence*: detect the liar, discount the bad tool, decay the stale agent. What is not studied is reliability estimation when **nobody is lying** and the channel is simply *partial* — when a verifier reports one bit that is true but insufficient. That is the next thread, and it is where this thesis lives.

---

## 6. Thread E — Execution feedback is censored, not merely noisy

This is the thread that changed the project's direction in the last month, and the one a reviewer will use to test whether we have read the field.

**Established (evaluation).** EvalPlus **[FT]** demonstrates that unit tests which pass are not proof of correctness: augmented test suites change model rankings, because the base suite under-detects wrong code. The claim "passing tests ≠ correct" is therefore **prior work**, not ours.

**Established (training).** ExecuCritic **[AX]** makes the same observation from the reward side: reducing a program to one pass/fail bit creates a hard credit-assignment problem, so it trains a critic on the same execution rollouts and *calibrates it against execution*. Li et al. **[AX]** study the standard remedy — a pass-*rate* reward — and report that it relieves sparsity, yet a consistent pattern across base models and algorithms argues against treating a partial pass as a partial success. Nechnech et al. **[AX]** push the granularity down to function level with automatically generated tests.

**The formal consequence this project adopts.** Let `B = 1` mean the basic tests pass and `F = 1` mean the full suite passes. Then `B = 0 ⇒ F = 0`, but `B = 1 ⇏ F = 1`. The label is informative in one direction only. The quantity worth estimating is therefore **conditional**:

```
P(F = 1 | B = 1, agent, task, verification state)   ≠   P(F = 1 | agent)
```

Two consequences follow that no paper above draws for *reputation*. First, auditing a `B = 0` case cannot teach anything: it is a label bought for a known answer. Second, an agent with many public-test failures can still be the most reliable one among survivors — a mechanism that can reorder a team rather than merely shave a calibration score.

**What remains open.** Whether that mechanism actually appears in a realistic pool is an empirical question, and it is exactly next week's pre-registered gate in this project. No paper found in this search measures it.

---

## 7. Thread F — Auditing under a label budget

A reputation system that must *buy* labels lives or dies on where it spends them. The theory here is mature, and it is the second place where our framing must be modest.

**Established.** Selective auditing with a confidence score and an expert fallback is analysed by Gibbs et al. **[AX]**, who give the accept-versus-consult rule a statistical guarantee — this is the closest formalisation of "spend the audit where the decision is uncertain". DIVA **[AX]** reaches the same conclusion behaviourally: LLMs waste checks on evidence that cannot change their decision, and a decision-informed value-of-information rule fixes it. Wang et al. **[AX]** make verification *action-conditioned*: the same remembered fact may be safe to act on in a routine case and must be re-verified before a valuable one — the cleanest statement of "verification state" as a first-class variable. Chu et al. **[AX]** benchmark whether models translate partner evidence into *calibrated reliance* at all. On the statistical side, Ao et al. **[AX]** and the generative-proxy line **[AX]** reduce the number of expensive labels needed for best-arm identification, and Active Statistical Inference **[PR]** generalises inference with actively acquired labels.

**What this costs us.** "Audit the cases that can change the decision" is **not** a novelty. It is a consequence of established decision theory that our project independently re-derived from a failed experiment. The defensible residue is specific: *auditing when the certification signal is censored* — the budget problem of §6 is not the budget problem of §7, because the value of a label depends on a conditional probability that the channel itself cannot report.

---

## 8. Thread G — Selection interfaces, routing and evaluation protocols

**Two hard results we must respect.**

1. *Selection is not free.* Ma et al. **[AX]** name the **hidden interface tax**: a correct answer can sit in the candidate pool and still go unselected because it is unparseable or misaligned with what the selector expects. Our Study 3 is an instance: the same stored outputs score 15/24 under one reading convention and 20/24 under a corrected one, with zero new model calls. We measured the tax; they named it first.
2. *Routers are crowded.* LLMRouterBench **[PR]** already spans >400K instances and 33 models and reports that many routers do not reliably beat the best single model; RouteLLM and R2-Router **[PR]** cover cost–quality prompt routing; EvoRouter **[AX]** searches multi-agent configurations under sparse execution reward. "A better router" is not an available contribution.

**Consequence for HistRepEval.** The evaluation protocol cannot be another routing-accuracy table. Its defensible axis is the one this review keeps returning to: **provenance and censoring of the feedback**, the cost of acquiring labels, and whether the resulting reputation changes a *decision* rather than a score.

---

## 9. Comparison table

Attributes: what is trusted · feedback source · assumes ground truth · task conditioning · uncertainty kept · censoring modelled · audit budget · decision-level endpoint.

| Work | Object trusted | Feedback source | Assumes GT | Task-cond. | Uncertainty | Censoring | Audit budget | Decision endpoint |
|---|---|---|---|---|---|---|---|---|
| Ebrahimi et al. 2025 **[FT]** | agent answer | majority agreement | partly | no | no | no | no | accuracy vs attackers |
| Xia & Wang 2026 **[FT]** | agent × skill | verified outcomes | **yes** | skill taxonomy | shrinkage | no | no | accuracy, laundering |
| MiniRep 2026 **[AX]** | debate answer | history + risk | partly | no | limited | no | no | debate accuracy |
| Pappu et al. 2026 **[FT]** | team member | task outcomes | yes | no | no | no | no | team vs best member |
| Trust No Tool 2026 **[FT]** | tool output | trajectory evidence | no | no | yes | no | no | task success, attack |
| SentinelNet 2026 **[FT]** | agent | behaviour credit | mixed | no | no | no | no | detection quality |
| DREvo 2026 **[AX]** | harness experience | distilled history | yes | no | no | no | no | task score |
| Choi et al. 2026 **[AX]** | judge verdict | no reference | **no** | no | calibration | no | yes | verdict accuracy |
| EvalPlus 2023 **[FT]** | program | unit tests | oracle suite | no | no | **partly** | no | pass@k |
| ExecuCritic 2026 **[AX]** | critic vs execution | execution rollouts | oracle | no | **calibrated** | **yes** | no | RL reward |
| Li et al. 2026 **[AX]** | pass-rate reward | unit tests | oracle | no | no | **yes** | no | pass@1 |
| Gibbs et al. 2026 **[AX]** | AI decision | human audit | purchased | no | confidence | no | **yes** | accept/consult |
| DIVA 2026 **[AX]** | information check | lookup | no | no | VOI | no | **yes** | decision value |
| Wang et al. 2026 **[AX]** | memory premise | re-verification | purchased | **action-cond.** | no | no | **yes** | harm avoided |
| Chu et al. 2026 **[AX]** | partner | evidence stream | no | no | **calibrated trust** | no | no | reliance policy |
| Ao et al. 2026 **[AX]** | arm | LLM judge + human | purchased | no | **BAI** | no | **yes** | best arm |
| Ma et al. 2026 **[AX]** | candidate | none | no | no | no | no | no | selection rate |
| EvoRouter 2026 **[AX]** | configuration | execution reward | mixed | no | no | no | no | cost–quality |
| **RepGuard (this work)** | agent × task | **censored** verification | **no** | Q×T strata | Beta posterior | **yes** | **yes** | decision change |

The empty column pattern is the argument: *censoring* and *audit budget* are each studied, **never together**, and never inside a reputation/transfer framework.

---

## 10. What the literature leaves open — four assumptions nobody tests

1. **That feedback quality and task relevance are separable and both matter.** Skill-conditioned work varies relevance with a taxonomy and holds feedback fixed; feedback-security work varies reliability and holds the task fixed. Our Q×T grid varies both, and finds they act on *calibration* but barely on *decisions* — a dissociation that no table above reports.
2. **That a partial verifier can be turned into a reputation.** Everyone either has ground truth (RL, EvalPlus) or explicitly avoids it (Trust No Tool). Nobody estimates `P(F=1 | B=1, agent, task)` from survivors.
3. **That an action bank can be short of headroom.** The routing literature assumes candidates differ; composition work assumes merges can rescue. We measured a bank where four independent interventions collapse onto six identical answers (oracle over them also six), and a second family that contributes **zero** unique successes (union 20 = best fixed 20).
4. **That a correct answer can be unselectable for interface reasons.** Ma et al. name it; we quantified it end-to-end: 15/24 → 20/24 on the same stored outputs, with zero new calls, after fixing the reading convention.

## 11. Positioning statement (falsifiable)

> Historical teammate reputation under imperfect feedback is limited less by the estimator than by **what the feedback channel can certify**. When verification is one-directional (a pass rules out failure but does not certify success) and the action bank has saturated, no reputation rule can improve decisions; the useful object of study becomes the *conditional* reliability of the channel and the *decision value* of the next audit.

This is deliberately weaker than the project's original claim (ECRT beats skill-conditioned baselines) and deliberately stronger than "we tried and it did not work", because it predicts a regime: give the channel a nested structure (basic vs extended suites), and a conditional reputation model should beat both raw pass/fail reputation and a contextual action-value learner holding the same information. Next week's gate tests exactly that, and is written to fail fast.

## 12. What we may not claim (prior-art boundary)

- ❌ "Passing tests is not proof of correctness" — EvalPlus **[FT]**, 2023.
- ❌ Multi-agent generation with iterative testing — AgentCoder **[FT]**, CANDOR **[FT]**.
- ❌ Skill-conditional reputation, evidence borrowing, zero-evidence gate, laundering — Xia & Wang **[FT]**.
- ❌ Credibility scoring from historical agreement — Ebrahimi et al. **[FT]**.
- ❌ Malicious-agent detection, dynamic or time-decayed trust — SentinelNet **[FT]**, CogTrust **[PR]**.
- ❌ Audit where the decision is uncertain; action-conditioned verification; VOI-based information seeking — Gibbs **[AX]**, Wang **[AX]**, DIVA **[AX]**, Ao **[AX]**.
- ❌ Calibrating a critic against execution feedback — ExecuCritic **[AX]**.
- ❌ Naming the interface/unselectability phenomenon — Ma et al. **[AX]**.
- ❌ "Our router beats the best single model" — LLMRouterBench **[PR]** already reports that this is hard to establish.
- ❌ Any of our own numbers as a method win until the corresponding gate passes: `+0.02 pp`, `20/24`, `17/24` are diagnostics, not results (`research_ops/paper_claims.md`).

## 13. How the review shaped the implementation

Each thread has a corresponding artefact in the repository; the review is not ornamental.

| Thread | Design decision it forced | Artefact |
|---|---|---|
| A, B | Weight influence, not accuracy; keep uncertainty in the score | `src/repguard/reputation/` (Beta posteriors, zero-evidence gate) |
| C | Keep skill conditioning as a **baseline**, not a contribution | baselines: global / skill / cross-skill borrowing |
| D | Treat judge feedback as weak evidence with estimated sensitivity | judge calibration split in `results/real_week5_*` |
| E | Model `B` and `F` separately; audit only survivors | `docs/analysis/repguard_research_decision_2026-10-20.md`, EvalPlus inventory in `docs/analysis/prepare_evalplus_source_inventory.py` |
| F | Count the audit budget in revealed labels, not wall-clock | protocol sections in `repguard_research_cycle_03_2026-10-20.md` |
| G | Report decision-level endpoints (changed answers, regret), not only Brier | `thesis_pilot/` analyses, `docs/analysis/repguard_week3_real_report.md` |

## 14. Verification backlog before submission

1. Re-verify every **[PR]** entry against the actual paper (MERIT, C3, GCJR, Repair-or-Resample, STAR, RLCascadeRouter, CogTrust, LLMRouterBench, RouteLLM, R2-Router, Active Statistical Inference).
2. For each **[AX]** entry, read the full text before quoting any *number*; this draft quotes only abstracts.
3. Decide the citation style (IEEE vs ACL) and move the list below into `references.bib` — a starter file is at `docs/analysis/repguard_references_2026-10-27.bib`.
4. Add the second benchmark (AppWorld or EvalPlus results) to the comparison table once the gate runs, so the table has a row with real decision-level numbers.

---

## References

*Markers: [FT] full text in repo · [AX] metadata verified 27.10.2026 · [PR] project-recorded, to verify.*

**Reputation, trust, expert leveraging**

- R1. **[FT]** Ebrahimi, S., Dehghankar, M., Asudeh, A. *An Adversary-Resistant Multi-Agent LLM System via Credibility Scoring.* IJCNLP-AACL 2025, 1676–1693.
- R2. **[FT]** Xia, Y., Wang, T. *When Should Agent Trust Be Conditional? Characterizing and Attacking Skill-Conditional Reputation in Agent Swarms.* arXiv:2606.14200, 2026.
- R3. **[AX]** *MiniRep: Robust Reputation-Based Aggregation for Multi-Agent Debate.* arXiv:2609.39297, 2026-09-30.
- R4. **[AX]** Sarker, A., Choudhury, M., Mahmud, S. *Knowing Whom to Trust is not Enough: The Trust–Agreement Gap in Repeated Multi-Party LLM Negotiation.* arXiv:2610.31971, 2026-10-22.
- R5. **[AX]** Tritthart, F., Zehle, T. *Credit Where Credit Is Due: Contrastive Attribution Topology Search for Multi-Agent Systems.* arXiv:2610.29292, 2026-10-21.
- R6. **[FT]** Pappu, A., El, B., Cao, H., et al. *Multi-Agent Teams Hold Experts Back.* arXiv:2602.01011, 2026.
- R7. **[AX]** Guo, H., Shi, W., Chen, Z., et al. *DREvo: Distilling Recalibrated Historical Experience for Harness Self-Evolution.* arXiv:2607.26722, 2026-07-29.
- R8. **[PR]** Wang, J., et al. *CogTrust: Cognitive Logic-Based Framework for Dynamic Trust Evaluation in Multi-Agent Systems.* Expert Systems with Applications 313, 131535 (2026). doi:10.1016/j.eswa.2026.131535.

**Untrusted feedback and judge reliability**

- R9. **[FT]** Yan, L., Li, R., Han, X., et al. *Trust No Tool: Evaluating and Defending LLM Agents under Untrusted Tool Feedback.* arXiv:2605.17453, 2026.
- R10. **[FT]** Feng, Y., Pan, X. *SentinelNet: Safeguarding Multi-Agent Collaboration Through Credit-Based Dynamic Threat Detection.* WWW 2026. doi:10.1145/3774904.3792462 (arXiv:2510.16219).
- R11. **[AX]** Choi, H., et al. *LLM Judges Can Be Too Generous When There Is No Reference Answer.* arXiv:2607.12885, 2026-07-14.
- R12. **[AX]** Choi, H., Kuai, C., Li, Z. *From Self-Confidence to Statistical Accuracy: Scaling Human-in-the-Loop Evaluation with Direct and LLM-Assisted Auditing.* arXiv:2610.35698, 2026-10-26.
- R13. **[PR]** Liu, Z., et al. *A Survey on the Feedback Mechanism of LLM-based AI Agents.* IJCAI 2025. doi:10.24963/ijcai.2025/1175.

**Execution feedback and censored verification**

- R14. **[FT]** Liu, J., Xia, C. S., Wang, Y., Zhang, L. *Is Your Code Generated by ChatGPT Really Correct? Rigorous Evaluation of Large Language Models for Code Generation* (EvalPlus). NeurIPS 2023. arXiv:2305.01210.
- R15. **[AX]** Cao, J., He, Y. *ExecuCritic: Calibrated Critic Shaping for Code Generation with Verifiable Rewards.* arXiv:2609.16604, 2026-09-15.
- R16. **[AX]** Li, X.-Y., Liu, R.-B., Zhang, Y.-J. *Exploring Pass-Rate Reward in Reinforcement Learning for Code Generation.* arXiv:2605.02944, 2026-05-01.
- R17. **[AX]** Nechnech, I., Kim, S., Seo, J. *Function-Level Execution Feedback for Code Preference Optimization.* arXiv:2608.23632, 2026-08-23.
- R18. **[FT]** Huang, D., Zhang, J. M., Luck, M., Bu, Q., Qing, Y., Cui, H., Guo, J., Sun, Y., Zhang, D., Wu, Q., et al. *AgentCoder: Multi-Agent-based Code Generation with Iterative Testing and Optimisation.* arXiv:2312.13010, 2023.
- R19. **[FT]** *Hallucination to Consensus: Multi-Agent LLMs for End-to-End JUnit Test Generation* (CANDOR). arXiv:2506.02943, 2025.

**Auditing, verification and label budgets**

- R20. **[AX]** Gibbs, I., Han, E. L., Tibshirani, R. J. *Reliable AI-Assisted Decisions via Selective Auditing.* arXiv:2610.31662, 2026-10-22.
- R21. **[AX]** Lee, S., Seo, J., Kang, J. *Not All Information Is Worth Asking For: Decision-Informed Information Seeking with LLMs* (DIVA). arXiv:2610.32181, 2026-10-23.
- R22. **[AX]** Wang, Y., Wang, Y., Zhang, J. *When Is a Memory Safe Enough to Act On? Action-Conditioned Verification for Long-Lived Agents.* arXiv:2610.31446, 2026-10-22.
- R23. **[AX]** Chu, M., Huang, J. *Can LLMs Trust Appropriately? Evaluating Calibrated Reliance on Imperfect Partners.* arXiv:2610.34107, 2026-10-25.
- R24. **[AX]** Ao, et al. *Best Arm Identification with LLM Judges and Limited Human Feedback.* arXiv:2601.21471, 2026-01-29.
- R25. **[AX]** *Best-Arm Identification with Generative Proxy.* arXiv:2607.06879, 2026-07-08.
- R26. **[PR]** Zrnic, T., Candès, E. J. *Active Statistical Inference.* ICML 2024 (PMLR v235).

**Selection, routing and evaluation protocols**

- R27. **[AX]** Ma, Q., Tang, Z., Meng, F. *Correct but Unselectable: The Hidden Interface Tax in Multi-Candidate Reasoning.* arXiv:2610.32235, 2026-10-23.
- R28. **[AX]** Xiao, Y., Zhang, X., Cheng, Y. *EvoRouter: Cost-Efficient Multi-Agent Routing via Insight-Guided On-Policy Distillation.* arXiv:2610.35690, 2026-10-26.
- R29. **[PR]** *LLMRouterBench.* Findings of ACL 2026.
- R30. **[PR]** *RouteLLM.* ICLR 2025; *R2-Router.* ICML 2026 (PMLR v306).

**Repair and failure attribution (design constraints for the action bank)**

- R31. **[AX]** *Diagnosis Before Recovery: Turning Agent Failures into Selective Self-Correction* (DARC). arXiv:2608.11772, 2026-08-12.
- R32. **[AX]** *MoCA-Agent: A Market-of-Claims Code Agent for Financial and Numerical Reasoning.* arXiv:2606.11537, 2026-06-10.
- R33. **[AX]** *CLAIR-Fin: An Adversarial Multi-Agent Framework for Claim-Level Verification and Adaptive Debate.* arXiv:2608.13706, 2026-08-13.
- R34. **[PR]** MERIT (arXiv:2608.05906), C3 (arXiv:2603.06859), GCJR (arXiv:2608.29228), *Repair or Resample?* (arXiv:2608.25920), STAR (arXiv:2605.10057), RLCascadeRouter (arXiv:2608.15817) — all 2026, recorded in `repguard_research_gap_2026-10-19.md`.

**Benchmarks used**

- R35. **[FT]** Wang, Y., Ma, X., Zhang, G., et al. *MMLU-Pro: A More Robust and Challenging Multi-Task Language Understanding Benchmark.* NeurIPS 2024. arXiv:2406.01574.
- R36. **[FT]** Trivedi, H., Khot, T., Hartmann, M., et al. *AppWorld: A Controllable World of Apps and People for Benchmarking Interactive Coding Agents.* ACL 2024. arXiv:2407.18901.
