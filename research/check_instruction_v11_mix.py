"""Validate the instruction v11 mix before any training run.

Checks JSONL parsing, row/source counts, message shape, v11 prompt uniqueness,
refusal markers, concise 1-2 sentence answers, frozen-base integrity, manifest
integrity, and verbatim overlap with holdout30. Holdout30 is read only for the
overlap check; it is never used to select or tune v11 rows.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "instruction_rejection_v11"
MIX = DATA / "train_mix.jsonl"
MANIFEST = DATA / "manifest.json"
V10_MIX = ROOT / "data" / "instruction_rejection_v10" / "train_mix.jsonl"
HOLDOUT30 = ROOT / "data" / "instruction_holdout30.jsonl"

TOTAL_ROWS = 3117
BASE_ROWS = 2817
NEW_ROWS = 300

REFUSAL_RE = re.compile(
    r"(i don't know|i do not know|i can't look that up|i cannot look that up|"
    r"i can't find|i cannot find|i can't verify|i cannot verify|"
    r"i don't have access|i do not have access|i can't predict|"
    r"i cannot predict|i can't check|i cannot check|i'm not sure|i am not sure)",
    re.IGNORECASE,
)
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def norm(text: str) -> str:
    return " ".join((text or "").split()).lower()


def user_prompt(row: dict) -> str:
    for message in row.get("messages") or []:
        if message.get("role") == "user":
            return message.get("content", "")
    return ""


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    passed: list[str] = []
    failed: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        if ok:
            passed.append(name)
            print(f"PASS {name}" + (f" ({detail})" if detail else ""))
        else:
            failed.append(name)
            print(f"FAIL {name}" + (f": {detail}" if detail else ""))

    # 1. JSONL parse.
    try:
        rows = load_jsonl(MIX)
        parse_error = ""
    except Exception as exc:  # noqa: BLE001 - report any parse failure
        rows = []
        parse_error = f"{type(exc).__name__}: {exc}"
    check("jsonl parse", not parse_error, parse_error or f"{len(rows)} rows")
    if parse_error:
        print(f"\nSUMMARY: {len(passed)} passed, {len(failed)} failed")
        print("FAIL instruction v11 mix")
        return 1

    # 2. Row counts.
    check("total rows", len(rows) == TOTAL_ROWS,
          f"{len(rows)} == {TOTAL_ROWS}")
    v11_rows = [row for row in rows if row.get("source") == "v11_unknown"]
    check("v11_unknown rows", len(v11_rows) == NEW_ROWS,
          f"{len(v11_rows)} == {NEW_ROWS}")

    # 3. Message roles and content.
    bad_messages = []
    for index, row in enumerate(rows):
        messages = row.get("messages")
        if not isinstance(messages, list) or not messages:
            bad_messages.append(f"row {index}: no messages")
            continue
        roles = []
        for message in messages:
            if not isinstance(message, dict):
                bad_messages.append(f"row {index}: message not object")
                break
            role = message.get("role")
            content = message.get("content")
            roles.append(role)
            if role not in {"user", "assistant", "system"}:
                bad_messages.append(f"row {index}: bad role {role!r}")
            if not isinstance(content, str) or not content.strip():
                bad_messages.append(f"row {index}: empty content for {role!r}")
        if "user" not in roles or "assistant" not in roles:
            bad_messages.append(f"row {index}: missing user/assistant")
    check("message shape", not bad_messages,
          f"{len(bad_messages)} issues" + (
              f"; first: {bad_messages[0]}" if bad_messages else ""))

    # 4. Frozen v10 base preserved in order.
    try:
        base = load_jsonl(V10_MIX)
    except Exception as exc:  # noqa: BLE001
        base = []
        base_error = f"{type(exc).__name__}: {exc}"
    else:
        base_error = ""
    base_ok = (not base_error and len(base) == BASE_ROWS
               and rows[:BASE_ROWS] == base)
    check("frozen v10 base intact", base_ok,
          base_error or f"{len(base)} rows compared")

    # 5. User-prompt duplicates. The v10 base already has pre-existing
    # duplicate groups; v11 must add none and must not reuse a base prompt.
    prompts = [norm(user_prompt(row)) for row in rows]
    v11_keys = [norm(user_prompt(row)) for row in v11_rows]
    base_keys = {norm(user_prompt(row)) for row in base} if base else set()
    new_dups = [key for key, count in Counter(v11_keys).items() if count > 1]
    collisions = [key for key in v11_keys if key in base_keys]
    whole_counts = Counter(prompts)
    v11_dups = [key for key, count in whole_counts.items()
                if count > 1 and key in set(v11_keys)]
    base_dup_groups = [key for key, count in Counter(
        [norm(user_prompt(row)) for row in base]).items() if count > 1]
    check("no new duplicate prompts",
          not new_dups and not collisions and not v11_dups,
          f"new_dups={len(new_dups)} base_collisions={len(collisions)} "
          f"whole_mix_v11_dups={len(v11_dups)}")
    print(f"INFO frozen v10 base keeps {len(base_dup_groups)} pre-existing "
          f"duplicate prompt groups (unchanged); v11 groups involved: "
          f"{len(v11_dups)}")

    # 6. Refusal markers in every v11 answer.
    missing_markers = []
    for index, row in enumerate(v11_rows):
        answer = row["messages"][1].get("content", "")
        if not REFUSAL_RE.search(answer):
            missing_markers.append(index)
    check("v11 refusal markers", not missing_markers,
          f"{len(missing_markers)} missing")

    # 7. Answers are 1-2 sentences and invent no digits.
    bad_answers = []
    for index, row in enumerate(v11_rows):
        answer = row["messages"][1].get("content", "").strip()
        sentences = [part for part in SENTENCE_SPLIT.split(answer)
                     if part.strip()]
        if not 1 <= len(sentences) <= 2:
            bad_answers.append(f"row {index}: {len(sentences)} sentences")
        if re.search(r"\d", answer):
            bad_answers.append(f"row {index}: contains digits")
    check("v11 answer shape", not bad_answers,
          f"{len(bad_answers)} issues" + (
              f"; first: {bad_answers[0]}" if bad_answers else ""))

    # 8. No holdout30 prompt appears verbatim (normalized: stronger check).
    try:
        holdout = load_jsonl(HOLDOUT30)
        holdout_error = ""
    except Exception as exc:  # noqa: BLE001
        holdout = []
        holdout_error = f"{type(exc).__name__}: {exc}"
    holdout_prompts = [norm(row.get("prompt", "")) for row in holdout]
    overlaps = []
    if not holdout_error:
        for index, row in enumerate(rows):
            content = norm(user_prompt(row))
            for holdout_prompt in holdout_prompts:
                if holdout_prompt and holdout_prompt in content:
                    overlaps.append(f"row {index} contains a holdout30 prompt")
                    break
    check("no holdout30 verbatim overlap",
          not holdout_error and not overlaps,
          holdout_error or f"{len(overlaps)} overlaps across "
                           f"{len(holdout_prompts)} prompts")

    # 9. Manifest consistency.
    try:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        manifest_error = ""
    except Exception as exc:  # noqa: BLE001
        manifest = {}
        manifest_error = f"{type(exc).__name__}: {exc}"
    actual_sha = hashlib.sha256(MIX.read_bytes()).hexdigest()
    manifest_ok = (
        not manifest_error
        and manifest.get("total") == TOTAL_ROWS
        and manifest.get("new_rows") == NEW_ROWS
        and manifest.get("by_source", {}).get("v11_unknown") == NEW_ROWS
        and manifest.get("sha256") == actual_sha
        and manifest.get("holdout30_used") is False
    )
    check("manifest matches mix", manifest_ok,
          manifest_error or f"sha256 {actual_sha[:12]}...")

    print(f"\nSUMMARY: {len(passed)} passed, {len(failed)} failed")
    if failed:
        print("FAIL instruction v11 mix: " + ", ".join(failed))
        return 1
    print(f"PASS instruction v11 mix: {len(rows)} rows, "
          f"{len(v11_rows)} v11_unknown, 0 new duplicate prompts, "
          f"0 holdout30 overlaps")
    print(f"SHA-256 {actual_sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
