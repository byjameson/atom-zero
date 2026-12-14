def pack_bins(items, capacity):
    """Pack items into the first bin that still has room, keeping order."""
    bins = []
    remaining = []
    for item in items:
        if item > capacity:
            raise ValueError("item larger than capacity")
        placed = False
        for index in range(len(bins)):
            if remaining[index] >= item:
                bins[index].append(item)
                remaining[index] -= item
                placed = True
                break
        if not placed:
            bins.append([item])
            remaining.append(capacity - item)
    return bins
