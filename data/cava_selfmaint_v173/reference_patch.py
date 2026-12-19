"""Reference fix for the relations source scan window."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '    for item in docs.chunks(5000):\n        value = str(item.get("source", ""))\n        if source and value != source:\n            continue\n        if source_prefix and not value.startswith(source_prefix):\n            continue\n        matched_source = True\n        for sentence in _sentences(item.get("chunk", "")):\n            for name, pattern in RELATION_PATTERNS:\n                if relation and name != relation:\n                    continue\n                for match in pattern.finditer(sentence):\n                    subject = _clean(match.group("subject"))\n                    object_value = _clean(match.group("object"))\n                    if not subject or not object_value:\n                        continue\n                    if _fold(subject) == _fold(object_value):\n                        continue\n                    if entity_key and entity_key not in _fold(subject) \\\n                            and entity_key not in _fold(object_value):\n                        continue\n                    found.append({\n                        "relation": name,\n                        "subject": subject,\n                        "object": object_value,\n                        "text": sentence[:500],\n                        "source": value,\n                        "title": item.get("title", ""),\n                        "page": item.get("page"),\n                        "section": item.get("section", ""),\n                        "kind": item.get("kind", "document"),\n                        "verified": bool(item.get("verified", True)),\n                        "entities": sorted({subject, object_value}),\n                    })'

NEW = '    items = None\n    if source and hasattr(docs, "source_evidence"):\n        try:\n            items = docs.source_evidence(source, limit=50)["data"]\n        except Exception:\n            items = None\n    for item in (items if items is not None else docs.chunks(5000)):\n        value = str(item.get("source", ""))\n        if source and value != source:\n            continue\n        if source_prefix and not value.startswith(source_prefix):\n            continue\n        matched_source = True\n        for sentence in _sentences(item.get("chunk", "")):\n            for name, pattern in RELATION_PATTERNS:\n                if relation and name != relation:\n                    continue\n                for match in pattern.finditer(sentence):\n                    subject = _clean(match.group("subject"))\n                    object_value = _clean(match.group("object"))\n                    if not subject or not object_value:\n                        continue\n                    if _fold(subject) == _fold(object_value):\n                        continue\n                    if entity_key and entity_key not in _fold(subject) \\\n                            and entity_key not in _fold(object_value):\n                        continue\n                    found.append({\n                        "relation": name,\n                        "subject": subject,\n                        "object": object_value,\n                        "text": sentence[:500],\n                        "source": value,\n                        "title": item.get("title", ""),\n                        "page": item.get("page"),\n                        "section": item.get("section", ""),\n                        "kind": item.get("kind", "document"),\n                        "verified": bool(item.get("verified", True)),\n                        "entities": sorted({subject, object_value}),\n                    })'


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/relations.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: relations scan loop")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: relations scan loop")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("relations_source_window reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
