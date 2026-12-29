"""Sensitivity of the primary analysis to the GPU term (Section 4.6.4; Reviewer 3, second round).

Repeats the primary analysis (12 resolvable, correctness-qualified cases, compatible determinants)
on CPU + RAM energy only, from the existing raw logs. Separate from reanalysis.py so that the
published bootstrap intervals (shared random generator) are unchanged.

Usage:  python analysis/gpu_sensitivity.py --repo . --out results/stats
Writes tests_qualified_energy_noGPU.csv and gpu_sensitivity.json.
"""
import argparse, json
from pathlib import Path
import numpy as np

import reanalysis as ra
from load_logs import load_runs


def analyse(d, Q, metric):
    ra.RNG = np.random.default_rng(20261120)
    r = ra.pairwise_tests(d, Q, metric)
    x = d.copy(); x["E_mWh"] = x[metric]
    s = ra.summarise(x)
    rb = ra.robust_best(r, Q)
    name = lambda dct: {f"{k[0]}@{k[1]}": v for k, v in dct.items()}
    order, means = {}, {}
    for alg, n in Q:
        g = s[(s.algorithm == alg) & (s["size"] == n)].set_index("llm").E_mean
        order[f"{alg}@{n}"] = list(g.sort_values().index)
        means[f"{alg}@{n}"] = {m: float(g[m]) for m in ra.LLMS}
    wins = {m: sum(o[0] == m for o in order.values()) for m in ra.LLMS}
    bt = ra.boot_totals(d, Q, B=20000, metric=metric)
    tot = {m: sum(v[m] for v in means.values()) / 1000 for m in ra.LLMS}
    ci = lambda v, k: [round(float(q), k) for q in np.percentile(v, [2.5, 97.5])]
    return r, dict(
        welch_unadj=int((r.p_welch < .05).sum()), welch_holm=int(r.holm_welch.sum()),
        mwu_unadj=int((r.p_mwu < .05).sum()), mwu_holm=int(r.holm_mwu.sum()),
        agree=int((r.holm_welch == r.holm_mwu).sum()),
        best_welch=name(rb["holm_welch"][0]), best_mwu=name(rb["holm_mwu"][0]),
        worst_welch=name(rb["holm_welch"][1]), worst_mwu=name(rb["holm_mwu"][1]),
        order=order, means_mWh=means, wins=wins,
        score_case=ra.scores(s, Q, "E_mean", "case"), score_alg=ra.scores(s, Q, "E_mean", "algorithm"),
        totals_Wh={m: [round(tot[m], 3), ci(bt[m] / 1000, 3)] for m in ra.LLMS},
        total_ratios={f"{a}/{b}": [round(tot[a] / tot[b], 4), ci(bt[a] / bt[b], 4)] for a, b in ra.PAIRS})


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--repo", required=True); ap.add_argument("--out", default="results/stats")
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    d = load_runs(Path(a.repo), determinant="compatible")
    d["E_noGPU_mWh"] = (d["cpu_energy"] + d["ram_energy"]) * 1e6
    cls = ra.classify(ra.summarise(d)); Q = sorted(k for k, v in cls.items() if v == "C")
    rg, g = analyse(d, Q, "E_mWh"); rn, n = analyse(d, Q, "E_noGPU_mWh"); _, t = analyse(d, Q, "duration")
    m = rg.merge(rn, on=["algorithm", "size", "pair"], suffixes=("_gpu", "_nogpu"))
    ch = {}
    for test in ("welch", "mwu"):
        lab = lambda q: [f"{x.algorithm}@{x['size']} {x.pair}" for _, x in q.iterrows()]
        A, B = m[f"holm_{test}_gpu"], m[f"holm_{test}_nogpu"]
        ch[test] = dict(gained=lab(m[~A & B]), lost=lab(m[A & ~B]))
    both = m[(m.holm_welch_gpu | m.holm_mwu_gpu) & (m.holm_welch_nogpu | m.holm_mwu_nogpu)]
    res = dict(n_cases=len(Q), with_gpu=g, without_gpu=n, changes=ch,
               sign_reversals_among_significant=int((np.sign(both.t_gpu) != np.sign(both.t_nogpu)).sum()),
               ranking_changes={k: [g["order"][k], n["order"][k]] for k in g["order"] if g["order"][k] != n["order"][k]},
               noGPU_vs_duration={k: [n["order"][k], t["order"][k]] for k in n["order"] if n["order"][k] != t["order"][k]})
    res["GPU_vs_duration"] = {k: [g["order"][k], t["order"][k]] for k in g["order"] if g["order"][k] != t["order"][k]}
    rn.to_csv(out / "tests_qualified_energy_noGPU.csv", index=False)
    json.dump(res, open(out / "gpu_sensitivity.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
