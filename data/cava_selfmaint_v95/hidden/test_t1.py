import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.timeline import extract_timeline


class _Chunks:
    def __init__(self, rows):
        self.rows = rows

    def chunks(self, limit):
        return list(self.rows)


def _row(source, page, section, chunk, title="Report"):
    return {
        "source": source,
        "title": title,
        "page": page,
        "section": section,
        "chunk": chunk,
    }


def test_same_dated_sentence_keeps_distinct_page_and_section_provenance():
    sentence = "The launch was on 5 January 2020."
    docs = _Chunks([
        _row("report.txt", 1, "Intro", sentence),
        _row("report.txt", 3, "Appendix", sentence),
        _row("report.txt", 1, "Details", sentence),
    ])
    result = extract_timeline(docs)
    assert result["count"] == 3
    assert sorted((event["page"], event["section"])
                  for event in result["events"]) == [
        (1, "Details"), (1, "Intro"), (3, "Appendix")]
    assert {event["date"] for event in result["events"]} == {"2020-01-05"}


def test_same_page_exact_duplicate_still_collapses_and_sources_stay_distinct():
    sentence = "The launch was on 5 January 2020."
    docs = _Chunks([
        _row("report.txt", 2, "Findings", sentence),
        _row("report.txt", 2, "Findings", sentence),
        _row("memo.txt", 1, "Summary", sentence, title="Memo"),
    ])
    result = extract_timeline(docs)
    assert result["count"] == 2
    assert [(event["source"], event["page"], event["section"])
            for event in result["events"]] == [
        ("memo.txt", 1, "Summary"),
        ("report.txt", 2, "Findings"),
    ]
    filtered = extract_timeline(docs, source="report.txt")
    assert filtered["count"] == 1
