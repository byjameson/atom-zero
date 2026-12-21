"""Reference fix for AgentSession._chat tag-audit Unicode digit parsing.

Target: src/atomzero/agent_runtime.py:AgentSession._chat (def lines
1720-2213; bug lines 2086-2097).
The tag-audit parser accepts a token when token.isdigit(), then calls
int(token). Python's str.isdigit() is true for superscript/circled digits such
as U+00B2 (2), U+00B3 (3) and U+2460 (1), but int() rejects them, so chat
messages like "tag audit limit \u00b2" or "tag audit \u00b2" raise ValueError
instead of returning the normal parser error reply. Use isdecimal(), which
matches exactly the tokens int() can parse.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''                if token == "limit":
                    if (index + 1 >= len(tokens)
                            or not tokens[index + 1].isdigit()):
                        error = "Limit filter needs a number."
                        break
                    limit = int(tokens[index + 1])
                    index += 2
                    continue
                if tokens[index].isdigit():
                    limit = int(tokens[index])
                    index += 1
                    continue
'''

NEW_BLOCK = '''                if token == "limit":
                    if (index + 1 >= len(tokens)
                            or not tokens[index + 1].isdecimal()):
                        error = "Limit filter needs a number."
                        break
                    limit = int(tokens[index + 1])
                    index += 2
                    continue
                if tokens[index].isdecimal():
                    limit = int(tokens[index])
                    index += 1
                    continue
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/agent_runtime.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: agent_runtime _chat tag audit")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: agent_runtime _chat tag audit")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("agent_runtime _chat tag-audit digit validation fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
