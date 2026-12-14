"""Column aggregation over simple CSV lines."""

from csvtool.parse import parse_amount, parse_row


def sum_column(lines, column):
    """Sum a named amount column, using the first line as the header."""
    if not lines:
        return 0
    header = parse_row(lines[0])
    if column not in header:
        raise KeyError(column)
    index = header.index(column)
    total = 0
    for line in lines[1:]:
        fields = parse_row(line)
        total += parse_amount(fields[index])
    return total
