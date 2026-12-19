import tempfile
from pathlib import Path


def _docs(pairs):
    from atomzero.doc_memory import DocMemory

    docs = DocMemory(Path(tempfile.mkdtemp()) / "docs.db")
    for source, text in pairs:
        docs.add_text(source, text, title="Account")
    return docs


def test_a_long_number_conflict_does_not_crash():
    from atomzero.contradictions import compare_sources

    docs = _docs([
        ("a.txt", "The account value is " + "9" * 30 + "."),
        ("b.txt", "The account value is 12345."),
    ])
    try:
        result = compare_sources(docs, "a.txt", "b.txt")
    finally:
        docs.close()
    assert result["summary"]["conflict_count"] == 1
    assert result["summary"]["numeric_mismatch"] == 1


def test_equal_long_numbers_do_not_crash_or_conflict():
    from atomzero.contradictions import compare_sources

    value = "9" * 29
    docs = _docs([
        ("a.txt", "The account value is " + value + "."),
        ("b.txt", "The account value is " + value + "."),
    ])
    try:
        result = compare_sources(docs, "a.txt", "b.txt")
    finally:
        docs.close()
    assert result["summary"]["conflict_count"] == 0
