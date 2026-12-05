def bubble_sort(arr: list[int]) -> list[int]:
    result = arr.copy()
    n = len(result)

    while n > 1:
        last_swap = 0

        for i in range(1, n):
            if result[i - 1] > result[i]:
                result[i - 1], result[i] = result[i], result[i - 1]
                last_swap = i

        if last_swap == 0:
            break

        n = last_swap

    return result
