> **Out of date.** See `REVISION_HANDOFF.md` in the repository root for the current status.

# Revision R1: what's done and what remains

The folder `D:\Desktop\claude\claude` holds the **R1 revision package** for the paper, ready for resubmission. It contains the revised manuscript, the three response letters to the reviewers and the code behind the changes. Most of the work is done. What remains are 17 `\todo` markers in the `.tex` and about 23 `[AUTHORS: …]` markers in the letters, which only the authors can fill in.

The subfolder `files (1)` is an exact copy of the rest of the folder and can be ignored or deleted.

## Contents

| File | Purpose |
|---|---|
| `Manuscript-R1.tex` / `.pdf` | The revised paper. Changes are colour-coded: red for Reviewer 1, green for Reviewer 2, blue for Reviewer 3. Missing items appear in magenta as `TODO (authors)`. |
| `Response_to_Reviewer_1/2/3.docx` | Responses to every comment, with the sections where each change was made. |
| `fig4.pdf`, `fig5.pdf` | The new figures (Figure 1 and Figure 5 in the paper). |
| `revision_package/…` | The code: `analysis/`, `validation/`, `experiments/`, `results/`, with instructions in `README_REVISION.md`. |

## Already done

1. **New framing.** The title is now *"Modelled Execution Energy of LLM-Generated Algorithm Implementations: A Methodological Case Study of Software-Based Energy Estimation"*. The paper is presented as a methodological study of the energy estimator, not as a measurement of real energy use.
2. **CodeCarbon mechanism.** The source code of CodeCarbon 3.2.9 shows why short executions are not metered: a run is metered only if it lasts longer than about 50 ms. The existing logs confirm this: 1084 of the 1890 runs have t_E between 2 and 12 ms, and none falls between 11.7 and 53.4 ms. This explains classes A and B (new Section 4.2.4, Figure 1).
3. **Correctness validation.** Every implementation was checked against independent references (SciPy, Knuth, mathematical certificates) and on 732 additional inputs. Results are in `results/validation_*.csv` and in the new Table 2.
4. **Determinant excluded.** The determinant was removed from the primary comparison. The primary analysis now rests on 11 valid cases with 33 tests.
5. **New statistics.** The analysis was redone with bootstrap CIs, TOST equivalence, balanced scores and leave-one-algorithm-out. `analysis/reanalysis.py` reproduces exactly both the numbers of the original submission and the new ones.
6. **Disclosure about Claude's code.** The audit of the repository history showed that the measured Claude determinant was not a first generation. The paper and the letters state this openly.
7. **Narrower conclusions.** The claims now apply only to the specific sampled implementations, not to the models themselves. The paper also separates running-time differences from real energy savings explicitly.
8. **Control experiments.** Experiments (a) to (g) of Section 3.8 are designed and implemented (`experiments/run_controls.py`, `variants.py`, prompts) but **have not been run**.

## Still to do

### A. Only the authors know the answer

- Line 256 of the `.tex` and all three letters: describe exactly how the replacement Claude determinant was obtained (for example, was the failure reported in the same conversation?). Also confirm that no other generated file was edited.
- Line 260: confirm that no location was set in a CodeCarbon configuration file.
- Line 1327: the author list of the `mapping2026` reference is missing.

### B. Runs on the original machine (i9-13900F)

- **Strassen validation at n = 1024.** 3 of the 189 combinations are missing, about 10 minutes each:

  ```
  python validation/validate_all.py --repo . --suite benchmark
  ```

  Then run `make_validation_table.py` and update Table 2 and line 400.
- **Control experiments (a) to (g).** The commands are in `README_REVISION.md`, Section 3. Fill in Table 17 (lines 997–1007), Section 4.11 and every `[AUTHORS: results — Table 17, row …]` in the letters. Two of them need preparation:
  - (d) and (e) first need new code from the three LLMs: 5 generations for 6 algorithms, and answers to the efficiency prompts. Save them in `generated_code/<model>_g2…` and `<model>_eff`.
  - (c) needs LibreHardwareMonitor running as administrator, or an external wall meter.
- For any experiment that is not run, delete its item from Section 3.8, Table 17 and the letters. The package itself notes that the main conclusions do not depend on these experiments.
- If the results change any statement, also update the Abstract, Section 5.1 (RQs) and the Conclusions.

### C. Integration into the repository

- The package has **not yet been copied** into `D:\Documents\Programming\Python\Evaluating-the-Environmental-Impact-of-LLM-Generated-Software-PAPER`. That repository has no `experiments/` folder and no `README_REVISION.md`, and its `analysis/` and `validation/` folders contain only the old scripts. Copy `analysis/`, `validation/`, `experiments/`, `requirements.txt` and `README_REVISION.md` to the repository root, then run `reanalysis.py` and `make_figures.py` to confirm the numbers.
- Push, tag the release and cite it in the Data Availability statement (line 1136).

### D. Final check before submission

Search for `\todo` and `[AUTHORS` so that none remain, then recompile the PDF.
