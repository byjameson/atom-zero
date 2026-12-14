"""Document wrapper for JSON Pointer resolution."""

from jsonptr.pointer import parse_pointer
from jsonptr.walk import walk


class Document:
    """A nested value that can be queried with JSON Pointers."""

    def __init__(self, value):
        self.value = value

    def resolve(self, pointer):
        """Resolve a JSON pointer against the document."""
        return walk(self.value, parse_pointer(pointer))
