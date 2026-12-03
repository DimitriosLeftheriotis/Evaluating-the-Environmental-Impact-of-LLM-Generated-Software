def strassen_algorithm(A, B):
    """
    Multiply two square matrices using Strassen's algorithm.

    A, B: square 2D lists of size n x n, where n is a power of 2.
    Returns: A new n x n matrix containing A @ B.
    """

    n = len(A)

    # Classical multiplication is faster for small matrices in CPython.
    CUTOFF = 32

    def classical(a, b, size):
        c = [[0] * size for _ in range(size)]

        for i in range(size):
            ci = c[i]
            ai = a[i]

            for k in range(size):
                aik = ai[k]
                bk = b[k]

                for j in range(size):
                    ci[j] += aik * bk[j]

        return c

    def strassen(a, b, size):
        if size <= CUTOFF:
            return classical(a, b, size)

        half = size // 2

        # Allocate the four quadrants of each matrix.
        a11 = [row[:half] for row in a[:half]]
        a12 = [row[half:] for row in a[:half]]
        a21 = [row[:half] for row in a[half:]]
        a22 = [row[half:] for row in a[half:]]

        b11 = [row[:half] for row in b[:half]]
        b12 = [row[half:] for row in b[:half]]
        b21 = [row[:half] for row in b[half:]]
        b22 = [row[half:] for row in b[half:]]

        # Matrix addition and subtraction.
        def add(x, y):
            return [
                [u + v for u, v in zip(rx, ry)]
                for rx, ry in zip(x, y)
            ]

        def sub(x, y):
            return [
                [u - v for u, v in zip(rx, ry)]
                for rx, ry in zip(x, y)
            ]

        # Strassen's seven multiplications.
        m1 = strassen(
            add(a11, a22),
            add(b11, b22),
            half
        )

        m2 = strassen(
            add(a21, a22),
            b11,
            half
        )

        m3 = strassen(
            a11,
            sub(b12, b22),
            half
        )

        m4 = strassen(
            a22,
            sub(b21, b11),
            half
        )

        m5 = strassen(
            add(a11, a12),
            b22,
            half
        )

        m6 = strassen(
            sub(a21, a11),
            add(b11, b12),
            half
        )

        m7 = strassen(
            sub(a12, a22),
            add(b21, b22),
            half
        )

        # Reconstruct the resulting quadrants.
        c11 = add(sub(add(m1, m4), m5), m7)
        c12 = add(m3, m5)
        c21 = add(m2, m4)
        c22 = add(add(sub(m1, m2), m3), m6)

        # Combine quadrants into the final matrix.
        result = [[0] * size for _ in range(size)]

        for i in range(half):
            top = result[i]
            bottom = result[i + half]

            top[:half] = c11[i]
            top[half:] = c12[i]

            bottom[:half] = c21[i]
            bottom[half:] = c22[i]

        return result

    return strassen(A, B, n)
