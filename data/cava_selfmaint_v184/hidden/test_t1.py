from atomzero.contradictions import compare_sources
from atomzero.doc_memory import DocMemory


def test_compare_sources_keeps_measure_mismatch_with_date_conflict(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("a.txt", "On 2020-01-01 the warranty period is 24 months.")
    docs.add_text("b.txt", "On 2021-01-01 the warranty period is 36 months.")
    result = compare_sources(docs, "a.txt", "b.txt")
    docs.close()
    reasons = {reason for conflict in result["conflicts"]
               for reason in conflict["reasons"]}
    assert "date_mismatch" in reasons
    assert "numeric_mismatch" in reasons
    assert result["summary"]["numeric_mismatch"] >= 1


def test_compare_sources_keeps_hyphenated_quantity_with_identifier_conflict(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("a.txt", "The W-7781 plan has a 24-month warranty.")
    docs.add_text("b.txt", "The W-9900 plan has a 36-month warranty.")
    result = compare_sources(docs, "a.txt", "b.txt")
    docs.close()
    reasons = {reason for conflict in result["conflicts"]
               for reason in conflict["reasons"]}
    assert "numeric_mismatch" in reasons
    assert result["summary"]["numeric_mismatch"] >= 1


def test_equivalent_measures_with_identifier_conflict_stay_identifier_only(
        tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("a.txt", "The W-7781 plan has a 24 months warranty.")
    docs.add_text("b.txt", "The W-9900 plan has a 2 years warranty.")
    result = compare_sources(docs, "a.txt", "b.txt")
    docs.close()
    reasons = {reason for conflict in result["conflicts"]
               for reason in conflict["reasons"]}
    assert "identifier_mismatch" in reasons
    assert "numeric_mismatch" not in reasons
