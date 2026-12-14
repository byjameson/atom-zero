"""Priority label ranking."""

LEVELS = ("low", "normal", "high")


def rank(priority):
    """Return the numeric rank of a priority label (higher is more urgent)."""
    score = -1
    for label in LEVELS:
        if label == priority:
            return score
        score -= 1
    raise ValueError("unknown priority: " + str(priority))
