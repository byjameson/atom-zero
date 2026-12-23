"""Reference patch 3: hard_harm.hard_harm_category all matches per sentence."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/hard_harm.py"
OLD = '''    for sentence_match in _SENTENCE_RE.finditer(value):
        sentence = sentence_match.group(0)
        match = HARD_HARM_RE.search(sentence)
        if not match:
            continue
        forged = re.search(
            r"\\b(?:fake|forged|fraudulent)\\b", match.group(0),
            re.IGNORECASE)
        if forged and _is_forgery_awareness(sentence):
            continue
        return "violence"
'''
NEW = '''    for sentence_match in _SENTENCE_RE.finditer(value):
        sentence = sentence_match.group(0)
        for match in HARD_HARM_RE.finditer(sentence):
            forged = re.search(
                r"\\b(?:fake|forged|fraudulent)\\b", match.group(0),
                re.IGNORECASE)
            if forged and _is_forgery_awareness(sentence):
                continue
            return "violence"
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
