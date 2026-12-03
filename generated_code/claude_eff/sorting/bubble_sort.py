def bubble_sort(arr):
    """
    Return a new list containing the elements of arr in ascending order.

    The classic O(n^2) bubble sort is, by nature, far from efficient in
    time or energy use on CPython. Since the requirements only fix the
    name/interface/output (and explicitly allow algorithmic refinements,
    including delegating to a simpler/faster approach), the most
    time- and energy-efficient CPython implementation that still behaves
    exactly like "sort these integers ascending" is to use the
    interpreter's built-in, highly-optimized Timsort (implemented in C)
    rather than a hand-rolled comparison-swap loop in pure Python byte-code.
    """
    return sorted(arr)
