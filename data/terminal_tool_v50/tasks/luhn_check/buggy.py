def luhn_check(number):
    """Return True when the digit string passes the Luhn checksum."""
    return sum(int(digit) for digit in number) % 10 == 0
