from itertools import accumulate


def optimal_bst(keys, p, q, n):
    """Return the minimum search cost for an optimal binary search tree.

    Uses dynamic programming with Knuth's root-monotonicity optimization and
    flat 1D lists to reduce CPython allocation and indexing overhead.
    """
    if n <= 0:
        return float(q[0]) if q else 0.0

    # Prefix sums give the exact weight of keys [i, j) and dummies [i, j] in O(1).
    pref_p = [0.0] + list(accumulate(p[:n]))
    pref_q = [0.0] + list(accumulate(q[: n + 1]))

    stride = n + 1
    cost = [0.0] * (stride * stride)
    opt_root = [0] * (stride * stride)

    # Empty subtrees [i, i) represent dummy leaf q[i]; single keys [i, i + 1) have root i.
    for i in range(n + 1):
        cost[i * stride + i] = float(q[i])

    for i in range(n):
        idx = i * stride + i + 1
        weight = pref_p[i + 1] - pref_p[i] + pref_q[i + 2] - pref_q[i]
        cost[idx] = cost[i * stride + i] + cost[(i + 1) * stride + i + 1] + weight
        opt_root[idx] = i

    inf = float("inf")

    # Build optimal subtrees in increasing order of key span length `span` (2..n).
    for span in range(2, n + 1):
        max_i = n - span + 1
        for i in range(max_i):
            j = i + span
            row_i = i * stride
            row_i1 = (i + 1) * stride

            # Knuth's monotonicity restricts the optimal root to [lo, hi].
            lo = opt_root[row_i + j - 1]
            hi = opt_root[row_i1 + j]
            if lo < i:
                lo = i
            if hi >= j:
                hi = j - 1

            weight = pref_p[j] - pref_p[i] + pref_q[j + 1] - pref_q[i]
            best_cost = inf
            best_r = lo

            for r in range(lo, hi + 1):
                total = cost[row_i + r] + cost[(r + 1) * stride + j]
                if total < best_cost:
                    best_cost = total
                    best_r = r

            cost[row_i + j] = best_cost + weight
            opt_root[row_i + j] = best_r

    return cost[n]
