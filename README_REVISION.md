# Revision package (R1)

Copy the folders `analysis/`, `validation/`, `experiments/` and this README into the root of the
repository (next to `data/`, `generated_code/`, `results/`, `benchmarks/`). All commands below are run from
the repository root. Measurements in the original campaign used Python 3.11.9 and CodeCarbon 3.2.9.

    pip install -r requirements.txt

## 1. Reproduce every number of the paper from the raw logs (minutes)

    python analysis/reanalysis.py --repo . --out results/stats
    python analysis/make_figures.py . results/figures results/stats

`reanalysis.py` reproduces the submitted analysis exactly (36 tests: 24/18 Welch, 26/20 Mann-Whitney,
32 agreements; totals 10.09/9.79/10.37 Wh; scores 1.16/1.08/1.22) and computes the revision's analyses:
correctness-qualified family (33 tests), bootstrap CIs, TOST equivalence (5%, 10%), case- and
algorithm-balanced scores, leave-one-algorithm-out, totals with CIs, dependence diagnostics, the
identical-code gap and the metering mechanism (t_E = CPU energy / CPU power). Outputs: `results/stats/*.csv`,
`summary.json`; figures `fig4.pdf` (Figure 1 of the revision) and `fig5.pdf` (Figure 5).

## 2. Correctness, completion and input-mutation validation

    python validation/validate_all.py --repo . --suite benchmark     # all 189 measured combinations
    python validation/validate_all.py --repo . --suite extended      # 732 additional inputs/regimes
    python validation/validate_all.py --repo . --suite determinant   # first generation + scaled n=1024
    python analysis/make_validation_table.py results                 # rows of Table 2

Every job runs in a fresh process with a time-out; results are appended and the script resumes where it
stopped. The benchmark suite needs roughly 1-1.5 h (Strassen n=1024 about 10 min per model).
NOTE: in the environment used to prepare the revision, see `results/validation_benchmark.csv` for which
combinations were completed; re-run the benchmark suite to complete the rest and update Table 2.

## 3. Control experiments on the original machine (Section 3.8)

Close all applications, use the same machine, Python and CodeCarbon version. Pick a performance-core
index for `--affinity` (on the i9-13900F, Windows typically numbers the P-core threads first, 0-15; check in Task Manager). Run on at least two days.

    # (a) calibration + amplification of class A/B cases + untracked run time
    python experiments/run_controls.py calibrate --out results/controls/calibration.csv
    # (b) randomised blocks, 3 implementations + identical-code control, qualified cases
    python experiments/run_controls.py blocks --blocks 10 --affinity 0 --out results/controls/blocks.csv
    python experiments/run_controls.py blocks --blocks 5 --affinity 0 --cases strassen_algorithm:1024 --out results/controls/blocks_strassen1024.csv
    # (c) hardware cross-check: start LibreHardwareMonitor as administrator, then add --lhm --idle-s 30
    python experiments/run_controls.py blocks --blocks 5 --affinity 0 --lhm --idle-s 30 --cases lu_decomposition:1024,naive_matrix_multiplication:1024,bubble_sort:100000,lcs:10000,dinic:1000 --out results/controls/hardware.csv
    #     or, with an external wall meter: --marker-file results/controls/markers.csv
    # (d) generations k=2..5 in generated_code/<model>_g<k>/ (collect with experiments/collect_generations.py,
    #     protocol in experiments/GENERATION_PROTOCOL.md; validate with validate_all.py --suite new first)
    python experiments/run_controls.py blocks --blocks 10 --affinity 0 --arms chatgpt,chatgpt_g2,chatgpt_g3,chatgpt_g4,chatgpt_g5,claude,claude_g2,claude_g3,claude_g4,claude_g5,gemini,gemini_g2,gemini_g3,gemini_g4,gemini_g5 --cases dinic:1000,knapsack_01:1000,naive_matrix_multiplication:1024,optimal_bst:1000,lcs:10000,bubble_sort:10000 --out results/controls/generations.csv
    # (e) compatible prompts (generated_code/<model>_compat/). The efficiency prompts (<model>_eff/) are not
    #     collected for now; if they are, run the first command as well.
    # python experiments/run_controls.py blocks --blocks 10 --affinity 0 --arms chatgpt,chatgpt_eff,claude,claude_eff,gemini,gemini_eff --out results/controls/efficiency.csv
    python experiments/run_controls.py blocks --blocks 10 --affinity 0 --arms chatgpt,chatgpt_compat,claude,claude_compat,gemini,gemini_compat --cases dinic:1000 --out results/controls/compat_dinic.csv
    python experiments/run_controls.py blocks --blocks 10 --affinity 0 --arms chatgpt_compat,claude_compat,gemini_compat --cases matrix_determinant:128,matrix_determinant:1024 --out results/controls/compat_determinant.csv
    # (f) ablations
    python experiments/run_controls.py ablations --blocks 10 --affinity 0 --out results/controls/ablations.csv
    python experiments/run_controls.py ablations --blocks 5 --affinity 0 --ablations strassen_cutoff --out results/controls/ablations_strassen.csv
    # (g) input regimes
    python experiments/run_controls.py blocks --blocks 10 --affinity 0 --cases "bubble_sort:10000:n10000_sorted,bubble_sort:10000:n10000_reversed,bubble_sort:10000:n10000_duplicates_0-100,bubble_sort:10000:n10000_random_seed1,dinic:1000:V1000_sparse_connected_seed21,prim:1000:V1000_sparse_connected_seed21,tarjan_scc:1000:V1000_directed_multiSCC_seed31" --out results/controls/inputs.csv
    # analysis of any block file: block-level ratios with 95% t-intervals across blocks
    python experiments/run_controls.py analyze --inp results/controls/blocks.csv --save results/controls/blocks_effects.csv

Validate every new generation before timing it:

    python validation/validate_all.py --repo . --suite new      # every *_g<k>, *_eff, *_compat directory, all 3 sizes

Results go to `results/validation_new.csv`; the (sign, logabsdet) determinant is checked against NumPy slogdet at
every size, including n = 1024. Fill Table 17 and Section 4.11 with the results; if an experiment is not run,
delete its item in Section 3.8 and Table 17 and in the response letters.

## Files
- analysis/: load_logs.py, reanalysis.py, make_figures.py, make_validation_table.py
- validation/: validate_all.py, references.py (self-tested), first_generation/claude_matrix_determinant_v1.py
- experiments/: run_controls.py, variants.py, prompts_efficiency/ (21 prompts), prompts_compatible/ (determinant, Dinic)
- results/: validation_*.csv and logs, stats/, figures/
