"""A small, deterministic three-expert router with abstention.

This is the pilot baseline, not a learned router. It routes clear file-fix
coding prompts to the code expert, arithmetic to the calculator and document
questions to the document expert. Ambiguous or weak inputs abstain.

    route_text("Fix this Python file so the tests pass...")
    # {"expert": "code", "confidence": 0.8, "scores": {...}}
"""
from __future__ import annotations

import re

CODE_STRONG = (
    "fix this python file", "fix the failing test", "return only the complete",
    "test failure", "tests:", "pytest", "traceback", "def ", ".py",
)
CODE_WEAK = ("python", "function", "code block", "file", "bug", "import ")

DOC_STRONG = (
    "according to", "document", "policy", "manual", "warranty",
    "handbook", "guideline", "what is the", "which", "how many",
    "when does", "who owns", "where is", "what time",
)
DOC_WEAK = ("question", "answer", "source", "section", "page", "claim")

MATH_STRONG = ("calculate", "sum of", "plus", "times", "multiplied by",
               "divided by", "how much is")
MATH_EXPR = re.compile(r"\d\s*(?:\+|-|\*|/|%|\*\*)\s*\d|\(\s*\d")


def _score(text: str) -> tuple[int, int, int]:
    low = (text or "").lower()
    code = sum(3 for marker in CODE_STRONG if marker in low)
    code += sum(1 for marker in CODE_WEAK if marker in low)
    doc = sum(3 for marker in DOC_STRONG if marker in low)
    doc += sum(1 for marker in DOC_WEAK if marker in low)
    math = sum(3 for marker in MATH_STRONG if marker in low)
    if MATH_EXPR.search(low):
        math += 3
    return code, doc, math


def route_text(text: str) -> dict:
    """Return code, document, math, or abstain with a simple confidence."""
    code, doc, math = _score(text)
    total = code + doc + math
    if total == 0:
        if str(text).strip().endswith("?"):
            return {"expert": "document", "confidence": 0.5,
                    "scores": {"code": 0, "doc": 0, "math": 0}}
        return {"expert": "abstain", "confidence": 0.0,
                "scores": {"code": 0, "doc": 0, "math": 0}}
    if code >= 3 and code >= max(doc, math) * 1.5:
        expert, top = "code", code
    elif math >= 3 and math >= max(code, doc) * 1.5:
        expert, top = "math", math
    elif doc >= 3 and doc >= max(code, math) * 1.5:
        expert, top = "document", doc
    elif str(text).strip().endswith("?") and code < 3 and math < 3:
        expert, top = "document", max(doc, 1)
    else:
        expert, top = "abstain", max(code, doc, math)
    return {
        "expert": expert,
        "confidence": round(top / total, 3) if total else 0.0,
        "scores": {"code": code, "doc": doc, "math": math},
    }
