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
