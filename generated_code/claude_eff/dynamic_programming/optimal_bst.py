from operator import add


def optimal_bst(keys, p, q, n):
    """Minimum expected search cost of an optimal BST (CLRS cost model:
    every key and dummy leaf is weighted by (depth + 1)).

    p: key probabilities (length n; a length n+1 list with a leading
       placeholder at index 0 is also accepted).
    q: dummy probabilities (length n+1).
    Uses Knuth's optimization: O(n^2) time, O(n^2) memory.
    """
    if n <= 0:
        return q[0] if q else 0
    if len(p) == n + 1:
        p = p[1:]

    # T[j] = sum(p[:j]) + sum(q[:j+1]).
    # Weight of keys i..j-1 is w(i, j) = sum(p[i:j]) + sum(q[i:j+1])
    #                                  = T[j] - (T[i] - q[i]).
    T = [0] * (n + 1)
    sp = 0
    sq = q[0]
    T[0] = sq
    for j in range(1, n + 1):
        sp += p[j - 1]
        sq += q[j]
        T[j] = sp + sq

    # c[i][j]: cost for keys i..j-1; ct[j][i] mirrors it for contiguous slicing.
    c = [[0] * (n + 1) for _ in range(n + 1)]
    ct = [[0] * (n + 1) for _ in range(n + 1)]
    root = [[0] * (n + 1) for _ in range(n + 2)]

    for i in range(n + 1):
        c[i][i] = q[i]
        ct[i][i] = q[i]

    for i in range(n - 1, -1, -1):
        ci = c[i]
        ri = root[i]
        rnext = root[i + 1]
        Ti = T[i] - q[i]  # corrected: includes q[i] in w(i, j)
        for j in range(i + 1, n + 1):
            if j == i + 1:
                lo = hi = i
            else:
                lo = ri[j - 1]
                hi = rnext[j]
            ctj = ct[j]
            # candidate root k in [lo, hi]: ci[k] + cost[k+1][j]
            vals = list(map(add, ci[lo:hi + 1], ctj[lo + 1:hi + 2]))
            m = min(vals)
            ri[j] = lo + vals.index(m)
            v = m + T[j] - Ti
            ci[j] = v
            ctj[i] = v

    return c[0][n]
