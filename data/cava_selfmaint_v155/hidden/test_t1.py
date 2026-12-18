import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.sandbox import sanitized_env


def test_credentials_and_profile_are_scrubbed():
    env = sanitized_env(None, base={
        "MYSQL_PWD": "s3cret",
        "APPDATA": r"C:\Users\someone\AppData\Roaming",
        "SSH_AUTH_SOCK": "/tmp/agent.sock",
        "GIT_CONFIG_GLOBAL": r"C:\Users\someone\.gitconfig",
        "OPENAI_API_KEY": "sk-x"})
    assert env["MYSQL_PWD"] == ""
    assert env["SSH_AUTH_SOCK"] == ""
    assert env["GIT_CONFIG_GLOBAL"] == ""
    assert env["APPDATA"] == env["HOME"]
    assert "OPENAI_API_KEY" not in env


def test_home_is_a_temp_directory():
    env = sanitized_env(None, base={})
    assert env["HOME"] == env["USERPROFILE"]
    assert "atomzero-sandbox-home-" in env["HOME"]
