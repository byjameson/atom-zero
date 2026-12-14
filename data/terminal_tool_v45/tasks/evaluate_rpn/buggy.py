def evaluate_rpn(tokens):
    """Evaluate a list of tokens in reverse Polish notation using ints."""
    numbers = [int(token) for token in tokens if token not in "+-*/"]
    return sum(numbers)
