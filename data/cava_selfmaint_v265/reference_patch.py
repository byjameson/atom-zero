"""Reference fix for teacher_verification._validated_result status/count checks.

Target: src/atomzero/teacher_verification.py:_validated_result
(lines 208:233 at base; bug lines 227:233).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    counts = _event_counts(result)
    if status == VERIFIED and (
            counts["conflict_count"] or counts["weak_count"]
            or counts["unsupported_count"]):
        raise ValueError(
            "a verified result cannot carry conflicts or weak claims")
    return status, reason, verified, counts
'''

NEW_BLOCK = '''    counts = _event_counts(result)
    if status == EMPTY and (
            counts["claim_count"] or counts["conflict_count"]
            or counts["source_count"]):
        raise ValueError(
            "an empty result cannot carry claims, conflicts or sources")
    if status == CONFLICTED and (
            not counts["conflict_count"] or not counts["claim_count"]):
        raise ValueError(
            "a conflicted result must carry claims and a conflict")
    if (status == UNVERIFIED and reason == INSUFFICIENT_SUPPORT
            and not (counts["weak_count"] or counts["unsupported_count"])):
        raise ValueError(
            "insufficient_support requires a weak or unsupported claim")
    if (status == UNVERIFIED and reason == NO_SOURCES
            and (counts["source_count"] or counts["weak_count"]
                 or counts["unsupported_count"])):
        raise ValueError(
            "no_sources requires supported claims without sources")
    if status == VERIFIED and not counts["claim_count"]:
        raise ValueError("a verified result must carry at least one claim")
    if status == VERIFIED and (
            counts["conflict_count"] or counts["weak_count"]
            or counts["unsupported_count"]):
        raise ValueError(
            "a verified result cannot carry conflicts or weak claims")
    return status, reason, verified, counts
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/teacher_verification.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: teacher_verification _validated_result")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: teacher_verification _validated_result")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("teacher_verification _validated_result status/count fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
