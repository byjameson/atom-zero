"""Reference fix for doc_ingest._HTMLBlocks._flush inline-tag spacing.

Target: src/atomzero/doc_ingest.py:_HTMLBlocks._flush lines 104:108.
The HTML block reader stores text data chunks in a buffer and _flush joins the
chunks with " ". Inline elements (<b>, <code>, <a>, <em>, ...) split one text
run into several chunks, so joining with spaces inserts spurious spaces before
punctuation: <p>The code is <b>W-7781</b>.</p> became "The code is W-7781 .".
Joining the chunks with "" preserves the original source whitespace, which is
then collapsed to single spaces.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''        text = " ".join(" ".join(self._buffer).split())
        if text:
            self.blocks.append({
                "text": text, "page": None, "section": self._section})
        self._buffer = []
'''

NEW_BLOCK = r'''        text = " ".join("".join(self._buffer).split())
        if text:
            self.blocks.append({
                "text": text, "page": None, "section": self._section})
        self._buffer = []
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/doc_ingest.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: _HTMLBlocks._flush count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("doc_ingest._HTMLBlocks._flush inline spacing fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
