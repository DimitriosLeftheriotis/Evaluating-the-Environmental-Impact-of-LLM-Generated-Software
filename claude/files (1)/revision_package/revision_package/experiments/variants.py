"""Controlled variants of generated implementations for the ablation experiments (Reviewer 3, comment 9).

Each variant changes exactly one design decision relative to a generated original, so that its
effect can be measured in isolation under the randomised-block protocol of run_controls.py.
"""
from collections import deque


# --- naive multiplication: where the inner product is accumulated -------------------------------
def naive_mult_indexed(A, B):
    """ChatGPT/Gemini structure: update C[i][j] in the innermost loop (original)."""
    n, k, p = len(A), len(B), len(B[0])
    C = [[0 for _ in range(p)] for _ in range(n)]
    for i in range(n):
        for j in range(p):
            for l in range(k):
                C[i][j] += A[i][l] * B[l][j]
    return C


def naive_mult_accumulator(A, B):
    """Single change: accumulate in a local variable and store once (Claude's structure)."""
    n, k, p = len(A), len(B), len(B[0])
    C = [[0 for _ in range(p)] for _ in range(n)]
    for i in range(n):
        for j in range(p):
            total = 0
            for l in range(k):
                total += A[i][l] * B[l][j]
            C[i][j] = total
    return C


def naive_mult_accumulator_rowhoist(A, B):
    """Accumulator plus hoisting the row A[i] out of the two inner loops (expert refinement)."""
    n, k, p = len(A), len(B), len(B[0])
    C = [[0 for _ in range(p)] for _ in range(n)]
    for i in range(n):
        Ai, Ci = A[i], C[i]
        for j in range(p):
            total = 0
            for l in range(k):
                total += Ai[l] * B[l][j]
            Ci[j] = total
    return C


# --- 0/1 knapsack: loop-invariant reads ----------------------------------------------------------
def knapsack_invariant_inside(weights, values, W):
    """Gemini's structure: weights[i-1], values[i-1] read inside the capacity loop (original)."""
    n = len(weights)
    dp = [[0] * (W + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for w in range(1, W + 1):
            weight = weights[i - 1]
            value = values[i - 1]
            if weight <= w:
                dp[i][w] = max(value + dp[i - 1][w - weight], dp[i - 1][w])
            else:
                dp[i][w] = dp[i - 1][w]
    return dp[n][W]


def knapsack_invariant_hoisted(weights, values, W):
    """Single change: read weights[i-1], values[i-1] once per item."""
    n = len(weights)
    dp = [[0] * (W + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        weight = weights[i - 1]
        value = values[i - 1]
        for w in range(1, W + 1):
            if weight <= w:
                dp[i][w] = max(value + dp[i - 1][w - weight], dp[i - 1][w])
            else:
                dp[i][w] = dp[i - 1][w]
    return dp[n][W]


# --- Dinic: residual-graph representation within one common skeleton ----------------------------
def _dinic_skeleton(nodes, neighbours, cap_get, cap_push, source, sink):
    flow = 0
    while True:
        level = {source: 0}
        q = deque([source])
        while q:
            u = q.popleft()
            for e in neighbours(u):
                v = e[0] if isinstance(e, tuple) else e
                if cap_get(u, e) > 0 and v not in level:
                    level[v] = level[u] + 1
                    q.append(v)
        if sink not in level:
            return flow
        ptr = {u: 0 for u in nodes}

        def dfs(u, pushed):
            if u == sink:
                return pushed
            nb = neighbours(u)
            while ptr[u] < len(nb):
                e = nb[ptr[u]]
                v = e[0] if isinstance(e, tuple) else e
                c = cap_get(u, e)
                if c > 0 and level.get(v, -1) == level[u] + 1:
                    d = dfs(v, min(pushed, c))
                    if d > 0:
                        cap_push(u, e, d)
                        return d
                ptr[u] += 1
            return 0
        while True:
            f = dfs(source, float("inf"))
            if f == 0:
                break
            flow += f


def dinic_dict_of_dicts(graph, source, sink):
    nodes = set(graph) | {v for nb in graph.values() for v, _ in nb}
    res = {u: {} for u in nodes}
    for u, nb in graph.items():
        for v, c in nb:
            res[u][v] = res[u].get(v, 0) + c
            res[v].setdefault(u, 0)
    lists = {u: list(res[u]) for u in nodes}

    def push(u, v, d):
        res[u][v] -= d; res[v][u] += d
    return _dinic_skeleton(nodes, lambda u: lists[u], lambda u, v: res[u][v], push, source, sink)


def dinic_edge_list(graph, source, sink):
    """Flat edge list [to, cap, rev] (Claude's representation)."""
    nodes = set(graph) | {v for nb in graph.values() for v, _ in nb}
    adj = {u: [] for u in nodes}; E = []
    for u, nb in graph.items():
        for v, c in nb:
            adj[u].append(len(E)); E.append([v, c, len(E) + 1])
            adj[v].append(len(E)); E.append([u, 0, len(E) - 1])
    nbr = {u: [(E[i][0], i) for i in adj[u]] for u in nodes}

    def push(u, e, d):
        E[e[1]][1] -= d; E[E[e[1]][2]][1] += d
    return _dinic_skeleton(nodes, lambda u: nbr[u], lambda u, e: E[e[1]][1], push, source, sink)


# --- Strassen with a crossover to the classical algorithm ---------------------------------------
def make_strassen_cutoff(cutoff):
    """ChatGPT's Strassen with a single change: below `cutoff` use naive multiplication.
    cutoff=1 reproduces the generated recursion to 1x1 blocks."""
    def add(X, Y):
        return [[X[i][j] + Y[i][j] for j in range(len(X))] for i in range(len(X))]

    def sub(X, Y):
        return [[X[i][j] - Y[i][j] for j in range(len(X))] for i in range(len(X))]

    def split(X):
        m = len(X) // 2
        return ([r[:m] for r in X[:m]], [r[m:] for r in X[:m]], [r[:m] for r in X[m:]], [r[m:] for r in X[m:]])

    def mul(X, Y):
        n = len(X)
        if n <= cutoff:
            return naive_mult_accumulator(X, Y) if n > 1 else [[X[0][0] * Y[0][0]]]
        A11, A12, A21, A22 = split(X); B11, B12, B21, B22 = split(Y)
        M1 = mul(add(A11, A22), add(B11, B22)); M2 = mul(add(A21, A22), B11)
        M3 = mul(A11, sub(B12, B22)); M4 = mul(A22, sub(B21, B11))
        M5 = mul(add(A11, A12), B22); M6 = mul(sub(A21, A11), add(B11, B12))
        M7 = mul(sub(A12, A22), add(B21, B22))
        C11 = add(sub(add(M1, M4), M5), M7); C12 = add(M3, M5)
        C21 = add(M2, M4); C22 = add(sub(add(M1, M3), M2), M6)
        return [C11[i] + C12[i] for i in range(len(C11))] + [C21[i] + C22[i] for i in range(len(C21))]
    mul.__name__ = f"strassen_cutoff_{cutoff}"
    return mul


# --- optimal BST: Knuth's rule ---------------------------------------------------------------------
def optimal_bst_knuth(keys, p, q, n):
    """Same output as the generated cubic DP; root search restricted by Knuth's monotonicity."""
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
            hi = root[i + 1][j] if j > i else j
            best, br = float("inf"), lo
            for r in range(lo, hi + 1):
                c = e[i][r - 1] + e[r + 1][j]
                if c < best:
                    best, br = c, r
            e[i][j] = best + w[i][j]; root[i][j] = br
    return e[1][n]


ABLATIONS = {
    # name: (case used for inputs, {arm: callable or ("generated", llm)})
    "naive_accumulator": ("naive_matrix_multiplication", 1024,
                          {"indexed(orig ChatGPT)": ("generated", "chatgpt"), "indexed(variant)": naive_mult_indexed,
                           "accumulator": naive_mult_accumulator, "accumulator+rowhoist": naive_mult_accumulator_rowhoist}),
    "knapsack_hoist": ("knapsack_01", 1000,
                       {"inside(orig Gemini)": ("generated", "gemini"), "hoisted": knapsack_invariant_hoisted}),
    "dinic_representation": ("dinic", 1000,
                             {"dict_of_dicts": dinic_dict_of_dicts, "edge_list": dinic_edge_list,
                              "orig ChatGPT": ("generated", "chatgpt"), "orig Claude": ("generated", "claude"),
                              "orig Gemini": ("generated", "gemini")}),
    "strassen_cutoff": ("strassen_algorithm", 1024,
                        {f"cutoff={c}": make_strassen_cutoff(c) for c in (1, 16, 32, 64, 128)}),
    "optimal_bst_knuth": ("optimal_bst", 1000,
                          {"cubic(orig ChatGPT)": ("generated", "chatgpt"), "knuth": optimal_bst_knuth}),
}
