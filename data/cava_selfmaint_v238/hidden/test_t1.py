"""Hidden tests for quickstart.main --reset-demo ordering."""
from __future__ import annotations

import pytest

from atomzero import quickstart


def _seed_db(path):
    path.write_text("existing-demo-db", encoding="utf-8")
    return path


def _stub_startup(monkeypatch, calls):
    def fake_ensure(cache, download=True, **kwargs):
        calls["ensure"] = (str(cache), download)
        return {"chat_en_bpe8k.json": "tokenizer.json"}

    def fake_seed(path):
        calls["seed"] = str(path)
        return 0

    def fake_serve(*args, **kwargs):
        calls["serve"] = True
        return 0

    monkeypatch.setattr(quickstart, "ensure_assets", fake_ensure)
    monkeypatch.setattr(quickstart, "seed_demo", fake_seed)
    monkeypatch.setattr(quickstart, "serve", fake_serve)


def test_invalid_model_repo_keeps_reset_demo_db(tmp_path):
    db = _seed_db(tmp_path / "demo.db")
    with pytest.raises(SystemExit) as exc:
        quickstart.main([
            "--reset-demo", "--no-browser", "--model-repo", "bad",
            "--docs", str(db)])
    assert exc.value.code == 2
    assert db.exists()
    assert db.read_text(encoding="utf-8") == "existing-demo-db"


def test_missing_local_assets_keeps_reset_demo_db(tmp_path):
    db = _seed_db(tmp_path / "demo.db")
    empty_cache = tmp_path / "empty_cache"
    empty_cache.mkdir()
    with pytest.raises(FileNotFoundError):
        quickstart.main([
            "--reset-demo", "--no-browser", "--no-download",
            "--cache", str(empty_cache), "--docs", str(db)])
    assert db.exists()


def test_bad_local_hf_model_keeps_reset_demo_db(tmp_path):
    db = _seed_db(tmp_path / "demo.db")
    bad_hf = tmp_path / "bad_hf"
    bad_hf.mkdir()
    with pytest.raises(SystemExit) as exc:
        quickstart.main([
            "--reset-demo", "--no-browser", "--hf-model", str(bad_hf),
            "--docs", str(db)])
    assert exc.value.code == 2
    assert db.exists()


def test_remote_bridge_without_download_keeps_reset_demo_db(tmp_path):
    db = _seed_db(tmp_path / "demo.db")
    with pytest.raises(SystemExit) as exc:
        quickstart.main([
            "--reset-demo", "--no-browser", "--tier", "bridge",
            "--no-download", "--hf-repo", "nonexistent-owner-xyz/name",
            "--docs", str(db)])
    assert exc.value.code == 2
    assert db.exists()


def test_control_successful_reset_still_deletes_and_starts(tmp_path, monkeypatch):
    db = _seed_db(tmp_path / "demo.db")
    calls = {}
    _stub_startup(monkeypatch, calls)
    code = quickstart.main([
        "--reset-demo", "--no-browser", "--no-download",
        "--docs", str(db), "--cache", str(tmp_path / "cache")])
    assert code == 0
    assert not db.exists()
    assert calls["seed"] == str(db)
    assert calls["serve"] is True


def test_control_no_reset_keeps_existing_db(tmp_path, monkeypatch):
    db = _seed_db(tmp_path / "demo.db")
    calls = {}
    _stub_startup(monkeypatch, calls)
    code = quickstart.main([
        "--no-browser", "--no-download", "--docs", str(db),
        "--cache", str(tmp_path / "cache")])
    assert code == 0
    assert db.read_text(encoding="utf-8") == "existing-demo-db"
    assert calls["seed"] == str(db)
    assert calls["serve"] is True


def test_control_invalid_repo_without_reset_keeps_db(tmp_path):
    db = _seed_db(tmp_path / "demo.db")
    with pytest.raises(SystemExit) as exc:
        quickstart.main([
            "--no-browser", "--model-repo", "bad", "--docs", str(db)])
    assert exc.value.code == 2
    assert db.exists()


def test_control_direct_reset_demo_still_works(tmp_path):
    db = _seed_db(tmp_path / "demo.db")
    quickstart.reset_demo(db)
    assert not db.exists()
    quickstart.reset_demo(tmp_path / "missing.db")
    assert not (tmp_path / "missing.db").exists()
