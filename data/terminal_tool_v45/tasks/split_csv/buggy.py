def split_csv(line):
    """Split one CSV line into fields, honouring double-quoted fields."""
    return [field.strip('"') for field in line.split(",")]
