import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.sandbox import cleaned_env


def test_cache_keys_removed_path_kept():
    base = {"PATH": "/usr/bin", "KEEP_ME": "yes",
            "HF_HOME": "/hf", "TRANSFORMERS_CACHE": "/tc",
            "TORCH_HOME": "/th", "XDG_CACHE_HOME": "/xdg"}
    cleaned = cleaned_env(base)
    assert cleaned == {"PATH": "/usr/bin", "KEEP_ME": "yes"}
    assert base["HF_HOME"] == "/hf"


def test_tokens_and_proxy_still_removed():
    base = {"PATH": "/usr/bin", "UNRELATED": "keep",
            "OPENAI_API_KEY": "sk-x", "MY_SECRET": "s",
            "HF_TOKEN": "hf_x", "HTTP_PROXY": "http://proxy",
            "HTTPS_PROXY": "http://proxy", "ALL_PROXY": "http://proxy"}
    assert cleaned_env(base) == {"PATH": "/usr/bin", "UNRELATED": "keep"}
