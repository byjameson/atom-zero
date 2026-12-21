"""Reference fix for hf_chat REPL history cap.

Target: src/atomzero/hf_chat.py:main (lines 74:81 at HEAD d04e576e).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''        messages.append({"role": "user", "content": text})
        answer = reply(
            backend, messages, temperature=args.temperature,
            top_p=args.top_p)
        print(f"atom> {answer}")
        messages.append({"role": "assistant", "content": answer})
        if len(messages) > 12:
            messages = messages[-12:]
'''

NEW_BLOCK = '''        messages.append({"role": "user", "content": text})
        if len(messages) > 11:
            messages = messages[-11:]
        answer = reply(
            backend, messages, temperature=args.temperature,
            top_p=args.top_p)
        print(f"atom> {answer}")
        messages.append({"role": "assistant", "content": answer})
        if len(messages) > 12:
            messages = messages[-12:]
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/hf_chat.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: hf_chat reply turn")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: hf_chat reply turn")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("hf_chat history-cap fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
