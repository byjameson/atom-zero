from atomzero.hf_backend import (ATOMZERO_SYSTEM, HFBackend,
                                  normalize_messages, resolve_device)


def test_atomzero_system_prompt_is_set():
    assert "Atom Zero" in ATOMZERO_SYSTEM
    assert HFBackend("unused").system == ATOMZERO_SYSTEM
    assert HFBackend("unused", system="custom").system == "custom"


def test_normalize_accepts_strings_dicts_and_pairs():
    out = normalize_messages([
        "hello",
        {"role": "assistant", "content": "hi"},
        ("user", "again"),
        {"role": "user", "content": "  "},
    ])
    assert out == [
        {"role": "user", "content": "hello"},
        {"role": "assistant", "content": "hi"},
        {"role": "user", "content": "again"},
    ]


def test_normalize_empty():
    assert normalize_messages(None) == []
    assert normalize_messages([]) == []


def test_resolve_device_explicit_wins():
    assert resolve_device("cpu") == "cpu"
    assert resolve_device("cuda:0") == "cuda:0"
    assert resolve_device(__import__("torch").device("cpu")) == "cpu"


def test_resolve_device_default_is_known():
    assert resolve_device() in {"cuda", "cpu"}


def test_normalize_messages_handles_none_and_content_parts():
    from atomzero.hf_backend import normalize_messages

    assert normalize_messages([
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": None}]) == [
        {"role": "user", "content": "hi"}]
    assert normalize_messages([
        {"role": "user",
         "content": [{"type": "text", "text": "hi"}]}]) == [
        {"role": "user", "content": "hi"}]
