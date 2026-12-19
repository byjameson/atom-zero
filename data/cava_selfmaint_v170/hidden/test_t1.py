def _crowded_docs():
    class FakeDocs:
        def __init__(self, rows):
            self._rows = rows

        def chunks(self, limit=500):
            limit = max(1, min(int(limit), 5000))
            return self._rows[:limit]

    rows = []
    for index in range(2501):
        text = (f"NodeA{index} was born in PlaceA{index}. "
                f"NodeB{index} was born in PlaceB{index}.")
        if index == 0:
            text += " Zeta is the capital of Yotta."
        rows.append({
            "chunk": text, "source": "s", "title": "T", "page": 1,
            "section": "", "kind": "document", "verified": True,
        })
    return FakeDocs(rows)


def test_a_relation_type_survives_a_crowd_of_another_type():
    from atomzero.relations import relation_path

    result = relation_path(_crowded_docs(), "Zeta", "Yotta")
    assert result["found"] is True
    assert result["hops"] == 1
    assert [edge["relation"] for edge in result["edges"]] == ["capital_of"]
