"""Correctness of every generated implementation on the actual benchmark inputs.

The unit tests in validation/test_*.py use tiny hand-made inputs. This script
runs each implementation on the same input files and argument layout as the
benchmark runners (benchmarks/*_runner.py), at every measured size, and checks
the output against independent references (NumPy, NetworkX, or a reference
implementation written here). Agreement between models is never used as an
oracle.

Usage:
    python -I validation/check_benchmark_inputs.py [--families sorting graph ...]
           [--max-seconds S] [--out validation/benchmark_input_checks.csv]

Statuses:
    correct          output matches the reference within the stated tolerance
    incorrect        output does not match (see 'detail')
    truncated        Dinic only: integer part of the correct real-valued flow
                     (the prompt requires an integer output, the capacities are real)
    not_verifiable   determinant only: |det| exceeds the double-precision range,
                     so no finite value can be compared (detail gives log10|det|)
    exception        the call raised (see 'detail')
    skipped          the case was not run because of --max-seconds

Running every case takes about as long as one full benchmark pass
(Strassen n=1024 alone takes ~10 min per model). Use --max-seconds to skip
cases whose measured mean duration exceeds a limit.
"""
import argparse
import copy
import csv
import math
import os
import sys
import threading
import time
import traceback
from pathlib import Path

import networkx as nx
import numpy as np

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from utils import load_algorithm  # noqa: E402

DATA = REPO / "data"
LLMS = ["chatgpt", "claude", "gemini"]

# Tolerances
RTOL_MATRIX = 1e-9      # relative, per element (NumPy allclose)
ATOL_MATRIX = 1e-6      # absolute, per element
LU_RESIDUAL_TOL = 1e-8  # ||A - LU||_F / ||A||_F
DET_RTOL = 1e-9         # relative error of the determinant
FLOAT_TOL = 1e-9        # relative tolerance for scalar float results (distances, costs, flows)


# ---------------------------------------------------------------------------
# Input loading (identical to the benchmark runners)
# ---------------------------------------------------------------------------

def load_sorting(n):
    with open(DATA / "sorting" / f"unordered_numbers_{n}.csv") as f:
        r = csv.reader(f)
        next(r)
        return [int(row[0]) for row in r]


def load_graph(n):
    edges = []
    with open(DATA / "graph" / f"graph_{n}.csv") as f:
        r = csv.reader(f)
        next(r)
        for row in r:
            edges.append((int(row[0]), int(row[1]), float(row[2])))
    adj_u = {v: [] for v in range(n)}
    adj_w = {v: [] for v in range(n)}
    for u, v, w in edges:
        adj_u[u].append(v)
        adj_u[v].append(u)
        adj_w[u].append((v, w))
        adj_w[v].append((u, w))
    return edges, adj_u, adj_w


def load_matrix(path):
    with open(path) as f:
        return [[float(x) for x in row] for row in csv.reader(f)]


def load_dp(algo, n):
    d = DATA / "dynamic_programming"
    if algo == "fibonacci_memoized":
        with open(d / f"fibonacci_{n}.csv") as f:
            r = csv.reader(f)
            next(r)
            return (int(next(r)[0]),)
    if algo == "knapsack_01":
        cap = n * 10
        weights, values = [], []
        with open(d / f"knapsack_{n}_{cap}.csv") as f:
            r = csv.reader(f)
            next(r)
            next(r)
            for row in r:
                weights.append(int(row[0]))
                values.append(int(row[1]))
        return (weights, values, cap)
    if algo in ("lcs", "edit_distance"):
        with open(d / f"{algo}_{n}.csv") as f:
            r = csv.reader(f)
            next(r)
            row = next(r)
            return (row[0], row[1])
    if algo == "optimal_bst":
        keys, p, q = [], [], []
        with open(d / f"optimal_bst_{n}.csv") as f:
            r = csv.reader(f)
            next(r)
            q.append(float(next(r)[2]))
            for row in r:
                keys.append(int(row[0]))
                p.append(float(row[1]))
                q.append(float(row[2]))
        return (keys, p, q, len(keys))
    raise ValueError(algo)


# ---------------------------------------------------------------------------
# Independent references
# ---------------------------------------------------------------------------

def ref_fibonacci(n):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def ref_knapsack(weights, values, cap):
    dp = [0] * (cap + 1)
    for w, v in zip(weights, values):
        for c in range(cap, w - 1, -1):
            if dp[c - w] + v > dp[c]:
                dp[c] = dp[c - w] + v
    return dp[cap]


def ref_lcs_length(a, b):
    prev = [0] * (len(b) + 1)
    for ca in a:
        cur = [0]
        for j, cb in enumerate(b, 1):
            cur.append(prev[j - 1] + 1 if ca == cb else max(prev[j], cur[j - 1]))
        prev = cur
    return prev[-1]


def is_subsequence(s, t):
    it = iter(t)
    return all(ch in it for ch in s)


def ref_edit_distance(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def ref_optimal_bst(p, q, n):
    """CLRS expected search cost e[1][n], computed with Knuth's O(n^2) root bounds
    (a different algorithm from the cubic DP of the generated code)."""
    e = [[0.0] * (n + 2) for _ in range(n + 2)]
    w = [[0.0] * (n + 2) for _ in range(n + 2)]
    root = [[0] * (n + 2) for _ in range(n + 2)]
    for i in range(1, n + 2):
        e[i][i - 1] = w[i][i - 1] = q[i - 1]
    for length in range(1, n + 1):
        for i in range(1, n - length + 2):
            j = i + length - 1
            w[i][j] = w[i][j - 1] + p[j - 1] + q[j]
            lo = root[i][j - 1] if j > i else i
            hi = root[i + 1][j] if j > i else i
            best, best_r = math.inf, lo
            for r in range(lo, hi + 1):
                t = e[i][r - 1] + e[r + 1][j]
                if t < best:
                    best, best_r = t, r
            e[i][j] = best + w[i][j]
            root[i][j] = best_r
    return e[1][n]


def close(x, y, rtol=FLOAT_TOL):
    return math.isclose(float(x), float(y), rel_tol=rtol, abs_tol=1e-9)


# ---------------------------------------------------------------------------
# Checks: each returns (status, detail)
# ---------------------------------------------------------------------------

def check_sorting(result, data):
    if list(result) != sorted(data):
        return "incorrect", "output differs from sorted(input)"
    return "correct", f"equals sorted(input), n={len(data)}"


def check_matmul(result, A, B):
    ref = np.array(A) @ np.array(B)
    res = np.array(result, dtype=float)
    if res.shape != ref.shape:
        return "incorrect", f"shape {res.shape} != {ref.shape}"
    err = np.max(np.abs(res - ref))
    ok = np.allclose(res, ref, rtol=RTOL_MATRIX, atol=ATOL_MATRIX)
    return ("correct" if ok else "incorrect"), f"max abs error {err:.3e} vs NumPy"


def check_transpose(result, A):
    ref = np.array(A).T
    res = np.array(result, dtype=float)
    ok = res.shape == ref.shape and np.array_equal(res, ref)
    return ("correct" if ok else "incorrect"), "exact comparison with NumPy transpose"


def check_lu(result, A):
    L, U = (np.array(m, dtype=float) for m in result)
    An = np.array(A)
    n = An.shape[0]
    if L.shape != (n, n) or U.shape != (n, n):
        return "incorrect", f"shapes L{L.shape} U{U.shape}"
    if not (np.allclose(np.triu(L, 1), 0) and np.allclose(np.diag(L), 1)):
        return "incorrect", "L is not unit lower triangular"
    if not np.allclose(np.tril(U, -1), 0):
        return "incorrect", "U is not upper triangular"
    resid = np.linalg.norm(An - L @ U) / np.linalg.norm(An)
    ok = resid < LU_RESIDUAL_TOL
    return ("correct" if ok else "incorrect"), f"||A-LU||/||A|| = {resid:.3e} (tol {LU_RESIDUAL_TOL:g})"


def check_determinant(result, A):
    sign, logabs = np.linalg.slogdet(np.array(A))
    log10abs = logabs / math.log(10)
    max_log = math.log(sys.float_info.max)
    r = float(result)
    if logabs > max_log:
        detail = (f"reference |det| = 10^{log10abs:.1f} exceeds double range; "
                  f"returned {r!r}, reference sign {int(sign):+d}")
        return "not_verifiable", detail
    ref = sign * math.exp(logabs)
    if not math.isfinite(r):
        return "incorrect", f"returned {r!r}, reference {ref:.6e}"
    rel = abs(r - ref) / abs(ref) if ref else abs(r)
    ok = rel < DET_RTOL
    return ("correct" if ok else "incorrect"), f"returned {r:.6e}, reference {ref:.6e}, rel. error {rel:.2e}"


def check_shortest_paths(result, G):
    ref = nx.single_source_dijkstra_path_length(G, 0, weight="weight")
    res = dict(result) if not isinstance(result, dict) else result
    bad = [v for v in G.nodes if not close(res.get(v, math.inf), ref.get(v, math.inf))]
    if bad:
        v = bad[0]
        return "incorrect", f"{len(bad)} wrong distances, e.g. node {v}: {res.get(v)} vs {ref.get(v)}"
    return "correct", f"all {len(ref)} distances match NetworkX"


def check_mst(result, G):
    ref_w = nx.minimum_spanning_tree(G, weight="weight").size(weight="weight")
    edges = list(result)
    T = nx.Graph()
    T.add_nodes_from(G.nodes)
    total = 0.0
    for u, v, w in edges:
        if not G.has_edge(u, v) or not close(G[u][v]["weight"], w):
            return "incorrect", f"edge ({u},{v},{w}) not in the input graph"
        T.add_edge(u, v)
        total += w
    if len(edges) != G.number_of_nodes() - 1 or not nx.is_tree(T):
        return "incorrect", f"{len(edges)} edges, spanning tree: {nx.is_tree(T)}"
    ok = close(total, ref_w)
    return ("correct" if ok else "incorrect"), f"weight {total:.6f} vs NetworkX {ref_w:.6f}"


def check_scc(result, adj_u):
    D = nx.DiGraph()
    D.add_nodes_from(adj_u)
    D.add_edges_from((u, v) for u, nbrs in adj_u.items() for v in nbrs)
    ref = {frozenset(c) for c in nx.strongly_connected_components(D)}
    res = [frozenset(c) for c in result]
    ok = len(res) == len(ref) and set(res) == ref
    return ("correct" if ok else "incorrect"), f"{len(res)} components vs NetworkX {len(ref)}"


def check_maxflow(result, adj_w, s, t):
    D = nx.DiGraph()
    for u, nbrs in adj_w.items():
        for v, cap in nbrs:
            D.add_edge(u, v, capacity=cap)
    ref = nx.maximum_flow_value(D, s, t)
    if close(result, ref, rtol=1e-9):
        return "correct", f"flow {result} vs NetworkX {ref:.6f}"
    if isinstance(result, int) and result == math.floor(ref + 1e-9):
        return "truncated", f"returned int {result}; real-valued max flow {ref:.6f}"
    return "incorrect", f"flow {result} vs NetworkX {ref:.6f}"


# ---------------------------------------------------------------------------
# Case enumeration
# ---------------------------------------------------------------------------

def cases(families):
    if "sorting" in families:
        for n in (1000, 10000, 100000):
            for algo in ("bubble_sort", "merge_sort", "heap_sort", "radix_sort", "counting_sort"):
                yield "sorting", algo, n
    if "graph" in families:
        for n in (10, 100, 1000):
            for algo in ("dijkstra", "bellman_ford", "kruskal", "prim", "tarjan_scc", "dinic"):
                yield "graph", algo, n
    if "matrix" in families:
        for n in (8, 128, 1024):
            for algo in ("naive_matrix_multiplication", "strassen_algorithm", "matrix_transpose",
                         "lu_decomposition", "matrix_determinant"):
                yield "matrix", algo, n
    if "dynamic_programming" in families:
        for algo, sizes in [("fibonacci_memoized", (1000, 10000, 100000)), ("knapsack_01", (10, 100, 1000)),
                            ("lcs", (100, 1000, 10000)), ("edit_distance", (100, 1000, 10000)),
                            ("optimal_bst", (10, 100, 1000))]:
            for n in sizes:
                yield "dynamic_programming", algo, n


def measured_mean_duration(llm, family, algo, n):
    path = REPO / "results" / llm / family / algo / f"{algo}_{n}.csv"
    if not path.exists():
        return None
    with open(path, newline="") as f:
        d = [float(r["duration"]) for r in csv.DictReader(f)]
    return sum(d) / len(d) if d else None


def run_case(llm, family, algo, n, cache):
    """Run one implementation on the benchmark input; return (status, detail, seconds, input_unchanged)."""
    if family == "sorting":
        data = cache.setdefault(("sorting", n), load_sorting(n))
        args = (data,)
    elif family == "graph":
        edges, adj_u, adj_w = cache.setdefault(("graph", n), load_graph(n))
        if algo in ("dijkstra", "bellman_ford", "prim"):
            args = (adj_w, 0)
        elif algo == "kruskal":
            args = (adj_w,)
        elif algo == "tarjan_scc":
            args = (adj_u,)
        else:
            args = (adj_w, 0, n - 1)
    elif family == "matrix":
        A = cache.setdefault(("A", n), load_matrix(DATA / "matrix" / f"matrix_{n}_A.csv"))
        B = cache.setdefault(("B", n), load_matrix(DATA / "matrix" / f"matrix_{n}_B.csv"))
        args = (A, B) if algo in ("naive_matrix_multiplication", "strassen_algorithm") else (A,)
    else:
        args = cache.setdefault((algo, n), load_dp(algo, n))

    snapshot = copy.deepcopy(args)
    func = load_algorithm(llm, family, algo)
    t0 = time.perf_counter()
    try:
        result = func(*args)
    except Exception as exc:  # noqa: BLE001 - record any failure of generated code
        return "exception", f"{type(exc).__name__}: {exc}", time.perf_counter() - t0, args == snapshot
    elapsed = time.perf_counter() - t0
    unchanged = args == snapshot

    try:
        if family == "sorting":
            status, detail = check_sorting(result, args[0])
        elif family == "graph":
            G = nx.Graph()
            G.add_nodes_from(range(n))
            G.add_weighted_edges_from(edges)
            if algo in ("dijkstra", "bellman_ford"):
                status, detail = check_shortest_paths(result, G)
            elif algo in ("kruskal", "prim"):
                status, detail = check_mst(result, G)
            elif algo == "tarjan_scc":
                status, detail = check_scc(result, adj_u)
            else:
                status, detail = check_maxflow(result, adj_w, 0, n - 1)
        elif family == "matrix":
            if algo in ("naive_matrix_multiplication", "strassen_algorithm"):
                status, detail = check_matmul(result, *args)
            elif algo == "matrix_transpose":
                status, detail = check_transpose(result, args[0])
            elif algo == "lu_decomposition":
                status, detail = check_lu(result, args[0])
            else:
                status, detail = check_determinant(result, args[0])
        else:
            if algo == "fibonacci_memoized":
                ok = result == ref_fibonacci(args[0])
                status, detail = ("correct" if ok else "incorrect"), "exact comparison with iterative Fibonacci"
            elif algo == "knapsack_01":
                ref = ref_knapsack(*args)
                status = "correct" if result == ref else "incorrect"
                detail = f"value {result} vs reference {ref}"
            elif algo == "lcs":
                ref = ref_lcs_length(*args)
                if isinstance(result, str):
                    ok = len(result) == ref and is_subsequence(result, args[0]) and is_subsequence(result, args[1])
                else:
                    ok = result == ref
                status, detail = ("correct" if ok else "incorrect"), f"length {result if not isinstance(result, str) else len(result)} vs reference {ref}"
            elif algo == "edit_distance":
                ref = ref_edit_distance(*args)
                status = "correct" if result == ref else "incorrect"
                detail = f"distance {result} vs reference {ref}"
            else:
                ref = ref_optimal_bst(args[1], args[2], args[3])
                status = "correct" if close(result, ref) else "incorrect"
                detail = f"cost {result!r} vs Knuth O(n^2) reference {ref!r}"
    except Exception as exc:  # noqa: BLE001 - malformed output
        status, detail = "incorrect", f"output could not be checked: {type(exc).__name__}: {exc}"
    return status, detail, elapsed, unchanged


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--families", nargs="+", default=["sorting", "graph", "matrix", "dynamic_programming"],
                    choices=["sorting", "graph", "matrix", "dynamic_programming"])
    ap.add_argument("--llms", nargs="+", default=LLMS, choices=LLMS)
    ap.add_argument("--max-seconds", type=float, default=None,
                    help="skip cases whose measured mean duration (results/) exceeds this")
    ap.add_argument("--out", type=Path, default=REPO / "validation" / "benchmark_input_checks.csv")
    args = ap.parse_args()

    cache = {}
    rows = []
    for family, algo, n in cases(args.families):
        for llm in args.llms:
            mean_t = measured_mean_duration(llm, family, algo, n)
            if args.max_seconds is not None and mean_t is not None and mean_t > args.max_seconds:
                status, detail, elapsed, unchanged = "skipped", f"measured mean duration {mean_t:.1f} s", None, None
            else:
                try:
                    status, detail, elapsed, unchanged = run_case(llm, family, algo, n, cache)
                except Exception:  # noqa: BLE001 - harness failure, keep going
                    status, detail, elapsed, unchanged = "exception", traceback.format_exc(limit=1).strip(), None, None
            rows.append(dict(family=family, algorithm=algo, n=n, llm=llm, status=status,
                             input_unchanged=unchanged,
                             seconds=None if elapsed is None else round(elapsed, 3), detail=detail))
            print(f"{family:20s} {algo:28s} {n:>7d} {llm:8s} {status:15s} {detail}", flush=True)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    counts = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    print(f"\n{len(rows)} checks: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    mutated = [r for r in rows if r["input_unchanged"] is False]
    print(f"inputs mutated by the call: {len(mutated)}")
    print(f"results written to {args.out}")


if __name__ == "__main__":
    # Deep recursion (memoised Fibonacci n=1e5, Tarjan, Strassen) needs a large
    # recursion limit and a thread stack to match.
    sys.setrecursionlimit(1_000_000)
    threading.stack_size(256 * 1024 * 1024 - 4096)  # Windows maximum is < 256 MiB
    t = threading.Thread(target=main)
    t.start()
    t.join()
