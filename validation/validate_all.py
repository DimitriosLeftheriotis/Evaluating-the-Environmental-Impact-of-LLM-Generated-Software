"""Validate every generated implementation on the measured benchmark inputs (all sizes)
and on additional inputs (seeds and structural regimes).

For every (model, algorithm, input) the implementation runs in a fresh child process
with a timeout. The harness records completion status, exceptions, whether the input
object was mutated, and the outcome of an independent correctness check
(see references.py).

Usage:
    python validation/validate_all.py --repo <path-to-repo> --suite benchmark
    python validation/validate_all.py --repo <path-to-repo> --suite extended
    python validation/validate_all.py --repo <path-to-repo> --suite determinant
Results are written to results/validation_<suite>.csv.
"""
import argparse, copy, csv, importlib.util, math, multiprocessing as mp, os, random, sys, time, zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
LLMS = ["chatgpt", "claude", "gemini"]
SIZES = {
    "dynamic_programming": {"fibonacci_memoized": [1000, 10000, 100000], "knapsack_01": [10, 100, 1000],
                            "lcs": [100, 1000, 10000], "edit_distance": [100, 1000, 10000],
                            "optimal_bst": [10, 100, 1000]},
    "graph": {a: [10, 100, 1000] for a in ["dijkstra", "bellman_ford", "kruskal", "prim", "tarjan_scc", "dinic"]},
    "matrix": {a: [8, 128, 1024] for a in ["naive_matrix_multiplication", "strassen_algorithm",
                                            "matrix_transpose", "lu_decomposition", "matrix_determinant"]},
    "sorting": {a: [1000, 10000, 100000] for a in ["bubble_sort", "merge_sort", "heap_sort", "radix_sort", "counting_sort"]},
}
FAMILY = {a: f for f, d in SIZES.items() for a in d}


# ------------------------------------------------------------------ input loading (as in the runners)
def load_benchmark_input(repo, algo, size):
    data = Path(repo) / "data"
    fam = FAMILY[algo]
    if fam == "sorting":
        with open(data / "sorting" / f"unordered_numbers_{size}.csv") as f:
            r = csv.reader(f); next(r)
            return ([int(row[0]) for row in r],)
    if fam == "matrix":
        def lm(p):
            with open(p) as f:
                return [[float(x) for x in row] for row in csv.reader(f)]
        A = lm(data / "matrix" / f"matrix_{size}_A.csv")
        if algo in ("naive_matrix_multiplication", "strassen_algorithm"):
            return (A, lm(data / "matrix" / f"matrix_{size}_B.csv"))
        return (A,)
    if fam == "graph":
        edges = []
        with open(data / "graph" / f"graph_{size}.csv") as f:
            r = csv.reader(f); next(r)
            for row in r:
                edges.append((int(row[0]), int(row[1]), float(row[2])))
        return graph_args(algo, undirected_adj(size, edges), size)
    d = data / "dynamic_programming"
    if algo == "fibonacci_memoized":
        with open(d / f"fibonacci_{size}.csv") as f:
            r = csv.reader(f); next(r)
            return (int(next(r)[0]),)
    if algo == "knapsack_01":
        cap = size * 10; w, v = [], []
        with open(d / f"knapsack_{size}_{cap}.csv") as f:
            r = csv.reader(f); next(r); next(r)
            for row in r:
                w.append(int(row[0])); v.append(int(row[1]))
        return (w, v, cap)
    if algo in ("lcs", "edit_distance"):
        with open(d / f"{algo}_{size}.csv") as f:
            r = csv.reader(f); next(r); row = next(r)
            return (row[0], row[1])
    if algo == "optimal_bst":
        keys, p, q = [], [], []
        with open(d / f"optimal_bst_{size}.csv") as f:
            r = csv.reader(f); next(r); q.append(float(next(r)[2]))
            for row in r:
                keys.append(int(row[0])); p.append(float(row[1])); q.append(float(row[2]))
        return (keys, p, q, len(keys))
    raise KeyError(algo)


def undirected_adj(n, edges):
    adj = {v: [] for v in range(n)}
    for u, v, w in edges:
        adj[u].append((v, w)); adj[v].append((u, w))
    return adj


def graph_args(algo, adj, n, directed=False):
    if algo in ("dijkstra", "bellman_ford", "prim"):
        return (adj, 0)
    if algo == "kruskal":
        return (adj,)
    if algo == "tarjan_scc":
        return ({u: [v for v, _ in nb] for u, nb in adj.items()},)
    if algo == "dinic":
        return (adj, 0, n - 1)
    raise KeyError(algo)


# ------------------------------------------------------------------ additional inputs (R3: seeds and regimes)
def extended_inputs(algo):
    """Yield (input_id, thunk) where thunk() builds the arguments lazily. Smaller sizes than the benchmark where needed to keep runtime moderate."""
    fam = FAMILY[algo]
    if fam == "sorting":
        sizes = [1000, 10000]
        for n in sizes:
            for s in (1, 2, 3):
                yield f"n{n}_random_seed{s}", (random.Random(s).sample(range(10**6 + 1), n),)
            base = random.Random(7).sample(range(10**6 + 1), n)
            yield f"n{n}_sorted", (sorted(base),)
            yield f"n{n}_reversed", (sorted(base, reverse=True),)
            rr = random.Random(8)
            yield f"n{n}_duplicates_0-100", ([rr.randint(0, 100) for _ in range(n)],)
            rr = random.Random(9)
            yield f"n{n}_signed_wide", ([rr.randint(-10**6, 10**6) for _ in range(n)],)
    elif fam == "graph":
        import networkx as nx
        def sparse(s):
            g = nx.erdos_renyi_graph(1000, 0.006, seed=s)
            rr = random.Random(s); perm = list(range(1000)); rr.shuffle(perm)
            g.add_edges_from(zip(perm, perm[1:]))       # random spanning path -> connected, sparse
            return g
        regimes = [(f"V100_dense_p0.75_seed{s}", 100, (lambda s=s: nx.erdos_renyi_graph(100, 0.75, seed=s)), False) for s in (11, 12)]
        regimes.append(("V1000_dense_p0.75_seed13", 1000, lambda: nx.erdos_renyi_graph(1000, 0.75, seed=13), False))
        regimes += [(f"V1000_sparse_connected_seed{s}", 1000, (lambda s=s: sparse(s)), False) for s in (21, 22)]
        if algo in ("dijkstra", "bellman_ford", "dinic", "tarjan_scc"):
            regimes += [(f"V1000_directed_multiSCC_seed{s}", 1000, (lambda s=s: planted_scc_digraph(1000, s)), True) for s in (31, 32)]

        def build(rid, n, mk, directed):
            g = mk(); rr = random.Random(zlib.crc32(rid.encode()))
            adj = {v: [] for v in range(n)}
            for u, v in g.edges():
                w = round(rr.uniform(1.0, 50.0), 2)
                adj[u].append((v, w))
                if not directed:
                    adj[v].append((u, w))
            return graph_args(algo, adj, n, directed)
        for rid, n, mk, directed in regimes:
            yield rid, (lambda rid=rid, n=n, mk=mk, directed=directed: build(rid, n, mk, directed))
    elif fam == "matrix":
        def rm(n, m, s):
            r = random.Random(s); return [[round(r.uniform(-10, 10), 4) for _ in range(m)] for _ in range(n)]
        def im(n, s):
            r = random.Random(s); return [[r.randint(-9, 9) for _ in range(n)] for _ in range(n)]
        for n in (64, 128):
            for s in (1, 2, 3):
                A, B = rm(n, n, 100 * n + s), rm(n, n, 200 * n + s)
                yield f"float_n{n}_seed{s}", ((A, B) if algo in ("naive_matrix_multiplication", "strassen_algorithm") else (A,))
        if algo in ("naive_matrix_multiplication", "matrix_transpose"):
            A, B = rm(64, 32, 5), rm(32, 48, 6)
            yield "float_rectangular", ((A, B) if algo == "naive_matrix_multiplication" else (A,))
        # integer matrices: the input domain for which the determinant prompt is compatible
        for n in (4, 8, 16, 32, 64):
            for s in (1, 2, 3):
                A, B = im(n, 300 * n + s), im(n, 400 * n + s)
                yield f"int_n{n}_seed{s}", ((A, B) if algo in ("naive_matrix_multiplication", "strassen_algorithm") else (A,))
    else:
        if algo in ("lcs", "edit_distance"):
            for s in (1, 2, 3):
                r = random.Random(s)
                yield f"ACGT_n1000_seed{s}", ("".join(r.choices("ACGT", k=1000)), "".join(r.choices("ACGT", k=1000)))
            r = random.Random(4)
            yield "binary_n1000", ("".join(r.choices("01", k=1000)), "".join(r.choices("01", k=1000)))
            r = random.Random(5)
            yield "alpha26_700x1000", ("".join(r.choices("abcdefghijklmnopqrstuvwxyz", k=700)),
                                       "".join(r.choices("abcdefghijklmnopqrstuvwxyz", k=1000)))
            yield "empty_vs_abc", ("", "abc")
        elif algo == "knapsack_01":
            for s, (n, W) in enumerate([(100, 1000), (100, 1000), (300, 3000), (1000, 10000)], 1):
                r = random.Random(s)
                yield f"n{n}_W{W}_seed{s}", ([r.randint(1, 100) for _ in range(n)], [r.randint(10, 1000) for _ in range(n)], W)
        elif algo == "optimal_bst":
            for n in (100, 300):
                for s in (1, 2, 3):
                    r = random.Random(1000 * n + s)
                    f = [r.uniform(0.1, 10.0) for _ in range(2 * n + 1)]; t = sum(f); f = [x / t for x in f]
                    yield f"n{n}_seed{s}", (sorted(r.sample(range(1, 10 * n), n)), f[:n], f[n:], n)
        elif algo == "fibonacci_memoized":
            for n in (0, 1, 2, 10, 500, 2000, 30000):
                yield f"n{n}", (n,)


def planted_scc_digraph(n, seed):
    """Sparse digraph with planted strongly connected blocks of random sizes plus forward DAG edges."""
    import networkx as nx
    r = random.Random(seed)
    g = nx.DiGraph(); g.add_nodes_from(range(n))
    perm = list(range(n)); r.shuffle(perm)
    blocks, i = [], 0
    while i < n:
        k = r.choice([1, 1, 2, 3, 5, 8, 20, 50]); blocks.append(perm[i:i + k]); i += k
    for b in blocks:                       # a directed cycle makes each block strongly connected
        if len(b) > 1:
            g.add_edges_from(zip(b, b[1:] + b[:1]))
            for _ in range(len(b) // 2):
                g.add_edge(r.choice(b), r.choice(b))
    for _ in range(2 * n):                 # edges only from earlier to later blocks keep blocks separate
        a, c = sorted(r.sample(range(len(blocks)), 2))
        g.add_edge(r.choice(blocks[a]), r.choice(blocks[c]))
    g.remove_edges_from(nx.selfloop_edges(g))
    return g


# ------------------------------------------------------------------ correctness checks
def check(algo, args, out):
    import numpy as np
    import references as R
    if FAMILY[algo] == "sorting":
        ok = isinstance(out, list) and out == sorted(args[0])
        return ok, "", "equals sorted()"
    if algo == "fibonacci_memoized":
        return out == R.fib_ref(args[0]), "", "fast doubling"
    if algo == "knapsack_01":
        ref = R.knapsack_ref(*args); return out == ref, f"{out} vs {ref}", "NumPy 1-D DP"
    if algo == "lcs":
        ref = R.lcs_bitparallel(*args); return out == ref, f"{out} vs {ref}", "bit-parallel LCS"
    if algo == "edit_distance":
        ref = R.lev_bitparallel(*args); return out == ref, f"{out} vs {ref}", "bit-parallel Levenshtein"
    if algo == "optimal_bst":
        _, p, q, n = args; ref = R.optimal_bst_knuth(p, q, n)
        err = abs(out - ref) / max(1.0, abs(ref)); return err <= 1e-9, f"relerr={err:.2e}", "Knuth O(n^2)"
    if algo in ("dijkstra", "bellman_ford"):
        adj, src = args; ref = R.shortest_paths_ref(adj, src)
        reach = {v for v, d in ref.items() if math.isfinite(d)}
        if not isinstance(out, dict):
            return False, f"type {type(out).__name__}", "SciPy Dijkstra"
        got = {v for v, d in out.items() if math.isfinite(d)}
        if got != reach:
            return False, f"reachable set differs ({len(got)} vs {len(reach)})", "SciPy Dijkstra"
        err = max((abs(out[v] - ref[v]) / max(1.0, ref[v]) for v in reach), default=0.0)
        return err <= 1e-9, f"max relerr={err:.1e}", "SciPy Dijkstra"
    if algo in ("kruskal", "prim"):
        adj = args[0]; ref = R.mst_weight_ref(adj)
        ok, why = R.check_spanning_tree(out, adj, len(adj), 1e-9)
        tot = sum(e[2] for e in out) if ok else float("nan")
        okw = ok and abs(tot - ref) <= 1e-6 * max(1.0, ref)
        return okw, f"{why}; weight {tot:.2f} vs {ref:.2f}", "spanning-tree certificate + SciPy MST weight"
    if algo == "dinic":
        adj, s, t = args; ref, cert = R.maxflow_ref(adj, s, t)
        if isinstance(out, int) and not isinstance(out, bool) and abs(ref - round(ref)) > 1e-9:
            ok = out == math.floor(ref + 1e-9)
            return ok, f"{out} = floor({ref:.2f}) (integer output requested by prompt); cut-cert={cert}", "exact integerised max-flow + min-cut"
        err = abs(out - ref) / max(1.0, abs(ref))
        return err <= 1e-9 and cert, f"{out} vs {ref:.2f}; relerr={err:.1e}; cut-cert={cert}", "exact integerised max-flow + min-cut"
    if algo == "tarjan_scc":
        ref = R.scc_ref(args[0])
        got = {frozenset(c) for c in out}
        ok = got == ref and sum(len(c) for c in out) == len(args[0])
        return ok, f"{len(got)} vs {len(ref)} components", "SciPy SCC partition"
    if algo == "matrix_transpose":
        return out == [list(r) for r in zip(*args[0])], "", "exact"
    if algo in ("naive_matrix_multiplication", "strassen_algorithm"):
        A, B = (np.array(x, dtype=float) for x in args)
        C = np.array(out, dtype=float); ref = A @ B
        err = np.linalg.norm(C - ref) / np.linalg.norm(ref); return err <= 1e-10, f"rel. Frobenius err={err:.1e}", "NumPy A@B"
    if algo == "lu_decomposition":
        A = np.array(args[0], dtype=float); L, U = (np.array(x, dtype=float) for x in out)
        shape = np.allclose(np.triu(L, 1), 0, atol=0) and np.allclose(np.diag(L), 1) and np.allclose(np.tril(U, -1), 0, atol=0)
        res = np.linalg.norm(A - L @ U) / np.linalg.norm(A)
        return shape and res <= 1e-8, f"unit-lower/upper={shape}; residual={res:.1e}", "reconstruction residual"
    if algo == "matrix_determinant":
        A = args[0]
        if isinstance(out, tuple) and len(out) == 2:
            # (sign, logabsdet) interface of the compatible prompt (experiments/prompts_compatible/):
            # verifiable at every size, including n = 1024 where |det| overflows double precision
            sign, logabs = np.linalg.slogdet(np.array(A, dtype=float))
            try:
                s, la = float(out[0]), float(out[1])
            except Exception:
                return False, f"non-numeric {out!r}"[:200], "NumPy slogdet"
            if sign == 0:
                return s == 0.0 and la == -math.inf, f"out={out}; ref singular", "NumPy slogdet"
            err = abs(la - logabs) / max(1.0, abs(logabs))
            ok = s == sign and err <= 1e-8
            return ok, f"sign {s:+.0f} vs {sign:+.0f}; logabsdet {la:.6f} vs {logabs:.6f}; relerr={err:.1e}", "NumPy slogdet"
        if all(isinstance(x, int) for row in A for x in row):
            ref = R.bareiss_det(A); return out == ref, f"{out} vs {ref}", "exact Bareiss (integer input)"
        sign, logabs = np.linalg.slogdet(np.array(A, dtype=float))
        if not math.isfinite(logabs) or logabs > 709.0:
            # |det| exceeds double range: only the sign of an overflowing result can be checked
            v = float(out) if out is not None else float("nan")
            note = f"out={v}; ref sign={sign:+.0f}, log10|det|={logabs / math.log(10):.1f} (not representable)"
            return None, note, "NumPy slogdet"
        try:
            v = float(out)
        except Exception:
            return False, f"non-numeric {out!r}", "NumPy slogdet"
        if not math.isfinite(v) or v == 0.0:
            return False, f"out={v}; ref={sign * math.exp(logabs):.4e}", "NumPy slogdet"
        err = abs(math.log(abs(v)) - logabs)
        ok = (math.copysign(1, v) == sign) and err <= 1e-8
        return ok, f"out={v:.6e}; ref={sign * math.exp(logabs):.6e}; |dlog|={err:.1e}", "NumPy slogdet"
    raise KeyError(algo)


# ------------------------------------------------------------------ child process
def load_fn(path, name):
    spec = importlib.util.spec_from_file_location(f"m_{abs(hash(str(path)))}", path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return getattr(m, name)


def child(q, repo, llm, algo, size, input_id, code_path, transform):
    sys.setrecursionlimit(200000)
    try:
        if input_id == "benchmark":
            args = load_benchmark_input(repo, algo, size)
        else:
            v = dict(extended_inputs(algo))[input_id]
            args = v() if callable(v) else v
        if transform == "scaled":   # det(A/c) with c = |det A|^(1/n): representable, verifiable
            import numpy as np
            A = args[0]; _, la = np.linalg.slogdet(np.array(A)); c = math.exp(la / len(A))
            args = ([[x / c for x in row] for row in A],)
        snap = copy.deepcopy(args)
        fn = load_fn(code_path, algo)
        t0 = time.perf_counter(); out = fn(*args); t = time.perf_counter() - t0
        mutated = args != snap
        ok, detail, ref = check(algo, snap, out)
        status = "pass" if ok else ("unverifiable" if ok is None else "FAIL")
        q.put(dict(status=status, mutated=mutated, detail=detail, reference=ref, runtime_s=round(t, 3)))
    except Exception as e:
        q.put(dict(status="ERROR", mutated="", detail=f"{type(e).__name__}: {e}"[:300], reference="", runtime_s=""))


def run_one(repo, llm, algo, size, input_id, timeout, code_path=None, transform=""):
    code_path = code_path or str(Path(repo) / "generated_code" / llm / FAMILY[algo] / f"{algo}.py")
    q = mp.Queue()
    p = mp.Process(target=child, args=(q, repo, llm, algo, size, input_id, code_path, transform))
    p.start(); p.join(timeout)
    if p.is_alive():
        p.terminate(); p.join()
        res = dict(status="TIMEOUT", mutated="", detail=f"no result within {timeout} s", reference="", runtime_s="")
    else:
        res = q.get() if not q.empty() else dict(status="CRASH", mutated="", detail=f"exit code {p.exitcode}", reference="", runtime_s="")
    return dict(llm=llm, algorithm=algo, size=size, input=input_id + (f"[{transform}]" if transform else ""), **res)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--suite", choices=["benchmark", "extended", "determinant", "new"], required=True)
    ap.add_argument("--arms", default="",
                    help="suite 'new': comma-separated generated_code/ subdirectories (e.g. claude_g2,gemini_eff); "
                         "default: every directory named *_g<k>, *_eff or *_compat")
    ap.add_argument("--out", default=str(HERE.parent / "results"))
    ap.add_argument("--timeout", type=float, default=7200)
    a = ap.parse_args()
    import references as R
    assert R.self_test_string_refs(500)
    os.makedirs(a.out, exist_ok=True)
    out_path = Path(a.out) / f"validation_{a.suite}.csv"
    jobs = []
    if a.suite == "new":
        # new generations for control experiments (d) and (e): every file present in each arm directory,
        # on the measured benchmark inputs at all three sizes, before any of them is timed
        import re
        gc = Path(a.repo) / "generated_code"
        arms = [x for x in a.arms.split(",") if x] or sorted(
            p.name for p in gc.iterdir() if p.is_dir() and re.search(r"_(g\d+|eff|compat)$", p.name))
        for arm in arms:
            present = [(alg, s) for fam, d in SIZES.items() for alg, ss in d.items()
                       if (gc / arm / fam / f"{alg}.py").exists() for s in ss]
            if not present:
                print(f"note: no implementations found in generated_code/{arm}/", flush=True)
            for alg, s in sorted(present, key=lambda x: (x[1] >= 1024 and x[0] == "strassen_algorithm",
                                                          x[1] >= 100000 and x[0] == "bubble_sort")):
                jobs.append((arm, alg, s, "benchmark", a.timeout, None, ""))
    elif a.suite == "benchmark":
        order = sorted(((alg, s) for fam in SIZES.values() for alg, ss in fam.items() for s in ss),
                       key=lambda x: (x[1] >= 1024 and x[0] == "strassen_algorithm", x[1] >= 100000 and x[0] == "bubble_sort"))
        for alg, s in order:
            for llm in LLMS:
                jobs.append((llm, alg, s, "benchmark", a.timeout, None, ""))
    elif a.suite == "extended":
        for fam in SIZES.values():
            for alg in fam:
                for iid, _ in extended_inputs(alg):
                    for llm in LLMS:
                        jobs.append((llm, alg, 0, iid, 30 if alg == "matrix_determinant" else 90, None, ""))
    else:
        first_gen = str(HERE / "first_generation" / "claude_matrix_determinant_v1.py")
        for s in (8, 128):
            jobs.append(("claude[first-generation]", "matrix_determinant", s, "benchmark", 120, first_gen, ""))
        for s in (128, 1024):
            for llm in LLMS:
                jobs.append((llm, "matrix_determinant", s, "benchmark", a.timeout, None, "scaled"))
    fields = ["llm", "algorithm", "size", "input", "status", "mutated", "detail", "reference", "runtime_s"]
    done = set()
    if out_path.exists():   # resume: keep finished jobs
        with open(out_path) as f:
            done = {(r["llm"], r["algorithm"], str(r["size"]), r["input"]) for r in csv.DictReader(f)}
    with open(out_path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        if not done:
            w.writeheader()
        for j in jobs:
            if (j[0], j[1], str(j[2]), j[3] + (f"[{j[6]}]" if j[6] else "")) in done:
                continue
            r = run_one(a.repo, *j)
            w.writerow(r); f.flush()
            print(f"{r['status']:12s} {r['llm']:24s} {r['algorithm']:28s} {r['size']!s:7s} {r['input']:32s} {r['detail'][:90]}", flush=True)


if __name__ == "__main__":
    main()
