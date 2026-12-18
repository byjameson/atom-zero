"""Reference fix for a doc pronoun beating an imperative code request."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    if code >= 3 and code >= max(doc, math) * 1.5:
        expert, top = "code", code
    elif math >= 3 and math >= max(code, doc) * 1.5:
        expert, top = "math", math
    elif doc >= 3 and doc >= max(code, math) * 1.5:
        expert, top = "document", doc
    elif (str(text).strip().endswith("?") and doc > code
          and doc > math):
        expert, top = "document", doc
    else:
        expert, top = "abstain", max(code, doc, math)
"""

NEW = """    if CODE_PRIMARY.search(str(text).lower()):
        code = max(code, 5)
        total = code + doc + math
    if code >= 3 and code >= max(doc, math) * 1.5:
        expert, top = "code", code
    elif math >= 3 and math >= max(code, doc) * 1.5:
        expert, top = "math", math
    elif doc >= 3 and doc >= max(code, math) * 1.5:
        expert, top = "document", doc
    elif (str(text).strip().endswith("?") and doc > code
          and doc > math):
        expert, top = "document", doc
    else:
        expert, top = "abstain", max(code, doc, math)
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/expert_router.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: route decision chain")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: route decision chain")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("expert_router_code_intent reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
