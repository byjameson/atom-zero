from atomzero.contradictions import compare_sources, extract_claims
from atomzero.doc_memory import DocMemory


def test_compare_sources_preserves_negative_percent_sign(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("a.txt", "The interest rate is -5%.")
    docs.add_text("b.txt", "The interest rate is 5%.")
    claims = extract_claims(docs, "a.txt")
    result = compare_sources(docs, "a.txt", "b.txt")
    docs.close()
    assert claims[0]["measures"] == ["percent:-5"]
    assert result["summary"]["numeric_mismatch"] == 1
    assert any("numeric_mismatch" in conflict["reasons"]
               for conflict in result["conflicts"])


def test_compare_sources_preserves_negative_amount(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("a.txt", "The refund balance is -1,500 dollars.")
    docs.add_text("b.txt", "The refund balance is 1,500 dollars.")
    claims = extract_claims(docs, "a.txt")
    result = compare_sources(docs, "a.txt", "b.txt")
    docs.close()
    assert claims[0]["numbers"] == ["-1500"]
    assert result["summary"]["numeric_mismatch"] == 1
