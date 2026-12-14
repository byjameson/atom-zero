def dutch_flag(values, pivot):
    """Partition values in place into < pivot, == pivot, > pivot."""
    low = 0
    index = 0
    high = len(values) - 1
    while index <= high:
        value = values[index]
        if value < pivot:
            values[low], values[index] = values[index], values[low]
            low += 1
            index += 1
        elif value > pivot:
            values[index], values[high] = values[high], values[index]
            high -= 1
        else:
            index += 1
    return low, index - low
