"""Aggregate metrics of the manuscript (Tables 8 and 9 and the counts in Sections 4.4-4.6).

Run analysis/mwu_analysis.py first; this script reads its outputs.

Usage: python -I analysis/aggregates.py <mwu_out_dir>

Inputs  (written by mwu_analysis.py):
    <mwu_out_dir>/summary.csv        per model and case: means, SDs, resolution class ("regime")
    <mwu_out_dir>/tests_energy.csv   pairwise Welch / Mann-Whitney tests on energy, Holm-adjusted
    <mwu_out_dir>/all_runs.csv       every run (used for the emission totals)
Outputs (written to the same directory):
    aggregates.csv       Table 8
    family_scores.csv    Table 9
    ratios_to_best.csv   r_{l,c} for every case (Eq. 4)
    robust_outcomes.csv  robustly best / worst model per class-C case

Definitions (Section 3.5):
    r_{l,c} = mean energy of model l in case c / lowest mean energy in case c
    S_l     = geometric mean of r_{l,c} over a set of cases
    win     = lowest mean energy in a case
    robust win (loss) = energy significantly lower (higher) than BOTH other models
                        after Holm correction (alpha = 0.05)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

LLMS = ["chatgpt", "claude", "gemini"]
ALPHA = 0.05

out_dir = Path(sys.argv[1])
summ = pd.read_csv(out_dir / "summary.csv")
tests = pd.read_csv(out_dir / "tests_energy.csv")
runs = pd.read_csv(out_dir / "all_runs.csv")

# ---- ratios to best and scores ---------------------------------------------
wide = summ.pivot_table(index=["family", "algorithm", "n", "regime"], columns="llm", values="E_mean")[LLMS]
ratios = wide.div(wide.min(axis=1), axis=0)
ratios.to_csv(out_dir / "ratios_to_best.csv")

idx = wide.index
is_c = idx.get_level_values("regime") == "C"
is_det = idx.get_level_values("algorithm") == "matrix_determinant"
is_det_1024 = is_det & (idx.get_level_values("n") == 1024)
is_str_1024 = (idx.get_level_values("algorithm") == "strassen_algorithm") & (idx.get_level_values("n") == 1024)


def score(r):
    return np.exp(np.log(r).mean())


# ---- robust wins / losses ------------------------------------------------
def robust(test):
    """Per class-C case, the model significantly lower / higher than both others."""
    rows = []
    for (algo, n), case in tests.groupby(["algorithm", "n"]):
        lower = {m: 0 for m in LLMS}
        higher = {m: 0 for m in LLMS}
        for _, r in case.iterrows():
            if r[f"p_{test}_holm"] >= ALPHA:
                continue
            a, b = r.pair.split("-")
            # rel_diff_mean > 0  <=>  mean of a > mean of b
            hi, lo = (a, b) if r.rel_diff_mean > 0 else (b, a)
            higher[hi] += 1
            lower[lo] += 1
        best = next((m for m in LLMS if lower[m] == 2), None)
        worst = next((m for m in LLMS if higher[m] == 2), None)
        rows.append(dict(algorithm=algo, n=n, test=test, robust_best=best, robust_worst=worst))
    return pd.DataFrame(rows)


rob = pd.concat([robust("welch"), robust("mwu")], ignore_index=True)
rob.to_csv(out_dir / "robust_outcomes.csv", index=False)


def counts(series):
    return series.value_counts().reindex(LLMS, fill_value=0)


emis = runs.groupby(["llm", "algorithm", "n"])["emissions"].mean().groupby("llm").sum() * 1e3  # g

table8 = pd.DataFrame({
    "Total energy per benchmark pass (Wh)": wide.sum() / 1e3,
    "Total emissions per benchmark pass (g CO2eq)": emis.reindex(LLMS),
    "Total energy, resolvable cases only (Wh)": wide[is_c].sum() / 1e3,
    "Total energy excluding Strassen n=1024 (Wh)": wide[~is_str_1024].sum() / 1e3,
    "Total energy excluding determinant n=1024 (Wh)": wide[~is_det_1024].sum() / 1e3,
    "Wins by lowest mean (resolvable cases)": counts(wide[is_c].idxmin(axis=1)),
    "Robust wins (Welch)": counts(rob[rob.test == "welch"].robust_best),
    "Robust wins (MWU)": counts(rob[rob.test == "mwu"].robust_best),
    "Robust losses (Welch)": counts(rob[rob.test == "welch"].robust_worst),
    "Robust losses (MWU)": counts(rob[rob.test == "mwu"].robust_worst),
    "Score S_l (resolvable cases)": score(ratios[is_c]),
    "Score S_l excluding determinant": score(ratios[is_c & ~is_det]),
}).T
table8.to_csv(out_dir / "aggregates.csv")

c_ratios = ratios[is_c]
table9 = c_ratios.groupby(level="family").apply(score)
table9["n_cases"] = c_ratios.groupby(level="family").size()
table9.to_csv(out_dir / "family_scores.csv")

pd.set_option("display.width", 200)
print(f"resolvable (class C) cases: {int(is_c.sum())} of {len(wide)}")
print("\n===== Table 8: aggregate metrics =====")
print(table8.round(3).to_string())
print("\n===== Table 9: score S_l per family (resolvable cases) =====")
print(table9.round(3).to_string())
print("\n===== Robustly best / worst per resolvable case =====")
print(rob.to_string(index=False))
