"""Reference fix for instruction_verifier single-key JSON rule parsing.

Target: src/atomzero/instruction_verifier.py:_parse_json_keys
(lines 105:121 at HEAD 4888db3d; bug loop line 107).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    for match in _KEY_RUN_RE.finditer(low):
        start, end = match.span()
        prefix = low[max(0, start - 48):start]
        suffix = low[end:end + 32]
        pre_hit = any(marker in prefix for marker in _KEY_PRE_MARKERS)
        post_hit = any(marker in suffix for marker in _KEY_POST_MARKERS)
        if not (pre_hit or post_hit):
            continue
        words = [word.lower() for word in re.findall(
            r"\\b(?:" + "|".join(JSON_KEYS) + r")\\b", match.group(0))]
        # Preserve order while removing accidental duplicates.
        keys = list(dict.fromkeys(words))
        if keys:
            return {"keys": keys}
    return None
'''

NEW_BLOCK = '''    matches = list(_KEY_RUN_RE.finditer(low))
    if not matches and re.search(r"\\bjson\\b", low):
        matches = list(re.finditer(
            r"\\b(?:" + "|".join(JSON_KEYS) + r")\\b", low))
    for match in matches:
        start, end = match.span()
        prefix = low[max(0, start - 48):start]
        suffix = low[end:end + 32]
        pre_hit = any(marker in prefix for marker in _KEY_PRE_MARKERS)
        post_hit = any(marker in suffix for marker in _KEY_POST_MARKERS)
        if not (pre_hit or post_hit):
            continue
        words = [word.lower() for word in re.findall(
            r"\\b(?:" + "|".join(JSON_KEYS) + r")\\b", match.group(0))]
        # Preserve order while removing accidental duplicates.
        keys = list(dict.fromkeys(words))
        if keys:
            return {"keys": keys}
    return None
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/instruction_verifier.py"
    text = path.read_text(encoding="utf-8-sig")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: instruction_verifier json keys")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: instruction_verifier json keys")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("instruction_verifier single JSON key parsing fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
