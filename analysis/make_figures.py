"""Figures added in the revision: (4) energy-integration time per run, (5) relative effects with 95% CIs."""
import sys
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from load_logs import load_runs

repo, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.size": 9, "font.family": "serif", "pdf.fonttype": 42})
d = load_runs(repo)
d["t_cpu"] = d.cpu_energy * 3.6e6 / d.cpu_power
fig, ax = plt.subplots(1, 2, figsize=(6.3, 2.6))
bins = np.logspace(-3.2, 3, 80)
ax[0].hist(d.t_cpu, bins=bins, color="0.35")
ax[0].axvline(0.05, ls="--", c="k", lw=0.8); ax[0].text(0.056, ax[0].get_ylim()[1] * 0.85, "50 ms", fontsize=8)
ax[0].set_xscale("log"); ax[0].set_xlabel(r"Metered time $t_E$ = CPU energy / CPU power (s)"); ax[0].set_ylabel("Runs")
ax[0].set_title("(a) All 1890 runs", fontsize=9)
s = d.t_cpu > 0.045
ax[1].scatter(d.duration[~s], d.t_cpu[~s], s=4, c="0.6", label="not metered")
ax[1].scatter(d.duration[s], d.t_cpu[s], s=4, c="k", label="metered")
x = np.logspace(-0.8, 2.8, 50); ax[1].plot(x, np.clip(x - 0.212, 1e-3, None), "k--", lw=0.8, label=r"$t_E = t - 0.21$ s")
ax[1].set_xscale("log"); ax[1].set_yscale("log"); ax[1].set_xlabel("Recorded duration $t$ (s)"); ax[1].set_ylabel("$t_E$ (s)")
ax[1].legend(fontsize=7, frameon=False, loc="upper left"); ax[1].set_title("(b) Metered vs recorded time", fontsize=9)
fig.tight_layout(); fig.savefig(out / "fig4.pdf"); plt.close(fig)

r = pd.read_csv(Path(sys.argv[3]) / "tests_qualified_energy.csv")
lab = {"edit_distance": "Edit distance", "knapsack_01": "Knapsack", "lcs": "LCS", "optimal_bst": "Optimal BST",
       "dinic": "Dinic", "lu_decomposition": "LU", "naive_matrix_multiplication": "Naive mult.",
       "strassen_algorithm": "Strassen", "bubble_sort": "Bubble sort",
       "matrix_determinant": "Determinant (compat.)"}
pn = {"chatgpt-claude": "GPT/Cla", "chatgpt-gemini": "GPT/Gem", "claude-gemini": "Cla/Gem"}
r["label"] = [f"{lab[a]} {n}: {pn[p]}" for a, n, p in zip(r.algorithm, r["size"], r.pair)]
fig, ax = plt.subplots(figsize=(6.3, 6.4))
y = np.arange(len(r))[::-1]
ax.axvspan(1 / 1.05, 1.05, color="0.9", lw=0, label=r"$\pm$5% margin")
# The compatible determinants were all measured in one session (5 Dec 2026), so they are not marked.
cross = r.algorithm.isin(["lu_decomposition", "naive_matrix_multiplication", "strassen_algorithm"]) & r.pair.str.startswith("chatgpt")
for yi, (_, row), cr in zip(y, r.iterrows(), cross):
    ax.plot([row.boot95_lo, row.boot95_hi], [yi, yi], c="k", lw=1)
    ax.plot(row.ratio_means, yi, "o", mfc="w" if cr else "k", mec="k", ms=3.5)
ax.axvline(1, c="k", lw=0.6); ax.axvline(1.223, c="k", ls=":", lw=0.8)
ax.text(1.226, y[-1] - 0.4, "identical code,\ntwo sessions", fontsize=7, va="bottom")
ax.set_yticks(y); ax.set_yticklabels(r.label, fontsize=7); ax.set_xscale("log")
ax.set_xticks([0.6, 0.8, 1, 1.25, 1.5, 1.8]); ax.set_xticklabels(["0.6", "0.8", "1", "1.25", "1.5", "1.8"])
ax.set_xlabel("Ratio of mean modelled energy (first / second model), 95% bootstrap CI")
ax.plot([], [], "o", mfc="w", mec="k", ms=3.5, label="models measured on different days")
# Legend above the axes: inside, it hid the first row (Bubble sort 10000: GPT/Cla).
ax.legend(fontsize=7, frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
fig.tight_layout(); fig.savefig(out / "fig5.pdf"); plt.close(fig)

# Figures 2 and 3 of the paper, regenerated for the primary analysis (the 12 resolvable cases, with the
# compatible-prompt determinants). The source of the submitted versions is not in the repository.
c = pd.read_csv(Path(sys.argv[3]) / "case_summary.csv")
c = c[c["class"] == "C"].copy()
c["cvE"], c["cvt"] = 100 * c.E_sd / c.E_mean, 100 * c.t_sd / c.t_mean
mk = {"chatgpt": ("o", "ChatGPT"), "claude": ("s", "Claude"), "gemini": ("^", "Gemini")}
fig, ax = plt.subplots(figsize=(4.2, 3.6))
for m, (sym, name) in mk.items():
    g = c[c.llm == m]
    ax.scatter(g.cvt, g.cvE, marker=sym, s=18, facecolors="none" if m == "claude" else ("k" if m == "chatgpt" else "0.55"),
               edgecolors="k", lw=0.7, label=name)
lim = [0.2, 40]
ax.plot(lim, lim, "k-", lw=0.6); ax.plot(lim, [3 * v for v in lim], "k:", lw=0.6)
ax.text(0.25, 0.9, "CV$_E$ = 3 CV$_t$", fontsize=7, rotation=33)
for _, row in c[c.cvE > 3 * c.cvt].iterrows():
    ax.annotate(f"{lab[row.algorithm].replace(' (compat.)', '')}, {mk[row.llm][1]}", (row.cvt, row.cvE),
                fontsize=6, xytext=(3, -7 if row.llm == "chatgpt" else 2), textcoords="offset points")
ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(lim); ax.set_ylim(lim)
ax.set_xlabel("CV of duration (%)"); ax.set_ylabel("CV of energy (%)")
ax.legend(fontsize=7, frameon=False, loc="lower right")
fig.tight_layout(); fig.savefig(out / "fig2.pdf"); plt.close(fig)

c["case"] = [f"{lab[a].replace(' (compat.)', '')}, {n}" for a, n in zip(c.algorithm, c["size"])]
order = c.drop_duplicates("case")[["family", "algorithm", "size", "case"]].sort_values(["family", "algorithm", "size"]).case
w = c.pivot(index="case", columns="llm", values="E_mean").loc[order]
ov = 100 * (w.div(w.min(axis=1), axis=0) - 1)
fig, ax = plt.subplots(figsize=(6.3, 2.9))
x = np.arange(len(ov))
for i, (m, col) in enumerate(zip(("chatgpt", "claude", "gemini"), ("k", "w", "0.6"))):
    ax.bar(x + (i - 1) * 0.27, ov[m], 0.27, color=col, edgecolor="k", lw=0.6, label=mk[m][1])
ax.set_xticks(x); ax.set_xticklabels(ov.index, rotation=40, ha="right", fontsize=7)
ax.set_ylabel("Energy above per-case best (%)"); ax.legend(fontsize=7, frameon=False)
fig.tight_layout(); fig.savefig(out / "fig3.pdf"); plt.close(fig)
print("figures written")
