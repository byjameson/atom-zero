from jsonptr.document import Document


def test_resolve_nested_object_path():
    document = Document({"a": {"b": 5}})
    assert document.resolve("/a/b") == 5


def test_resolve_array_index():
    document = Document({"items": [{"id": 1}]})
    assert document.resolve("/items/0/id") == 1


def test_resolve_reads_escaped_slash_key():
    document = Document({"a/b": {"x": 7}})
    assert document.resolve("/a~1b/x") == 7


def test_resolve_reads_escaped_tilde_key():
    document = Document({"m~n": {"flag": True}})
    assert document.resolve("/m~0n/flag") is True


def test_resolve_empty_pointer_returns_document():
    value = {"a": 1}
    document = Document(value)
    assert document.resolve("") is value
