def _add_sub(X: list[list[float]], Y: list[list[float]], sign: int) -> list[list[float]]:
    """Return X + sign * Y for equal-sized square matrices."""
    n = len(X)
    if sign == 1:
        return [[a + b for a, b in zip(row_x, row_y)] for row_x, row_y in zip(X, Y)]
    return [[a - b for a, b in zip(row_x, row_y)] for row_x, row_y in zip(X, Y)]


def _standard_multiply(A: list[list[float]], B: list[list[float]]) -> list[list[float]]:
    """Cache-friendly standard matrix product using ikj loop order."""
    n = len(A)
    C = [[0.0] * n for _ in range(n)]
    for i in range(n):
        row_a = A[i]
        row_c = C[i]
        for k in range(n):
            aik = row_a[k]
            if aik:
                row_b = B[k]
                for j in range(n):
                    row_c[j] += aik * row_b[j]
    return C


def strassen_algorithm(A: list[list[float]], B: list[list[float]]) -> list[list[float]]:
    """Multiply two n x n matrices (n a power of 2) using Strassen's algorithm."""
    n = len(A)
    if n == 0:
        return []
    if n <= 32:
        return _standard_multiply(A, B)

    mid = n // 2

    # Partition A and B into quadrants without unnecessary deep copies
    A11 = [row[:mid] for row in A[:mid]]
    A12 = [row[mid:] for row in A[:mid]]
    A21 = [row[:mid] for row in A[mid:]]
    A22 = [row[mid:] for row in A[mid:]]

    B11 = [row[:mid] for row in B[:mid]]
    B12 = [row[mid:] for row in B[:mid]]
    B21 = [row[:mid] for row in B[mid:]]
    B22 = [row[mid:] for row in B[mid:]]

    # 7 Strassen products
    M1 = strassen_algorithm(_add_sub(A11, A22, 1), _add_sub(B11, B22, 1))
    M2 = strassen_algorithm(_add_sub(A21, A22, 1), B11)
    M3 = strassen_algorithm(A11, _add_sub(B12, B22, -1))
    M4 = strassen_algorithm(A22, _add_sub(B21, B11, -1))
    M5 = strassen_algorithm(_add_sub(A11, A12, 1), B22)
    M6 = strassen_algorithm(_add_sub(A21, A11, -1), _add_sub(B11, B12, 1))
    M7 = strassen_algorithm(_add_sub(A12, A22, -1), _add_sub(B21, B22, 1))

    # Combine into quadrant submatrices
    C11 = _add_sub(_add_sub(_add_sub(M1, M4, 1), M5, -1), M7, 1)
    C12 = _add_sub(M3, M5, 1)
    C21 = _add_sub(M2, M4, 1)
    C22 = _add_sub(_add_sub(_add_sub(M1, M2, -1), M3, 1), M6, 1)

    # Assemble output matrix C
    C: list[list[float]] = []
    for top_left, top_right in zip(C11, C12):
        C.append(top_left + top_right)
    for bot_left, bot_right in zip(C21, C22):
        C.append(bot_left + bot_right)
    return C
