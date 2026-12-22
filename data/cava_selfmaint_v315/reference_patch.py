"""Reference fix for TeacherProvider malformed URL validation.

Target: src/atomzero/teacher_provider.py:TeacherProvider.__init__ lines 40:52.
Malformed URLs either leaked raw ValueError (unclosed IPv6 bracket) or were
accepted with invalid ports / whitespace in the host (bad port text, port
out of range, port 0, host containing spaces). The constructor must raise
TeacherProviderError for an invalid URL.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''        parsed = urllib.parse.urlparse(base_url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise TeacherProviderError("teacher URL must be an http(s) URL")
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = str(api_key or "")
        try:
            self.timeout = max(1, min(int(timeout), 300))
        except (TypeError, ValueError) as exc:
            raise TeacherProviderError(
                "teacher timeout must be an integer") from exc
        self.label = str(label or "openai-compatible")[:100]
        self.host = parsed.netloc.rsplit("@", 1)[-1]
'''

NEW_BLOCK = r'''        try:
            parsed = urllib.parse.urlparse(base_url)
            hostname = parsed.hostname
            port = parsed.port
        except ValueError as exc:
            raise TeacherProviderError(
                f"teacher URL is invalid: {exc}") from exc
        if (parsed.scheme not in ("http", "https") or not hostname
                or (port is not None and not 1 <= port <= 65535)
                or any(char.isspace() or ord(char) < 32 or ord(char) == 127
                       for char in parsed.netloc)):
            raise TeacherProviderError("teacher URL must be an http(s) URL")
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = str(api_key or "")
        try:
            self.timeout = max(1, min(int(timeout), 300))
        except (TypeError, ValueError) as exc:
            raise TeacherProviderError(
                "teacher timeout must be an integer") from exc
        self.label = str(label or "openai-compatible")[:100]
        self.host = parsed.netloc.rsplit("@", 1)[-1]
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/teacher_provider.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: TeacherProvider.__init__ count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("TeacherProvider malformed URL fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
