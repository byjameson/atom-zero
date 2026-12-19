import json

from atomzero.doc_memory import DocMemory, main
from atomzero.relations import extract_relations, relation_path


def _docs(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("geo.txt",
                  "Ankara is the capital of Turkey. "
                  "Ankara is in Turkey.", title="Geography")
    docs.add_text("company.txt",
                  "Acme was founded by Jane Doe. "
                  "Jane Doe is the CEO of Acme.", title="Company")
    docs.add_text("life.txt", "Jane Doe was born in Istanbul.", title="Life")
    docs.add_text("tr.txt",
                  "Ankara, Türkiye'nin başkentidir. "
                  "Acme, Jane Doe tarafından kuruldu. "
                  "Jane Doe, Acme'nin CEO'su. "
                  "Jane Doe Ankara'da doğdu.", title="Türkçe")
    docs.add_text("control.txt",
                  "Ankara and Turkey are mentioned together.",
                  title="Control")
    return docs


def test_extract_relations_finds_typed_triples(tmp_path):
    docs = _docs(tmp_path)
    result = extract_relations(docs)
    names = {item["relation"] for item in result["relations"]}
    assert {"capital_of", "located_in", "founded_by", "ceo_of",
            "born_in"} <= names
    assert result["weights_changed"] is False
    for item in result["relations"]:
        assert item["subject"] != item["object"]
        assert item["source"]
        assert item["text"]
    filtered = extract_relations(docs, entity="Ankara")
    assert filtered["count"] >= 2
    for item in filtered["relations"]:
        text = (item["subject"] + " " + item["object"]).casefold()
        assert "ankara" in text
    capitals = extract_relations(docs, relation="capital_of")
    assert capitals["count"] >= 1
    assert all(item["relation"] == "capital_of"
               for item in capitals["relations"])
    docs.close()


def test_relation_path_multihop_and_limits(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("path.txt",
                  "Jane Doe founded Acme. Acme is in Boston.",
                  title="Path")
    docs.add_text("geo.txt", "Ankara is the capital of Turkey.",
                  title="Geography")
    direct = relation_path(docs, "Ankara", "Turkey", max_depth=1)
    assert direct["found"] is True
    assert direct["hops"] == 1
    assert direct["path"] == ["Ankara", "Turkey"]
    multihop = relation_path(docs, "Jane Doe", "Boston", max_depth=2)
    assert multihop["found"] is True
    assert multihop["hops"] == 2
    assert "Acme" in multihop["path"]
    assert multihop["edges"]
    assert multihop["sources"]
    shallow = relation_path(docs, "Jane Doe", "Boston", max_depth=1)
    assert shallow["found"] is False
    missing = relation_path(docs, "Atlantis", "Boston")
    assert missing["found"] is False
    assert "source entity not found" in missing["reason"]
    same = relation_path(docs, "Ankara", "Ankara")
    assert same["found"] is True and same["hops"] == 0
    docs.close()


def test_relations_cli(tmp_path, capsys):
    source = tmp_path / "geo.txt"
    source.write_text("Ankara is the capital of Turkey.", encoding="utf-8")
    db = tmp_path / "cli.db"
    main(["add", str(source), "--db", str(db), "--title", "Geography"])
    capsys.readouterr()
    main(["relations", "--db", str(db)])
    output = json.loads(capsys.readouterr().out)
    assert output["relations"][0]["relation"] == "capital_of"
    assert output["relations"][0]["subject"] == "Ankara"
    assert output["relations"][0]["object"] == "Turkey"


class _FoldDocs:
    def __init__(self, chunks):
        self._chunks = chunks

    def chunks(self, limit=500):
        return self._chunks[:limit]


def _row(text):
    return {"chunk": text, "source": "s", "title": "T", "page": 1,
            "section": "", "kind": "document", "verified": True}


def test_turkish_dotted_and_dotless_i_match():
    from atomzero.relations import extract_relations

    docs = _FoldDocs([_row("\u0130stanbul is in Turkey.")])
    assert extract_relations(docs, entity="Istanbul")["count"] == 1
    ascii_docs = _FoldDocs([_row("Istanbul is in Turkey.")])
    assert extract_relations(ascii_docs, entity="\u0130stanbul")["count"] == 1


def test_abbreviations_do_not_split_sentences():
    from atomzero.relations import extract_relations

    docs = _FoldDocs([_row("Acme Inc. was founded by Jane Doe. "
                           "U.S. Army is in France.")])
    relations = {(item["relation"], item["subject"], item["object"])
                 for item in extract_relations(docs)["relations"]}
    assert ("founded_by", "Acme Inc", "Jane Doe") in relations
    assert ("located_in", "U.S. Army", "France") in relations


def test_a_relation_type_survives_a_crowd_of_another_type():
    from atomzero.relations import relation_path

    rows = []
    for index in range(2501):
        text = (f"NodeA{index} was born in PlaceA{index}. "
                f"NodeB{index} was born in PlaceB{index}.")
        if index == 0:
            text += " Zeta is the capital of Yotta."
        rows.append(_row(text))
    result = relation_path(_FoldDocs(rows), "Zeta", "Yotta")
    assert result["found"] is True
    assert result["hops"] == 1
    assert [edge["relation"] for edge in result["edges"]] == ["capital_of"]


class _LateSourceDocs:
    def chunks(self, limit=500):
        return [_row("nothing here.") for _ in range(5)]

    def source_evidence(self, source, page=None, section="", limit=20):
        from atomzero.doc_memory import SourceNotFound

        if source != "late.txt":
            raise SourceNotFound(f"no evidence for source: {source}")
        return {"source": "late.txt", "page": None, "section": "",
                "returned": 1,
                "data": [{**_row("Ankara is the capital of Turkey."),
                          "source": "late.txt"}]}


def test_a_source_outside_the_scan_window_is_still_scanned():
    from atomzero.relations import extract_relations

    result = extract_relations(_LateSourceDocs(), source="late.txt")
    assert result["count"] == 1
    assert result["relations"][0]["subject"] == "Ankara"
    assert result["relations"][0]["relation"] == "capital_of"


def test_an_unknown_source_still_raises_not_found():
    import pytest

    from atomzero.doc_memory import SourceNotFound
    from atomzero.relations import extract_relations

    with pytest.raises(SourceNotFound):
        extract_relations(_LateSourceDocs(), source="missing.txt")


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
