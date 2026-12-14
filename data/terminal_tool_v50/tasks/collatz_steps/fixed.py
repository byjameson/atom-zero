def collatz_steps(number):
    """Return how many Collatz steps are needed to reach 1."""
    if number < 1:
        raise ValueError("number must be positive")
    steps = 0
    while number != 1:
        if number % 2 == 0:
            number //= 2
        else:
            number = 3 * number + 1
        steps += 1
    return steps
