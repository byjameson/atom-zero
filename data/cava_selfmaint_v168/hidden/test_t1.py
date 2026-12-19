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
