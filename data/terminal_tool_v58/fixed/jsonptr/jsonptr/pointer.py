"""JSON Pointer token parsing."""

from jsonptr.errors import PointerError


def parse_pointer(pointer):
    """Split a JSON pointer into unescaped tokens."""
    if pointer == "":
        return []
    if not pointer.startswith("/"):
        raise PointerError("pointer must start with /")
    tokens = []
    for token in pointer.split("/")[1:]:
        tokens.append(token.replace("~1", "/").replace("~0", "~"))
    return tokens
