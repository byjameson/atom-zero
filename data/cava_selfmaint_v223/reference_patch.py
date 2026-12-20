"""Reference fix for copy_router.detect_copy_request pair-content scanning.

Target: src/atomzero/copy_router.py:detect_copy_request (top-level function),
complete function lines 155:188 at HEAD 170ff509 / 69aadd5b.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''def detect_copy_request(prompt: str) -> str | None:
    """Return the requested copy format, or ``None`` for every other prompt.

    Detection is intentionally conservative. The prompt must contain an
    explicit transcription instruction (for example ``copy these pairs`` or
    ``return only compact JSON``) and pair-shaped content with 2-4 pairs.
    Questions, summaries, comparisons, paraphrases and open-ended chat return
    ``None`` even when they mention keys or values.
    """
    if not isinstance(prompt, str):
        return None
    text = prompt.strip()
    if not text or len(text) > MAX_PROMPT_CHARS:
        return None
    instruction = _instruction_text(text)
    if not instruction:
        trailing = _TRAILING_COPY_RE.search(text)
        instruction = trailing.group(0) if trailing else ""
    if not instruction:
        return None
    if _is_question(text) or _ANALYSIS_RE.search(text):
        return None
    if not (_COPY_INTENT_RE.search(instruction)
            or _COPY_INTENT_RE.search(text)):
        return None
    try:
        pairs = _pairs_from_prompt(text)
    except ValueError:
        if not _has_pair_evidence(text):
            return None
        return _detect_format(instruction + " " + _format_hint(text))
    if not MIN_PAIRS <= len(pairs) <= MAX_PAIRS:
        return None
    return _detect_format(instruction + " " + _format_hint(text))
'''

NEW_BLOCK = '''def detect_copy_request(prompt: str) -> str | None:
    """Return the requested copy format, or ``None`` for every other prompt.

    Detection is intentionally conservative. The prompt must contain an
    explicit transcription instruction (for example ``copy these pairs`` or
    ``return only compact JSON``) and pair-shaped content with 2-4 pairs.
    Questions, summaries, comparisons, paraphrases and open-ended chat return
    ``None`` even when they mention keys or values.
    """
    if not isinstance(prompt, str):
        return None
    text = prompt.strip()
    if not text or len(text) > MAX_PROMPT_CHARS:
        return None
    instruction = _instruction_text(text)
    if not instruction:
        trailing = _TRAILING_COPY_RE.search(text)
        instruction = trailing.group(0) if trailing else ""
    if not instruction:
        return None
    check_text = _BRACKET_RE.sub(" ", text)
    if _is_question(check_text) or _ANALYSIS_RE.search(check_text):
        return None
    if not (_COPY_INTENT_RE.search(instruction)
            or _COPY_INTENT_RE.search(check_text)):
        return None
    try:
        pairs = _pairs_from_prompt(text)
    except ValueError:
        if not _has_pair_evidence(text):
            return None
        return _detect_format(instruction + " " + _format_hint(text))
    if not MIN_PAIRS <= len(pairs) <= MAX_PAIRS:
        return None
    return _detect_format(instruction + " " + _format_hint(text))
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/copy_router.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: detect_copy_request")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: detect_copy_request")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("copy_router pair-content scanning fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
