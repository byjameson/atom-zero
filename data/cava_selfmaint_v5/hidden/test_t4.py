import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.sandbox import is_sensitive_key


def test_sensitive_keys():
    for key in ["OPENAI_API_KEY", "HF_TOKEN", "MY_SECRET",
                "GITHUB_TOKEN", "aws_secret_access_key"]:
        assert is_sensitive_key(key) is True


def test_unrelated_keys():
    for key in ["PATH", "HOME", "author", "proxy"]:
        assert is_sensitive_key(key) is False
    assert is_sensitive_key("openai_api_key") is True
