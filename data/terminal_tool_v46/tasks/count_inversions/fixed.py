def count_inversions(values):
    """Count pairs where an earlier value is greater than a later value."""
    def merge_sort(items):
        if len(items) < 2:
            return items, 0
        middle = len(items) // 2
        left, left_count = merge_sort(items[:middle])
        right, right_count = merge_sort(items[middle:])
        merged = []
        total = left_count + right_count
        i = 0
        j = 0
        while i < len(left) and j < len(right):
            if left[i] <= right[j]:
                merged.append(left[i])
                i += 1
            else:
                merged.append(right[j])
                total += len(left) - i
                j += 1
        merged.extend(left[i:])
        merged.extend(right[j:])
        return merged, total

    return merge_sort(list(values))[1]
