def pascal_row(row):
    """Return row number row of Pascal's triangle, counting from 0."""
    if row < 0:
        raise ValueError("negative row")
    values = [1]
    for _ in range(row):
        next_row = [1]
        for index in range(len(values) - 1):
            next_row.append(values[index] + values[index + 1])
        next_row.append(1)
        values = next_row
    return values
