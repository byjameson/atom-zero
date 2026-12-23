"""Reference patch 2: attribute word-limit cues to the nearest N-words match."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/instruction_verifier.py"
OLD = '''def _word_limits(low: str) -> tuple[int | None, int | None]:
    """Return (max_words, min_words) parsed from a prompt."""
    max_value = None
    min_value = None
    for match in re.finditer(rf"\\b({_NUM})[\\s-]+words?\\b", low):
        value = _number(match.group(1))
        if value is None:
            continue
        start, end = match.span()
        window = low[max(0, start - 90):min(len(low), end + 35)]
        if "exactly" in low[max(0, start - 12):start]:
            continue
        # "N-word description/note/snapshot/budget" is a maximum frame.
        tail = low[end:end + 30]
        min_hit = any(cue in window for cue in _MIN_CUES)
        max_hit = any(cue in window for cue in _MAX_CUES)
        if re.search(r"[- ]word\\s+(?:description|note|snapshot|summary|"
                     r"answer|paragraph|version|budget|max|cap)\\b", tail):
            max_hit = True
        if min_hit:
            min_value = value
        elif max_hit:
            max_value = value
    return max_value, min_value
'''
NEW = '''def _word_limits(low: str) -> tuple[int | None, int | None]:
    """Return (max_words, min_words) parsed from a prompt."""
    max_value = None
    min_value = None
    for match in re.finditer(rf"\\b({_NUM})[\\s-]+words?\\b", low):
        value = _number(match.group(1))
        if value is None:
            continue
        start, end = match.span()
        window_start = max(0, start - 90)
        window = low[window_start:min(len(low), end + 35)]
        rel_start = start - window_start
        rel_end = end - window_start
        if "exactly" in low[max(0, start - 12):start]:
            continue

        def nearest(cues):
            best = None
            for cue in cues:
                pos = window.find(cue)
                while pos != -1:
                    cue_end = pos + len(cue)
                    if cue_end <= rel_start:
                        distance = rel_start - cue_end
                    elif pos >= rel_end:
                        distance = pos - rel_end
                    else:
                        distance = 0
                    if best is None or distance < best:
                        best = distance
                    pos = window.find(cue, pos + 1)
            return best

        min_distance = nearest(_MIN_CUES)
        max_distance = nearest(_MAX_CUES)
        # "N-word description/note/snapshot/budget" is a maximum frame.
        tail = low[end:end + 30]
        if re.search(r"[- ]word\\s+(?:description|note|snapshot|summary|"
                     r"answer|paragraph|version|budget|max|cap)\\b", tail):
            max_distance = 0
        if min_distance is not None and (
                max_distance is None or min_distance < max_distance):
            min_value = value
        elif max_distance is not None:
            max_value = value
    return max_value, min_value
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
    applied = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    if applied.count(NEW) != 1 or applied.count(OLD) != 0:
        raise SystemExit(f"verification failed for {path}")
    print(f"patched {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
