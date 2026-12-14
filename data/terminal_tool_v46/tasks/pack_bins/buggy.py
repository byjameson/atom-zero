def pack_bins(items, capacity):
    """Pack items into bins of the given capacity, keeping input order."""
    return [items[index:index + capacity]
            for index in range(0, len(items), capacity)]
