import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

import urllib.request  # noqa: E402

from atomzero.teacher_provider import (  # noqa: E402
    TeacherProvider, TeacherProviderError)


class _Response:
    def __init__(self, payload):
        self.payload = payload

    def read(self, n=-1):
        return self.payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class _Opener:
    payload = b""

    def open(self, request, timeout=None):
        return _Response(self.payload)


def _provider(monkeypatch, payload):
    opener = _Opener()
    opener.payload = payload
    monkeypatch.setattr(urllib.request, "build_opener", lambda *a, **k: opener)
    return TeacherProvider("http://example.com/v1", "m")


def test_content_parts_are_joined(monkeypatch):
    provider = _provider(
        monkeypatch,
        b'{"choices": [{"message": {"content": '
        b'[{"type": "text", "text": "hi"}]}}]}')
    assert provider.ask("q") == "hi"


def test_non_text_content_is_rejected(monkeypatch):
    provider = _provider(
        monkeypatch, b'{"choices": [{"message": {"content": 123}}]}')
    with pytest.raises(TeacherProviderError):
        provider.ask("q")
