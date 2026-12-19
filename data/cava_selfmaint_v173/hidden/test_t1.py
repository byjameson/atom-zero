from atomzero.doc_memory import SourceNotFound


class _LateSourceDocs:
    def chunks(self, limit=500):
        return [{
            "chunk": "nothing here.", "source": "early.txt", "title": "T",
            "page": 1, "section": "", "kind": "document", "verified": True,
        } for _ in range(5)]

    def source_evidence(self, source, page=None, section="", limit=20):
        if source != "late.txt":
            raise SourceNotFound(f"no evidence for source: {source}")
        return {
            "source": "late.txt", "page": None, "section": "",
            "returned": 1,
            "data": [{
                "chunk": "Ankara is the capital of Turkey.",
                "source": "late.txt", "title": "Late", "page": 1,
                "section": "", "char_start": 0, "char_end": 34,
            }],
        }


def test_a_source_outside_the_scan_window_is_still_scanned():
    from atomzero.relations import extract_relations

    result = extract_relations(_LateSourceDocs(), source="late.txt")
    assert result["count"] == 1
    assert result["relations"][0]["subject"] == "Ankara"
    assert result["relations"][0]["relation"] == "capital_of"


def test_an_unknown_source_still_raises_not_found():
    from atomzero.relations import extract_relations

    try:
        extract_relations(_LateSourceDocs(), source="missing.txt")
    except SourceNotFound:
        pass
    else:
        raise AssertionError("expected SourceNotFound")
