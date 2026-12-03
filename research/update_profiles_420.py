"""Update the GitHub profile bio and repo description for 4.2.0."""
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
                "63M tiny tier, a four-path 300M tier and a 1.5B bridge. "
                "Open source, Apache-2.0. Benchmarks and negative results "
                "published."),
    }, tok)
    repo = patch("https://api.github.com/repos/byjameson/atom-zero", {
        "description": ("Atom Zero 4.2.0: local, source-cited AI with a "
                        "four-path 300M chat/copy tier, a 63M CPU demo, "
                        "150M/1.5B tiers, exact structured copy and a "
                        "verified coding loop. Apache-2.0."),
        "homepage": "https://huggingface.co/byjameson/atom-zero-300m",
    }, tok)
    print(json.dumps({"bio": bio, "repo": repo}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
