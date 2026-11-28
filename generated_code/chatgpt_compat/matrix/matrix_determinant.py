
import math


def matrix_determinant(matrix):
    """
    Compute the determinant of a square matrix using Gaussian
    elimination with partial pivoting.

    Args:
        matrix: A 2D list of floats representing an n x n matrix.

    Returns:
        A tuple (sign, logabsdet), where:
            sign =  1.0 if determinant is positive
                   -1.0 if determinant is negative
                    0.0 if matrix is singular
            logabsdet = natural logarithm of the absolute
                        determinant, or -inf if singular.
    """
    n = len(matrix)

    if any(len(row) != n for row in matrix):
        raise ValueError("Matrix must be square.")

    if n == 0:
        return 1.0, 0.0

    # Create a copy so the input matrix is not modified.
    a = [row[:] for row in matrix]

    sign = 1.0
    logabsdet = 0.0

    for k in range(n):
        # Find pivot row using partial pivoting.
        pivot_row = max(
            range(k, n),
            key=lambda i: abs(a[i][k])
        )

        pivot = a[pivot_row][k]

        # Singular matrix.
        if pivot == 0.0:
            return 0.0, float("-inf")

        # Swap rows if necessary.
        if pivot_row != k:
            a[k], a[pivot_row] = a[pivot_row], a[k]
            sign *= -1.0

        pivot = a[k][k]

        # Accumulate determinant sign and log magnitude.
        if pivot < 0.0:
            sign *= -1.0

        logabsdet += math.log(abs(pivot))

        # Eliminate entries below the pivot.
        for i in range(k + 1, n):
            factor = a[i][k] / pivot
            a[i][k] = 0.0

            for j in range(k + 1, n):
                a[i][j] -= factor * a[k][j]

    return sign, logabsdet
