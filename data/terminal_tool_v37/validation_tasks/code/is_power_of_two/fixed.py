def is_power_of_two(number):
    """Return True when number is a positive power of two."""
    if number <= 0:
        return False
    return number & (number - 1) == 0
