def bubble_sort(arr):
    """
    Bubble sort: repeated passes over the list, swapping adjacent
    out-of-order elements, until no swaps are needed.

    Efficiency refinements (all preserving the algorithm's identity
    as bubble sort, just cutting wasted work):
      - Operates on a local copy `a` (so the input isn't mutated,
        matching "a new list" in the output spec) using a plain
        Python list and index-based access, which is the fastest
        general way to do in-place adjacent swaps in CPython.
      - Early exit: if a full pass performs no swaps, the list is
        already sorted, so we stop immediately instead of running
        all n passes.
      - Shrinking boundary: each pass bubbles the current largest
        unsorted element to its final position at the end of the
        unsorted region, so the next pass's inner loop doesn't
        rescan that already-sorted tail.
      - Track the last index where a swap occurred during a pass;
        everything after it is already sorted (not just the single
        last element), so the next pass's boundary can shrink by
        more than one when the tail happens to already be in order.
        This is a classic bubble-sort optimization that reduces the
        number of comparisons without changing the algorithm.
      - Local variable binding (`a = arr[:]`, caching `len`) avoids
        repeated attribute/global lookups in the hot loop, which
        matters for CPython bytecode execution speed.
    """
    a = arr[:]
    n = len(a)

    # `end` marks the boundary up to which elements may still be unsorted.
    end = n - 1
    while end > 0:
        last_swap = 0  # if no swap happens, loop ends after this pass
        for j in range(end):
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
                last_swap = j
        end = last_swap  # everything past last_swap is already sorted

    return a
