# Reviewer comments: status (6 December 2026)

Since the last table, the manuscript has been updated to the 12-case analysis (compatible determinants) and now reports the post-feedback efficiency results. The response letters still describe the earlier 11-case analysis.

✅ done · 🟡 paper updated, response letter not yet · ⚠️ needs your input · ⬜ nothing to fix

## Reviewer 1

| # | Comment | What we've done | Status |
|---|---|---|---|
| 1 | Calibrate CodeCarbon's resolution | Mechanism found (50 ms threshold; 0.21 s timed but not metered). Calibration confirms it with known workloads. Amplification resolves 6 of 11 short cases. RAPL cross-check run. All in §4.11, Table 17 and the reply. | ✅ |
| 2 | Session effects; randomised blocks | Blocks run with an identical-code control. The 22% gap was the session (1.1% within blocks). 8 of the 15 significant differences reproduced after Holm correction, including all above 10%. | ✅ |
| 3 | Correctness as a condition; compatible prompts | All 189 measured combinations validated. Compatible determinant and Dinic correct for all 3 models. The compatible determinants are now measured with the original protocol and used in the main analysis. | 🟡 reply not updated |
| 4 | Separate generation variance from execution variance | Text only (decision D1): claims restricted to the sampled implementations | ✅ text only |
| 5 | CO₂e covers execution energy only | New title, abstract and scope paragraph | ✅ |

## Reviewer 2

| # | Comment | What we've done | Status |
|---|---|---|---|
| 1 | General summary | — | ⬜ |
| 2 | Only one generation per model | Text only (D1). The reply gives no reason why no more generations were sampled. | ⚠️ needs your sentence |
| 3 | Only 12 of 63 cases resolvable | Limitation stated; mechanism explained; amplification resolves 6 of 11 short cases | ✅ |
| 4 | Validate with hardware | RAPL cross-check: modelled ratios hold for large differences; power differs by up to 12% between implementations | ✅ |
| 5 | Single machine; sessions; randomise order | Blocks run; single machine stated as a limitation | ✅ |
| 6 | Exclude the incorrect determinant | **Option B done.** The compatible determinants were measured with 10 runs at all 3 sizes and replace the originals in the main analysis. At n=1024 no difference is significant (ratios 0.94–1.08). The main analysis is now 12 cases and 36 tests. The earlier 11-case analysis is kept as a sensitivity check. | 🟡 reply not updated |
| 7 | Justify model selection | §2.3 | ✅ |
| 8 | Efficiency-oriented prompts | **First answers:** Strassen 26–28× faster; Dinic 0.30 / 0.43 / 1.04; optimal BST 0/3 correct; 2 of 3 bubble sorts used `sorted()`. **After feedback:** optimal BST 54–76× faster; bubble sort 0.97 / 1.02 / 0.89. Now reported by `control_results.py` and in §3.8(d)/§4.11(d). | 🟡 reply not updated; ⚠️ dates of the feedback chats needed (TODO in the paper) |
| 9 | Running-time differences vs real energy | Separated throughout; RAPL confirms it | ✅ |

## Reviewer 3

| # | Comment | What we've done | Status |
|---|---|---|---|
| 1 | Align contribution with what is measured; hardware validation | Reframed as modelled energy; RAPL cross-check | ✅ |
| 2 | 22% gap; interleaved runs | Blocks run; gap attributed to the session | ✅ |
| 3 | Correctness at every size | 189/189 validated, plus 732 runs on additional inputs. The compatible determinants pass at all 3 sizes. | ✅ |
| 4 | Exclude determinant; recompute; verify n=1024 | Recomputed with the compatible determinants. Numbers change slightly: Mann–Whitney 16 of 36 significant (was 17 of 33); scores 1.064 / 1.088 / 1.063; totals 9.74 / 9.78 / 9.60 Wh. The conclusion doesn't change. | 🟡 reply not updated |
| 5 | Conclusions about models; multiple generations | Claims restricted to the sampled implementations | ✅ |
| 6 | One input per size; Tarjan has one component | Input regimes run: differences persist, and a Tarjan difference appears | ✅ |
| 7 | Significance vs reproducibility vs equivalence | Bootstrap intervals, TOST, block intervals with Holm correction | ✅ |
| 8 | Valid case set; explicit weighting | Balanced scores and leave-one-algorithm-out, recomputed with the determinant | 🟡 reply not updated |
| 9 | Ablations | All run; each single change explains its difference | ✅ |
| 10 | Released code reproduces the analysis | `reanalysis.py` (both determinant versions), `mwu_analysis.py` (it failed on the current `results/` folder and now works again), `control_results.py`, the new determinant runner and README commands. All pushed. Tag and public repository pending. | 🟡 |

**15 of 24 fully done.** Nothing more has to run on the lab PC.

## What's left

1. **Letters:** update them for the determinant (R1.3, R2.6, R3.4, R3.8) and the post-feedback results (R2.8). The manuscript is done, apart from two TODOs on the feedback chats in §3.8(d).
1b. **Figures:** upload the regenerated `fig2.pdf` and `fig3.pdf` (in `claude/`) to the Overleaf `images/` folder.
1c. **Repository:** commit the post-feedback implementations (`generated_code/*_eff_fix*`), which are on the lab PC but not in git.
2. **From the authors:** the dates of the feedback chats (R2.8) and a sentence on why more generations were not sampled (R2.2).
3. **Final:** compile the PDF on Overleaf, shorten the abstract, check the letters in Word, tag `R1` and make the repository public. Don't merge into `main`.
