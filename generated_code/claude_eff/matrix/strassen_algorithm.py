def strassen_algorithm(A, B):
    """
    Multiply two n x n matrices (n a power of 2) using Strassen's algorithm.

    Input:
        A, B: 2D lists representing n x n matrices.
    Output:
        2D list representing the product matrix C = A @ B.
    """
    n = len(A)
    if n == 0:
        return []

    # Crossover: below this size, plain triple-loop multiplication is faster
    # than paying the overhead of further recursive splitting/combining.
    THRESHOLD = 64

    def add(X, Y):
        return [[x + y for x, y in zip(rx, ry)] for rx, ry in zip(X, Y)]

    def sub(X, Y):
        return [[x - y for x, y in zip(rx, ry)] for rx, ry in zip(X, Y)]

    def split(M, mid):
        return (
            [row[:mid] for row in M[:mid]],
            [row[mid:] for row in M[:mid]],
            [row[:mid] for row in M[mid:]],
            [row[mid:] for row in M[mid:]],
        )

    def standard_multiply(X, Y):
        # Transpose Y once so the inner product uses zip() over contiguous
        # rows on both sides (better cache behaviour than indexing columns).
        Yt = list(zip(*Y))
        return [[sum(a * b for a, b in zip(row, col)) for col in Yt] for row in X]

    def strassen(X, Y):
        m = len(X)
        if m <= THRESHOLD:
            return standard_multiply(X, Y)

        mid = m // 2
        A11, A12, A21, A22 = split(X, mid)
        B11, B12, B21, B22 = split(Y, mid)

        M1 = strassen(add(A11, A22), add(B11, B22))
        M2 = strassen(add(A21, A22), B11)
        M3 = strassen(A11, sub(B12, B22))
        M4 = strassen(A22, sub(B21, B11))
        M5 = strassen(add(A11, A12), B22)
        M6 = strassen(sub(A21, A11), add(B11, B12))
        M7 = strassen(sub(A12, A22), add(B21, B22))

        C11 = add(sub(add(M1, M4), M5), M7)
        C12 = add(M3, M5)
        C21 = add(M2, M4)
        C22 = add(sub(add(M1, M3), M2), M6)

        C = [[0] * m for _ in range(m)]
        for i in range(mid):
            C[i][:mid] = C11[i]
            C[i][mid:] = C12[i]
            C[i + mid][:mid] = C21[i]
            C[i + mid][mid:] = C22[i]
        return C

    return strassen(A, B)
