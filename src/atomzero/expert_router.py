"""A small, deterministic two-expert router with abstention.

This is the pilot baseline, not a learned router. It routes clear file-fix
coding prompts to the code expert and document questions to the document
expert. Ambiguous or weak inputs abstain instead of guessing.

    route_text("Fix this Python file so the tests pass...")
    # {"expert": "code", "confidence": 0.8, "scores": {...}}
"""
from __future__ import annotations

CODE_STRONG = (
    "fix this python file", "return only the complete",
    "test failure", "tests:", "pytest", "traceback", "def ",
)
CODE_WEAK = ("python", "function", "code block", "file", "bug", "import ")

DOC_STRONG = (
    "according to", "document", "policy", "manual", "warranty",
    "handbook", "guideline", "what is the", "which", "how many",
    "when does", "who owns", "where is", "what time",
)
DOC_WEAK = ("question", "answer", "source", "section", "page", "claim")


def _score(text: str) -> tuple[int, int]:
    low = (text or "").lower()
    code = sum(3 for marker in CODE_STRONG if marker in low)
    code += sum(1 for marker in CODE_WEAK if marker in low)
    doc = sum(3 for marker in DOC_STRONG if marker in low)
    doc += sum(1 for marker in DOC_WEAK if marker in low)
    return code, doc


def route_text(text: str) -> dict:
    """Return code, document, or abstain with a simple confidence."""
    code, doc = _score(text)
    total = code + doc
    if total == 0:
        if str(text).strip().endswith("?"):
            return {"expert": "document", "confidence": 0.5,
                    "scores": {"code": 0, "doc": 0}}
        return {"expert": "abstain", "confidence": 0.0,
                "scores": {"code": 0, "doc": 0}}
    if code >= 3 and code >= doc * 1.5:
        expert, top = "code", code
    elif doc >= 3 or (str(text).strip().endswith("?") and code < 3):
        expert, top = "document", max(doc, 1)
    else:
        expert, top = "abstain", max(code, doc)
    return {
        "expert": expert,
        "confidence": round(top / total, 3) if total else 0.0,
        "scores": {"code": code, "doc": doc},
    }
