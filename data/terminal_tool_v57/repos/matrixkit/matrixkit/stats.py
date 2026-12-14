"""Small matrix statistics."""


def trace(matrix):
    """Return the sum of the main diagonal of a square matrix."""
    return sum(matrix[index][index] for index in range(len(matrix)))
