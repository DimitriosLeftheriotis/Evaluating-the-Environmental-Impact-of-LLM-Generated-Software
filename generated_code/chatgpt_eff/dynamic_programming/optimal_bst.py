def optimal_bst(keys, p, q, n):
    if n == 0:
        return q[0]

    # Prefix sums of successful and unsuccessful search probabilities.
    prefix = [0.0] * (n + 1)
    prefix_q = [0.0] * (n + 2)

    for i in range(n):
        prefix[i + 1] = prefix[i] + p[i]

    for i in range(n + 1):
        prefix_q[i + 1] = prefix_q[i] + q[i]

    # DP and optimal-root tables.
    dp = [[0.0] * (n + 1) for _ in range(n + 2)]
    root = [[0] * (n + 1) for _ in range(n + 2)]

    # Empty subtrees.
    for i in range(1, n + 2):
        dp[i][i - 1] = q[i - 1]
        root[i][i - 1] = i

    # Increasing interval lengths.
    for length in range(1, n + 1):
        for i in range(1, n - length + 2):
            j = i + length - 1

            # Total probability weight of the interval.
            weight = (
                prefix[j] - prefix[i - 1]
                + prefix_q[j + 1] - prefix_q[i - 1]
            )

            # Knuth's optimization bounds.
            lo = root[i][j - 1]
            hi = root[i + 1][j]

            best = float('inf')
            best_root = lo

            for r in range(lo, hi + 1):
                cost = dp[i][r - 1] + dp[r + 1][j]

                if cost < best:
                    best = cost
                    best_root = r

            dp[i][j] = best + weight
            root[i][j] = best_root

    return dp[1][n]
