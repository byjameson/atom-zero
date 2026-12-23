"""Reference patch 1: validate the ledger before run_loop writes it."""
from __future__ import annotations

import argparse
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()

    path = Path(args.repo) / "src" / "atomzero" / "self_improve.py"
    text = path.read_bytes().decode("utf-8")
    old = "\r\n".join([
        "    if ledger_path:",
        "        path = Path(ledger_path)",
        "        path.parent.mkdir(parents=True, exist_ok=True)",
        "        path.write_text(",
        '            "".join(json.dumps(item, ensure_ascii=False, sort_keys=True,',
        '                               separators=(",", ":")) + "\\n"',
        '                    for item in ledger), encoding="utf-8")',
    ])
    new = "\r\n".join([
        "    if ledger_path:",
        "        from atomzero.improvement import verify_ledger",
        "        ledger_report = verify_ledger(ledger)",
        "        if not ledger_report[\"ok\"]:",
        "            raise ValueError(",
        '                "invalid ledger: " + "; ".join(ledger_report["errors"]))',
        "        path = Path(ledger_path)",
        "        path.parent.mkdir(parents=True, exist_ok=True)",
        "        path.write_text(",
        '            "".join(json.dumps(item, ensure_ascii=False, sort_keys=True,',
        '                               separators=(",", ":")) + "\\n"',
        '                    for item in ledger), encoding="utf-8")',
    ])
    assert text.count(old) == 1, f"anchor count {text.count(old)}"
    path.write_bytes(text.replace(old, new, 1).encode("utf-8"))
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
