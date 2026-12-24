"""Reference patch 2: answerability._score_entropy avoid overflow via max scaling."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/answerability.py"
OLD = """    values = [max(0.0, float(score)) for score in scores]
    total = sum(values)
    if total <= 0 or len(values) < 2:
        return 0.0
    probabilities = [value / total for value in values]
    entropy = -sum(p * math.log(p + 1e-12) for p in probabilities)
    return max(0.0, min(1.0, entropy / math.log(len(values))))
"""
NEW = """    values = []
    for score in scores:
        try:
            value = max(0.0, float(score))
        except (TypeError, ValueError, OverflowError):
            value = 0.0
        if not math.isfinite(value):
            value = 0.0
        values.append(value)
    if len(values) < 2:
        return 0.0
    peak = max(values)
    if peak <= 0:
        return 0.0
    scaled = [value / peak for value in values]
    total = sum(scaled)
    if total <= 0:
        return 0.0
    probabilities = [value / total for value in scaled]
    entropy = -sum(p * math.log(p + 1e-12) for p in probabilities)
    return max(0.0, min(1.0, entropy / math.log(len(values))))
"""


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
