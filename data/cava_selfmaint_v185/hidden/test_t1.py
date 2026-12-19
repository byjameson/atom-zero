from atomzero.doc_memory import DocMemory
from atomzero.relations import extract_relations


def test_relations_beyond_the_first_50_chunks_of_a_source_are_scanned(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    para = " ".join(
        f"Filler sentence number {i} about a local archive."
        for i in range(8))
    text = ("\n\n".join([para] * 150) +
            "\n\nAnkara is the capital of Turkey.")
    added = docs.add_text("long.txt", text, title="Long")
    assert added > 50
    result = extract_relations(docs, source="long.txt")
    docs.close()
    assert result["count"] == 1
    assert result["relations"][0]["relation"] == "capital_of"
    assert result["relations"][0]["subject"] == "Ankara"


def test_short_source_relation_is_still_found(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("short.txt", "Ankara is the capital of Turkey.",
                  title="Short")
    result = extract_relations(docs, source="short.txt")
    docs.close()
    assert result["count"] == 1
