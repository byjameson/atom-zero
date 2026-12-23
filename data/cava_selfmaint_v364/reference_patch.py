"""Reference patch 1: validate JEPAReranker.rerank lexical_weight overrides."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/jepa_rerank.py"
OLD = '''        weight = (self.lexical_weight if lexical_weight is None
                  else (None if lexical_weight is None
                        else float(lexical_weight)))
        if weight is not None and not 0.0 <= weight <= 1.0:
            raise ValueError("lexical_weight must be in [0, 1]")
'''
NEW = '''        if lexical_weight is None:
            weight = self.lexical_weight
        else:
            if (isinstance(lexical_weight, bool)
                    or not isinstance(lexical_weight, (int, float))):
                raise ValueError("lexical_weight must be in [0, 1]")
            try:
                weight = float(lexical_weight)
            except (OverflowError, ValueError, TypeError) as exc:
                raise ValueError(
                    "lexical_weight must be in [0, 1]") from exc
        if weight is not None and not 0.0 <= weight <= 1.0:
            raise ValueError("lexical_weight must be in [0, 1]")
'''


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    path = Path(args.repo) / TARGET
    raw = path.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in raw else "\n"
    text = raw.replace("\r\n", "\n")
    count = text.count(OLD)
    if count != 1:
        raise SystemExit(f"anchor occurs {count} times in {path}, expected 1")
    out = text.replace(OLD, NEW, 1)
    if newline != "\n":
        out = out.replace("\n", newline)
    path.write_bytes(out.encode("utf-8"))
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
