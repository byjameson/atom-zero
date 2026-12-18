"""Reference fix for a decode failure silently routing to echo."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """        try:
            row = ids[0].tolist() if getattr(ids, "dim", lambda: 1)() > 1 else ids.tolist()
            try:
                text = self.tokenizer.decode(row, skip_special_tokens=False)
            except TypeError:
                text = self.tokenizer.decode(row)
        except Exception:
            text = ""
"""

NEW = """        try:
            row = ids[0].tolist() if getattr(ids, "dim", lambda: 1)() > 1 else ids.tolist()
            try:
                text = self.tokenizer.decode(row, skip_special_tokens=False)
            except TypeError:
                text = self.tokenizer.decode(row)
        except Exception:
            return self.base(ids)
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/routed.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: forward decode")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: forward decode")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("routed_decode_failure_uses_base reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
