"""Independent references and certificates used to validate the generated code.

Every reference uses a different algorithm or library from the generated code,
so agreement is not a consequence of shared implementation choices:
  * edit distance / LCS : bit-parallel algorithms (Hyyroe 2001; Allison-Dix 1986)
  * knapsack            : vectorised 1-D NumPy DP
  * optimal BST         : Knuth's O(n^2) algorithm (Knuth 1971)
  * Fibonacci           : fast doubling
  * shortest paths      : SciPy csgraph Dijkstra
  * MST                 : SciPy minimum_spanning_tree + spanning-tree certificate
  * max-flow            : SciPy exact integer max-flow (capacities x100) + min-cut certificate
  * SCC                 : SciPy strongly connected components (partition equality)
  * matrix ops          : NumPy (product, transpose), LU reconstruction residual,
                          slogdet for the determinant, exact Bareiss for integer matrices
"""
import math
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import (dijkstra as sp_dijkstra, minimum_spanning_tree,
                                  maximum_flow, connected_components)


# ---------------------------------------------------------------- strings
def lev_bitparallel(a: str, b: str) -> int:
    """Levenshtein distance, Myers/Hyyroe bit-vector algorithm (global variant)."""
    n = len(a)
    if n == 0:
        return len(b)
    mask = (1 << n) - 1
    peq = {}
    for i, c in enumerate(a):
        peq[c] = peq.get(c, 0) | (1 << i)
    pv, mv, score, hb = mask, 0, n, 1 << (n - 1)
    for c in b:
        eq = peq.get(c, 0)
        xv = eq | mv
        xh = ((((eq & pv) + pv) & mask) ^ pv) | eq
        ph = (mv | ~(xh | pv)) & mask
        mh = pv & xh
        if ph & hb:
            score += 1
        elif mh & hb:
            score -= 1
        ph = ((ph << 1) | 1) & mask
        mh = (mh << 1) & mask
        pv = (mh | ~(xv | ph)) & mask
        mv = ph & xv
    return score


def lcs_bitparallel(a: str, b: str) -> int:
    """LCS length, Allison-Dix / Hyyroe bit-vector algorithm."""
    n = len(a)
    if n == 0:
        return 0
    mask = (1 << n) - 1
    pm = {}
    for i, c in enumerate(a):
        pm[c] = pm.get(c, 0) | (1 << i)
    v = mask
    for c in b:
        u = v & pm.get(c, 0)
        v = ((v + u) | (v - u)) & mask
    return n - bin(v).count("1")


def _naive_lev(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _naive_lcs(a, b):
    prev = [0] * (len(b) + 1)
    for ca in a:
        cur = [0]
        for j, cb in enumerate(b, 1):
            cur.append(prev[j - 1] + 1 if ca == cb else max(prev[j], cur[j - 1]))
        prev = cur
    return prev[-1]


def self_test_string_refs(trials=3000, seed=0):
    """Cross-check the bit-parallel references against textbook DP on random strings."""
    import random
    rng = random.Random(seed)
    for _ in range(trials):
        alpha = rng.choice(["AB", "ACGT", "abcdefghij"])
        a = "".join(rng.choices(alpha, k=rng.randint(0, 70)))
        b = "".join(rng.choices(alpha, k=rng.randint(0, 70)))
        assert lev_bitparallel(a, b) == _naive_lev(a, b), (a, b)
        assert lcs_bitparallel(a, b) == _naive_lcs(a, b), (a, b)
    return True


# ---------------------------------------------------------------- DP
def knapsack_ref(weights, values, W):
    dp = np.zeros(W + 1, dtype=np.int64)
    for w, v in zip(weights, values):
        if w <= W:
            dp[w:] = np.maximum(dp[w:], dp[:W + 1 - w] + v)
    return int(dp[W])


def optimal_bst_knuth(p, q, n):
    """Expected cost e[1][n] (CLRS convention), Knuth's O(n^2) root-monotonicity DP."""
    e = [[0.0] * (n + 2) for _ in range(n + 2)]
    w = [[0.0] * (n + 2) for _ in range(n + 2)]
    root = [[0] * (n + 2) for _ in range(n + 2)]
    for i in range(1, n + 2):
        e[i][i - 1] = w[i][i - 1] = q[i - 1]
    for length in range(1, n + 1):
        for i in range(1, n - length + 2):
            j = i + length - 1
            w[i][j] = w[i][j - 1] + p[j - 1] + q[j]
            lo = root[i][j - 1] if j - 1 >= i else i
            hi = root[i + 1][j] if i + 1 <= j else j
            best, best_r = math.inf, lo
            for r in range(lo, hi + 1):
                c = e[i][r - 1] + e[r + 1][j]
                if c < best:
                    best, best_r = c, r
            e[i][j] = best + w[i][j]
            root[i][j] = best_r
    return e[1][n]


def fib_ref(n):
    def fd(k):
        if k == 0:
            return (0, 1)
        a, b = fd(k >> 1)
        c = a * (2 * b - a)
        d = a * a + b * b
        return (d, c + d) if k & 1 else (c, d)
    return fd(n)[0]


# ---------------------------------------------------------------- graphs
def _csr(adj, nodes):
    idx = {v: i for i, v in enumerate(nodes)}
    r, c, w = [], [], []
    for u, nb in adj.items():
        for v, wt in nb:
            r.append(idx[u]); c.append(idx[v]); w.append(wt)
    return csr_matrix((w, (r, c)), shape=(len(nodes), len(nodes))), idx


def shortest_paths_ref(adj, src):
    nodes = sorted(set(adj) | {v for nb in adj.values() for v, _ in nb})
    m, idx = _csr(adj, nodes)
    d = sp_dijkstra(m, directed=True, indices=idx[src])
    return {v: float(d[i]) for v, i in idx.items()}


def mst_weight_ref(adj):
    nodes = sorted(adj)
    m, _ = _csr(adj, nodes)
    # adjacency is symmetric; keep upper triangle to obtain the undirected graph
    from scipy.sparse import triu
    t = minimum_spanning_tree(triu(m).tocsr())   # symmetric input: keep one direction
    return float(t.sum())


def check_spanning_tree(edges, adj, n_nodes, tol):
    """Certificate: |E|=V-1, every edge exists with that weight, acyclic & connected."""
    wmap = {}
    for u, nb in adj.items():
        for v, w in nb:
            wmap[(u, v)] = w
    if len(edges) != n_nodes - 1:
        return False, f"{len(edges)} edges, expected {n_nodes - 1}"
    parent = {v: v for v in adj}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for e in edges:
        u, v, w = e
        if (u, v) not in wmap or abs(wmap[(u, v)] - w) > tol:
            return False, f"edge {e} not in graph"
        ru, rv = find(u), find(v)
        if ru == rv:
            return False, f"cycle at {e}"
        parent[ru] = rv
    return True, "spanning tree"


def maxflow_ref(adj, s, t, scale=100):
    """Exact max-flow on integerised capacities; returns (value, min-cut certificate ok)."""
    nodes = sorted(set(adj) | {v for nb in adj.values() for v, _ in nb})
    idx = {v: i for i, v in enumerate(nodes)}
    cap = {}
    for u, nb in adj.items():
        for v, c in nb:
            k = (idx[u], idx[v])
            cap[k] = cap.get(k, 0) + int(round(c * scale))
    r = [k[0] for k in cap]; c = [k[1] for k in cap]; w = list(cap.values())
    m = csr_matrix((np.array(w, dtype=np.int32), (r, c)), shape=(len(nodes), len(nodes)))
    res = maximum_flow(m, idx[s], idx[t])
    flow = res.flow.tocsr()
    # min-cut certificate: vertices reachable from s in the residual graph
    resid = {}
    for (a, b), cc in cap.items():
        resid[(a, b)] = resid.get((a, b), 0) + cc
    coo = flow.tocoo()
    for a, b, f in zip(coo.row, coo.col, coo.data):
        resid[(a, b)] = resid.get((a, b), 0) - f
    out = {}
    for (a, b), cc in resid.items():
        if cc > 0:
            out.setdefault(a, []).append(b)
    seen, stack = {idx[s]}, [idx[s]]
    while stack:
        x = stack.pop()
        for y in out.get(x, []):
            if y not in seen:
                seen.add(y); stack.append(y)
    cut = sum(cc for (a, b), cc in cap.items() if a in seen and b not in seen)
    return res.flow_value / scale, (cut == res.flow_value and idx[t] not in seen)


def scc_ref(adj_unweighted):
    nodes = sorted(set(adj_unweighted) | {v for nb in adj_unweighted.values() for v in nb})
    idx = {v: i for i, v in enumerate(nodes)}
    r = [idx[u] for u, nb in adj_unweighted.items() for _ in nb]
    c = [idx[v] for u, nb in adj_unweighted.items() for v in nb]
    m = csr_matrix((np.ones(len(r)), (r, c)), shape=(len(nodes), len(nodes)))
    _, lab = connected_components(m, directed=True, connection="strong")
    groups = {}
    for v, i in idx.items():
        groups.setdefault(lab[i], set()).add(v)
    return {frozenset(g) for g in groups.values()}


# ---------------------------------------------------------------- matrices
def bareiss_det(M):
    """Exact determinant of an integer matrix (fraction-free Bareiss elimination)."""
    a = [list(map(int, r)) for r in M]
    n, sign, prev = len(a), 1, 1
    for k in range(n - 1):
        if a[k][k] == 0:
            sw = next((i for i in range(k + 1, n) if a[i][k] != 0), None)
            if sw is None:
                return 0
            a[k], a[sw] = a[sw], a[k]
            sign = -sign
        for i in range(k + 1, n):
            for j in range(k + 1, n):
                a[i][j] = (a[i][j] * a[k][k] - a[i][k] * a[k][j]) // prev
        prev = a[k][k]
    return sign * a[-1][-1]
