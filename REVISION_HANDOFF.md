# R1 revision: handoff and status

**Last updated:** 28 November 2026, after commit `dd5b14e` on branch `revision-reproducibility`.
**Supersedes** `claude/REVISION_STATUS.md` and `claude/REVIEWER_POINTS.md`, which are out of date.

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
| `claude/Manuscript-R1.pdf` | **Stale**: compiled before this session's edits. Recompile (e.g. Overleaf; there is no LaTeX on the laptop used so far) |
| `claude/Response_to_Reviewer_1/2/3.docx` | Response letters. Open items are magenta bold `[AUTHORS: ...]` |
| `README_REVISION.md` | Every command: reanalysis, validation, control experiments |
| `experiments/run_controls.py` | Control experiments (a)-(g) of Section 3.8 |
| `experiments/collect_generations.py` | Helper to collect new LLM generations (clipboard in/out, saves and logs) |
| `experiments/GENERATION_PROTOCOL.md` | Rules for collecting generations (read before collecting) |
| `generated_code/generation_log.csv` | Log of every new generation (78 rows: 6 done, 72 pending) |
| `validation/validate_all.py` | Correctness validation; `--suite new` validates new generations |
| `results/validation_*.csv` | Validation results |
| `claude/revision_package/revision_package/` | Old copy of the package from before it was integrated into the root. Do not edit; the root copies are current |

---

## 2. Status of every reviewer point

✅ done · 🟡 partly done · ⬜ nothing to fix. The control experiments (a)-(g) are described in §3.8;
their results go in Table 17 (`.tex` lines 997-1007) and §4.11.

### Reviewer 1

| # | Comment | Done | Still to do | Status |
|---|---|---|---|---|
| 1 | Calibrate CodeCarbon's resolution (empty/fixed workloads, several calls per interval, hardware check) | Mechanism explained: only runs > ~50 ms are metered (§4.2.4, Fig. 1) | Run **(a)** and **(c)** on the lab PC | 🟡 |
| 2 | Session effects (identical code 22% slower in another session); randomised blocks | Gap quantified and compared with every effect (§3.3, §4.6.3, Fig. 5) | Run **(b)** | 🟡 |
| 3 | Correctness as a condition of the comparison; compatible prompts for determinant and Dinic | All 189 measured combinations validated (Table 2: 182 pass, the 7 failures are determinants). Compatible prompts generated for all 3 models; **all 6 implementations correct at every size** (`results/validation_new.csv`) | Time the compatible implementations (run **(e)-compat**); add the correctness result to the paper (see decision D3) | 🟡 |
| 4 | Separate generation variance from execution variance | Claims restricted to the sampled implementations. Collection tooling ready | **Decision D1**, then collect, validate, run **(d)** | 🟡 |
| 5 | CO2e covers modelled execution energy only | New title, abstract, scope paragraph | — | ✅ |

### Reviewer 2

| # | Comment | Done | Still to do | Status |
|---|---|---|---|---|
| 1 | General summary | — | — | ⬜ |
| 2 | Only one generation per model | As R1.4 | As R1.4. **This reviewer offered no text-only alternative** | 🟡 |
| 3 | Only 12 of 63 cases long enough | Limitation stated (11 of 63 qualified), mechanism explained | (a) amplification would recover more cases | 🟡 |
| 4 | Validate with hardware measurements | Reframed as modelled energy | Run **(c)** | 🟡 |
| 5 | Single machine, sessions, randomise order | Limitation stated, design specified | Run **(b)** | 🟡 |
| 6 | Exclude the incorrect determinant | All rankings recomputed without it | — | ✅ |
| 7 | Justify model selection | §2.3; `mapping2026` cited with full author list | — | ✅ |
| 8 | Efficiency-oriented prompts | 21 prompts written (`experiments/prompts_efficiency/`) | **Decision D2** | 🟡 |
| 9 | Running-time differences vs real energy savings | Separated (§4.9.5, §5.1, §5.3, §5.6, §6) | — | ✅ |

### Reviewer 3

| # | Comment | Done | Still to do | Status |
|---|---|---|---|---|
| 1 | Align contribution with what is measured; hardware validation | Paper about modelled energy | Run **(c)** | 🟡 |
| 2 | 22% gap; interleaved/randomised runs | Gap quantified | Run **(b)** | 🟡 |
| 3 | Correctness at every size with independent references | 189/189 validated; 732 extra inputs | — | ✅ |
| 4 | Exclude determinant, recompute, verify n=1024 | Excluded and recomputed (33 tests); provenance of Claude's replaced determinant disclosed (see §4 below); compatible determinant correct for all 3 models incl. n=1024 | Optional: reinstate the determinant using the compatible versions once timed | ✅ |
| 5 | Conclusions about models; multiple generations | Claims restricted to sampled implementations (the reviewer's own alternative) | (d) would strengthen it | ✅ text / 🟡 data |
| 6 | One input per size; Tarjan has one component | Correctness on many regimes; claims narrowed | Run **(g)** | 🟡 |
| 7 | Significance vs reproducibility vs equivalence | Bootstrap CIs, TOST | Optional: block-based CIs after (b) | ✅ |
| 8 | Valid case set, explicit weighting | Balanced scores, leave-one-algorithm-out | — | ✅ |
| 9 | Ablations | Variants coded (`experiments/variants.py`) | Run **(f)** | 🟡 |
| 10 | Released code must reproduce the analysis | Package in repo; branch pushed; Data Availability cites release `R1` | At the very end: tag `R1`, make repo public, merge to `main` (§6) | 🟡 |

**Fully done: 11 of 24.** 11 of the 13 open points wait on the lab PC runs.

---

## 3. Open decisions

**D1. Scope of experiment (d), generations** (R1.4, R2.2, R3.5). All three reviewers objected to one
generation per model. The text already restricts claims to the sampled implementations, which satisfies R3
and partly R1; R2 asks for data. Options:

| Option | Conversations | Notes |
|---|---|---|
| Full (what §3.8(d) now says): 6 algorithms × g2-g5 × 3 models | 72 | Full answer |
| **Reduced (recommended)**: 3 algorithms (naive_matrix_multiplication, dinic, bubble_sort) × g2-g3 × 3 models | 18 | Minimum for estimating generation variance; answers R1 and R2 with data |
| Skip | 0 | Delete (d) from §3.8, Table 17 row (d) and the letters |

If reduced: delete the other rows from `generated_code/generation_log.csv` (or re-create it), shorten the
`--arms`/`--cases` of the (d) command in `README_REVISION.md`, and rewrite §3.8(d) (`.tex` line 386).

**D2. Efficiency prompts** (R2.8). Removed from the collection plan "for now". Either collect them
(`python experiments/collect_generations.py init --with-efficiency --force` **before anything new is logged**,
because `--force` rewrites the log; or add the 63 rows by hand) or drop the experiment. If dropped, rewrite:
§3.8(e) (`.tex` line 388) so it covers only the compatible prompts, Table 17 row (e) (line 1005), Appendix A
(the efficiency requirement), and the reply to R2 comment 8. The reply would then rest on the discussion of
choices fixed by the prompts (§4.9.2, §5.3) plus the released prompts.

**D3. Report the compatible-prompt correctness now?** All three models produce correct code once the prompt
matches the input type. This can be added now to §4.1, §4.9.1 and the replies to R1.3 and R3.4 (the timing
comparison waits for the lab PC). Not yet done.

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

---

## 5. Remaining work, in order

### 5.1 Before the lab PC (any computer)

- [ ] Decide **D1** and **D2** (and **D3**).
- [ ] Collect the (d) generations per D1. Either run
      `python experiments/collect_generations.py next --model chatgpt` (and `claude`, `gemini`; Windows only,
      uses PowerShell for the clipboard), or save each answer by hand at the path in the log's `target_file`
      column and fill the row. Rules: same model, new temporary chat per prompt, paste the prompt unchanged,
      first answer only, keep failures.
- [ ] Validate: `python validation/validate_all.py --repo . --suite new` (results append to
      `results/validation_new.csv`; already-validated rows are skipped). Commit and push.

### 5.2 At the lab PC (i9-13900F, the original measurement machine)

- [ ] **Line 260:** check whether `C:\Users\<user>\.codecarbon.config` exists (and whether a
      `.codecarbon.config` existed in the folder the benchmarks were run from). If none, delete the `\todo` at
      line 260. If one sets a location, rewrite that sentence.
- [ ] `git pull` on `revision-reproducibility`; close all applications; same Python and CodeCarbon versions.
- [ ] Run the control experiments (`README_REVISION.md`, Section 3), preferably over two days. Priority:
  1. **(b) randomised blocks** → R1.2, R2.5, R3.2
  2. **(c) hardware cross-check**, LibreHardwareMonitor running as administrator → R1.1, R2.4, R3.1
  3. **(d) generations** (after 5.1) → R1.4, R2.2, R3.5
  4. **(a) calibration**, **(e)-compat** (two commands, already in the README), **(f) ablations**, **(g) input regimes**
- [ ] Commit and push everything in `results/controls/`.

### 5.3 After the runs

- [ ] Analyse each block file: `python experiments/run_controls.py analyze --inp results/controls/<file>.csv --save ...`
- [ ] Fill Table 17 (lines 997-1007), §4.11 and the paragraph at line 986; update Abstract, §5.1 and
      Conclusions where a result changes a statement.
- [ ] For any experiment not run: delete it from §3.8, Table 17 and the letters.
- [ ] Fill the 17 remaining `[AUTHORS: ...]` markers (R1: 4, R2: 6, R3: 7): 14 result placeholders plus one
      "before sending" reminder per letter, which is simply deleted at the end.
- [ ] If (e) is reduced to the compatible prompts (D2): update the §3.8(e) wording, which currently says the
      efficiency implementations are "measured in the block design".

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
- line 986: instruction to run the controls and update the text
- lines 997-1007: Table 17 rows (a)×3, (b)×3, (c), (d), (e), (f), (g)

**Letters, 17 `[AUTHORS]`:** all wait on control results:
- R1: "before sending" note; rows (a)+(c); (b); (d)
- R2: "before sending" note; (d); (a) amplification; (c); (b); (e)
- R3: "before sending" note; (c); (b); (d); (g); (b); (f)

The letters are .docx; each marker is a single magenta bold run, so it can be replaced in Word directly.

---

## 7. Notes and pitfalls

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
- Line numbers above refer to commit `dd5b14e`; they shift once text is edited. Search for the marker text instead.
