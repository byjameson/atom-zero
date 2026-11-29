import sys

import pytest

from atomzero import __version__
from atomzero import chat_server
from atomzero.chat_server import PAGE, chat_prompt, main


def test_chat_prompt_uses_training_format():
    prompt = chat_prompt([{"role": "user", "content": "hello"}])
    assert prompt == "<|user|> hello <|assistant|>"


def test_chat_prompt_includes_the_last_turns():
    prompt = chat_prompt([
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": "Hello!"},
        {"role": "user", "content": "how are you?"},
    ])
    assert "<|user|> hi" in prompt
    assert "<|assistant|> Hello!" in prompt
    assert prompt.endswith("<|assistant|>")


def test_version_exits_zero(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["atomzero", "--version"])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_demo_rag_chips_are_present():
    assert 'data-q="what is the launch code?"' in PAGE
    assert 'data-q="how long do I have to submit a warranty claim?"' in PAGE
    assert "no-source demo" in PAGE


def test_serve_hf_only_skips_custom_checkpoint(monkeypatch, tmp_path):
    model = tmp_path / "qwen"
    model.mkdir()
    (model / "config.json").write_text("{}", encoding="utf-8")

    class FakeServer:
        def __init__(self, address, handler):
            self.address = address

        def serve_forever(self):
            raise KeyboardInterrupt

        def server_close(self):
            pass

    monkeypatch.setattr(chat_server, "ThreadingHTTPServer", FakeServer)
    code = chat_server.serve(
        "", "", host="127.0.0.1", port=0, docs_path="",
        queue_path="", research_queue_path="", feedback_path="",
        feedback_export_path="", gap_store_path="", hungry_ledger_path="",
        active_adapter_file=str(tmp_path / "adapter.json"),
        skills_dir=str(tmp_path / "skills"),
        weekly_reports_path=str(tmp_path / "reports.json"),
        hf_model=str(model))
    assert code == 0
    assert chat_server._state["model"] is None
    assert chat_server._state["hf_model"] == str(model)
    assert chat_server._state["name"] == "qwen"
