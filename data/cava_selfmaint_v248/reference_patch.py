"""Reference fix for transformer.generate repetition_penalty validation.

Target: src/atomzero/transformer.py:generate (lines 95:99 at HEAD f360f3f1).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    dev = device or next(model.parameters()).device
    model.eval()
    end_id = tok.token_to_id("<|end|>")
    user_id = tok.token_to_id("<|user|>")
    assistant_id = tok.token_to_id("<|assistant|>")
'''

NEW_BLOCK = '''    import math

    if (isinstance(repetition_penalty, bool)
            or not isinstance(repetition_penalty, (int, float))
            or not math.isfinite(float(repetition_penalty))
            or repetition_penalty <= 0):
        raise ValueError(
            "repetition_penalty must be a finite number greater than 0")
    dev = device or next(model.parameters()).device
    model.eval()
    end_id = tok.token_to_id("<|end|>")
    user_id = tok.token_to_id("<|user|>")
    assistant_id = tok.token_to_id("<|assistant|>")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/transformer.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: generate repetition_penalty")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: generate repetition_penalty")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("transformer.generate repetition_penalty validation fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
