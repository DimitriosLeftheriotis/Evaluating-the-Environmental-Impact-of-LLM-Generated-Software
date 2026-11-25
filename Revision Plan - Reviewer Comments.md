# Revision Plan: Response to Reviewer Comments

Source: `Reviewer Comments.docx.md` (Reviewer 1: 5 comments, Reviewer 2: 9 comments, Reviewer 3: 10 comments).

Priority legend: **Must** = all reviewers raise it, or the conclusions can't stand without it · **Should** = strongly requested · **Optional** = improves the paper but can be handled in the text.

---

## 1. Summary

The reviewers like the transparent analysis of measurement validity. They do not accept the current conclusions for four reasons:

1. **The measurements can't resolve the differences being reported.** CodeCarbon gives modelled energy that mostly tracks runtime, and only 12 of the 63 cases are long enough to resolve.
2. **Session effects are uncontrolled.** Identical code ran 22% slower in another session, which is larger than many of the reported differences.
3. **Correctness is not a condition of the comparison.** The determinant comparison is invalid, and correctness checks are incomplete and sometimes rely on agreement between models.
4. **There is one generation per model.** That leaves no basis for claims about model behaviour.

All three reviewers raise points 2, 3 and 4 (and point 1 in substance).

**Recommended strategy:** run a focused set of corrective experiments, covering calibration, randomized blocks, a correctness gate, and multiple generations for a subset. Recompute every table on a *correctness-qualified, resolvable* set. Narrow the title, abstract and conclusions to "modelled execution energy of the sampled implementations." Where an experiment isn't feasible, use the narrower text fallbacks in Section 6.

---

## 2. Cross-reviewer concern matrix

| Theme | R1 | R2 | R3 | Priority |
|---|---|---|---|---|
| A. Measurement validity / CodeCarbon resolution / hardware validation | 1 | 3, 4 | 1 | Must |
| B. Session effects (22% gap), randomization, hardware conditions | 2 | 5 | 2, 7 | Must |
| C. Correctness as a gate at all measured sizes | 3 | 6 | 3 | Must |
| D. Determinant and Dinic cases | 3 | 6 | 4 | Must |
| E. Generation vs execution variability | 4 | 2 | 5 | Must |
| F. Input diversity (seeds, graph structures, sort distributions) | — | — | 6 | Should |
| G. Statistics, equivalence, aggregates and weighting | 2 | 3 | 7, 8 | Must |
| H. Scope and framing (modelled execution energy, CO₂e, search cost) | 5 | 9 | 1 | Must |
| I. Model-selection justification | — | 7 | — | Should |
| J. Prompt effects / efficiency-oriented prompts | — | 8 | 9 | Should |
| K. Controlled ablations | — | — | 9 | Optional / Should |
| L. Reproducibility of the released artifacts | — | — | 10 | Must |

---

## 3. Required changes by theme

### A. Measurement validity: Must
*Answers R1.1, R2.4, R3.1 · Sections 3.7, 4.1, 4.3*

- [ ] **Calibrate CodeCarbon.** Run (a) an empty tracked region and (b) fixed-duration workloads (e.g. a busy loop for 0.1, 1, 5, 10, 30 s). Use them to find the fixed overhead and the sampling/resolution floor. Report the minimum duration that gives a reliable estimate.
- [ ] **Raise the signal for short cases.** Rerun representative Class A and B cases with *several calls per tracked interval* (e.g. repeat until the interval is ≥ 10× the floor) and divide by the call count.
- [ ] **Time the functions separately** (`time.perf_counter_ns`) outside CodeCarbon, so runtime and the energy estimate can be compared directly.
- [ ] **Validate against hardware.** Measure a subset (e.g. 4–6 cases from different classes) with Intel RAPL (via `pyRAPL`/`perf`/LIKWID, or HWiNFO on Windows) and/or an external wall meter. Report:
  - the **measurement boundary** (package / DRAM / whole system),
  - the **idle baseline**, and whether it is subtracted,
  - the correlation and the ratio between CodeCarbon and hardware readings.
- [ ] **State the estimation mode clearly.** Say whether CodeCarbon used RAPL or the TDP fallback, how RAM power was modelled, and that the unused GPU adds only idle consumption (Section 4.3).
- [ ] Add a **"resolvable" flag** for every case, based on the calibrated floor. Report non-resolvable cases separately and leave them out of the headline results.

### B. Session and condition confounding: Must
*Answers R1.2, R2.5, R3.2 · Sections 3.3, 4.8.4*

- [ ] **Redesign the protocol as randomized blocks.** Each block (one session) runs *all three implementations* of a case in **randomized, interleaved order**, plus an **identical-code control**: the same implementation run twice under different labels.
- [ ] Run **several independent sessions** (e.g. ≥ 5 blocks on different days or after reboots).
- [ ] **Control the hardware conditions:**
  - pin the process to specific cores (P-cores only on the hybrid CPU), e.g. with `psutil.Process().cpu_affinity()` / `taskset` / `start /affinity`;
  - fix the power plan (High performance), disable turbo or log frequency, keep AC power connected;
  - log CPU temperature, frequency and power settings for each run;
  - close background processes and record the OS and Python versions.
- [ ] **Explain or bound the 22% gap** (83.87 s vs 102.57 s). Show that the identical-code control now agrees within a stated tolerance, or report the residual between-session variance.
- [ ] Analyse with **block-aware statistics**: a mixed-effects model with session as a random effect, or paired within-block ratios with bootstrap CIs over blocks.

### C. Correctness as a gate: Must
*Answers R1.3, R2.6, R3.3 · Sections 3.2, 5.7.1*

- [ ] Validate **every timed input size** (small, medium and **largest**) against **independent references** with **explicit numerical tolerances**:
  - Matrix multiplication / Strassen: compare with `numpy` (`np.allclose`, stated rtol/atol).
  - LU: reconstruction residual `‖PA − LU‖ / ‖A‖ < tol`, plus the structure of L and U.
  - MST: total weight equals the `networkx`/`scipy` reference, the result is a spanning tree, edge count = n − 1.
  - Max flow (Dinic): flow conservation, capacity feasibility, and value = min-cut (certificate), compared with `networkx`.
  - SCC (Tarjan): the partition equals the `networkx.strongly_connected_components` result.
  - Shortest paths: compare distances with a reference.
  - Optimal BST: the cost equals the reference DP.
  - Sorting: output equals `sorted(input)`, and it is a permutation of the input.
- [ ] **Stop using agreement between models as an oracle.**
- [ ] Record the **completion status** (completed / timeout / exception / incorrect) for each case and run.
- [ ] Add the **largest-size correctness results** that Section 5.7.1 says are still to be documented.
- [ ] Rule: **only correct and resolvable cases enter the primary comparison.** Report failures in a separate table.

### D. Determinant and Dinic cases: Must
*Answers R1.3, R2.6, R3.4 · Tables 5–9*

- [ ] **Take the determinant out of the primary efficiency comparison**, including Tables 5–9, the significance counts, the robust wins and the headline totals.
- [ ] Keep the original determinant results as a **failure-analysis subsection** (an integer-oriented prompt run on floating-point inputs).
- [ ] Optionally redo the determinant correctly: a **compatible prompt** with a **sign/log-determinant interface** (like `np.linalg.slogdet`) or **scaled inputs** that avoid overflow, checked against an independent numerical reference.
- [ ] Remove the claim that Claude's `inf` at n = 1024 is a valid determinant. Report it as overflow or not verified.
- [ ] **Dinic:** make the input domain match the prompt (integer capacities, directed graph, source and sink as specified).

### E. Generation vs execution variability: Must
*Answers R1.4, R2.2, R3.5 · Sections 5.3, 5.6*

- [ ] For a **representative subset** of algorithms (e.g. 4–6 covering the classes), sample **k independent completions per model** (e.g. k = 5, fresh chat each time, same prompt, recorded date and model version).
- [ ] Measure each completion under the new protocol. **Decompose the variance** into between-model, between-generation (within model) and between-execution (within artifact).
- [ ] Report **how often rankings hold across generations** (e.g. the share of generation triples with the same winner; Kendall's τ).
- [ ] **Narrow the claims.** Rewrite the statements in §5.3 ("energy efficiency is not provided by default") and §5.6 ("choosing an assistant is a weak lever"), and the claim that implementation choices matter more than model choice, so they refer to the **sampled implementations** unless the multi-generation data supports them.

### F. Input diversity: Should
*Answers R3.6*

- [ ] Use **several independently generated inputs (seeds) at each size**, e.g. 5 seeds.
- [ ] Graph algorithms: add **sparse** graphs, **directed** graphs, and graphs with **multiple SCCs**, so Tarjan doesn't always return a single component, alongside the current dense undirected positive-weight graph.
- [ ] Sorting: vary the **input order** (random, sorted, reverse, nearly sorted) and the **key distribution** (uniform, many duplicates).
- [ ] If this can't be done, **narrow the claims about algorithm families and size effects** to the single input tested.

### G. Statistics and aggregates: Must
*Answers R1.2, R2.3, R3.7, R3.8 · Tables 8–9*

- [ ] Report **relative effects (ratios) with confidence intervals** computed over independent blocks, not over consecutive runs.
- [ ] Note that Welch and Mann–Whitney assume independent observations. Use block-aware methods (see B).
- [ ] **Recompute the Holm correction, significance counts and win counts** after the correctness and resolvability exclusions.
- [ ] **Equivalence:** don't read non-significance as equivalence. Define a justified **equivalence margin** (e.g. ±5%, based on the identical-code control variance) and use **TOST**, or drop "practically indistinguishable" (the totals within 2%).
- [ ] **Aggregates:**
  - present the **qualified results first**, with the full 63-case totals as secondary or in the appendix;
  - state the **weighting** explicitly. Strassen and bubble sort each count twice (two sizes), so add an **algorithm-balanced** sensitivity analysis;
  - Table 9: say that the graph family is represented only by Dinic and sorting only by bubble sort, and **don't present the family scores as representative** of the whole family;
  - explain how to read the totals versus the geometric-mean scores.

### H. Scope and framing: Must
*Answers R1.5, R2.9, R3.1 · Title, Abstract, RQs, Conclusions*

- [ ] Say **"modelled execution energy"** (or similar) in the **title and abstract**.
- [ ] State that **CO₂e = energy × a fixed carbon intensity**, so it gives **no independent comparison**. Report it once, as a conversion only.
- [ ] Separate **execution-time differences** from **actual energy savings** throughout the conclusions. With modelled power, energy differences are mostly runtime differences.
- [ ] Separate the **cost of finding** an efficient implementation (LLM inference, multiple generations, prompt iteration) from the **cost of running** it. Cite *Swift Sampler: Efficient Learning of Sampler by 10 Parameters* (NeurIPS 2024) as the parallel R1 suggests. Optionally give a break-even estimate (how many executions offset the generation cost).
- [ ] If hardware validation (A) is not done, **reframe the paper as a methodological case study of runtime-based energy estimation** (R3.1 alternative) and change the title and RQs to match.

### I. Model-selection justification: Should
*Answers R2.7 · Section 3 (Methodology), Related Work*

- [ ] Justify the choice of models, versions and tiers (free vs paid; release dates; what users actually use), and list exact model IDs and access dates.
- [ ] Discuss how **architecture, alignment strategy and training objectives** may affect the quality of generated code, and acknowledge that comparing different generations and tiers is a limitation.
- [ ] Cite *"Mapping the LLM landscape: A cross-family survey of architectures, alignment methods, and benchmark performance."*

### J. Prompt effects: Should
*Answers R2.8, R3.9 · Section 3, Appendix A*

- [ ] Add an **efficiency-oriented prompt** condition (e.g. "write the most time- and energy-efficient Python implementation") for a subset, and compare it with the baseline prompts.
- [ ] In the text, separate **limits set by the prompt** from **choices the model made**.
- [ ] **Appendix A / Strassen:** the prompt asks for seven multiplications on 2 × 2 subproblems but **doesn't forbid a crossover** to standard multiplication. Remove the claim that scalar recursion is "literally required" and explain how the prompt was interpreted.

### K. Controlled ablations: Optional / Should
*Answers R3.9 · Section 5 (Discussion)*

Benchmark modified versions under the corrected protocol to measure the effects that code inspection currently explains only qualitatively:
- [ ] local accumulators vs repeated indexing;
- [ ] loop-invariant indexing hoisted vs not hoisted;
- [ ] residual-graph representation (adjacency list vs matrix vs dict) for Dinic;
- [ ] **Strassen cut-off** sweep (e.g. 16, 32, 64, 128);
- [ ] **Knuth's optimization** for the optimal BST vs plain O(n³) DP, plus an **optimized OBST reference**.

### L. Reproducibility artifacts: Must
*Answers R3.10 · Section 3.6.1, Algorithm 1, repository*

- [ ] Release the **per-run Welch / Mann–Whitney (and new block-aware) statistics script** announced in Section 3.6.1. At present `process_emissions.py` only aggregates medians and `generate_plots.py` only plots them.
- [ ] **Reconcile input copying with Algorithm 1.** Make a fresh input copy *outside* the tracked region for every run. Currently the sorting and matrix runners reuse loaded objects, and some bubble-sort functions copy internally.
- [ ] **Audit for input mutation.** Assert that the input is unchanged after each call, or always pass a copy.
- [ ] Release the **exact environment** (`requirements.txt`/lock file with versions, Python version, CodeCarbon config, OS and power settings), the **raw logs**, and **one command or script** that regenerates every table, figure and statistical decision in the paper from the raw logs.
- [ ] Release the **exact prompts and all generated code**, including the new multiple generations, with timestamps and model IDs.

---

## 4. Per-comment checklist (basis for the response letter)

### Reviewer 1
- [ ] **R1.1** Calibrate CodeCarbon resolution, multi-call intervals, separate runtime, hardware validation: Theme A.
- [ ] **R1.2** Randomized blocks across sessions with identical-code controls; block-aware effect sizes and intervals: Themes B, G.
- [ ] **R1.3** Correctness at every size with tolerances; compatible determinant/Dinic domains; exclude incorrect and below-resolution cases from the headline: Themes C, D, A.
- [ ] **R1.4** Separate generation from execution variability with independent completions; implementation-level framing: Theme E.
- [ ] **R1.5** Scope of the CO₂e claims (modelled execution energy) in the title and abstract; finding cost vs running cost; cite Swift Sampler: Theme H.

### Reviewer 2
- [ ] **R2.1** General summary. Acknowledge it and point to the changes below.
- [ ] **R2.2** Multiple independent generations: Theme E.
- [ ] **R2.3** Only 12 of 63 cases are resolvable: calibration and multi-call intervals raise the number of resolvable cases (Theme A); qualified-set analysis (Theme G).
- [ ] **R2.4** Hardware-based validation, especially for short runs: Theme A.
- [ ] **R2.5** Single machine, 22% gap, randomization, hardware conditions: Theme B. Acknowledge the single-machine limitation; optionally add a second machine.
- [ ] **R2.6** Exclude or separately evaluate incorrect implementations: Themes C, D.
- [ ] **R2.7** Justify the model selection; architecture and alignment discussion; cite the LLM-landscape survey: Theme I.
- [ ] **R2.8** Efficiency-oriented prompt experiment: Theme J.
- [ ] **R2.9** Distinguish execution-time differences from actual energy savings: Theme H.

### Reviewer 3
- [ ] **R3.1** Align the contribution with what is measured; hardware validation or reframing as a methodological case study; CO₂e adds nothing independent: Themes A, H.
- [ ] **R3.2** 22% gap; randomized/interleaved runs, independent sessions, core pinning, thermal and power logging, identical-code controls: Theme B.
- [ ] **R3.3** Correctness at all sizes with independent references and certificates; completion status; largest-size results (§5.7.1): Theme C.
- [ ] **R3.4** Exclude the determinant from the primary comparison; recompute; slogdet or scaled inputs; the `inf` at n = 1024 is not verified: Theme D.
- [ ] **R3.5** Multiple generations, or restrict the §5.3/§5.6 claims to the sampled implementations: Theme E.
- [ ] **R3.6** Multiple inputs and seeds; sparse, directed and multi-SCC graphs; sort distributions; or narrow the claims: Theme F.
- [ ] **R3.7** Significance vs reproducibility vs equivalence; CIs over blocks; equivalence margin; recompute Holm and the wins: Theme G.
- [ ] **R3.8** Qualified results first; explicit weighting; algorithm-balanced sensitivity; caveats on family scores in Table 9: Theme G.
- [ ] **R3.9** Controlled ablations; Knuth's rule; Strassen cut-offs; optimized OBST; Appendix A wording: Themes K, J.
- [ ] **R3.10** Release the statistics script; fix input copying and timing boundaries; mutation audit; full reproduction pipeline: Theme L.

---

## 5. Suggested execution order

1. **Correctness harness** (Theme C) and **CodeCarbon calibration** (Theme A). These decide which cases qualify.
2. **New measurement protocol:** randomized blocks, identical-code controls, core pinning, condition logging (Theme B), and the input-copy and mutation fixes (Theme L).
3. **Hardware validation** with RAPL or a wall meter on a subset (Theme A).
4. **Rerun the qualified cases** under the new protocol.
5. **Extensions:** multiple generations (E), input seeds and structures (F), efficiency-oriented prompts (J), the corrected determinant (D).
6. **Ablations** (K), if time allows.
7. **Recompute all statistics and tables** on the qualified set, with block-aware CIs, TOST, the recomputed Holm correction and the weighting sensitivity analysis (G).
8. **Rewrite** the title, abstract, RQs, discussion and conclusions with the narrowed scope (H), and add the model-selection text and citations (I).
9. **Release the artifacts** and the reproduction script (L). **Draft the response letter** from the Section 4 checklist.

---

## 6. Text-only fallbacks (if an experiment isn't feasible)

| Experiment not done | Narrower wording / mitigation |
|---|---|
| Hardware validation (A) | Reframe as "a methodological case study of runtime-based (modelled) energy estimation"; state that no claims about actual power draw are made. |
| Multiple generations (E) | Make all model-level claims refer to "the sampled implementation for each model"; drop "choosing an assistant is a weak lever" and "efficiency is not provided by default" as general claims. |
| Input diversity (F) | Limit graph and sorting conclusions to "dense undirected positive-weight graphs" and "uniformly random inputs"; drop family-level generalizations. |
| Equivalence testing (G) | Replace "practically indistinguishable" with "no statistically significant difference was detected." |
| Efficiency prompts (J) | Add a limitation saying the results reflect the given prompts, which constrained algorithmic choices. |
| Ablations (K) | Present the code-inspection explanations as *hypotheses* rather than measured causes. |
| Second machine (B) | State the single-machine limitation explicitly and report the identical-code control variance as a bound on session effects. |

**Not optional even without new experiments:** excluding the determinant from the primary comparison (D), recomputing the aggregates on the qualified set (G), the framing changes (H), and the reproducibility fixes (L).
