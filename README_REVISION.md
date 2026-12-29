# Revision package (R1)

Analyses, validation and control experiments added in the first revision. All commands below are run from
the repository root. Measurements in the original campaign used Python 3.11.9 and CodeCarbon 3.2.9.

    pip install -r requirements.txt

## 1. Reproduce every number of the paper from the raw logs (minutes)

    python analysis/reanalysis.py --repo . --out results/stats
    python analysis/make_figures.py . results/figures results/stats

`reanalysis.py` reproduces the submitted analysis exactly (36 tests: 24/18 Welch, 26/20 Mann-Whitney,
32 agreements; totals 10.09/9.79/10.37 Wh; scores 1.16/1.08/1.22) and computes the revision's analyses:
bootstrap CIs, TOST equivalence (5%, 10%), case- and algorithm-balanced scores, leave-one-algorithm-out,
totals with CIs, dependence diagnostics, the identical-code gap and the metering mechanism
(t_E = CPU energy / CPU power). Outputs: `results/stats/*.csv`, `summary.json`; figures `fig4.pdf`
(Figure 1 of the revision) and `fig5.pdf` (Figure 5).

Determinant. The first-generation determinants failed validation (Section 3.2). In the revision's primary
analysis (`tests_qualified_*.csv`, `case_summary.csv`, top-level keys of `summary.json`) they are replaced,
at every size, by the compatible-prompt determinants, measured with the original protocol (same inputs,
sizes and ten runs, online tracker) on 5 Dec 2026:

    python benchmarks/determinant_compat_runner.py      # writes results/<model>_compat/matrix/matrix_determinant/

This gives 12 resolvable cases and 36 tests. The other 60 cases are the submitted logs. The analysis of the
submitted data without the determinant at n=1024 (11 cases, 33 tests) is kept as a sensitivity analysis:
`tests_excl_determinant_*.csv` and `summary.json["excl_determinant"]`. `case_summary_submitted.csv` holds
the per-case summary of the submitted data. `analysis/load_logs.py` loads either version
(`load_runs(determinant="original" | "compatible")`).

GPU sensitivity. All implementations are CPU-based, so the primary analysis is repeated on CPU + RAM energy only:

    python analysis/gpu_sensitivity.py --repo . --out results/stats

Outputs: `tests_qualified_energy_noGPU.csv` and `gpu_sensitivity.json`.

The submitted pipeline (`analysis/mwu_analysis.py` and `analysis/aggregates.py`, Tables 8 and 9) takes the
same choice as an optional third argument:

    python -I analysis/mwu_analysis.py results analysis_out/tests              # submitted data
    python -I analysis/mwu_analysis.py results analysis_out/tests compatible   # compatible determinants
    python -I analysis/aggregates.py analysis_out/tests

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

Lettering follows the revised paper: (a) calibration, (b) randomised blocks, (c) hardware cross-check,
(d) efficiency-oriented (4 cases) and compatible prompts, (e) ablations, (f) input regimes. The earlier
generation experiment was dropped.

Close all applications, use the same machine, Python and CodeCarbon version. Pick a performance-core
index for `--affinity` (on the i9-13900F, Windows typically numbers the P-core threads first, 0-15; check in Task Manager). Run on at least two days.

    # (a) calibration + amplification of class A/B cases + untracked run time
    python experiments/run_controls.py calibrate --out results/controls/calibration.csv
    # (b) randomised blocks, 3 implementations + identical-code control, qualified cases
    python experiments/run_controls.py blocks --blocks 10 --affinity 0 --out results/controls/blocks.csv
    python experiments/run_controls.py blocks --blocks 5 --affinity 0 --cases strassen_algorithm:1024 --out results/controls/blocks_strassen1024.csv
    # (c) hardware cross-check: --rapl reads the RAPL package-energy counter through Windows' built-in Energy Meter
    #     performance counters (no driver or admin rights needed; LibreHardwareMonitor >= 0.9.5 has no WMI provider,
    #     and v0.9.4 exposed no CPU power sensor on the lab PC). --lhm is kept for machines where LHM works.
    python experiments/run_controls.py blocks --blocks 5 --affinity 0 --rapl --idle-s 30 --cases lu_decomposition:1024,naive_matrix_multiplication:1024,bubble_sort:100000,lcs:10000,dinic:1000 --out results/controls/hardware.csv
    #     or, with an external wall meter: --marker-file results/controls/markers.csv
    # (d) efficiency-oriented prompts for 4 cases (generated_code/<model>_eff/; collect with
    #     experiments/collect_generations.py, protocol in experiments/GENERATION_PROTOCOL.md, validate with
    #     validate_all.py --suite new first). Strassen n=1024 (~10 min per original run) in separate blocks, as in (b).
    #     Rough cost if the efficient versions are not faster: ~25 min per block for the first command (10 blocks ~4 h),
    #     ~35-60 min per block for the second (5 blocks ~3-5 h).
    #     optimal_bst is NOT timed: all three *_eff versions fail validation (results/validation_new.csv).
    python experiments/run_controls.py blocks --blocks 10 --affinity 0 --arms chatgpt,chatgpt_eff,claude,claude_eff,gemini,gemini_eff --cases dinic:1000,bubble_sort:100000 --out results/controls/efficiency.csv
    python experiments/run_controls.py blocks --blocks 5 --affinity 0 --arms chatgpt,chatgpt_eff,claude,claude_eff,gemini,gemini_eff --cases strassen_algorithm:1024 --out results/controls/efficiency_strassen1024.csv
    # (d) compatible prompts (generated_code/<model>_compat/, already collected and validated)
    python experiments/run_controls.py blocks --blocks 10 --affinity 0 --arms chatgpt,chatgpt_compat,claude,claude_compat,gemini,gemini_compat --cases dinic:1000 --out results/controls/compat_dinic.csv
    python experiments/run_controls.py blocks --blocks 10 --affinity 0 --arms chatgpt_compat,claude_compat,gemini_compat --cases matrix_determinant:128,matrix_determinant:1024 --out results/controls/compat_determinant.csv
    # (e) ablations
    python experiments/run_controls.py ablations --blocks 10 --affinity 0 --out results/controls/ablations.csv
    python experiments/run_controls.py ablations --blocks 5 --affinity 0 --ablations strassen_cutoff --out results/controls/ablations_strassen.csv
    # (f) input regimes
    python experiments/run_controls.py blocks --blocks 10 --affinity 0 --cases "bubble_sort:10000:n10000_sorted,bubble_sort:10000:n10000_reversed,bubble_sort:10000:n10000_duplicates_0-100,bubble_sort:10000:n10000_random_seed1,dinic:1000:V1000_sparse_connected_seed21,prim:1000:V1000_sparse_connected_seed21,tarjan_scc:1000:V1000_directed_multiSCC_seed31" --out results/controls/inputs.csv
    # analysis of any block file: block-level ratios with 95% t-intervals across blocks
    python experiments/run_controls.py analyze --inp results/controls/blocks.csv --save results/controls/blocks_effects.csv
    # every number of Section 4.11 and Table 17 (writes results/controls/control_results.txt and the effect tables)
    python analysis/control_results.py --out results/controls

Validate every new generation before timing it:

    python validation/validate_all.py --repo . --suite new      # every *_eff and *_compat directory, all 3 sizes

Results go to `results/validation_new.csv`; the (sign, logabsdet) determinant is checked against NumPy slogdet at
every size, including n = 1024. Fill Table 17 and Section 4.11 with the results; if an experiment is not run,
delete its item in Section 3.8 and Table 17 and in the response letters.

## Files
- analysis/: load_logs.py, reanalysis.py, make_figures.py, make_validation_table.py, control_results.py
- validation/: validate_all.py, references.py (self-tested), first_generation/claude_matrix_determinant_v1.py
- experiments/: run_controls.py, variants.py, prompts_efficiency/ (4 prompts: optimal_bst, dinic, strassen_algorithm, bubble_sort), prompts_compatible/ (determinant, Dinic)
- results/: validation_*.csv and logs, stats/, figures/
