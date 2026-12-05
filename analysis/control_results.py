"""Regenerate every number of Section 4.11 and Table 17 (control experiments) from the raw per-run files.

    python analysis/control_results.py                 # prints the report
    python analysis/control_results.py --out results/controls   # also writes control_results.txt and the CSV tables

Input: results/controls/*.csv written by experiments/run_controls.py. Ratios between arms are block-level
geometric means: in every block, the log-ratio of the two arms is taken, and a t-interval across blocks gives
the 95% CI (as in `run_controls.py analyze`). Equivalence (TOST) uses the 90% interval and the margin
[1/1.05, 1.05], as in Section 3.6. Holm correction is applied over the 33 primary pairs.
"""
import argparse, io, math, os, sys
import numpy as np, pandas as pd
from scipy import stats

R = "results/controls/"
PAIRS = (("chatgpt", "claude"), ("chatgpt", "gemini"), ("claude", "gemini"))
# Holm-significant pairs (Welch, energy) of Table 4 in the paper: (case, size, first, second)
PAPER_HOLM = {("knapsack_01", 1000, "chatgpt", "gemini"), ("knapsack_01", 1000, "claude", "gemini"),
              ("lcs", 10000, "chatgpt", "gemini"), ("dinic", 1000, "chatgpt", "claude"),
              ("dinic", 1000, "chatgpt", "gemini"), ("dinic", 1000, "claude", "gemini"),
              ("lu_decomposition", 1024, "claude", "gemini"), ("naive_matrix_multiplication", 1024, "chatgpt", "claude"),
              ("naive_matrix_multiplication", 1024, "chatgpt", "gemini"), ("naive_matrix_multiplication", 1024, "claude", "gemini"),
              ("strassen_algorithm", 128, "claude", "gemini"), ("strassen_algorithm", 1024, "chatgpt", "claude"),
              ("strassen_algorithm", 1024, "chatgpt", "gemini"), ("strassen_algorithm", 1024, "claude", "gemini"),
              ("bubble_sort", 100000, "claude", "gemini")}
out = io.StringIO()


def say(*a):
    print(*a); print(*a, file=out)


def load(name):
    return pd.read_csv(R + name + ".csv")


def ratio_ci(lr, level=0.95):
    lr = np.asarray(lr, float); k = len(lr); m = lr.mean(); se = lr.std(ddof=1) / math.sqrt(k)
    tq = stats.t.ppf(1 - (1 - level) / 2, k - 1)
    return math.exp(m), math.exp(m - tq * se), math.exp(m + tq * se)


def block_lr(g, a, b, metric):
    piv = g.pivot_table(index="block", columns="arm", values=metric, aggfunc="mean").dropna(subset=[a, b])
    return np.log(piv[b] / piv[a])


def fmt(r, lo, hi, d=3):
    return f"{r:.{d}f} [{lo:.{d}f}, {hi:.{d}f}]"


def holm(p):
    p = np.asarray(p); o = np.argsort(p); m = len(p); adj = np.empty(m); run = 0
    for rank, i in enumerate(o):
        run = max(run, (m - rank) * p[i]); adj[i] = min(1.0, run)
    return adj


def calibration():
    say("\n== (a) Calibration ==")
    c = load("calibration"); cal = c[c.experiment == "calibration"].copy()
    cal["s"] = cal.case.str.extract(r"_([\d.]+)s")[0].astype(float)
    for t in ("offline", "online"):
        e = cal[(cal.tracker == t) & (cal.s == 0)].duration
        say(f"empty region, {t}: median {e.median()*1000:.1f} ms, IQR {e.quantile(.25)*1000:.1f}-{e.quantile(.75)*1000:.1f} ms (n={len(e)})")
    short = cal[cal.s <= 0.04]; floor = short.energy_kWh.median()
    at_floor = (short.energy_kWh < 2e-8).sum()
    say(f"workloads 0-40 ms: {at_floor} of {len(short)} report the floor energy (median {floor:.2e} kWh)")
    long = cal[cal.s >= 0.05]
    slope = (long.energy_kWh * 3.6e6 / long.s).median()
    say(f"workloads >= 50 ms: median energy/duration {slope:.1f} W")
    for s in (0.05, 1, 30):
        x = cal[(cal.s == s) & (cal.tracker == "offline") & (cal.mps == 15)].groupby("arm").energy_kWh.median()
        say(f"  {s} s, offline, mps 15: busy {x['busy']:.3e}, sleep {x['sleep']:.3e} kWh")
    x = long.groupby("mps").apply(lambda g: (g.energy_kWh * 3.6e6 / g.s).median(), include_groups=False)
    say(f"  energy/duration by measure_power_secs: {x.round(2).to_dict()}")
    on = cal[cal.tracker == "online"]; off = cal[cal.tracker == "offline"]
    say(f"online minus offline duration (median over workloads): "
        f"{(on.groupby('case').duration.median() - off.groupby('case').duration.median()).median():.3f} s")

    say("\n== (a) Amplification (energy per call, ratio to ChatGPT, paired by repetition) ==")
    a = c[c.experiment == "amplification"].copy(); a["E"] = a.energy_kWh / a.k_calls
    cv = a.groupby(["case", "arm"]).E.agg(lambda v: v.std() / v.mean() * 100)
    rows = []
    for case, g in a.groupby("case"):
        piv = g.pivot_table(index="block", columns="arm", values="E")
        for arm in ("claude", "gemini"):
            r, lo, hi = ratio_ci(np.log(piv[arm] / piv["chatgpt"]))
            rows.append(dict(case=case, arm=arm, ratio=r, lo=lo, hi=hi))
    t = pd.DataFrame(rows); t.to_csv(R + "amplification_effects.csv", index=False) if ARGS.out else None
    for _, x in t.iterrows():
        say(f"  {x.case:28s} {x.arm:7s} {fmt(x.ratio, x.lo, x.hi)}")
    ok = t[t.case != "fibonacci_memoized"]
    diff = ok[((ok.lo > 1) | (ok.hi < 1)) & ((ok.ratio - 1).abs() >= 0.05)].case.unique()
    eq = [cs for cs, g in ok.groupby("case") if (g.ratio - 1).abs().max() <= 0.025]
    say(f"cases with a difference >=5% whose CI excludes 1: {len(diff)} {sorted(diff)}")
    say(f"cases equal within 2.5%: {len(eq)} {eq}")
    say(f"CV of energy per call: median {cv.median():.2f}% ; ChatGPT Fibonacci {cv[('fibonacci_memoized','chatgpt')]:.1f}% ; "
        f"max excluding Fibonacci {cv.drop('fibonacci_memoized', level=0).max():.2f}%")


def blocks():
    say("\n== (b) Randomised blocks ==")
    b = pd.concat([load("blocks"), load("blocks_strassen1024")])
    for met in ("fn_time", "energy_kWh"):
        rs = []
        for (case, n), g in b.groupby(["case", "size"]):
            rs.append(ratio_ci(block_lr(g, "chatgpt", "control_chatgpt_copy", met)))
        say(f"identical-code control, {met}: ratios {min(r[0] for r in rs):.3f}-{max(r[0] for r in rs):.3f}; "
            f"all CIs contain 1: {all(lo <= 1 <= hi for _, lo, hi in rs)}")
    rows = []
    for (case, n), g in b.groupby(["case", "size"]):
        for x, y in PAIRS:
            for met in ("energy_kWh", "fn_time"):
                lr = block_lr(g, x, y, met); r, lo, hi = ratio_ci(lr); _, l90, h90 = ratio_ci(lr, 0.90)
                p = stats.ttest_1samp(lr, 0).pvalue
                rows.append(dict(case=case, size=n, first=x, second=y, metric=met, blocks=len(lr), ratio=r, lo=lo, hi=hi,
                                 lo90=l90, hi90=h90, p=p))
    t = pd.DataFrame(rows)
    for met in ("energy_kWh", "fn_time"):
        s = t[t.metric == met].copy(); s["p_holm"] = holm(s.p.values); t.loc[s.index, "p_holm"] = s.p_holm
        sig = s[s.p_holm < 0.05]
        keys = {(r.case, r.size, r.first, r.second) for r in sig.itertuples()}
        eqv = ((s.lo90 >= 1 / 1.05) & (s.hi90 <= 1.05)).sum()
        say(f"{met}: unadjusted CIs excluding 1: {((s.lo > 1) | (s.hi < 1)).sum()} of {len(s)}; "
            f"Holm-significant: {len(sig)}; of the paper's 15: {len(keys & PAPER_HOLM)}; "
            f"new: {sorted(keys - PAPER_HOLM)}; TOST-equivalent within 5%: {eqv}")
        if met == "energy_kWh":
            lost = sorted(PAPER_HOLM - keys)
            say(f"  paper's Holm-significant pairs not significant in the blocks: {lost}")
            for k in lost:
                r = s[(s.case == k[0]) & (s["size"] == k[1]) & (s["first"] == k[2]) & (s["second"] == k[3])].iloc[0]
                say(f"    {k}: {fmt(r.ratio, r.lo, r.hi)} (blocks={r.blocks}, Holm p={r.p_holm:.3f})")
    if ARGS.out:
        t.to_csv(R + "blocks_pairwise33.csv", index=False)
    g = b[(b.case == "naive_matrix_multiplication")]
    say(f"naive multiplication, Gemini/ChatGPT (identical code): energy {fmt(*ratio_ci(block_lr(g, 'chatgpt', 'gemini', 'energy_kWh')))}, "
        f"duration {fmt(*ratio_ci(block_lr(g, 'chatgpt', 'gemini', 'fn_time')))}")
    say(f"naive multiplication, Claude/ChatGPT: {fmt(*ratio_ci(block_lr(g, 'chatgpt', 'claude', 'fn_time')))}; "
        f"Gemini/Claude: {fmt(*ratio_ci(block_lr(g, 'claude', 'gemini', 'fn_time')))}")

    say("\n== (b) Identical code across sessions (median duration per session) ==")
    sessions = ["blocks", "blocks_strassen1024", "efficiency", "efficiency_strassen1024", "compat_dinic", "hardware"]
    rows = []
    for f in sessions:
        d = load(f)
        for (case, n, arm), g in d.groupby(["case", "size", "arm"]):
            if arm in ("chatgpt", "claude", "gemini", "control_chatgpt_copy"):
                rows.append(dict(case=case, size=n, arm=arm, session=f, median=g.fn_time.median()))
    x = pd.DataFrame(rows); x = x.groupby(["case", "size", "arm"]).filter(lambda g: len(g) > 1)
    spread = x.groupby(["case", "size", "arm"])["median"].agg(lambda v: v.max() / v.min())
    longc = x.groupby(["case", "size"])["median"].median() > 10
    for (case, n), s in spread.groupby(level=[0, 1]):
        say(f"  {case:28s} {n:7d} max/min of session medians: {s.max():.3f} ({'long' if longc[(case, n)] else 'short'})")
    say(f"  largest spread, long cases (>10 s): {max(s.max() for (c, n), s in spread.groupby(level=[0,1]) if longc[(c, n)]):.3f}")
    nm = x[(x.case == "naive_matrix_multiplication") & (x.arm == "chatgpt")].set_index("session")["median"]
    say(f"  ChatGPT naive multiplication: {nm.round(1).to_dict()}")
    h = load("hardware"); hg = h[h.case == "naive_matrix_multiplication"]
    say(f"  Claude/ChatGPT naive multiplication in the (c) session: {fmt(*ratio_ci(block_lr(hg, 'chatgpt', 'claude', 'fn_time')))}")


def hardware():
    say("\n== (c) Hardware cross-check (RAPL package energy) ==")
    h = load("hardware"); h["win"] = h.wall_end - h.wall_start
    h["pkg_W"] = h.hw_pkg_J / h.win; h["cc_W"] = h.energy_kWh * 3.6e6 / h.duration
    say(f"runs: {len(h)}, errors: {(h.error.fillna('') != '').sum()}, idle baseline per block: "
        f"{h.groupby('block').hw_idle_W.first().round(1).tolist()} W")
    say(f"modelled whole-system power: median {h.cc_W.median():.1f} W (normal runs)")
    say("package power by case (median W): " + str(h.groupby("case").pkg_W.median().round(1).to_dict()))
    rr = []
    for case, g in h.groupby("case"):
        for arm in ("claude", "gemini"):
            cc = ratio_ci(block_lr(g, "chatgpt", arm, "energy_kWh")); pk = ratio_ci(block_lr(g, "chatgpt", arm, "hw_pkg_J"))
            du = ratio_ci(block_lr(g, "chatgpt", arm, "fn_time")); pw = ratio_ci(block_lr(g, "chatgpt", arm, "pkg_W"))
            rr.append(pk[0] / du[0])
            say(f"  {case:28s} {arm:7s} modelled {fmt(*cc)}  package {fmt(*pk)}  duration {du[0]:.3f}  package power {fmt(*pw)}")
    say(f"package-energy ratio / duration ratio over the 10 comparisons: median {np.median(rr):.3f}, range {min(rr):.3f}-{max(rr):.3f}")
    odd = h[h.cpu_W > 20]
    say(f"CodeCarbon CPU power outliers: {len(odd)} runs "
        f"({odd[['case','arm','block','cpu_W']].round(1).to_dict('records')}); "
        f"their modelled energy / normal: {(odd.energy_kWh.values / h[(h.case.isin(odd.case)) & (h.cpu_W < 20)].energy_kWh.median()).round(2).tolist()}")


def efficiency():
    say("\n== (d) Efficiency-oriented prompts (duration, vs. the same model's original) ==")
    for f in ("efficiency", "efficiency_strassen1024"):
        d = load(f)
        for (case, n), g in d.groupby(["case", "size"]):
            for m in ("chatgpt", "claude", "gemini"):
                say(f"  {case:20s} {n:7d} {m:7s} {fmt(*ratio_ci(block_lr(g, m, m + '_eff', 'fn_time')))}  "
                    f"median {g[g.arm == m].fn_time.median():.3f} s -> {g[g.arm == m + '_eff'].fn_time.median():.4f} s")
    # Post-feedback implementations (5 Dec 2026): the author returned the validation failure to the model in the
    # same chat (one round; two for Gemini's optimal BST). They are logged under the same *_eff arm names as the
    # first answers above, so the two are kept apart by file: efficiency.csv holds the first answers.
    say("\n== (d) Efficiency-oriented prompts after feedback (duration, vs. the same model's original) ==")
    for f in ("efficiency_bst", "efficiency_bubble"):
        d = load(f)
        for (case, n), g in d.groupby(["case", "size"]):
            for m in ("chatgpt", "claude", "gemini"):
                if m + "_eff" in set(g.arm):
                    say(f"  {case:20s} {n:7d} {m:7s} {fmt(*ratio_ci(block_lr(g, m, m + '_eff', 'fn_time')), d=4)}  "
                        f"median {g[g.arm == m].fn_time.median():.3f} s -> {g[g.arm == m + '_eff'].fn_time.median():.4f} s")
    say("\n== (d) Compatible prompts ==")
    g = load("compat_dinic")
    for m in ("chatgpt", "claude", "gemini"):
        say(f"  Dinic {m}_compat vs {m}: {fmt(*ratio_ci(block_lr(g, m, m + '_compat', 'fn_time')))}; "
            f"median {g[g.arm == m + '_compat'].fn_time.median():.3f} s")
    g = load("compat_determinant")
    for n, gg in g.groupby("size"):
        med = gg.groupby("arm").fn_time.median()
        rs = [fmt(*ratio_ci(block_lr(gg, "chatgpt_compat", a, "fn_time"))) for a in ("claude_compat", "gemini_compat")]
        say(f"  determinant n={n}: medians {med.round(3).to_dict()} s; Claude, Gemini vs ChatGPT: {rs}")


def ablations():
    say("\n== (e) Ablations (duration) ==")
    a = load("ablations")
    refs = {"naive_matrix_multiplication": "naive_accumulator:indexed(orig ChatGPT)", "knapsack_01": "knapsack_hoist:inside(orig Gemini)",
            "dinic": "dinic_representation:orig ChatGPT", "optimal_bst": "optimal_bst_knuth:cubic(orig ChatGPT)"}
    for case, g in a.groupby("case"):
        for arm in sorted(g.arm.unique()):
            if arm != refs[case]:
                say(f"  {arm:45s} vs {refs[case]:40s} {fmt(*ratio_ci(block_lr(g, refs[case], arm, 'fn_time')))}")
    d = a[a.case == "dinic"]
    say(f"  edge list / dict of dicts within the skeleton: "
        f"{fmt(*ratio_ci(block_lr(d, 'dinic_representation:dict_of_dicts', 'dinic_representation:edge_list', 'fn_time')))}")
    say("  medians: " + str(a.groupby("arm").fn_time.median().round(3).to_dict()))
    s = load("ablations_strassen")
    for arm in sorted(s.arm.unique()):
        if arm != "strassen_cutoff:cutoff=1":
            r = ratio_ci(block_lr(s, "strassen_cutoff:cutoff=1", arm, "fn_time"))
            say(f"  {arm:30s} {fmt(*r, d=4)}  ({1 / r[0]:.1f}-fold)")


def inputs():
    say("\n== (f) Input regimes (duration, vs. ChatGPT) ==")
    d = load("inputs")
    for case, g in d.groupby("case"):
        rs = [f"{arm} {fmt(*ratio_ci(block_lr(g, 'chatgpt', arm, 'fn_time')))}" for arm in ("claude", "gemini", "control_chatgpt_copy")]
        say(f"  {case:45s} median {g.fn_time.median()*1000:8.2f} ms | " + " | ".join(rs))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--out", help="directory for control_results.txt and CSV tables")
    ARGS = ap.parse_args()
    if ARGS.out:
        R = ARGS.out.rstrip("/\\") + "/"
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    for f in (calibration, blocks, hardware, efficiency, ablations, inputs):
        f()
    if ARGS.out:
        with open(R + "control_results.txt", "w", encoding="utf-8") as fh:
            fh.write(out.getvalue())
