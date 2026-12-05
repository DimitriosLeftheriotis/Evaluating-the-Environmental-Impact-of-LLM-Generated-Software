"""Per-run statistical re-analysis of the CodeCarbon logs.

Usage: python -I mwu_analysis.py <results_dir> <out_dir> [original|compatible]
  <results_dir> = results/ folder of the repository (results/<llm>/<family>/<algo>/<algo>_<n>.csv)
  original   (default) = the submitted data, first-generation determinants
  compatible = determinant at every size replaced by the compatible-prompt implementations
               (results/<llm>_compat/matrix/matrix_determinant/, measured 5 Dec 2026)
"""
import sys, itertools, json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

res_dir, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
mode = sys.argv[3] if len(sys.argv) > 3 else "original"
assert mode in ("original", "compatible"), mode
out_dir.mkdir(parents=True, exist_ok=True)
LLMS = ["chatgpt", "claude", "gemini"]

# Only the raw logs under results/<llm>/ (results/ also holds validation, controls and stats output).
files = [f for llm in LLMS for f in (res_dir / llm).rglob("*.csv")]
if mode == "compatible":
    files = [f for f in files if f.parent.name != "matrix_determinant"]
    files += [f for llm in LLMS for f in (res_dir / f"{llm}_compat" / "matrix" / "matrix_determinant").glob("*.csv")]
rows = []
for f in sorted(files):
    llm, fam, algo = f.relative_to(res_dir).parts[:3]
    llm = llm.removesuffix("_compat")
    n = int(f.stem.rsplit("_", 1)[1])
    d = pd.read_csv(f)
    d["llm"], d["family"], d["algorithm"], d["n"] = llm, fam, algo, n
    d["run"] = np.arange(1, len(d) + 1)
    rows.append(d)
raw = pd.concat(rows, ignore_index=True)
raw["timestamp"] = pd.to_datetime(raw["timestamp"])
raw["E_mWh"] = raw["energy_consumed"] * 1e6
raw.to_csv(out_dir / "all_runs.csv", index=False)
print("total runs:", len(raw), " runs per file:", raw.groupby(["llm", "algorithm", "n"]).size().value_counts().to_dict())

# ---- per-case summary & regime classification
g = raw.groupby(["family", "algorithm", "n", "llm"])
summ = g.agg(t_mean=("duration", "mean"), t_sd=("duration", "std"),
             E_mean=("E_mWh", "mean"), E_sd=("E_mWh", "std"),
             E_med=("E_mWh", "median"), t_med=("duration", "median")).reset_index()
case_regime = {}
for (fam, algo, n), c in summ.groupby(["family", "algorithm", "n"]):
    if (c.t_mean >= 1).all():
        reg = "C"
    elif (c.E_mean < 0.1).all():
        reg = "A"
    else:
        reg = "B"
    case_regime[(fam, algo, n)] = reg
summ["regime"] = [case_regime[(a, b, c)] for a, b, c in zip(summ.family, summ.algorithm, summ.n)]
summ.to_csv(out_dir / "summary.csv", index=False)
print("regimes:", pd.Series(case_regime.values()).value_counts().to_dict())


def a12(x, y):
    """Vargha-Delaney A12: P(X>Y)+0.5P(X=Y)."""
    x, y = np.asarray(x), np.asarray(y)
    gt = (x[:, None] > y[None, :]).sum()
    eq = (x[:, None] == y[None, :]).sum()
    return (gt + 0.5 * eq) / (len(x) * len(y))


def holm(p):
    p = np.asarray(p); m = len(p); order = np.argsort(p)
    adj = np.empty(m); running = 0
    for k, i in enumerate(order):
        running = max(running, (m - k) * p[i]); adj[i] = min(1, running)
    return adj


def tests(metric):
    out = []
    for (fam, algo, n), reg in case_regime.items():
        if reg != "C":
            continue
        sub = raw[(raw.algorithm == algo) & (raw.n == n)]
        for a, b in itertools.combinations(LLMS, 2):
            x = sub[sub.llm == a][metric].values
            y = sub[sub.llm == b][metric].values
            ties = len(np.unique(np.concatenate([x, y]))) < len(x) + len(y)
            mw = stats.mannwhitneyu(x, y, alternative="two-sided",
                                    method="asymptotic" if ties else "exact")
            w = stats.ttest_ind(x, y, equal_var=False)
            out.append(dict(algorithm=algo, n=n, pair=f"{a}-{b}", U=mw.statistic,
                            p_mwu=mw.pvalue, A12=a12(x, y), t_welch=w.statistic, p_welch=w.pvalue,
                            ties=ties, rel_diff_mean=100 * (x.mean() / y.mean() - 1),
                            rel_diff_median=100 * (np.median(x) / np.median(y) - 1)))
    df = pd.DataFrame(out)
    df["p_mwu_holm"] = holm(df.p_mwu)
    df["p_welch_holm"] = holm(df.p_welch)
    return df


for metric, tag in [("E_mWh", "energy"), ("duration", "duration")]:
    df = tests(metric)
    df.to_csv(out_dir / f"tests_{tag}.csv", index=False)
    print(f"\n===== {tag} =====")
    print("MWU  unadj sig:", (df.p_mwu < .05).sum(), " Holm sig:", (df.p_mwu_holm < .05).sum())
    print("Welch unadj sig:", (df.p_welch < .05).sum(), " Holm sig:", (df.p_welch_holm < .05).sum())
    print("agreement Holm MWU vs Welch:", ((df.p_mwu_holm < .05) == (df.p_welch_holm < .05)).sum(), "/", len(df))
    pd.set_option("display.width", 250)
    print(df[["algorithm", "n", "pair", "U", "p_mwu", "p_mwu_holm", "A12", "t_welch", "p_welch_holm", "ties"]].round(5).to_string())
