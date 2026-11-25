"""Build the LaTeX body of the correctness-validation table from results/validation_*.csv."""
import sys
from pathlib import Path
import pandas as pd

res = Path(sys.argv[1] if len(sys.argv) > 1 else "results")
b = pd.read_csv(res / "validation_benchmark.csv"); e = pd.read_csv(res / "validation_extended.csv")
GROUPS = [
    ("Sorting (5 algorithms)", ["bubble_sort", "merge_sort", "heap_sort", "radix_sort", "counting_sort"], "equality with \\texttt{sorted()}", "exact"),
    ("Fibonacci", ["fibonacci_memoized"], "fast doubling", "exact"),
    ("0/1 knapsack", ["knapsack_01"], "vectorised NumPy DP", "exact"),
    ("LCS, edit distance", ["lcs", "edit_distance"], "bit-parallel algorithms~\\cite{allison1986,myers1999}", "exact"),
    ("Optimal BST", ["optimal_bst"], "Knuth's $O(n^2)$ algorithm~\\cite{knuth1971}", "rel.\\ $10^{-9}$"),
    ("Dijkstra, Bellman--Ford", ["dijkstra", "bellman_ford"], "SciPy Dijkstra; reachable set", "rel.\\ $10^{-9}$"),
    ("Kruskal, Prim", ["kruskal", "prim"], "spanning-tree certificate; SciPy MST weight", "rel.\\ $10^{-6}$"),
    ("Dinic", ["dinic"], "exact integerised max-flow; min-cut certificate", "rel.\\ $10^{-9}$$^{a}$"),
    ("Tarjan SCC", ["tarjan_scc"], "SciPy SCC partition", "exact"),
    ("Transpose", ["matrix_transpose"], "\\texttt{zip(*A)}", "exact"),
    ("Naive, Strassen mult.", ["naive_matrix_multiplication", "strassen_algorithm"], "NumPy $AB$", "rel.\\ Frobenius $10^{-10}$"),
    ("LU decomposition", ["lu_decomposition"], "triangular structure; residual $\\lVert A-LU\\rVert_F/\\lVert A\\rVert_F$", "$10^{-8}$"),
]
def cnt(df, algs, llm=None):
    x = df[df.algorithm.isin(algs)]
    if llm: x = x[x.llm == llm]
    return f"{(x.status == 'pass').sum()}/{len(x)}"
rows = []
for name, algs, ref, tol in GROUPS:
    rows.append(f"{name} & {ref} & {tol} & {cnt(b, algs)} & {cnt(e, algs)} \\\\")
for llm, lab in [("chatgpt", "ChatGPT"), ("claude", "Claude"), ("gemini", "Gemini")]:
    rows.append(f"Determinant, {lab} & NumPy \\texttt{{slogdet}}; exact Bareiss for integers~\\cite{{bareiss1968}} & $|\\Delta\\log|\\,10^{{-8}}$ & {cnt(b, ['matrix_determinant'], llm)}$^{{b}}$ & {cnt(e, ['matrix_determinant'], llm)} \\\\")
tot_b = f"{(b.status == 'pass').sum()}/{len(b)}"; tot_e = f"{(e.status == 'pass').sum()}/{len(e)}"
rows.append(f"\\midrule\nAll & & & {tot_b} & {tot_e} \\\\")
print("\n".join(rows))
print("% mutated (benchmark, extended):", b.mutated.astype(str).value_counts().to_dict(), e.mutated.astype(str).value_counts().to_dict())
print("% statuses:", b.status.value_counts().to_dict(), e.status.value_counts().to_dict())
