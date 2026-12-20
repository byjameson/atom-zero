"""Hidden tests for web_research.wikipedia_research non-positive limit."""
from __future__ import annotations

import json
import urllib.parse

import pytest

from atomzero import web_research


class _V232Response:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def read(self, *args):
        return self.payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class _V232Memory:
    def __init__(self):
        self.added = []

    def add_text(self, source, text, title=""):
        self.added.append((source, text, title))
        return 1


def _v232_install_api(monkeypatch, search_results):
    calls = []

    def fake_urlopen(request, timeout=20):
        url = request.full_url if hasattr(request, "full_url") else str(request)
        calls.append(url)
        query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        if query.get("list") == ["search"]:
            return _V232Response({"query": {"search": search_results}})
        pageid = query["pageids"][0]
        return _V232Response({"query": {"pages": {pageid: {
            "extract": f"Ankara page {pageid} is the capital of Turkey. "
                       "It is in Anatolia."}}}})

    monkeypatch.setattr(web_research.urllib.request, "urlopen", fake_urlopen)
    return calls


def _v232_results():
    return [
        {"pageid": 1, "title": "New Ankara Stadium"},
        {"pageid": 2, "title": "Ankara"},
        {"pageid": 3, "title": "Ankara Province"},
    ]


@pytest.mark.parametrize("limit", [0, -1, -5, -20, True, False])
def test_wikipedia_research_nonpositive_or_bool_limit_returns_empty(
        monkeypatch, limit):
    calls = _v232_install_api(monkeypatch, _v232_results())
    memory = _V232Memory()
    pages = web_research.wikipedia_research(memory, "Ankara", limit=limit)
    assert pages == []
    assert calls == []
    assert memory.added == []


def test_control_valid_limit_one_prefers_exact_title(monkeypatch):
    calls = _v232_install_api(monkeypatch, _v232_results())
    memory = _V232Memory()
    pages = web_research.wikipedia_research(memory, "Ankara", limit=1)
    assert len(pages) == 1
    assert pages[0]["title"] == "Ankara"
    assert pages[0]["source"].endswith("curid=2")
    assert len(calls) == 2


def test_control_valid_limit_two_and_cap_five(monkeypatch):
    results = [
        {"pageid": 10 + index, "title": f"Result {index}"}
        for index in range(8)
    ]
    _v232_install_api(monkeypatch, results)
    memory = _V232Memory()
    pages = web_research.wikipedia_research(memory, "query", limit=2)
    assert len(pages) == 2
    assert len(memory.added) == 2
    pages = web_research.wikipedia_research(memory, "query", limit=10)
    assert len(pages) == 5


def test_control_empty_search_results_unchanged(monkeypatch):
    calls = _v232_install_api(monkeypatch, [])
    pages = web_research.wikipedia_research(_V232Memory(), "missing",
                                           limit=2)
    assert pages == []
    assert len(calls) == 1
