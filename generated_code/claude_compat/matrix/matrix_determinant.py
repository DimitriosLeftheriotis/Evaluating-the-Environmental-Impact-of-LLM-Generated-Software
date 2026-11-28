import math


def matrix_determinant(matrix):
    """
    Compute the determinant of a square matrix using Gaussian elimination
    with partial pivoting.

    Args:
        matrix: A 2D list of floats representing an n x n square matrix.

    Returns:
        A tuple (sign, logabsdet) such that
        determinant ≈ sign * exp(logabsdet).
        sign is 1.0, -1.0, or 0.0 (if singular).
        logabsdet is float('-inf') if the matrix is singular.
    """
    n = len(matrix)
    if n == 0:
        return (1.0, 0.0)

    # Work on a local copy so the input matrix is not mutated.
    A = [row[:] for row in matrix]

    sign = 1.0
    logabsdet = 0.0
    eps = 1e-300  # treat pivots smaller than this as exactly zero

    for col in range(n):
        # Partial pivoting: find the row with the largest absolute value
        # in the current column, among rows >= col.
        pivot_row = max(range(col, n), key=lambda r: abs(A[r][col]))

        if abs(A[pivot_row][col]) < eps:
            # Singular matrix: determinant is zero.
            return (0.0, float('-inf'))

        if pivot_row != col:
            A[col], A[pivot_row] = A[pivot_row], A[col]
            sign = -sign

        pivot = A[col][col]
        if pivot < 0.0:
            sign = -sign

        logabsdet += math.log(abs(pivot))

        # Eliminate entries below the pivot.
        for r in range(col + 1, n):
            factor = A[r][col] / pivot
            if factor == 0.0:
                continue
            for c in range(col, n):
                A[r][c] -= factor * A[col][c]

    return (sign, logabsdet)
