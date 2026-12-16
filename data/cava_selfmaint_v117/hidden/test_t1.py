import socket
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

import pytest

from atomzero import web_research


class _FakeResponse:
    def __init__(self, final, body=b"<html><title>Demo</title>"
                                 b"<body><p>Hello world</p></body></html>",
                 content_type="text/html; charset=utf-8"):
        self._final = final
        self._body = body
        self.headers = {"Content-Type": content_type}

    def read(self, limit=-1):
        return self._body

    def geturl(self):
        return self._final

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _install_fake_transport(monkeypatch, final):
    real_getaddrinfo = socket.getaddrinfo

    def fake_getaddrinfo(host, *args, **kwargs):
        if host == "public.example":
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "",
                     ("93.184.216.34", 0))]
        return real_getaddrinfo(host, *args, **kwargs)

    monkeypatch.setattr(web_research.socket, "getaddrinfo", fake_getaddrinfo)
    monkeypatch.setattr(
        web_research.urllib.request, "urlopen",
        lambda request, timeout=15: _FakeResponse(final))


def test_public_redirect_to_loopback_is_rejected(monkeypatch):
    _install_fake_transport(monkeypatch, "http://127.0.0.1/private")
    with pytest.raises(ValueError, match="private/loopback"):
        web_research.fetch_url("http://public.example/page")


def test_allow_private_still_permits_an_explicit_private_redirect(monkeypatch):
    _install_fake_transport(monkeypatch, "http://127.0.0.1/private")
    final, body, ctype = web_research.fetch_url(
        "http://public.example/page", allow_private=True)
    assert final == "http://127.0.0.1/private"
    assert "Hello world" in body
    assert ctype == "text/html; charset=utf-8"


def test_redirect_to_a_public_url_still_returns_the_page(monkeypatch):
    _install_fake_transport(monkeypatch, "https://public.example/final")
    final, body, ctype = web_research.fetch_url("http://public.example/page")
    assert final == "https://public.example/final"
    assert "Demo" in body
    assert ctype.startswith("text/html")
