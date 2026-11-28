> **Out of date.** See `REVISION_HANDOFF.md` in the repository root for the current status.

# Reviewer points: where each is fixed and what it fixes

This lists all 24 points from the three response letters: what each reviewer asked for, where the fix is, what it fixes, and whether it's finished. **Section 3.8** is where the control experiments are described; their results go in **Table 17** and **Section 4.11**, which are still empty. Every 🟡 below is waiting on one of those runs.

**Status:** ✅ done · 🟡 text done, but a run or your input is still needed · ⬜ nothing to fix

## Reviewer 1 (red)

| # | Point | Where it's fixed | What it fixes | Status |
|---|---|---|---|---|
| 1 | Calibrate CodeCarbon's resolution: empty and fixed-length workloads, multiple calls per tracked interval, hardware check | §2.4, §3.7, §4.2.1–4.2.2, new §4.2.4 + Fig. 1 · `analysis/reanalysis.py` · protocol in §3.8(a),(c), `experiments/run_controls.py calibrate` | Explains *why* short runs give no reading (only runs over ~50 ms are metered), confirmed in the existing logs | 🟡 Explanation done; calibration and hardware runs (a), (c) not run |
| 2 | Session effects: identical code was 22% slower in another session; use randomised blocks with an identical-code control | §3.3, §3.6, §4.6.1, §4.6.3 (Fig. 5), §4.9.4, §5.1, §5.5, §5.7.1 · protocol §3.8(b), `run_controls.py blocks` | States which comparisons span sessions; compares every effect with the 22% gap (only 5 of 33 differences are larger) | 🟡 Block experiment (b) not run |
| 3 | Make correctness a condition of the main comparison; use compatible prompts for determinant and Dinic | §3.2, §3.6, §3.7, new §4.1 + Table 2, Tables 6–10, §4.5–4.9, Appendix A · `validation/validate_all.py`, `references.py`, `results/validation_*.csv` | Every size checked against independent references; determinant removed from the headline numbers | 🟡 3 Strassen n=1024 checks missing; compatible prompts are part of (e) |
| 4 | Separate variation between code generations from variation between runs | Introduction, §3.1, §5.2, §5.3, §5.6, §6 · protocol §3.8(d) | Claims now cover only the sampled implementations, not the models | 🟡 Generation experiment (d) not run |
| 5 | Make clear the CO₂e covers only modelled execution energy; separate the cost of finding code from the cost of running it | New title, Abstract, new scope paragraph in Introduction, §5.3, §5.5, §6 · Swift Sampler reference | Overclaiming in the title and conclusions | ✅ |

## Reviewer 2 (green)

| # | Point | Where it's fixed | What it fixes | Status |
|---|---|---|---|---|
| 1 | General summary | Whole paper reframed as a methodological study | — | ⬜ |
| 2 | Only one generation per model | Introduction, §3.1, §5.2, §5.3, §5.6, §6 · §3.8(d) | Same as R1.4 | 🟡 (d) not run |
| 3 | Only 12 of 63 cases are long enough to estimate | §3.7 (new paragraph), §4.2.4 + Fig. 1, Table 10, §5.7.3 · §3.8(a) | Limitation stated precisely (now 11 of 63, from 9 algorithms), with the mechanism explained | 🟡 Text done; amplification (a) would recover more cases |
| 4 | Validate with hardware measurements | Title, Abstract, RQs, §4.2.4, §5.1, §5.6, §6 · §3.8(c), `run_controls.py --lhm` | Reframed as "modelled" energy; hardware cross-check specified | 🟡 (c) not run |
| 5 | Single machine, different sessions, 22% gap; randomise order | §3.3, §4.6.3, §4.9.4, §5.7.4 · §3.8(b) | Single-machine limitation stated; randomised design specified | 🟡 (b) not run |
| 6 | Exclude the incorrect determinant from rankings | §3.2, §3.6, §4.1, Tables 6–10, §4.5–4.9, §5.2, §6 · `reanalysis.py` | All rankings and totals recomputed without it; it's kept as a separate failure analysis | ✅ |
| 7 | Justify the model selection; discuss architecture, alignment and training objectives | §2.3 (2 new paragraphs), §5.7.4 · `mapping2026` reference | Model choice justified | ✅ (`mapping2026` author list missing, line 1327) |
| 8 | Prompts limited optimisation; add efficiency-oriented prompts | §1.1, Appendix A, §4.9.2, §5.3 · §3.8(e), `experiments/prompts_efficiency/` (21 prompts) | Says which choices the prompts fixed; experiment and prompts ready | 🟡 Needs new LLM answers, then (e) |
| 9 | Separate running-time differences from real energy savings | §4.9.5, §5.1, §5.3, §5.6 (new implication), §6 | Results no longer presented as measured energy savings | ✅ |

## Reviewer 3 (blue)

| # | Point | Where it's fixed | What it fixes | Status |
|---|---|---|---|---|
| 1 | Align the contribution with what is measured; validate against hardware | Title, Abstract, keywords, RQs, contributions, §5.1, §5.7.2, §6 · §3.8(c) | Paper now about *modelled* energy | 🟡 (c) not run |
| 2 | 22% gap between identical kernels; use interleaved or randomised runs | §3.3 (session structure from timestamps), §3.6, §4.6.3, §4.9.4 (possible cause), §5.5, §5.7.1 · §3.8(b) | Gap quantified and compared with every effect | 🟡 (b) not run |
| 3 | Check correctness at every measured size with independent references, not agreement between models | §3.2, new §4.1 + Table 2, §5.7.1 · `validate_all.py`, `references.py` | LU residual, MST, max-flow and SCC certificates; 732 extra inputs | 🟡 3 Strassen n=1024 checks missing |
| 4 | Exclude the determinant, recompute, verify n=1024 | §3.2, §3.6, §4.1, §4.5–4.9, §4.9.1 rewritten, Appendix A · scaled-input check in `validate_all.py --suite determinant` | Statistics recomputed (33 tests); n=1024 verified with scaled inputs; disclosure of Claude's replaced determinant (§3.2) | 🟡 You must say how the replacement was obtained (line 256) |
| 5 | Conclusions still talk about model behaviour; sample multiple generations | Introduction, §3.1, §5.2, §5.3 (retitled), §5.6, §6 · §3.8(d) | Claims restricted to the sampled implementations | 🟡 (d) not run |
| 6 | One fixed input per size; Tarjan finds a single component | §3.2, §4.1, §4.8 (Table 10), §5.1, §5.7.4 · §3.8(g), `results/validation_extended.csv` | Correctness holds on sparse, directed, multi-SCC and other inputs; family-level claims narrowed | 🟡 Timing across inputs (g) not run |
| 7 | Separate significance from reproducibility and equivalence | §2.5, §3.5, §3.6, §4.6, §4.7, Tables 7–9, Fig. 5, §5.1, §5.2, §5.5, §5.7.3, §6 · `reanalysis.py` (bootstrap, TOST) | Effect sizes with CIs; 14 pairs equivalent within ±5% | ✅ With existing data (block-based CIs need (b)) |
| 8 | Aggregates need a valid set of cases and explicit weighting | §3.5, §4.7, §4.8, Tables 9 and 10 · `reanalysis.py` | Qualified results first; case- and algorithm-balanced scores; leave-one-algorithm-out | ✅ |
| 9 | Ablations: accumulators, hoisting, Dinic representation, Strassen cut-off, Knuth | §3.2, §4.9.2–4.9.5, §5.3, §6 · §3.8(f), `experiments/variants.py` | Explanations now labelled as untested; variants coded | 🟡 (f) not run |
| 10 | Released code must reproduce the analysis; Algorithm 1 doesn't match the runners | Algorithm 1 corrected, §3.2, §3.3, §3.6, §4.1, Data Availability · `reanalysis.py`, `make_figures.py`, input-mutation check | Missing per-run test script added; no implementation modifies its input, so the missing copies don't matter | 🟡 Push and tag the release (line 1136) |

## Overall

- **Fully done:** 7 of 24 points (R1.5, R2.6, R2.7, R2.9, R3.7, R3.8, plus R2.1, which needed no fix). R2.7 still lacks one reference's author list.
- **Waiting on the control experiments:** 13 points. If you can only run some of them, these cover the most:
  - **(b) randomised blocks** covers R1.2, R2.5 and R3.2, and strengthens R3.7.
  - **(c) hardware cross-check** covers R1.1, R2.4 and R3.1.
  - **(d) generations** covers R1.4, R2.2 and R3.5.
- **Only you can do:** say how Claude's determinant was replaced (R3.4), add the missing author list (R2.7), and push the code to the repository (R3.10).
