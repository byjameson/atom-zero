"""Reference fix for copy_router._detect_format negated format phrases.

Target: src/atomzero/copy_router.py:_detect_format lines 122:130.
The negation stripper only matched "not/no/do not/never [use] JSON". Phrases
such as "Not in JSON", "not as JSON", "instead of JSON" and "rather than JSON"
left the positive format token in place, so route_copy chose JSON/YAML instead
of the default kv format.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''    clean = re.sub(
        r"\b(?:not|no|don't|do not|never)\s+(?:use\s+)?(?:json|yaml|yml|kv)\b",
        " ", instruction, flags=re.IGNORECASE)
    if _JSON_RE.search(clean):
        return "json"
    if _YAML_RE.search(clean):
        return "yaml"
    # Bare "copy these pairs" requests default to the pair syntax they use.
    return "kv"
'''

NEW_BLOCK = r'''    clean = re.sub(
        r"\b(?:not|no|don't|do not|never)\s+(?:use\s+)?"
        r"(?:(?:in|as|into|of)\s+)?"
        r"(?:json|yaml|yml|kv)\b"
        r"(?:\s*(?:,|or|nor|and)\s*(?:json|yaml|yml|kv)\b)*"
        r"|\b(?:instead\s+of|rather\s+than)\s+"
        r"(?:json|yaml|yml|kv)\b"
        r"(?:\s*(?:,|or|nor|and)\s*(?:json|yaml|yml|kv)\b)*",
        " ", instruction, flags=re.IGNORECASE)
    if _JSON_RE.search(clean):
        return "json"
    if _YAML_RE.search(clean):
        return "yaml"
    # Bare "copy these pairs" requests default to the pair syntax they use.
    return "kv"
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/copy_router.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: copy_router._detect_format count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("copy_router._detect_format negation fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
