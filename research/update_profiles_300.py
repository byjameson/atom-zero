"""Update the GitHub profile bio and repo description for 3.0.0."""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

TOKENS = Path(r"C:\Users\biris\Desktop\tokenlar.txt")


def token() -> str:
    for line in TOKENS.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.lower().startswith("github") and ":" in line:
            return line.split(":", 1)[1].strip()
    raise SystemExit("no github token")


def patch(url: str, payload: dict, tok: str) -> int:
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode(), method="PATCH",
        headers={"Authorization": f"Bearer {tok}",
                 "Accept": "application/vnd.github+json",
                 "Content-Type": "application/json",
                 "User-Agent": "atomzero-profile"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.status


def main() -> int:
    tok = token()
    bio = patch("https://api.github.com/user", {
        "bio": ("Building Atom Zero: local, source-cited assistants with a "
                "63M tiny tier and a 1.5B bridge tier. Open source, "
                "Apache-2.0. Benchmarks and negative results published."),
    }, tok)
    repo = patch("https://api.github.com/repos/byjameson/atom-zero", {
        "description": ("Atom Zero 3.1: local source-cited assistant with a "
                        "63M tiny tier and a 1.5B bridge tier (RAG, "
                        "documents, citations, constrained tools)."),
        "homepage": "https://github.com/byjameson/atom-zero/blob/main/docs/DEMO_POLICY.md",
    }, tok)
    print(json.dumps({"bio": bio, "repo": repo}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
