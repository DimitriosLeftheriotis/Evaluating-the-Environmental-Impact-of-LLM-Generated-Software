"""Regenerate every table and statistical decision of the manuscript from the raw CodeCarbon logs,
and compute the additional analyses requested in the review.

Usage:  python analysis/reanalysis.py --repo <path-to-repo> [--out results]
Writes CSV files to <out>/ and prints a compact summary.
"""
import argparse, itertools, json, math
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

from load_logs import load_runs

LLMS = ["chatgpt", "claude", "gemini"]
PAIRS = list(itertools.combinations(LLMS, 2))
RNG = np.random.default_rng(20261120)
EXCLUDED_INVALID = {("matrix_determinant", 1024)}      # first-generation determinant: failed correctness / provenance (Section 3.2)


def holm(p):
    p = np.asarray(p, float); m = len(p); order = np.argsort(p)
    rej = np.zeros(m, bool); adj = np.zeros(m)
    running = 0.0
    for k, i in enumerate(order):
        running = max(running, min(1.0, (m - k) * p[i])); adj[i] = running
    for k, i in enumerate(order):
        if p[i] <= 0.05 / (m - k):
            rej[i] = True
        else:
            break
    return rej, adj


def summarise(d):
    g = d.groupby(["family", "algorithm", "size", "llm"])
    s = g.agg(t_mean=("duration", "mean"), t_sd=("duration", "std"),
              E_mean=("E_mWh", "mean"), E_sd=("E_mWh", "std"),
              E_med=("E_mWh", "median"), t_med=("duration", "median")).reset_index()
    return s


def classify(s):
    out = {}
    for (fam, alg, n), g in s.groupby(["family", "algorithm", "size"]):
        if (g.E_mean < 0.1).all():
            out[(alg, n)] = "A"
        elif (g.t_mean >= 1.0).all():
            out[(alg, n)] = "C"
        else:
            out[(alg, n)] = "B"
    return out


def pairwise_tests(d, cases, metric):
    rows = []
    for alg, n in cases:
        for a, b in PAIRS:
            x = d[(d.algorithm == alg) & (d["size"] == n) & (d.llm == a)][metric].to_numpy()
            y = d[(d.algorithm == alg) & (d["size"] == n) & (d.llm == b)][metric].to_numpy()
            t, pw = stats.ttest_ind(x, y, equal_var=False)
            u = stats.mannwhitneyu(x, y, alternative="two-sided", method="exact")
            rows.append(dict(algorithm=alg, size=n, pair=f"{a}-{b}", t=t, p_welch=pw, U=u.statistic,
                             p_mwu=u.pvalue, ratio_means=x.mean() / y.mean(), ratio_medians=np.median(x) / np.median(y)))
    r = pd.DataFrame(rows)
    r["holm_welch"], r["padj_welch"] = holm(r.p_welch)
    r["holm_mwu"], r["padj_mwu"] = holm(r.p_mwu)
    return r


def robust_best(r, cases):
    """Model significantly lower than both others (Holm) per case, for a given test column."""
    res = {}
    for col in ("holm_welch", "holm_mwu"):
        best, worst = {}, {}
        for alg, n in cases:
            sub = r[(r.algorithm == alg) & (r["size"] == n)]
            for m in LLMS:
                beats, loses = 0, 0
                for _, row in sub.iterrows():
                    a, b = row.pair.split("-")
                    if m not in (a, b) or not row[col]:
                        continue
                    lower = (row.t < 0) if m == a else (row.t > 0)
                    beats += lower; loses += (not lower)
                if beats == 2:
                    best[(alg, n)] = m
                if loses == 2:
                    worst[(alg, n)] = m
        res[col] = (best, worst)
    return res


def boot_ratio(x, y, B=20000, stat=np.mean):
    """Percentile bootstrap CI of stat(x)/stat(y), resampling runs within each implementation."""
    xi = RNG.integers(0, len(x), (B, len(x))); yi = RNG.integers(0, len(y), (B, len(y)))
    r = stat(x[xi], axis=1) / stat(y[yi], axis=1)
    return np.percentile(r, [2.5, 97.5])


def tost_logratio(x, y, margin):
    """Welch TOST on log values: equivalence if the 90% CI of the ratio of geometric means lies in [1/(1+m), 1+m]."""
    lx, ly = np.log(x), np.log(y)
    diff = lx.mean() - ly.mean()
    vx, vy = lx.var(ddof=1) / len(lx), ly.var(ddof=1) / len(ly)
    se = math.sqrt(vx + vy)
    dfree = (vx + vy) ** 2 / (vx ** 2 / (len(lx) - 1) + vy ** 2 / (len(ly) - 1))
    tq = stats.t.ppf(0.95, dfree)
    lo, hi = math.exp(diff - tq * se), math.exp(diff + tq * se)
    return lo, hi, (lo > 1 / (1 + margin)) and (hi < 1 + margin)


def scores(s, cases, metric="E_mean", weighting="case"):
    """Geometric-mean ratio-to-best. weighting='case' (each case weight 1) or 'algorithm' (each algorithm weight 1)."""
    logr = {m: {} for m in LLMS}
    for alg, n in cases:
        g = s[(s.algorithm == alg) & (s["size"] == n)].set_index("llm")[metric]
        best = g.min()
        for m in LLMS:
            logr[m][(alg, n)] = math.log(g[m] / best)
    out = {}
    for m in LLMS:
        if weighting == "case":
            out[m] = math.exp(np.mean(list(logr[m].values())))
        else:
            per_alg = {}
            for (alg, n), v in logr[m].items():
                per_alg.setdefault(alg, []).append(v)
            out[m] = math.exp(np.mean([np.mean(v) for v in per_alg.values()]))
    return out


def boot_totals(d, cases, B=5000, metric="E_mWh"):
    """Bootstrap the per-model total over `cases` (runs resampled within case and model)."""
    arrays = {(alg, n, m): d[(d.algorithm == alg) & (d["size"] == n) & (d.llm == m)][metric].to_numpy()
              for alg, n in cases for m in LLMS}
    tot = {m: np.zeros(B) for m in LLMS}
    for (alg, n, m), x in arrays.items():
        idx = RNG.integers(0, len(x), (B, len(x)))
        tot[m] += x[idx].mean(axis=1)
    return tot


def autocorrelation(d, cases, metric="duration"):
    rows = []
    for alg, n in cases:
        for m in LLMS:
            x = d[(d.algorithm == alg) & (d["size"] == n) & (d.llm == m)].sort_values("timestamp")[metric].to_numpy()
            r1 = np.corrcoef(x[:-1], x[1:])[0, 1]
            rho, p = stats.spearmanr(np.arange(len(x)), x)
            rows.append(dict(algorithm=alg, size=n, llm=m, lag1=r1, trend_rho=rho, trend_p=p))
    return pd.DataFrame(rows)


def qualified_block(d, s, Q, out, tag):
    """Pairwise tests with bootstrap CIs and TOST, scores, totals and sensitivity over the case set Q."""
    summary = {}
    rQE = pairwise_tests(d, Q, "E_mWh"); rQt = pairwise_tests(d, Q, "duration")
    for r in (rQE, rQt):
        lo, hi, eq5, eq10, ci_lo, ci_hi = [], [], [], [], [], []
        for _, row in r.iterrows():
            a_, b_ = row.pair.split("-")
            x = d[(d.algorithm == row.algorithm) & (d["size"] == row["size"]) & (d.llm == a_)]
            y = d[(d.algorithm == row.algorithm) & (d["size"] == row["size"]) & (d.llm == b_)]
            col = "E_mWh" if r is rQE else "duration"
            x, y = x[col].to_numpy(), y[col].to_numpy()
            c = boot_ratio(x, y); ci_lo.append(c[0]); ci_hi.append(c[1])
            l5, h5, e5 = tost_logratio(x, y, 0.05); _, _, e10 = tost_logratio(x, y, 0.10)
            lo.append(l5); hi.append(h5); eq5.append(e5); eq10.append(e10)
        r["boot95_lo"], r["boot95_hi"], r["tost90_lo"], r["tost90_hi"], r["equiv_5pct"], r["equiv_10pct"] = ci_lo, ci_hi, lo, hi, eq5, eq10
    rQE.to_csv(out / f"tests_{tag}_energy.csv", index=False); rQt.to_csv(out / f"tests_{tag}_duration.csv", index=False)
    rbE = robust_best(rQE, Q); rbt = robust_best(rQt, Q)
    summary["qualified"] = dict(
        n_cases=len(Q), n_tests=len(rQE),
        welch_unadj=int((rQE.p_welch < .05).sum()), welch_holm=int(rQE.holm_welch.sum()),
        mwu_unadj=int((rQE.p_mwu < .05).sum()), mwu_holm=int(rQE.holm_mwu.sum()),
        agree=int((rQE.holm_welch == rQE.holm_mwu).sum()),
        dur_welch_holm=int(rQt.holm_welch.sum()), dur_mwu_holm=int(rQt.holm_mwu.sum()),
        equiv5=int(rQE.equiv_5pct.sum()), equiv10=int(rQE.equiv_10pct.sum()),
        dur_equiv5=int(rQt.equiv_5pct.sum()), dur_equiv10=int(rQt.equiv_10pct.sum()),
        robust_best_welch={f"{k[0]}@{k[1]}": v for k, v in rbE["holm_welch"][0].items()},
        robust_best_mwu={f"{k[0]}@{k[1]}": v for k, v in rbE["holm_mwu"][0].items()},
        robust_worst_welch={f"{k[0]}@{k[1]}": v for k, v in rbE["holm_welch"][1].items()},
        robust_worst_mwu={f"{k[0]}@{k[1]}": v for k, v in rbE["holm_mwu"][1].items()},
        robust_best_dur_welch={f"{k[0]}@{k[1]}": v for k, v in rbt["holm_welch"][0].items()},
        robust_best_dur_mwu={f"{k[0]}@{k[1]}": v for k, v in rbt["holm_mwu"][0].items()},
    )
    # wins by lowest mean energy / duration
    wins = {m: 0 for m in LLMS}; wins_t = {m: 0 for m in LLMS}
    for alg, n in Q:
        g = s[(s.algorithm == alg) & (s["size"] == n)].set_index("llm")
        wins[g.E_mean.idxmin()] += 1; wins_t[g.t_mean.idxmin()] += 1
    summary["qualified"]["wins_energy"] = wins; summary["qualified"]["wins_duration"] = wins_t
    # scores: case-weighted vs algorithm-balanced, energy and duration
    summary["scores_Q"] = {w: {k: round(v, 4) for k, v in scores(s, Q, "E_mean", w).items()} for w in ("case", "algorithm")}
    summary["scores_Q_duration"] = {w: {k: round(v, 4) for k, v in scores(s, Q, "t_mean", w).items()} for w in ("case", "algorithm")}
    # leave-one-algorithm-out sensitivity (algorithm-balanced energy score)
    loo = {}
    for alg in sorted({k[0] for k in Q}):
        sub = [k for k in Q if k[0] != alg]
        loo[alg] = {k: round(v, 3) for k, v in scores(s, sub, "E_mean", "algorithm").items()}
    summary["loo_algorithm_scores"] = loo
    # family scores (case-weighted and algorithm-balanced)
    fam = {}
    for f in ["dynamic_programming", "graph", "matrix", "sorting"]:
        sub = [k for k in Q if s[(s.algorithm == k[0])].family.iloc[0] == f]
        if sub:
            fam[f] = dict(cases=[f"{k[0]}@{k[1]}" for k in sub],
                          case={k: round(v, 3) for k, v in scores(s, sub, "E_mean", "case").items()},
                          algorithm={k: round(v, 3) for k, v in scores(s, sub, "E_mean", "algorithm").items()})
    summary["family_scores_Q"] = fam
    # totals over Q with bootstrap CIs (energy, Wh) and ratio CIs
    inQ = s.apply(lambda r: (r.algorithm, r["size"]) in Q, axis=1)
    bt = boot_totals(d, Q)
    point = {m: s[(s.llm == m) & inQ].E_mean.sum() / 1000 for m in LLMS}
    summary["totals_Q_Wh"] = {m: dict(point=round(point[m], 3), ci=[round(x / 1000, 3) for x in np.percentile(bt[m], [2.5, 97.5])]) for m in LLMS}
    summary["totals_Q_ratios"] = {f"{a}/{b}": dict(point=round(point[a] / point[b], 4),
                                  ci=[round(x, 4) for x in np.percentile(bt[a] / bt[b], [2.5, 97.5])]) for a, b in PAIRS}
    btt = boot_totals(d, Q, metric="duration")
    pt = {m: s[(s.llm == m) & inQ].t_mean.sum() for m in LLMS}
    summary["totals_Q_duration_s"] = {m: dict(point=round(pt[m], 1), ci=[round(x, 1) for x in np.percentile(btt[m], [2.5, 97.5])]) for m in LLMS}
    # totals excluding Strassen 1024 and excluding the matrix family
    def tot(cases):
        return {m: round(s[(s.llm == m) & s.apply(lambda r: (r.algorithm, r["size"]) in cases, axis=1)].E_mean.sum() / 1000, 3) for m in LLMS}
    summary["totals_Q_noStrassen_Wh"] = tot([k for k in Q if k != ("strassen_algorithm", 1024)])
    summary["totals_Q_noMatrix_Wh"] = tot([k for k in Q if s[s.algorithm == k[0]].family.iloc[0] != "matrix"])
    return summary


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--repo", required=True); ap.add_argument("--out", default="results")
    a = ap.parse_args(); out = Path(a.out); out.mkdir(exist_ok=True, parents=True)

    # ---- submitted data: first-generation determinants (1890 runs)
    d0 = load_runs(Path(a.repo), determinant="original")
    s0 = summarise(d0); cls0 = classify(s0)
    s0["class"] = [cls0[(r.algorithm, r["size"])] for _, r in s0.iterrows()]
    s0.to_csv(out / "case_summary_submitted.csv", index=False)
    C0 = sorted([k for k, v in cls0.items() if v == "C"], key=lambda k: (k[0], k[1]))
    Q0 = [k for k in C0 if k not in EXCLUDED_INVALID]
    summary = {"class_counts": pd.Series(cls0).value_counts().to_dict(), "classC": C0}

    # reproduction of the submitted analysis (12 cases, 36 tests)
    r12E = pairwise_tests(d0, C0, "E_mWh"); r12t = pairwise_tests(d0, C0, "duration")
    r12E.to_csv(out / "tests_submitted_energy.csv", index=False); r12t.to_csv(out / "tests_submitted_duration.csv", index=False)
    summary["submitted"] = dict(welch_unadj=int((r12E.p_welch < .05).sum()), welch_holm=int(r12E.holm_welch.sum()),
                                mwu_unadj=int((r12E.p_mwu < .05).sum()), mwu_holm=int(r12E.holm_mwu.sum()),
                                agree=int((r12E.holm_welch == r12E.holm_mwu).sum()),
                                dur_mwu_holm=int(r12t.holm_mwu.sum()), dur_welch_holm=int(r12t.holm_welch.sum()))
    summary["totals_all63_Wh"] = (s0.groupby("llm").E_mean.sum() / 1000).round(3).to_dict()
    summary["scores_submitted"] = {k: round(v, 3) for k, v in scores(s0, C0).items()}

    # sensitivity: the submitted data without the determinant at n=1024 (11 cases, 33 tests).
    # Run first so that its bootstrap draws are the ones reported before the compatible
    # determinants were measured.
    summary["excl_determinant"] = qualified_block(d0, s0, Q0, out, "excl_determinant")

    # ---- primary analysis: compatible determinants at every size (5 Dec 2026), other 60 cases as submitted
    d = load_runs(Path(a.repo), determinant="compatible")
    s = summarise(d); cls = classify(s)
    s["class"] = [cls[(r.algorithm, r["size"])] for _, r in s.iterrows()]
    s.to_csv(out / "case_summary.csv", index=False)
    Q = sorted([k for k, v in cls.items() if v == "C"], key=lambda k: (k[0], k[1]))
    summary["revised"] = dict(class_counts=pd.Series(cls).value_counts().to_dict(), classC=Q,
                              totals_all63_Wh=(s.groupby("llm").E_mean.sum() / 1000).round(3).to_dict(),
                              determinant_cases={f"{alg}@{n}": cls[(alg, n)] for alg, n in cls if alg == "matrix_determinant"})
    summary.update(qualified_block(d, s, Q, out, "qualified"))

    # dependence diagnostics
    ac = autocorrelation(d, Q); ac.to_csv(out / "dependence_diagnostics.csv", index=False)
    summary["dependence"] = dict(lag1_median=round(ac.lag1.median(), 3), lag1_iqr=[round(x, 3) for x in ac.lag1.quantile([.25, .75])],
                                 n_trend_p05=int((ac.trend_p < .05).sum()), n_series=len(ac))
    # session effect: identical naive multiplication (ChatGPT 31 Jul vs Gemini 2 Aug)
    x = d[(d.algorithm == "naive_matrix_multiplication") & (d["size"] == 1024) & (d.llm == "gemini")].duration.to_numpy()
    y = d[(d.algorithm == "naive_matrix_multiplication") & (d["size"] == 1024) & (d.llm == "chatgpt")].duration.to_numpy()
    summary["identical_code_gap"] = dict(ratio=round(x.mean() / y.mean(), 4), ci=[round(v, 4) for v in boot_ratio(x, y)])
    # estimator mechanism (submitted 1890 runs): energy-implied CPU integration time
    d0["t_cpu"] = d0.cpu_energy * 3.6e6 / d0.cpu_power
    d0["gap"] = d0.duration - d0.t_cpu
    bins = [0, 0.005, 0.0125, 0.02, 0.03, 0.04, 0.05, 0.06, 0.1, 1, 10, 1e4]
    summary["t_cpu_hist"] = {str(k): int(v) for k, v in pd.cut(d0.t_cpu, bins).value_counts().sort_index().items()}
    reg = d0[d0.t_cpu > 0.045]; unreg = d0[d0.t_cpu <= 0.045]
    summary["mechanism"] = dict(n_unsampled=len(unreg), n_sampled=len(reg), unsampled_tcpu_max_ms=round(unreg.t_cpu.max() * 1000, 2),
                                sampled_tcpu_min_ms=round(reg.t_cpu.min() * 1000, 2),
                                gap_median_s=round(reg.gap.median(), 3), gap_iqr=[round(v, 3) for v in reg.gap.quantile([.25, .75])],
                                unsampled_duration_median=round(unreg.duration.median(), 3))
    # per-case fraction of sampled runs (explains class A/B)
    frac = d0.assign(sampled=d0.t_cpu > 0.045).groupby(["algorithm", "size", "llm"]).sampled.mean().reset_index()
    frac.to_csv(out / "sampled_fraction.csv", index=False)
    json.dump(summary, open(out / "summary.json", "w"), indent=1, default=str)
    print(json.dumps(summary, indent=1, default=str))


if __name__ == "__main__":
    main()
