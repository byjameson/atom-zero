def gray_code(bits):
    """Return the reflected Gray code sequence for the given bit width."""
    if bits < 0:
        raise ValueError("negative width")
    if bits == 0:
        return [0]
    previous = gray_code(bits - 1)
    return previous + [value | (1 << (bits - 1))
                       for value in reversed(previous)]
