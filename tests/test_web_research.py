import json
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from atomzero import web_research
from atomzero.doc_memory import DocMemory
from atomzero.web_research import html_to_text, index_url, wikipedia_research


class _Page(BaseHTTPRequestHandler):
    def do_GET(self):
        body = (b"<html><head><title>Demo page</title></head>"
                b"<body><h1>Blue Lantern</h1>"
                b"<p>The project codename is Blue Lantern.</p></body></html>")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        return


def test_html_to_text_extracts_title_and_body():
    title, text = html_to_text(
        "<html><title>T</title><body><p>Hello <b>world</b></p></body></html>")
    assert title == "T"
    assert "Hello" in text and "world" in text


def test_index_url_stores_source_and_search(tmp_path):
    try:
        docs = DocMemory(tmp_path / "docs.db")
    except Exception as exc:
        pytest.skip(f"sqlite fts5 unavailable: {exc}")
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Page)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}/"
    try:
        page = index_url(docs, url, allow_private=True)
        assert page["title"] == "Demo page"
        assert page["chunks"] >= 1
        hits = docs.search("Blue Lantern")
        assert hits and "Lantern" in hits[0]["chunk"]
        assert hits[0]["source"] == url
        with pytest.raises(ValueError):
            index_url(docs, url, allow_private=False)
    finally:
        httpd.shutdown()
        httpd.server_close()
        docs.close()


class _ApiResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def read(self):
        return self.payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_wikipedia_research_uses_intro_and_keeps_source(tmp_path, monkeypatch):
    try:
        docs = DocMemory(tmp_path / "docs.db")
    except Exception as exc:
        pytest.skip(f"sqlite fts5 unavailable: {exc}")
    calls = []

    def fake_urlopen(request, timeout=20):
        url = request.full_url if hasattr(request, "full_url") else str(request)
        calls.append(url)
        query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        if query.get("list") == ["search"]:
            return _ApiResponse({"query": {"search": [
                {"pageid": 123, "title": "Ankara"}]}})
        return _ApiResponse({"query": {"pages": {"123": {
            "extract": "Ankara is the capital of Turkey. It is in Anatolia."}}}})

    monkeypatch.setattr(web_research.urllib.request, "urlopen", fake_urlopen)
    pages = wikipedia_research(docs, "Ankara", limit=1)
    assert pages[0]["source"] == "https://en.wikipedia.org/?curid=123"
    assert pages[0]["title"] == "Ankara"
    extract_url = [url for url in calls if "prop=extracts" in url][0]
    assert urllib.parse.parse_qs(
        urllib.parse.urlparse(extract_url).query)["exintro"] == ["1"]
    hits = docs.search("capital Turkey")
    assert hits and hits[0]["source"] == pages[0]["source"]
    docs.close()


def test_wikipedia_research_prefers_exact_title(tmp_path, monkeypatch):
    try:
        docs = DocMemory(tmp_path / "docs.db")
    except Exception as exc:
        pytest.skip(f"sqlite fts5 unavailable: {exc}")
    calls = []

    def fake_urlopen(request, timeout=20):
        url = request.full_url if hasattr(request, "full_url") else str(request)
        query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        calls.append(query)
        if query.get("list") == ["search"]:
            return _ApiResponse({"query": {"search": [
                {"pageid": 2, "title": "New Ankara Stadium"},
                {"pageid": 1, "title": "Ankara"},
            ]}})
        pageid = query["pageids"][0]
        text = ("Ankara is the capital of Turkey. It is in Anatolia."
                if pageid == "1" else "A stadium in Ankara with a roof.")
        return _ApiResponse({"query": {"pages": {pageid: {"extract": text}}}})

    monkeypatch.setattr(web_research.urllib.request, "urlopen", fake_urlopen)
    pages = wikipedia_research(docs, "Ankara", limit=1)
    assert pages[0]["title"] == "Ankara"
    assert pages[0]["source"].endswith("curid=1")
    extract_calls = [call for call in calls if call.get("prop") == ["extracts"]]
    assert len(extract_calls) == 1
    assert extract_calls[0]["pageids"] == ["1"]
    docs.close()


"""Hidden tests for web_research.wikipedia_research non-positive limit."""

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
