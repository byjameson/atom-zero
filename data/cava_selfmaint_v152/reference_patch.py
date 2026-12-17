"""Reference fix for the agent bridge CLI crashing on non-UTF-8 stdout."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    if args.json:
        print(json.dumps(packet, ensure_ascii=False, indent=2))
    else:
        print(render_markdown(packet))
"""

NEW = """    text = (json.dumps(packet, ensure_ascii=False, indent=2)
            if args.json else render_markdown(packet))
    try:
        print(text)
    except UnicodeEncodeError:
        sys.stdout.buffer.write(text.encode("utf-8", "replace") + b"\\n")
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/agent_bridge.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: packet output")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: packet output")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("agent_bridge_stdout_encoding reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
