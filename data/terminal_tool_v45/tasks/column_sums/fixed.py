def column_sums(rows):
    """Sum a ragged grid column by column, padding missing cells with zero."""
    width = max((len(row) for row in rows), default=0)
    totals = [0] * width
    for row in rows:
        for index, value in enumerate(row):
            totals[index] += value
    return totals
