import math

def matrix_determinant(matrix):
    """
    Computes the determinant of a square matrix using Gaussian elimination
    with partial pivoting.

    Parameters:
    matrix (list of list of float): A square matrix of size n x n.

    Returns:
    tuple: (sign, logabsdet)
        - sign: 1.0, -1.0, or 0.0
        - logabsdet: natural logarithm of the absolute value of the determinant
          (-inf if the matrix is singular).
    """
    n = len(matrix)
    if n == 0:
        return (1.0, 0.0)

    # Create a deep copy to avoid modifying the original matrix
    A = [row[:] for row in matrix]

    sign = 1.0
    logabsdet = 0.0

    for i in range(n):
        # Partial pivoting: find the row with the largest absolute value in column i
        max_val = 0.0
        max_row = i
        for k in range(i, n):
            val = abs(A[k][i])
            if val > max_val:
                max_val = val
                max_row = k

        # If the maximum value is 0, the matrix is singular
        if max_val == 0.0:
            return (0.0, -float('inf'))

        # Swap rows if necessary
        if max_row != i:
            A[i], A[max_row] = A[max_row], A[i]
            sign = -sign

        pivot = A[i][i]
        if pivot < 0:
            sign = -sign
            pivot = -pivot

        logabsdet += math.log(pivot)

        # Elimination step
        for j in range(i + 1, n):
            factor = A[j][i] / A[i][i]
            if factor != 0.0:
                for k in range(i, n):
                    A[j][k] -= factor * A[i][k]

    return (sign, logabsdet)
