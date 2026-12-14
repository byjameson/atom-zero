"""Shape, transpose and multiplication helpers."""


def shape(matrix):
    """Return (rows, columns) for a rectangular matrix."""
    return len(matrix), len(matrix[0]) if matrix else 0


def transpose(matrix):
    """Return the transpose of a rectangular matrix."""
    if not matrix:
        return []
    return [[row[column] for row in matrix]
            for column in range(len(matrix[0]))]


def matmul(left, right):
    """Multiply two rectangular matrices."""
    rows = len(left)
    inner = len(right)
    cols = len(right[0])
    out = []
    for row in range(rows):
        line = []
        for col in range(cols):
            total = 0
            for k in range(inner):
                total += left[row][k] * right[k][col]
            line.append(total)
        out.append(line)
    return out
