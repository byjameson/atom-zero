import json

from atomzero.contradictions import compare_sources, extract_claims
from atomzero.doc_memory import DocMemory, main


def test_compare_sources_flags_numeric_negation_and_codes(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("policy_a.txt",
                  "The warranty period is 24 months. "
                  "The warranty covers water damage.", title="Policy A")
    docs.add_text("policy_b.txt",
                  "The warranty period is 36 months. "
                  "The warranty does not cover water damage.",
                  title="Policy B")
    docs.add_text("launch_a.txt", "The launch code is L-7781.",
                  title="Launch A")
    docs.add_text("launch_b.txt", "The launch code is W-7781.",
                  title="Launch B")
    docs.add_text("unrelated.txt", "Bananas are yellow.", title="Unrelated")

    claims = extract_claims(docs, "policy_a.txt")
    assert len(claims) == 2
    result = compare_sources(docs, "policy_a.txt", "policy_b.txt")
    reasons = {reason for conflict in result["conflicts"]
               for reason in conflict["reasons"]}
    assert "numeric_mismatch" in reasons
    assert "negation_mismatch" in reasons
    assert result["summary"]["conflict_count"] >= 2
    assert result["weights_changed"] is False

    code = compare_sources(docs, "launch_a.txt", "launch_b.txt")
    assert any("identifier_mismatch" in conflict["reasons"]
               for conflict in code["conflicts"])
    clean = compare_sources(docs, "unrelated.txt", "policy_a.txt")
    assert clean["conflicts"] == []
    docs.close()


def test_compare_sources_normalizes_formatted_numbers(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("price_a.txt", "The contract value is $1,500,000.",
                  title="Price A")
    docs.add_text("price_b.txt",
                  "The contract value is 1.5 million dollars.",
                  title="Price B")
    docs.add_text("price_c.txt", "The contract value is $1,300,000.",
                  title="Price C")
    docs.add_text("rate_a.txt", "The rate is 1,5 percent.", title="Rate A")
    docs.add_text("rate_b.txt", "The rate is 1.5 percent.", title="Rate B")

    equal = compare_sources(docs, "price_a.txt", "price_b.txt")
    assert equal["conflicts"] == []
    assert equal["summary"]["numeric_mismatch"] == 0

    conflict = compare_sources(docs, "price_a.txt", "price_c.txt")
    assert any("numeric_mismatch" in item["reasons"]
               for item in conflict["conflicts"])

    decimal = compare_sources(docs, "rate_a.txt", "rate_b.txt")
    assert decimal["conflicts"] == []
    docs.close()


def test_compare_sources_normalizes_dates(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("report_a.txt", "The launch is on 5 January 2020.",
                  title="Report A")
    docs.add_text("report_b.txt", "The launch is on January 5, 2020.",
                  title="Report B")
    docs.add_text("report_c.txt", "The launch is on 6 January 2020.",
                  title="Report C")
    docs.add_text("tr_a.txt", "Toplantı 5 Ocak 2020 tarihinde yapıldı.",
                  title="TR A")
    docs.add_text("tr_b.txt", "Toplantı Ocak 5, 2020 tarihinde yapıldı.",
                  title="TR B")
    docs.add_text("tr_c.txt", "Toplantı 6 Ocak 2020 tarihinde yapıldı.",
                  title="TR C")

    equal = compare_sources(docs, "report_a.txt", "report_b.txt")
    assert equal["conflicts"] == []
    assert equal["summary"]["date_mismatch"] == 0

    conflict = compare_sources(docs, "report_a.txt", "report_c.txt")
    assert any("date_mismatch" in item["reasons"]
               for item in conflict["conflicts"])
    assert conflict["summary"]["date_mismatch"] >= 1

    turkish_equal = compare_sources(docs, "tr_a.txt", "tr_b.txt")
    assert turkish_equal["conflicts"] == []
    turkish_conflict = compare_sources(docs, "tr_a.txt", "tr_c.txt")
    assert any("date_mismatch" in item["reasons"]
               for item in turkish_conflict["conflicts"])
    docs.close()


def test_compare_sources_normalizes_units(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("warranty_24.txt",
                  "The warranty period is 24 months.")
    docs.add_text("warranty_2y.txt", "The warranty period is 2 years.")
    docs.add_text("warranty_36.txt",
                  "The warranty period is 36 months.")
    docs.add_text("outage_days.txt", "The outage lasted 3 days.")
    docs.add_text("outage_hours.txt", "The outage lasted 72 hours.")
    docs.add_text("trail_km.txt",
                  "The hiking trail length is 5 km.")
    docs.add_text("trail_m.txt",
                  "The hiking trail length is 5000 meters.")
    docs.add_text("trail_6km.txt",
                  "The hiking trail length is 6 km.")

    equal = compare_sources(docs, "warranty_24.txt", "warranty_2y.txt")
    assert equal["conflicts"] == []
    conflict = compare_sources(docs, "warranty_24.txt",
                               "warranty_36.txt")
    assert any("numeric_mismatch" in item["reasons"]
               for item in conflict["conflicts"])

    outage = compare_sources(docs, "outage_days.txt", "outage_hours.txt")
    assert outage["conflicts"] == []
    trail = compare_sources(docs, "trail_km.txt", "trail_m.txt")
    assert trail["conflicts"] == []
    trail_conflict = compare_sources(docs, "trail_km.txt",
                                     "trail_6km.txt")
    assert any("numeric_mismatch" in item["reasons"]
               for item in trail_conflict["conflicts"])

    claims = extract_claims(docs, "warranty_24.txt")
    assert claims[0]["measures"] == ["months:24"]
    docs.close()


def test_compare_sources_aligns_topic_paraphrases(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("warranty_a.txt", "The warranty period is 24 months.",
                  title="Warranty A")
    docs.add_text("warranty_b.txt", "Coverage lasts for 3 years.",
                  title="Warranty B")
    docs.add_text("warranty_c.txt", "Coverage lasts for 2 years.",
                  title="Warranty C")
    docs.add_text("warranty_price.txt",
                  "The warranty price is 300 dollars.",
                  title="Warranty D")
    docs.add_text("shipping.txt", "Delivery takes 5 days.",
                  title="Shipping")
    docs.add_text("meeting_a.txt",
                  "The meeting is on 5 January 2020.", title="Meeting A")
    docs.add_text("meeting_b.txt",
                  "The gathering is on 6 January 2020.", title="Meeting B")

    paraphrase = compare_sources(docs, "warranty_a.txt",
                                 "warranty_b.txt")
    item = next(conflict for conflict in paraphrase["conflicts"]
                if "numeric_mismatch" in conflict["reasons"])
    assert item["alignment"] == "topic"
    assert "warranty" in item["topic_terms"]

    equal = compare_sources(docs, "warranty_a.txt", "warranty_c.txt")
    assert equal["conflicts"] == []
    cross = compare_sources(docs, "warranty_a.txt", "shipping.txt")
    assert cross["conflicts"] == []
    price = compare_sources(docs, "warranty_a.txt", "warranty_price.txt")
    assert price["conflicts"] == []

    dates = compare_sources(docs, "meeting_a.txt", "meeting_b.txt")
    assert any("date_mismatch" in conflict["reasons"]
               for conflict in dates["conflicts"])
    docs.close()


def test_compare_all_sources_and_cli(tmp_path, capsys):
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("policy_a.txt", "The warranty period is 24 months.")
    docs.add_text("policy_b.txt", "The warranty period is 36 months.")
    docs.add_text("other.txt", "Bananas are yellow.")
    all_sources = compare_sources(docs, "policy_a.txt")
    assert all_sources["summary"]["sources_compared"] == 2
    assert all_sources["conflicts"]
    docs.close()

    source_a = tmp_path / "policy_a.txt"
    source_b = tmp_path / "policy_b.txt"
    source_a.write_text("The warranty period is 24 months.", encoding="utf-8")
    source_b.write_text("The warranty period is 36 months.", encoding="utf-8")
    db = tmp_path / "cli.db"
    main(["add", str(source_a), "--db", str(db)])
    main(["add", str(source_b), "--db", str(db)])
    capsys.readouterr()
    main(["compare", str(source_a), "--against", str(source_b),
          "--db", str(db)])
    output = json.loads(capsys.readouterr().out)
    assert output["source"].endswith("policy_a.txt")
    assert output["conflicts"]


def _long_docs(pairs):
    import tempfile
    from pathlib import Path

    from atomzero.doc_memory import DocMemory

    docs = DocMemory(Path(tempfile.mkdtemp()) / "docs.db")
    for source, text in pairs:
        docs.add_text(source, text, title="Account")
    return docs


def test_a_long_number_conflict_does_not_crash():
    from atomzero.contradictions import compare_sources

    docs = _long_docs([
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
    docs = _long_docs([
        ("a.txt", "The account value is " + value + "."),
        ("b.txt", "The account value is " + value + "."),
    ])
    try:
        result = compare_sources(docs, "a.txt", "b.txt")
    finally:
        docs.close()
    assert result["summary"]["conflict_count"] == 0


def test_compare_sources_preserves_negative_percent_sign(tmp_path):
    from atomzero.contradictions import compare_sources, extract_claims
    from atomzero.doc_memory import DocMemory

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
    from atomzero.contradictions import compare_sources, extract_claims
    from atomzero.doc_memory import DocMemory

    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("a.txt", "The refund balance is -1,500 dollars.")
    docs.add_text("b.txt", "The refund balance is 1,500 dollars.")
    claims = extract_claims(docs, "a.txt")
    result = compare_sources(docs, "a.txt", "b.txt")
    docs.close()
    assert claims[0]["numbers"] == ["-1500"]
    assert result["summary"]["numeric_mismatch"] == 1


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


import pytest

from atomzero.contradictions import compare_sources, extract_claims
from atomzero.doc_memory import DocMemory


def _crowded_docs(target_title="Target"):
    docs = DocMemory(":memory:")
    blocks = [{
        "text": "Filler sentence about a local archive.",
        "page": None,
        "section": "",
    }] * 5001
    assert docs.add_blocks("filler.txt", blocks, title="Filler") == 5001
    assert docs.add_blocks(
        "target.txt",
        [{"text": "The warranty period is 24 months.",
          "page": 7, "section": "Warranty"}],
        title=target_title,
    ) == 1
    return docs


def test_extract_claims_finds_a_source_after_the_generic_chunk_scan():
    docs = _crowded_docs()
    try:
        claims = extract_claims(docs, "target.txt")
        assert len(claims) == 1
        claim = claims[0]
        assert claim["text"] == "The warranty period is 24 months."
        assert claim["source"] == "target.txt"
        assert claim["title"] == "Target"
        assert claim["page"] == 7
        assert claim["section"] == "Warranty"
        assert claim["measures"] == ["months:24"]
        assert claim["topic_terms"]
    finally:
        docs.close()


def test_compare_sources_with_an_explicit_late_source():
    docs = _crowded_docs()
    try:
        docs.add_text("early.txt", "The warranty period is 36 months.",
                      title="Early")
        result = compare_sources(docs, "early.txt", "target.txt")
        assert result["summary"]["conflict_count"] >= 1
        assert result["summary"]["numeric_mismatch"] >= 1
        assert any("numeric_mismatch" in conflict["reasons"]
                   for conflict in result["conflicts"])
    finally:
        docs.close()


def test_control_short_source_claims_are_unchanged():
    docs = DocMemory(":memory:")
    try:
        docs.add_text("short.txt", "The launch code is L-7781.",
                      title="Short")
        claims = extract_claims(docs, "short.txt")
        assert len(claims) == 1
        assert claims[0]["source"] == "short.txt"
        assert claims[0]["title"] == "Short"
        assert claims[0]["codes"] == ["l-7781"]
    finally:
        docs.close()


def test_control_missing_source_still_raises_and_empty_source_rejected():
    docs = _crowded_docs()
    try:
        with pytest.raises(ValueError, match="source not found: missing.txt"):
            extract_claims(docs, "missing.txt")
        with pytest.raises(ValueError, match="source is required"):
            extract_claims(docs, "   ")
    finally:
        docs.close()


class _FakeDocs:
    def __init__(self, rows):
        self.rows = rows

    def chunks(self, limit=5000):
        return list(self.rows[:limit])


def test_control_fake_docs_without_source_evidence_still_scan_chunks():
    fake = _FakeDocs([{
        "chunk": "The warranty period is 24 months.",
        "source": "fake.txt",
        "title": "Fake",
        "page": 2,
        "section": "Terms",
    }])
    claims = extract_claims(fake, "fake.txt")
    assert len(claims) == 1
    assert claims[0]["source"] == "fake.txt"
    assert claims[0]["page"] == 2
