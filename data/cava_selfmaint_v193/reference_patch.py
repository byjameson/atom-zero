"""Reference fix: Markdown heading-only documents keep the heading as a block.

Target: src/atomzero/doc_ingest.py:_markdown_blocks (top-level function, --replace)
Selector: src/atomzero/doc_ingest.py:_markdown_blocks
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_FUNCTION = '''def _markdown_blocks(text: str) -> list[dict]:
    blocks: list[dict] = []
    section = ""
    current: list[str] = []
    in_fence = False

    def flush() -> None:
        nonlocal current
        block = _block("\\n".join(current), section=section)
        if block:
            blocks.append(block)
        current = []

    for line in _clean(text).splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            current.append(line)
            continue
        heading = (None if in_fence
                   else re.match(r"^(#{1,6})\\s+(.+?)(?:\\s+#+)?\\s*$", line))
        if heading:
            flush()
            section = heading.group(2).strip()
            continue
        current.append(line)
    flush()
    if not blocks:
        block = _block(text)
        if block:
            blocks.append(block)
    return blocks
'''

NEW_FUNCTION = '''def _markdown_blocks(text: str) -> list[dict]:
    blocks: list[dict] = []
    section = ""
    current: list[str] = []
    in_fence = False

    def flush() -> None:
        nonlocal current
        block = _block("\\n".join(current), section=section)
        if block:
            blocks.append(block)
        current = []

    for line in _clean(text).splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            current.append(line)
            continue
        heading = (None if in_fence
                   else re.match(r"^(#{1,6})\\s+(.+?)(?:\\s+#+)?\\s*$", line))
        if heading:
            flush()
            section = heading.group(2).strip()
            continue
        current.append(line)
    flush()
    if not blocks and section:
        block = _block(section, section=section)
        if block:
            blocks.append(block)
    if not blocks:
        block = _block(text)
        if block:
            blocks.append(block)
    return blocks
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/doc_ingest.py"
    text = path.read_text(encoding="utf-8")
    if OLD_FUNCTION not in text:
        raise SystemExit("anchor not found: _markdown_blocks")
    if text.count(OLD_FUNCTION) != 1:
        raise SystemExit("anchor not unique: _markdown_blocks")
    path.write_text(text.replace(OLD_FUNCTION, NEW_FUNCTION, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("doc_ingest markdown heading-only reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
