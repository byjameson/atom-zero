"""Reference fix for credentials surviving the sandbox environment."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    env.update({
        "HOME": home,
        "USERPROFILE": home,
        "TMP": home,
        "TEMP": home,
        "TMPDIR": home,
        "PYTHONDONTWRITEBYTECODE": "1",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_TERMINAL_PROMPT": "0",
    })
"""

NEW = """    env.update({
        "HOME": home,
        "USERPROFILE": home,
        "TMP": home,
        "TEMP": home,
        "TMPDIR": home,
        "APPDATA": home,
        "LOCALAPPDATA": home,
        "XDG_CONFIG_HOME": home,
        "PYTHONDONTWRITEBYTECODE": "1",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_TERMINAL_PROMPT": "0",
        "SSH_AUTH_SOCK": "",
        "GIT_CONFIG_GLOBAL": "",
        "MYSQL_PWD": "",
    })
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/sandbox.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: sanitized_env update")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: sanitized_env update")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("sandbox_env_credentials reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
