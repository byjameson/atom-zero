def chunk_by_size(values, size):
    """Split values into consecutive chunks of at most size items."""
    chunks = []
    for start in range(0, len(values), size):
        chunks.append(values[start:start + size])
    return chunks
