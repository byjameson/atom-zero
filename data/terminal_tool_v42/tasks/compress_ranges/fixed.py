def compress_ranges(numbers):
    """Compress sorted integers into inclusive ranges like "1-3"."""
    if not numbers:
        return []
    ranges = []
    start = previous = numbers[0]
    for number in numbers[1:]:
        if number == previous + 1:
            previous = number
            continue
        ranges.append(str(start) if start == previous
                      else f"{start}-{previous}")
        start = previous = number
    ranges.append(str(start) if start == previous
                  else f"{start}-{previous}")
    return ranges
