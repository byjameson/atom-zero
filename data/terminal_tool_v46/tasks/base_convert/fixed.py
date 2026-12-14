def base_convert(number, base):
    """Render number in the given base (2-16), using uppercase digits."""
    if base < 2 or base > 16:
        raise ValueError("base out of range")
    digits = "0123456789ABCDEF"
    if number == 0:
        return "0"
    sign = "-" if number < 0 else ""
    value = abs(number)
    out = []
    while value:
        out.append(digits[value % base])
        value //= base
    return sign + "".join(reversed(out))
