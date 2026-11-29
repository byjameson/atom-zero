import pytest

from atomzero import __version__
from atomzero import quickstart
from atomzero.quickstart import main as quickstart_main
from atomzero.quickstart import reset_demo


def test_reset_demo_removes_db(tmp_path):
    db = tmp_path / "demo.db"
    db.write_text("old", encoding="utf-8")
    reset_demo(db)
    assert not db.exists()
    reset_demo(db)  # missing is fine


def test_reset_demo_missing_is_noop(tmp_path):
    reset_demo(tmp_path / "missing.db")
    assert not (tmp_path / "missing.db").exists()


def test_version_exits_zero(capsys):
    with pytest.raises(SystemExit) as exc:
        quickstart_main(["--version"])
    assert exc.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_quickstart_passes_teacher_flags(monkeypatch, tmp_path):
    monkeypatch.setattr(
        quickstart, "ensure_assets",
        lambda cache, download=True, **kwargs: {
            "chat_en_bpe8k.json": str(tmp_path / "tokenizer.json")})
    monkeypatch.setattr(quickstart, "seed_demo", lambda path: 0)
    captured = {}

    def fake_serve(*args, **kwargs):
        captured["args"] = args
        captured["kwargs"] = kwargs
        return 0

    monkeypatch.setattr(quickstart, "serve", fake_serve)
    code = quickstart_main([
        "--no-download", "--no-browser", "--teacher",
        "--docs", str(tmp_path / "docs.db"),
        "--cache", str(tmp_path / "cache"),
        "--reports-index", str(tmp_path / "reports.json"),
        "--teacher-url", "http://127.0.0.1:9999/v1",
        "--teacher-model", "fake"])
    assert code == 0
    assert captured["kwargs"]["teacher_url"] == "http://127.0.0.1:9999/v1"
    assert captured["kwargs"]["teacher_model"] == "fake"
    assert captured["kwargs"]["teacher_label"] == "ollama"
    assert captured["kwargs"]["weekly_reports_path"] == str(
        tmp_path / "reports.json")

def test_model_dir_uses_existing_checkpoint(monkeypatch, tmp_path):
    captured = {}

    def fake_ensure(cache, download=True, **kwargs):
        captured["cache"] = str(cache)
        captured["download"] = download
        return {"chat_en_bpe8k.json": str(tmp_path / "tokenizer.json")}

    monkeypatch.setattr(quickstart, "ensure_assets", fake_ensure)
    monkeypatch.setattr(quickstart, "seed_demo", lambda path: 0)
    monkeypatch.setattr(quickstart, "serve", lambda *a, **k: 0)
    code = quickstart_main([
        "--no-browser", "--model-dir", str(tmp_path / "candidate"),
        "--docs", str(tmp_path / "docs.db")])
    assert code == 0
    assert captured["cache"] == str(tmp_path / "candidate")
    assert captured["download"] is False


def test_model_repo_builds_download_base(monkeypatch, tmp_path):
    captured = {}

    def fake_ensure(cache, download=True, **kwargs):
        captured["hf_base"] = kwargs.get("hf_base")
        captured["download"] = download
        return {"chat_en_bpe8k.json": str(tmp_path / "tokenizer.json")}

    monkeypatch.setattr(quickstart, "ensure_assets", fake_ensure)
    monkeypatch.setattr(quickstart, "seed_demo", lambda path: 0)
    monkeypatch.setattr(quickstart, "serve", lambda *a, **k: 0)
    code = quickstart_main([
        "--no-browser", "--cache", str(tmp_path / "cache"),
        "--model-repo", "byjameson/atom-zero-63m-mixed",
        "--docs", str(tmp_path / "docs.db")])
    assert code == 0
    assert captured["hf_base"] == (
        "https://huggingface.co/byjameson/atom-zero-63m-mixed/resolve/main")
    assert captured["download"] is True


def test_model_repo_rejects_bad_name(monkeypatch, tmp_path):
    monkeypatch.setattr(quickstart, "seed_demo", lambda path: 0)
    with pytest.raises(SystemExit):
        quickstart_main([
            "--no-browser", "--model-repo", "not-a-repo",
            "--docs", str(tmp_path / "docs.db")])


def test_ensure_hf_model_accepts_local_dir(tmp_path):
    model = tmp_path / "qwen"
    model.mkdir()
    (model / "config.json").write_text("{}", encoding="utf-8")
    assert quickstart.ensure_hf_model(str(model)) == model


def test_ensure_hf_model_rejects_non_hf_dir(tmp_path):
    model = tmp_path / "empty"
    model.mkdir()
    with pytest.raises(ValueError, match="config.json"):
        quickstart.ensure_hf_model(str(model))


def test_ensure_hf_model_remote_needs_download(tmp_path):
    with pytest.raises(FileNotFoundError):
        quickstart.ensure_hf_model("owner/name", download=False)


def test_hf_model_skips_small_checkpoint(monkeypatch, tmp_path):
    model = tmp_path / "qwen"
    model.mkdir()
    (model / "config.json").write_text("{}", encoding="utf-8")
    captured = {}

    def fail_ensure(*args, **kwargs):
        raise AssertionError("ensure_assets must not run for --hf-model")

    monkeypatch.setattr(quickstart, "ensure_assets", fail_ensure)
    monkeypatch.setattr(quickstart, "seed_demo", lambda path: 0)
    monkeypatch.setattr(quickstart, "serve", lambda *a, **k: 0)
    code = quickstart_main([
        "--no-browser", "--no-download", "--hf-model", str(model),
        "--docs", str(tmp_path / "docs.db")])
    assert code == 0


def test_bridge_tier_uses_default_hf_repo(monkeypatch, tmp_path):
    captured = {}

    def fake_hf(spec, download=True):
        captured["spec"] = spec
        captured["download"] = download
        model = tmp_path / "hf"
        model.mkdir(exist_ok=True)
        (model / "config.json").write_text("{}", encoding="utf-8")
        return model

    def fake_serve(*args, **kwargs):
        captured.update(kwargs)
        return 0

    monkeypatch.setattr(quickstart, "ensure_hf_model", fake_hf)
    monkeypatch.setattr(quickstart, "seed_demo", lambda path: 0)
    monkeypatch.setattr(quickstart, "serve", fake_serve)
    code = quickstart_main([
        "--no-browser", "--tier", "bridge",
        "--docs", str(tmp_path / "docs.db")])
    assert code == 0
    assert captured["spec"] == "byjameson/atom-zero-1.5b"
    assert captured["hf_model"].endswith("hf")
    assert captured["hf_name"] == "byjameson/atom-zero-1.5b"
    assert captured["allow_general_chat"] is True
