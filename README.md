# Modelled Execution Energy of LLM-Generated Algorithm Implementations

Code, data and analysis for the paper *Modelled Execution Energy of LLM-Generated Algorithm Implementations: A Methodological Case Study of Software-Based Energy Estimation*.

## What the project does

We asked three assistants, ChatGPT (GPT-4o), Claude (Sonnet 5) and Gemini (3.6 Flash), to implement 21 classical algorithms in Python from identical prompts. We then ran every implementation at three input sizes, ten times each, and estimated its energy use with [CodeCarbon](https://github.com/mlco2/codecarbon): 21 algorithms × 3 sizes × 3 models × 10 runs = 1890 executions.

The study asks whether the implementations differ in energy use, and whether a software-based estimator can resolve those differences at all.

| Family | Algorithms | Input sizes |
|---|---|---|
| Sorting | bubble, merge, heap, radix, counting sort | 1000, 10,000, 100,000 |
| Graph | Dijkstra, Bellman–Ford, Kruskal, Prim, Tarjan SCC, Dinic | 10, 100, 1000 |
| Matrix | naive multiplication, Strassen, transpose, LU decomposition, determinant | 8, 128, 1024 |
| Dynamic programming | Fibonacci | 1000, 10,000, 100,000 |
| | LCS, edit distance | 100, 1000, 10,000 |
| | 0/1 knapsack, optimal BST | 10, 100, 1000 |

## Main findings

- Only 12 of the 63 algorithm–size cases run long enough for the estimator to resolve them.
- In those 12 cases, 15 of 36 pairwise energy differences are significant with Welch's test and 16 with the Mann–Whitney test, after Holm correction.
- The data do not support naming one model as the most energy-efficient.
- Leaving out the energy of the unused GPU changes the ranking in three of the 12 cases and raises the significant differences to 17 and 21. No significant difference reverses direction.

CodeCarbon models CPU and RAM power instead of measuring it, so the energy values mostly reflect running time.

## Repository layout

| Path | Contents |
|---|---|
| `prompts/` | The 21 prompts given to all three models |
| `generated_code/<model>/` | The measured implementations |
| `generated_code/<model>_compat/`, `<model>_eff/` | Code from the input-compatible and the efficiency-oriented prompts |
| `data/` | Benchmark inputs |
| `benchmarks/` | Input generator and measurement runners |
| `validation/` | Correctness checks against independent references |
| `experiments/` | Control experiments and their prompts |
| `results/<model>/`, `results/<model>_compat/` | Raw CodeCarbon logs, one row per run |
| `results/stats/`, `results/controls/`, `results/figures/` | Statistical results, control experiments, figures |
| `analysis/` | Scripts that turn the raw logs into the reported numbers |
| `plots/` | Descriptive plots of the median emissions |

## Setup

```bash
python -m pip install -r requirements.txt
```

The measurements used Python 3.11.9 and CodeCarbon 3.2.9 on Windows 11 (Intel Core i9-13900F, 64 GB RAM, NVIDIA RTX 4070). Run all commands from the repository root.

## Reproduce the analysis

These commands use the raw logs already in `results/` and take less than a minute in total.

```bash
python analysis/reanalysis.py --repo . --out results/stats        # tests, intervals, scores, totals
python analysis/gpu_sensitivity.py --repo . --out results/stats   # the same tests without GPU energy
python analysis/make_figures.py . results/figures results/stats   # figures
python analysis/control_results.py                                # control experiments (prints a report)
```

The main outputs in `results/stats/` are `summary.json`, `tests_qualified_energy.csv`, `tests_qualified_duration.csv` and `gpu_sensitivity.json`.

## Check correctness

```bash
python validation/validate_all.py --repo . --suite benchmark   # all 189 measured combinations, over an hour
```

The results are in `results/validation_*.csv`. The script resumes from an existing results file, so move that file away to repeat the checks from the start.

## Repeat the measurements

```bash
python benchmarks/sorting_runner.py
python benchmarks/graph_runner.py
python benchmarks/matrix_runner.py
python benchmarks/dp_runner.py
python benchmarks/determinant_compat_runner.py
```

CodeCarbon appends to existing logs, so move `results/` away first. The commands for the control experiments are described in `experiments/run_controls.py`.

## Note on the determinant

The original determinant prompt does not suit floating-point inputs. The ChatGPT and Gemini versions give wrong results on them, and the measured Claude version replaced a first one that also failed (kept in `validation/first_generation/`). The main analysis therefore uses determinants generated from a compatible prompt, which are correct for all three models.
