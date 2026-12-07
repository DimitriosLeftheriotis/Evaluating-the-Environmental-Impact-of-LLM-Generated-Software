# R1 revision: handoff and status

**Last updated:** 3 December 2026 (12 efficiency generations collected and validated, decision D4; see §4c), on branch
`revision-reproducibility`.
**Supersedes** `claude/REVISION_STATUS.md` and `claude/REVIEWER_POINTS.md`, which are out of date.

> **Lettering changed on 1 Dec 2026.** The generation experiment (old (d)) was dropped and the later items
> moved up. The control experiments of §3.8 are now: **(a)** calibration, **(b)** randomised blocks,
> **(c)** hardware cross-check, **(d)** efficiency-oriented prompts (4 cases) + compatible prompts,
> **(e)** ablations, **(f)** input regimes. Old (e) → (d), old (f) → (e), old (g) → (f). The paper, the
> letters and `README_REVISION.md` use the new letters. In `generated_code/generation_log.csv` the
> experiment ids are `eff` and `compat` (formerly `e` and `e-compat`).

This file holds everything needed to continue the revision on another computer: what each reviewer asked,
what is done, what is left, the open decisions, and the exact commands.

---

## 0. Getting started on the new computer

```
git clone https://github.com/DimitriosLeftheriotis/Evaluating-the-Environmental-Impact-of-LLM-Generated-Software-PAPER.git
cd Evaluating-the-Environmental-Impact-of-LLM-Generated-Software-PAPER
git checkout revision-reproducibility        # all revision work is on this branch, NOT on main
pip install -r requirements.txt              # Python 3.11.9, CodeCarbon 3.2.9 for the measurements
```

The repository is **private**. It must be made public (or the reviewers given access) before submission,
because the Data Availability statement points to it.

## 1. Key files

| File | What it is |
|---|---|
| `Reviewer Comments.md` | The original reviewer comments (R1: 5, R2: 9, R3: 10 points) |
| `claude/Manuscript-R1.tex` | The revised paper. Colours: red = Reviewer 1, green = Reviewer 2, blue = Reviewer 3. Open items are `\todo{...}` (magenta in the PDF) |
| `claude/Manuscript-R1.pdf` | **Stale**: compiled before the 28 Nov and 1 Dec edits. Recompile (e.g. Overleaf; there is no LaTeX on the laptop used so far) |
| `claude/Response_to_Reviewer_1/2/3.docx` | Response letters. Open items are magenta bold `[AUTHORS: ...]` |
| `README_REVISION.md` | Every command: reanalysis, validation, control experiments |
| `experiments/run_controls.py` | Control experiments (a)-(f) of Section 3.8 |
| `experiments/collect_generations.py` | Helper to collect new LLM generations (clipboard in/out, saves and logs) |
| `experiments/GENERATION_PROTOCOL.md` | Rules for collecting generations (read before collecting) |
| `generated_code/generation_log.csv` | Log of every new generation (18 rows: 6 `compat` done, 12 `eff` pending) |
| `validation/validate_all.py` | Correctness validation; `--suite new` validates new generations |
| `results/validation_*.csv` | Validation results |
| `claude/revision_package/revision_package/` | Old copy of the package from before it was integrated into the root. Do not edit; the root copies are current |

---

## 2. Status of every reviewer point

✅ done · 🟡 partly done · ⬜ nothing to fix. The control experiments (a)-(f) are described in §3.8;
their results go in Table 17 (`.tex` lines 995-1005) and §4.11.

### Reviewer 1

| # | Comment | Done | Still to do | Status |
|---|---|---|---|---|
| 1 | Calibrate CodeCarbon's resolution (empty/fixed workloads, several calls per interval, hardware check) | Mechanism explained: only runs > ~50 ms are metered (§4.2.4, Fig. 1) | Run **(a)** and **(c)** on the lab PC | 🟡 |
| 2 | Session effects (identical code 22% slower in another session); randomised blocks | Gap quantified and compared with every effect (§3.3, §4.6.3, Fig. 5) | Run **(b)** | 🟡 |
| 3 | Correctness as a condition of the comparison; compatible prompts for determinant and Dinic | All 189 measured combinations validated (Table 2: 182 pass, the 7 failures are determinants). Compatible prompts generated for all 3 models; **all 6 implementations correct at every size** (`results/validation_new.csv`) | Time the compatible implementations (run **(d)-compat**); add the correctness result to the paper (**D3, deferred**) | 🟡 |
| 4 | Separate generation variance from execution variance | Claims restricted to the sampled implementations. **D1: no generation experiment.** (d) removed from §3.8, Table 17 and the letters; the reply now says no further generations were sampled, persistence is an open question (Intro, §6) and §5.5 recommends it | — | ✅ text only |
| 5 | CO2e covers modelled execution energy only | New title, abstract, scope paragraph | — | ✅ |

### Reviewer 2

| # | Comment | Done | Still to do | Status |
|---|---|---|---|---|
| 1 | General summary | — | — | ⬜ |
| 2 | Only one generation per model | As R1.4 (framing only, no new generations) | — (D1). **Risk:** this reviewer offered no text-only alternative; consider adding a sentence to the reply explaining why generations were not sampled | ✅ text only |
| 3 | Only 12 of 63 cases long enough | Limitation stated (11 of 63 qualified), mechanism explained | (a) amplification would recover more cases | 🟡 |
| 4 | Validate with hardware measurements | Reframed as modelled energy | Run **(c)** | 🟡 |
| 5 | Single machine, sessions, randomise order | Limitation stated, design specified | Run **(b)** | 🟡 |
| 6 | Exclude the incorrect determinant | All rankings recomputed without it | — | ✅ |
| 7 | Justify model selection | §2.3; `mapping2026` cited with full author list | — | ✅ |
| 8 | Efficiency-oriented prompts | **D2: 4 cases** (optimal BST n=10³, Dinic n=10³, Strassen n=1024, bubble sort n=10⁵). §3.8(d), Table 17, Appendix A and the reply rewritten; log has the 12 rows; README commands ready | 12 generations collected and validated (9/12 correct; all 3 optimal BST wrong → not timed, **D4**). Run **(d)-eff** (Dinic, Strassen, bubble sort) | 🟡 |
| 9 | Running-time differences vs real energy savings | Separated (§4.9.5, §5.1, §5.3, §5.6, §6) | — | ✅ |

### Reviewer 3

| # | Comment | Done | Still to do | Status |
|---|---|---|---|---|
| 1 | Align contribution with what is measured; hardware validation | Paper about modelled energy | Run **(c)** | 🟡 |
| 2 | 22% gap; interleaved/randomised runs | Gap quantified | Run **(b)** | 🟡 |
| 3 | Correctness at every size with independent references | 189/189 validated; 732 extra inputs | — | ✅ |
| 4 | Exclude determinant, recompute, verify n=1024 | Excluded and recomputed (33 tests); provenance of Claude's replaced determinant disclosed (see §4 below); compatible determinant correct for all 3 models incl. n=1024 | Optional: reinstate the determinant using the compatible versions once timed | ✅ |
| 5 | Conclusions about models; multiple generations | Claims restricted to sampled implementations (the reviewer's own alternative); reply updated for D1 | — | ✅ |
| 6 | One input per size; Tarjan has one component | Correctness on many regimes; claims narrowed | Run **(f)** | 🟡 |
| 7 | Significance vs reproducibility vs equivalence | Bootstrap CIs, TOST | Optional: block-based CIs after (b) | ✅ |
| 8 | Valid case set, explicit weighting | Balanced scores, leave-one-algorithm-out | — | ✅ |
| 9 | Ablations | Variants coded (`experiments/variants.py`) | Run **(e)** | 🟡 |
| 10 | Released code must reproduce the analysis | Package in repo; branch pushed; Data Availability cites release `R1` | At the very end: tag `R1`, make repo public, merge to `main` (§6) | 🟡 |

**Fully done (✅/⬜): 12 of 24** (R1.4 and R2.2 closed by decision D1, text only). Of the 12 open points,
11 wait on the lab PC runs and R3.10 is the final release step.

---

## 3. Decisions

**D1. Generation experiment (old (d))** (R1.4, R2.2, R3.5). **Decided 1 Dec 2026: not done.** Applied
everywhere (see §4b). The replies rest on the implementation-level framing. R3 explicitly offered that
alternative and R1 asked for it in addition; **R2 offered no text-only alternative**, so the R2 reply is the
weakest point. The authors may want to add one sentence there saying why no further generations were sampled
(not added, because the reason is the authors' to state).

**D2. Efficiency prompts** (R2.8). **Decided 1 Dec 2026: done for 4 cases only**, each model, measured at:

| Algorithm | Measured size | Prompt file |
|---|---|---|
| optimal_bst | 1000 | `experiments/prompts_efficiency/dynamic_programming/optimal_bst.txt` |
| dinic | 1000 | `experiments/prompts_efficiency/graph/dinic.txt` |
| strassen_algorithm | 1024 | `experiments/prompts_efficiency/matrix/strassen_algorithm.txt` |
| bubble_sort | 100000 | `experiments/prompts_efficiency/sorting/bubble_sort.txt` |

That is 12 conversations (4 × 3 models), already in the log as pending `eff` rows. The new implementations are
validated at all three sizes (`--suite new` does this automatically) but timed only at the sizes above. The
paper justifies the choice as: the two cases where a known refinement is unused by all three implementations
(Strassen crossover, Knuth's rule), the 1.7× Dinic spread, and the longest-running case (bubble sort). Check
that this rationale matches yours. The other 17 efficiency prompt files were deleted on 1 Dec 2026 (recoverable from commit ad75168).

**D4. Optimal BST in the efficiency experiment.** **Decided 3 Dec 2026: kept in (d) and reported as 0/3
correct; not timed.** All three efficiency-prompt implementations adopted Knuth's rule and are wrong (ChatGPT:
IndexError; Claude: interval weight omits a dummy probability, 6-15% off; Gemini: empty subtrees cost 0, 5-15%
off). The reference was double-checked against a plain O(n^3) DP, and the three original implementations are
correct. Replacing the case after seeing the result was rejected (cherry-picking). Applied in §3.8(d) (rule:
incorrect implementations are not timed), Table 17 row (d) (correctness filled, timing still `	odo`), the R2.8
reply (correctness paragraph; marker now asks only for timing of Dinic, Strassen, bubble sort), and the (d)
command in `README_REVISION.md` / `run_controls.py`.

**D3. Report the compatible-prompt correctness now?** **Deferred** ("another time"). All three models produce
correct code once the prompt matches the input type. This can go into §4.1, §4.9.1 and the replies to R1.3
and R3.4 whenever convenient (the timing comparison waits for the lab PC). Not yet done.

---

## 4. What was done on 28 November 2026 (this session)

1. **Determinant provenance (line 256 + all 3 letters).** The authors do not remember how the replacement
   Claude determinant was obtained, so the text states only what the records support:
   - how the replacement was requested is not documented;
   - its docstring refers to "the near-zero-pivot blowups described in the bug report", indicating a revised
     answer from Claude to a description of the failure, so it is treated as an assisted second generation;
   - git history: after first commit, generated files changed only in `f001cb7` (Claude bubble/merge sort
     regenerated, 28 July), `6d95080` (Bellman-Ford regenerated for all models, 29 July) and `b5b075c`
     (Claude determinant replaced, 2 August). Edits before the first commit cannot be seen in git.
   - The determinant is excluded from the primary comparison, so this affects no reported result.
2. **Letters:** filled 6 markers (provenance ×3, Strassen n=1024 ×2, release ×1). 17 remain, all control results.
3. **Data Availability** (line 1136) now cites the tagged release `R1` (tag not created yet; see §6).
4. **Branch pushed** to GitHub (it had never been pushed).
5. **Tooling for new generations:** `collect_generations.py`, `GENERATION_PROTOCOL.md`, the log, and
   `validate_all.py --suite new` (also checks the `(sign, logabsdet)` determinant interface, verifiable at
   n=1024). `README_REVISION.md` updated; `--affinity 0` added to the (d)/(e) commands like the other runs.
6. **Compatible prompts collected and validated:** 6 implementations from GPT-4o, Claude Sonnet 5, Gemini 3.6
   Flash (same models as the original generations, confirmed by the authors), in
   `generated_code/<model>_compat/`. All 18 implementation-size combinations pass; no input mutation.
   Conversation links were not recorded (noted in the log).

## 4b. What was done on 1 December 2026 (not at the lab PC)

1. **Manuscript (`claude/Manuscript-R1.tex`)**: deleted §3.8(d) (generations) and Table 17 row (d); relabelled
   (e)→(d), (f)→(e), (g)→(f) including every `\ref{sec:controls}(x)` cross-reference; rewrote §3.8(d) for the
   4 efficiency cases; split Table 17's (d) into two rows (efficiency, 4 cases; compatible prompts); Appendix A
   efficiency paragraph now names the 4 cases; Intro (RQ paragraph), §5.3 and §6 now say persistence across
   generations is not tested and left to future work; two sentences in §5.3 now refer to the four-case
   efficiency protocol.
2. **Letters**: R1.4, R2.2 and R3.5 replies rewritten (no generation experiment; framing; §5.5
   recommendation); 3 `(d)` result markers removed; R2.8 reply rewritten for the 4 cases (marker kept,
   now row (d)); every 3.8(e/f/g) and row (e/f/g) relabelled; "multiple generations" removed from the
   summary paragraphs. **17 → 14 markers.**
3. **Tooling**: `collect_generations.py` now plans only `eff` (4 algorithms) and `compat` rows;
   `init --force` re-syncs the log with the plan and **keeps rows already done** (no longer destructive);
   `--with-efficiency` removed. Log migrated (`e-compat` → `compat`, 72 pending (d) rows removed, 12 `eff`
   rows added). `GENERATION_PROTOCOL.md`, `README_REVISION.md` (new (d) commands, relabelled (e)/(f), lettering
   note) and the `run_controls.py` docstring updated.
4. **Checks run**: scripts compile; `init --force` is idempotent; `validate_all.py --suite new` has nothing
   pending; a 2-block smoke test of `run_controls.py blocks` + `analyze` on Dinic with the `_compat` arms ran
   end to end on the laptop (output only in a temp folder; laptop timings are **not** data).

## 4c. What was done on 2-3 December 2026 (not at the lab PC)

1. **Efficiency prompts trimmed**: the 17 unused prompt files were deleted (`b123d4b`); only optimal_bst, dinic,
   strassen_algorithm and bubble_sort remain in `experiments/prompts_efficiency/`.
2. **12 efficiency generations collected** in `generated_code/<model>_eff/`. For Gemini, the authors opened three
   new chats per algorithm by mistake; the first chat of each is used, the other two were not saved (noted in the
   log). Claude's bubble sort came from a new chat after a rate limit. Log filled: model shown in the UI (same models as
   before), dates (2 Dec; Claude bubble sort 3 Dec); conversation links were not recorded.
3. **Validation** (`results/validation_new.csv`): Dinic and Strassen correct for all 3 models; bubble sort correct
   for all 3, but **ChatGPT and Claude return `sorted(arr)`** (no exchange sort; the prompt permits it), Gemini's
   is a real bubble sort; **optimal BST wrong for all 3** (see D4).

## 4d. Lab PC, day 1 (3-4 December 2026)

Ran (b) randomised blocks (`blocks.csv`, 10 blocks; `blocks_strassen1024.csv`, 5 blocks) and (d) efficiency
(`efficiency.csv`, 10 blocks Dinic + bubble sort; `efficiency_strassen1024.csv`, 5 blocks), 23:42 to 13:19,
570 runs, no errors. Effects in `results/controls/*_effects*.csv` (`_ref_claude`/`_ref_gemini` = each efficiency
version against its own model's original). Windows build 26300.10075, Python 3.11.9, CodeCarbon 3.2.9.
**`power_plan` column reads "unavailable"** in these four files: `powercfg` prints the plan name in the Greek OEM
code page and the decode failed. The plan was Balanced (`381b4222-...`, checked 3 Dec before the runs). Fixed
in `run_controls.py` (`encoding="oem"`) for the later runs. Results not yet written into the paper or letters.

## 4e. Lab PC, day 2 (4 December 2026)

Ran (a) calibration + amplification (`calibration.csv`, 4.6 h), (d)-compat (`compat_dinic.csv`,
`compat_determinant.csv`), (e) ablations (`ablations.csv`, `ablations_strassen.csv`) and (f) input regimes
(`inputs.csv`), 15:54 to 23:42, 2,335 rows, no errors, power plan recorded correctly. Effects in
`results/controls/*_effects*.csv`; amplification per-call ratios in `amplification_effects.csv` (ad hoc script,
same log-ratio t-interval as `analyze`, pairing by repetition). One CodeCarbon message at 20:27 (socket count
timed out after 10 s) had no visible effect on the rows around it. **Caveat:** ChatGPT's Fibonacci is unstable
under repetition (single call 0.23-1.5 s, 62-call region 14-282 s), probably garbage from its self-referencing
nested helper building up across calls; treat its amplification ratio as unreliable. **Still to run: (c)
hardware cross-check** (`--rapl`, see §4f). Results not yet written into the paper.

## 4f. Hardware source for (c) changed (5 December 2026)

LibreHardwareMonitor could not be used: v0.9.5+ has no WMI provider (the script read WMI), and v0.9.4 (last with
WMI) exposed no CPU power sensor on the lab PC, only "GPU Package" (which the old `--lhm` code would have
picked up by mistake, since it takes the first sensor with "Package" in its name). Windows itself exposes the
RAPL counters as performance counters (`\Energy Meter(RAPL_Package0_PKG)\Energy`, cumulative, pWh; `Power` in
mW). New option `--rapl` (`RaplCounterSampler` in `run_controls.py`, commit c3cc9c6) reads the cumulative energy
at 20 Hz and interpolates it at each run's start and end. Checked: idle ~44-46 W, one busy core +22 W, energy
and power counters agree; 1-block smoke test OK. §3.8(c), the three letters and README updated. LHM 0.9.4 and
0.9.6 are in `C:\Users\Guest_User\Tools\` and are not needed.

## 4g. Lab PC, (c) hardware cross-check (5 December 2026)

`hardware.csv`: 5 blocks, 100 runs, 00:48-02:57, no errors, `--rapl`. Effects (block t-intervals, ratios vs
ChatGPT) in `hardware_effects.csv` (ad hoc script, same method as `analyze`). Findings:
- CodeCarbon models ~36 W for every case and implementation; RAPL package power is 51-62 W and depends on the
  code (naive multiplication ~53-54 W, bubble sort/LCS ~60-61 W).
- Where run times differ a lot, RAPL package energy agrees with CodeCarbon: Claude naive mult. 0.755 vs 0.762,
  Claude Dinic 1.37 vs 1.41; LU, bubble sort equal under both.
- Gemini's Dinic draws 12% more package power [6%, 18%]: CodeCarbon 0.81 [0.74, 0.89] vs RAPL package 0.91
  [0.81, 1.03], i.e. modelled energy overstates the saving of the faster code.
- Idle baseline varied 33-45 W between blocks, so above-idle values are noisy; use total package energy.
- CodeCarbon anomaly: in 2 of 100 runs (LU, block 3, ChatGPT and Claude) its CPU power estimate jumped from
  12.8 W to 51.2 W and its energy was 3.5x normal; RAPL normal. This widens CodeCarbon's LU interval.
All control measurements are now done. Next: write results into Table 17, §4.11, abstract, §5.1, conclusions,
the 14 letter markers, and D3.

## 4h. Paper updated with the control results (5 December 2026)

`claude/Manuscript-R1.tex`: all `\todo` markers resolved. §4.11 has one paragraph per experiment (a)-(f) and
Table 17 is filled. §3.8 now describes the design as run (dates 3-5 Dec, Windows build 26300; blocks in one
overnight session plus repeated originals on the next two days; no temperature logging; RAPL only, no wall meter;
two Dinic representations in the skeleton; one instance per input regime). D3 done in §4.1 (compatible Dinic and
determinant correct) and §4.9.1. Results also worked into §4.6.3, §4.9 (Strassen, optimal BST, naive mult.,
knapsack/Dinic), RQ1/RQ3/RQ4, §5.2, §5.3, §5.6, threats, conclusion and abstract. Extra analysis files:
`results/controls/blocks_pairwise33.csv` (all 33 pairs from the blocks). PDF not recompiled (no LaTeX here).

## 4i. Letters completed (5 December 2026)

All 14 `[AUTHORS]` markers filled (the three "before sending" notes deleted) with the control results; replaced
runs carry normal body formatting. Protocol descriptions in the letters corrected to the design as run (same
corrections as §3.8), "specifies" changed to past tense where done, D3 added to the replies to R1.3 and R3.4,
"4.11" added to the "Changes:" lines, and three empty magenta runs left over from 1 Dec removed. Open the
letters in Word once to check their appearance. Remaining: recompile the PDF (Overleaf), final checks, tag
`R1`, make the repository public, merge into `main`, submit.

## 4j. Audit corrections (5 December 2026)

Corrected after an audit of the write-up, in the paper and the letters:
- Significance in the blocks is now Holm-corrected like Table 4: 9 of 33 significant (12 for duration), 8 of the
  paper's 15 reproduced with the same sign (was wrongly "10 of 15", from unadjusted intervals). Not reproduced:
  identical-code pair, 3 Strassen n=1024 pairs (5 blocks), 3 differences of 1-4%. All differences >10% between
  distinct code are reproduced. TOST (90% CI, margin [1/1.05, 1.05]): 14 equivalent.
- Efficiency prompts: 9 of 12 return correct results but only 7 implement the requested algorithm; the two
  `sorted()` bubble sorts are "non-compliant", not efficiency gains. "Largest savings" now refers to Strassen.
- New `analysis/control_results.py` regenerates every number of §4.11 / Table 17 (`--out results/controls`
  writes `control_results.txt`); it replaced the ad hoc scripts. Numbers corrected from it: slope 37.6 W (was
  37.8), identical code across days up to 6.5% (was 6%), graph runs 0.7-13 ms (was 1-16), package/duration
  median 0.995, crossover 21-25-fold, naive mult. package power ~54 W.
- §3.8(b): power-plan recording failed in the first session (plan checked manually: Balanced).
- §3.8(d) and the R2.8 reply: provenance of the new generations (dates, one chat per prompt, first answer; the
  three Gemini chats per efficiency prompt, first one used; links not recorded).
Do NOT merge into main (author's instruction, 5 Dec 2026).

## 4k. Post-feedback efficiency implementations timed (5 December 2026)

Provenance (important for any re-analysis): after the feedback rounds, commit c8c8d69 (author) replaced the
first answers in `generated_code/{chatgpt,claude,gemini}_eff/` with the post-feedback versions (optimal BST: all
three; bubble sort: ChatGPT and Claude) and deleted the `_eff_fix`/`_eff_fix2` folders. The first answers remain
in commit 7216701 and earlier (`_eff`), the post-feedback versions as validated in 7216701 (`_eff_fix`,
`_eff_fix2`; identical code, checked by hash). Consequently the arm names `*_eff` mean different code in
different result files:
- `results/controls/efficiency.csv`, `efficiency_strassen1024.csv` (4 Dec): **first answers** (bubble sort of
  ChatGPT and Claude = `sorted()`).
- `results/controls/efficiency_bst.csv`, `efficiency_bubble.csv` (5 Dec, 17:08-20:07): **post-feedback versions**.

The move was intended (author, 7 Dec 2026). `generated_code/generation_log.csv` was updated to match: the
`eff_fix`/`eff_fix2` rows now point to the `*_eff` files. The five superseded `eff` rows, and Gemini's first-round
optimal BST, give their `git show c8c8d69^:` paths. The current `*_eff` files are identical to the timed
post-feedback code, apart from one trailing blank line in ChatGPT's optimal BST. Still open: the date and chat of the
feedback rounds (`\todo` in §3.8(e) of the manuscript, and the "to record" notes in the log).

Results (duration vs. the same model's original, 10 blocks):
- optimal BST n=1000: ChatGPT 0.0185 [0.0180, 0.0190] (54x), Claude 0.0151 [0.0147, 0.0155] (66x),
  Gemini 0.0132 [0.0127, 0.0136] (76x) (Gemini after two rounds).
- bubble sort n=1e5: ChatGPT 0.974 [0.952, 0.996], Claude 1.024 [1.014, 1.035] (slower than its original);
  Gemini's first answer (already a bubble sort): 0.887 [0.811, 0.970] (efficiency.csv).
Not yet in the paper or letters, and not yet in `analysis/control_results.py`.

---

## 5. Remaining work, in order

### 5.1 Before the lab PC (any computer)

- [x] Decide **D1** and **D2** (done 1 Dec 2026). **D3** deferred.
- [x] Collect the **12 efficiency generations** (D2). Done 2-3 Dec 2026; see §4c. Either run
      `python experiments/collect_generations.py next --model chatgpt` (and `claude`, `gemini`; Windows only,
      uses PowerShell for the clipboard), or save each answer by hand at the path in the log's `target_file`
      column and fill the row. Rules: same model, new temporary chat per prompt, paste the prompt unchanged,
      first answer only, keep failures. Can be done on any computer.
- [x] Validate: `python validation/validate_all.py --repo . --suite new` (results append to
      `results/validation_new.csv`; already-validated rows are skipped). Commit and push.

### 5.2 At the lab PC (i9-13900F, the original measurement machine)

- [x] **Line 260:** (done 3 Dec 2026: no `.codecarbon.config` in `C:\Users\Guest_User`, the account that ran
      the original benchmarks, nor in the project; `\todo` deleted) check whether `C:\Users\<user>\.codecarbon.config` exists (and whether a
      `.codecarbon.config` existed in the folder the benchmarks were run from). If none, delete the `\todo` at
      line 260. If one sets a location, rewrite that sentence.
- [ ] `git pull` on `revision-reproducibility`; close all applications; same Python and CodeCarbon versions.
- [ ] Run the control experiments (`README_REVISION.md`, Section 3), preferably over two days. Priority:
  1. **(b) randomised blocks** → R1.2, R2.5, R3.2
  2. **(c) hardware cross-check** with `--rapl` (see §4f) → R1.1, R2.4, R3.1
  3. **(d) efficiency prompts** (two commands: 10 blocks of Dinic/bubble sort, < 4 h since optimal BST is dropped,
     5 blocks of Strassen n=1024 ≈ 3-5 h) → R2.8
  4. **(a) calibration**, **(d)-compat** (two commands), **(e) ablations**, **(f) input regimes**
- [ ] Commit and push everything in `results/controls/`.

### 5.3 After the runs

- [ ] Analyse each block file: `python experiments/run_controls.py analyze --inp results/controls/<file>.csv --save ...`
- [ ] Fill Table 17 (lines 995-1005), §4.11 and the paragraph at line 984; update Abstract, §5.1 and
      Conclusions where a result changes a statement.
- [ ] For any experiment not run: delete it from §3.8, Table 17 and the letters.
- [ ] Fill the 14 remaining `[AUTHORS: ...]` markers (R1: 3, R2: 5, R3: 6): 11 result placeholders plus one
      "before sending" reminder per letter, which is simply deleted at the end.
- [ ] D3 (whenever convenient): add the compatible-prompt correctness and timing to §4.1, §4.9.1 and the
      replies to R1.3 and R3.4.

### 5.4 Final

- [ ] Check that no markers remain: search the `.tex` for `\todo` (the macro definition near line 44 stays)
      and the letters for `[AUTHORS`.
- [ ] Recompile the PDF.
- [ ] Release: `git tag R1 && git push origin R1` on the final commit; make the GitHub repo public (or give
      reviewers access); merge `revision-reproducibility` into `main`.
- [ ] Submit the PDF and the three response letters.

---

## 6. Open markers right now

**`.tex` (`claude/Manuscript-R1.tex`), 13 `\todo`:**
- line 260: CodeCarbon config file (lab PC check)
- line 984: instruction to run the controls and update the text
- lines 995-1005: Table 17 rows (a)×3, (b)×3, (c), (d) efficiency, (d) compatible, (e), (f)

**Letters, 14 `[AUTHORS]`:** all wait on control results:
- R1: "before sending" note; rows (a)+(c); (b)
- R2: "before sending" note; (a) amplification; (c); (b); (d) efficiency
- R3: "before sending" note; (c); (b); (f); (b); (e)

The letters are .docx; each marker is a single magenta bold run, so it can be replaced in Word directly.

---

## 7. Notes and pitfalls

- **Windows was updated after the original measurements:** the lab PC now runs build 26300.10075 (the paper's
  data were taken on build 26200). The controls compare implementations within one session, so they are
  unaffected, but §3.8 must state the build used for the control runs. Pause Windows Update during the runs.
- The lab PC's P-cores are logical CPUs 0-15 and E-cores 16-31 (checked 3 Dec 2026), so `--affinity 0` is a P-core.
- **Never ask a model to fix its answer, and never replace a failed generation.** That is what happened with
  the Claude determinant and had to be disclosed.
- The original machine: Windows 11 Pro, i9-13900F, 64 GB, RTX 4070, Python 3.11.9, CodeCarbon 3.2.9.
  Timing runs elsewhere are not comparable with the paper's data. Correctness validation can run anywhere.
- `validate_all.py --suite new` takes about 1 minute per Dinic/knapsack set and about 20 s per n=1024
  determinant; Strassen n=1024 is about 8 min and bubble sort n=100,000 several minutes per implementation.
- On the laptop used so far, SciPy warns about the NumPy version (2.5.4); results are unaffected. Use the
  pinned `requirements.txt` on the lab PC.
- That laptop's console uses code page 1253 (Greek); set `PYTHONIOENCODING=utf-8` if printing fails.
  `collect_generations.py` already handles this.
- Line numbers above refer to the 1 Dec 2026 state; they shift once text is edited. Search for the marker text instead.
- The letters were edited with `python-docx` (run-level replacements, formatting kept). Open them in Word once
  to check that they look right.
