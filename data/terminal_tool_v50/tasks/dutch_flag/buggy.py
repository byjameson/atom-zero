def dutch_flag(values, pivot):
    """Partition values in place into < pivot, == pivot, > pivot."""
    left = 0
    for index in range(len(values)):
        if values[index] < pivot:
            values[left], values[index] = values[index], values[left]
            left += 1
    return left, len(values) - left
