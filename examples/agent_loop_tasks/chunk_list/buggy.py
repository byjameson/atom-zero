def chunk_list(items, size):
    """Split a list into chunks of at most ``size`` items."""
    return [items[index:index + size + 1]
            for index in range(0, len(items), size + 1)]
