"""Reference fix for web_research._check_public non-public IP blocking.

Target: src/atomzero/web_research.py:_check_public lines 70:74.
The private-host guard only checked is_private/is_loopback/is_link_local/
is_reserved. Shared carrier-grade NAT addresses (100.64.0.0/10), multicast
addresses (224.0.0.0/4, ff00::/8) and other non-global ranges were allowed,
so fetch_url/index_url could be pointed at non-public destinations even with
allow_private=False.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if (ip.is_private or ip.is_loopback or ip.is_link_local
                or ip.is_reserved):
            raise ValueError("private/loopback hosts are blocked")
'''

NEW_BLOCK = r'''    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if (not ip.is_global or ip.is_multicast
                or ip.is_private or ip.is_loopback or ip.is_link_local
                or ip.is_reserved):
            raise ValueError("private/loopback hosts are blocked")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/web_research.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: web_research._check_public count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("web_research._check_public non-public IP fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
