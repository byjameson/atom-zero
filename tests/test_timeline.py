import json

from atomzero.doc_memory import DocMemory, main
from atomzero.timeline import extract_timeline


def _docs(tmp_path):
    docs = DocMemory(tmp_path / "docs.db")
    docs.add_text("history.txt",
                  "The launch was on 5 January 2020. "
                  "A follow-up happened in 2021.", title="History")
    docs.add_text("toplanti.txt",
                  "Toplantı 6 Ocak 2020 tarihinde yapıldı.",
                  title="Toplantı")
    docs.add_text("notes.txt", "Bananas are yellow.", title="Notes")
    return docs


def test_extract_timeline_sorts_dates_and_keeps_provenance(tmp_path):
    docs = _docs(tmp_path)
    result = extract_timeline(docs)
    assert result["count"] == 3
    assert [event["date"] for event in result["events"]] == [
        "2020-01-05", "2020-01-06", "2021"]
    assert result["events"][0]["source"] == "history.txt"
    assert result["events"][0]["title"] == "History"
    assert result["events"][0]["precision"] == "day"
    assert result["events"][2]["precision"] == "year"
    assert all(event["text"] for event in result["events"])
    assert not any(event["source"] == "notes.txt"
                   for event in result["events"])
    docs.close()


def test_timeline_filters_by_entity(tmp_path):
    docs = _docs(tmp_path)
    january = extract_timeline(docs, entity="January")
    assert january["count"] == 1
    assert january["entity"] == "January"
    assert january["events"][0]["date"] == "2020-01-05"
    missing = extract_timeline(docs, entity="Atlantis")
    assert missing["count"] == 0
    docs.close()


def test_timeline_filters_limits_and_cli(tmp_path, capsys):
    docs = _docs(tmp_path)
    filtered = extract_timeline(docs, source="toplanti.txt")
    assert filtered["count"] == 1
    assert filtered["events"][0]["date"] == "2020-01-06"
    limited = extract_timeline(docs, limit=1)
    assert len(limited["events"]) == 1
    docs.close()

    path = tmp_path / "cli.db"
    source = tmp_path / "event.txt"
    source.write_text("The event is on 5 January 2020.", encoding="utf-8")
    main(["add", str(source), "--db", str(path), "--title", "Event"])
    capsys.readouterr()
    main(["timeline", "--db", str(path)])
    output = json.loads(capsys.readouterr().out)
    assert output["events"][0]["date"] == "2020-01-05"
    assert output["events"][0]["title"] == "Event"


def test_abbreviated_month_date_keeps_day_precision():
    from atomzero.timeline import extract_timeline

    class Docs:
        def chunks(self, limit):
            return [{
                "source": "history.txt", "title": "History", "page": None,
                "section": "",
                "chunk": "The launch was on Jan. 5, 2020.",
            }]

    result = extract_timeline(Docs())
    assert [(event["date"], event["precision"])
            for event in result["events"]] == [("2020-01-05", "day")]


def test_abbreviated_month_split_keeps_the_following_sentence():
    from atomzero.timeline import _sentences

    parts = _sentences(
        "The launch was on Jan. 5, 2020. Next step was in 2021.")
    assert len(parts) == 2
    assert "Jan. 5, 2020" in parts[0]
    assert parts[1] == "Next step was in 2021."


def test_a_year_only_mention_next_to_a_full_date_is_kept():
    from atomzero.timeline import extract_timeline

    class Docs:
        def chunks(self, limit):
            return [{
                "source": "history.txt", "title": "History", "page": None,
                "section": "",
                "chunk": ("The launch was on 5 January 2020 and a "
                          "follow-up happened in 2021."),
            }]

    result = extract_timeline(Docs())
    assert [(event["date"], event["precision"])
            for event in result["events"]] == [
        ("2020-01-05", "day"), ("2021", "year")]


def test_the_year_inside_a_full_date_is_not_reported_twice():
    from atomzero.timeline import extract_timeline

    class Docs:
        def chunks(self, limit):
            return [{
                "source": "history.txt", "title": "History", "page": None,
                "section": "",
                "chunk": "The launch was on 5 January 2020.",
            }]

    result = extract_timeline(Docs())
    assert [(event["date"], event["precision"])
            for event in result["events"]] == [("2020-01-05", "day")]


import pytest

from atomzero.doc_memory import DocMemory, SourceNotFound
from atomzero.timeline import extract_timeline


def _crowded_docs() -> DocMemory:
    docs = DocMemory(":memory:")
    blocks = [{
        "text": "Filler sentence about a local archive.",
        "page": None,
        "section": "",
    }] * 5001
    assert docs.add_blocks("filler.txt", blocks, title="Filler") == 5001
    assert docs.add_text(
        "target.txt", "The launch happened on 5 January 2020.",
        title="Target") == 1
    return docs


def test_timeline_finds_a_source_after_the_generic_chunk_scan():
    docs = _crowded_docs()
    try:
        result = extract_timeline(docs, source="target.txt")
        assert result["count"] == 1
        event = result["events"][0]
        assert event["date"] == "2020-01-05"
        assert event["precision"] == "day"
        assert event["source"] == "target.txt"
        assert event["title"] == "Target"
    finally:
        docs.close()


def test_control_short_source_timeline_is_unchanged():
    docs = DocMemory(":memory:")
    try:
        docs.add_text("short.txt", "The launch happened on 5 January 2020.",
                      title="Short")
        result = extract_timeline(docs, source="short.txt")
        assert result["count"] == 1
        assert result["events"][0]["source"] == "short.txt"
    finally:
        docs.close()


def test_control_missing_source_still_raises_source_not_found():
    docs = _crowded_docs()
    try:
        with pytest.raises(SourceNotFound):
            extract_timeline(docs, source="missing.txt")
    finally:
        docs.close()


def test_control_unfiltered_timeline_still_returns_early_events():
    docs = DocMemory(":memory:")
    try:
        docs.add_text("short.txt", "The launch happened on 5 January 2020.",
                      title="Short")
        result = extract_timeline(docs)
        assert result["count"] == 1
        assert result["events"][0]["date"] == "2020-01-05"
    finally:
        docs.close()
