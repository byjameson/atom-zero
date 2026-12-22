"""Self-contained hidden tests for chat_server.Handler.do_POST route dispatch."""
from __future__ import annotations

import io
import json

import pytest

from atomzero import chat_server


class _FakeDocs:
    def __init__(self, hits=None):
        self.hits = hits if hits is not None else {
            "alpha": [{"source": "note.md", "title": "Note", "section": "S1",
                       "page": 2, "chunk": "alpha fact"}],
            "beta": [{"source": "beta.md", "title": "Beta", "section": "S2",
                      "page": 3, "chunk": "beta fact"}],
        }
        self.calls = []

    def search(self, query, k=5, source="", source_prefix="", kind="",
               diverse=False):
        self.calls.append({
            "query": query, "k": k, "source": source,
            "source_prefix": source_prefix, "kind": kind, "diverse": diverse,
        })
        return list(self.hits.get(query, []))


class _FakeHandler:
    def __init__(self, path, body):
        self.path = path
        raw = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
        self.headers = {"Content-Length": str(len(raw))}
        self.rfile = io.BytesIO(raw)
        self.close_connection = False
        self.responses = []

    def _json(self, code, payload):
        self.responses.append((code, payload))


def _call(monkeypatch, path, body, docs_marker=False, api_key=""):
    docs = _FakeDocs() if docs_marker else None
    state = {"docs": docs}
    if api_key:
        state["api_key"] = api_key
    monkeypatch.setattr(chat_server, "_state", state)
    handler = _FakeHandler(path, body)
    chat_server.Handler.do_POST(handler)
    return handler.responses[-1], docs


@pytest.mark.parametrize("path", [
    "/v1/documents/search?trace=1",
    "/v1/documents/search?debug=1&x=2",
    "/v1/documents/search?",
])
def test_post_search_with_query_string_returns_search_hits(monkeypatch, path):
    status, payload = _call(
        monkeypatch, path, {"query": "alpha", "k": 2}, docs_marker=True)[0]
    assert status == 200
    assert payload == {"data": _FakeDocs().hits["alpha"]}


def test_post_search_with_query_string_preserves_filters_and_k(monkeypatch):
    (status, payload), docs = _call(
        monkeypatch,
        "/v1/documents/search?trace=abc&x=y",
        {"query": "beta", "k": 3, "source": "beta.md",
         "source_prefix": "beta", "kind": "document", "diverse": True},
        docs_marker=True,
    )
    assert status == 200
    assert payload == {"data": _FakeDocs().hits["beta"]}
    assert docs.calls[-1] == {
        "query": "beta", "k": 3, "source": "beta.md",
        "source_prefix": "beta", "kind": "document", "diverse": True,
    }


def test_post_search_with_query_string_returns_empty_data_not_generation(
        monkeypatch):
    (status, payload), docs = _call(
        monkeypatch, "/v1/documents/search?debug=1", {"query": "missing"},
        docs_marker=True,
    )
    assert status == 200
    assert payload == {"data": []}
    assert docs.calls[-1]["query"] == "missing"


def test_control_queryless_post_search_still_returns_hits(monkeypatch):
    (status, payload), docs = _call(
        monkeypatch, "/v1/documents/search", {"query": "alpha", "k": 2},
        docs_marker=True,
    )
    assert status == 200
    assert payload == {"data": _FakeDocs().hits["alpha"]}
    assert docs.calls[-1] == {
        "query": "alpha", "k": 2, "source": "",
        "source_prefix": "", "kind": "", "diverse": False,
    }


def test_control_unknown_post_route_with_query_is_404(monkeypatch):
    (status, payload), _docs = _call(
        monkeypatch, "/v1/not-a-route?x=1", {"query": "alpha"})
    assert status == 404
    assert payload == {"error": "not found"}


def test_control_invalid_json_is_still_400(monkeypatch):
    (status, payload), _docs = _call(
        monkeypatch, "/v1/documents/search", b"{not json")
    assert status == 400
    assert payload == {"error": "invalid JSON"}


def test_control_non_object_json_is_still_400(monkeypatch):
    (status, payload), _docs = _call(
        monkeypatch, "/v1/documents/search", b"[]")
    assert status == 400
    assert payload == {"error": "JSON object required"}


def test_control_no_docs_returns_empty_data(monkeypatch):
    (status, payload), _docs = _call(
        monkeypatch, "/v1/documents/search", {"query": "alpha"},
        docs_marker=False,
    )
    assert status == 200
    assert payload == {"data": []}


def test_control_api_key_auth_still_checked(monkeypatch):
    (status, payload), _docs = _call(
        monkeypatch, "/v1/documents/search?trace=1", {"query": "alpha"},
        docs_marker=True, api_key="secret",
    )
    assert status == 401
    assert payload == {"error": "unauthorized"}
