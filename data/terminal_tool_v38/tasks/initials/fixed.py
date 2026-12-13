def initials(name):
    """Return uppercase dot-separated initials with a trailing dot."""
    return "".join(word[0].upper() + "." for word in name.split())
