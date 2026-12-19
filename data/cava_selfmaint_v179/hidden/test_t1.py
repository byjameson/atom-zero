from atomzero.contradictions import compare_sources
from atomzero.doc_memory import DocMemory


def test_compare_sources_all_sources_does_not_starve_late_candidates(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("a.txt", "The warranty period is 24 months.")
    for index in range(25):
        docs.add_text(f"m{index:02d}.txt", "Alpha beta gamma delta epsilon.")
    docs.add_text("z.txt", "The warranty period is 36 months.")
    result = compare_sources(docs, "a.txt", max_claims=20)
    docs.close()
    assert result["summary"]["numeric_mismatch"] >= 1
    assert any("numeric_mismatch" in conflict["reasons"]
               for conflict in result["conflicts"])


def test_compare_sources_all_sources_still_finds_small_conflict(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("a.txt", "The warranty period is 24 months.")
    docs.add_text("b.txt", "The warranty period is 36 months.")
    docs.add_text("c.txt", "Bananas are yellow.")
    result = compare_sources(docs, "a.txt")
    docs.close()
    assert result["summary"]["numeric_mismatch"] >= 1
    assert result["summary"]["sources_compared"] == 2
