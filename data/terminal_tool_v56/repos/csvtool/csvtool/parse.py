"""Row and amount parsing for simple CSV files."""


def parse_row(line):
    """Split a simple CSV line into stripped fields."""
    return [field.strip() for field in line.split(",")]


def parse_amount(text):
    """Parse a money field like "$1,250" or "(300)" into whole units."""
    cleaned = text.strip()
    if cleaned.startswith("("):
        cleaned = cleaned[1:]
    if cleaned.endswith(")"):
        cleaned = cleaned[:-1]
    cleaned = cleaned.replace("$", "").replace(",", "")
    return int(cleaned)
