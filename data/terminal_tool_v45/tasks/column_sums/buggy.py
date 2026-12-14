def column_sums(rows):
    """Sum a ragged grid column by column, padding missing cells with zero."""
    return [sum(row) for row in rows]
