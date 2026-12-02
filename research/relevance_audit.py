"""Relevance audit for the internal multi-turn diagnostic text files.

The product metric only checks refusal/empty/short. This audit asks whether the
reply shares any content word with the last user turn (topic drift), and counts
refusals separately. It is a screening tool, not a quality judge.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

STOP = {
    "the", "a", "an", "and", "or", "but", "if", "then", "than", "that",
    "this", "these", "those", "is", "are", "was", "were", "be", "been",
    "being", "do", "does", "did", "can", "could", "should", "would",
    "will", "shall", "may", "might", "must", "i", "you", "we", "they",
    "he", "she", "it", "my", "your", "our", "their", "me", "us", "them",
    "to", "of", "in", "on", "at", "for", "with", "about", "from", "by",
    "as", "into", "over", "after", "before", "what", "which", "who",
    "when", "where", "why", "how", "there", "here", "not", "no", "yes",
    "so", "just", "very", "really", "some", "any", "all", "more", "most",
    "also", "too", "up", "out", "off", "down", "one", "two", "like",
    "get", "got", "have", "has", "had", "make", "made", "help", "need",
    "want", "please", "thanks", "thank", "okay", "ok", "well", "good",
}

REFUSAL = re.compile(
    r"\b(?:i can't|i cannot|i can not|i won't|i will not|unable to help|"
    r"can't help|cannot help|not able to help)\b", re.IGNORECASE)


def words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9']+", text.lower())
            if len(w) > 2 and w not in STOP]


def parse(path: Path) -> list[dict]:
    blocks = []
    current = None
    mode = None
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("### "):
            if current:
                blocks.append(current)
            header = line[4:].strip()
            category = ""
            match = re.search(r"\[([^\]]+)\]", header)
            if match:
                category = match.group(1)
            current = {"category": category, "prompt": "", "reply": ""}
            mode = None
            continue
        if current is None:
            continue
        if line.startswith("PROMPT: "):
            current["prompt"] = line[len("PROMPT: "):]
            mode = "prompt"
        elif line.startswith("REPLY: "):
            current["reply"] = line[len("REPLY: "):]
            mode = "reply"
        elif mode == "reply" and line.strip():
            current["reply"] += " " + line.strip()
        elif mode == "prompt" and line.strip():
            current["prompt"] += " " + line.strip()
    if current:
        blocks.append(current)
    return blocks


def last_user_turn(prompt: str) -> str:
    parts = re.split(r"<\|user\|>", prompt)
    turn = parts[-1] if parts else prompt
    return turn.split("<|assistant|>")[0].strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+")
    parser.add_argument("--out", default="")
    args = parser.parse_args()
    report = {}
    for path_text in args.files:
        path = Path(path_text)
        blocks = parse(path)
        totals = Counter()
        categories: dict[str, Counter] = defaultdict(Counter)
        for block in blocks:
            turn = last_user_turn(block["prompt"])
            prompt_words = words(turn)
            reply_words = words(block["reply"])
            overlap = len(set(prompt_words) & set(reply_words))
            refusal = bool(REFUSAL.search(block["reply"]))
            short = len(reply_words) < 4
            zero = overlap == 0 and bool(prompt_words) and not refusal
            totals["replies"] += 1
            totals["zero_overlap"] += int(zero)
            totals["refusal"] += int(refusal)
            totals["short"] += int(short)
            bucket = categories[block["category"] or "unknown"]
            bucket["replies"] += 1
            bucket["zero_overlap"] += int(zero)
            bucket["refusal"] += int(refusal)
        report[path.stem] = {
            "replies": totals["replies"],
            "zero_overlap": totals["zero_overlap"],
            "zero_overlap_rate": round(totals["zero_overlap"]
                                       / max(1, totals["replies"]), 4),
            "refusal": totals["refusal"],
            "refusal_rate": round(totals["refusal"]
                                  / max(1, totals["replies"]), 4),
            "short": totals["short"],
            "categories": {
                name: {"replies": c["replies"],
                       "zero_overlap": c["zero_overlap"],
                       "refusal": c["refusal"]}
                for name, c in sorted(categories.items())},
        }
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
