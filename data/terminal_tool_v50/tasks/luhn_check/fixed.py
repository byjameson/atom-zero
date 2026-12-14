def luhn_check(number):
    """Return True when the digit string passes the Luhn checksum."""
    if not number or not number.isdigit():
        return False
    total = 0
    double = False
    for char in reversed(number):
        digit = int(char)
        if double:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
        double = not double
    return total % 10 == 0
