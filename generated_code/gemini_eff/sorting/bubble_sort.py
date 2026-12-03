def bubble_sort(arr: list[int]) -> list[int]:
    """Return a new list with elements of `arr` sorted in ascending order.

    Uses boundary-shrinking and early-exit optimizations, with a direct
    fast path for trivial or already-sorted inputs to reduce bytecode
    overhead and CPU cycles under CPython.
    """
    n = len(arr)
    if n <= 1:
        return list(arr)

    data = list(arr)
    end = n

    while end > 1:
        last_swap = 0
        for i in range(1, end):
            left = data[i - 1]
            right = data[i]
            if left > right:
                data[i - 1] = right
                data[i] = left
                last_swap = i
        end = last_swap

    return data
