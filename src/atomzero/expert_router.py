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
MATH_EXPR = re.compile(r"\d\s*(?:\+|-|\*|/|%|\*\*)\s*\d")
CODE_HINTS = (".py", "python file", "tests:", "pytest",
              "return only the complete", "def ", "python function",
              "run the tests", "complete file")
CODE_PRIMARY = re.compile(
    r"^(?:fix\b|update\b|file:|return only the complete fixed python file\b"
    r"|there is a bug\b)")
MATH_TARGET = re.compile(
    r"(?:target|answer|result|total)\s*:\s*[^?\n]*"
    r"\d\s*(?:\+|-|\*|/|%|\*\*)\s*\d", re.IGNORECASE)
MATH_PRIMARY = re.compile(
    r"^(?:calculate\b|compute\b|what is\b|what's\b|how much is\b"
    r"|how many\b[^\n?]*\bis\b)", re.IGNORECASE)


def _score(text: str) -> tuple[int, int, int]:
    low = (text or "").lower()
    hit = lambda marker: re.search(
        (r"(?<!\w)" if marker[0].isalnum() else "")
        + re.escape(marker)
        + (r"(?!\w)" if marker[-1].isalnum() else ""), low) is not None
    code = sum(3 for marker in CODE_STRONG if hit(marker))
    code += sum(1 for marker in CODE_WEAK if hit(marker))
    doc = sum(3 for marker in DOC_STRONG if hit(marker))
    doc += sum(1 for marker in DOC_WEAK if hit(marker))
    math = sum(3 for marker in MATH_STRONG if hit(marker))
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
    if CODE_PRIMARY.search(str(text).lower()):
        code = max(code, 5)
        total = code + doc + math
    if code >= 3 and code >= max(doc, math) * 1.5:
        expert, top = "code", code
    elif math >= 3 and math >= doc and math >= code:
        expert, top = "math", math
    elif math >= 3 and math >= max(code, doc) * 1.5:
        expert, top = "math", math
    elif doc >= 3 and doc >= max(code, math) * 1.5:
        expert, top = "document", doc
    elif (str(text).strip().endswith("?") and doc > code
          and doc > math):
        expert, top = "document", doc
    else:
        expert, top = "abstain", max(code, doc, math)
    return {
        "expert": expert,
        "confidence": round(top / total, 3) if total else 0.0,
        "scores": {"code": code, "doc": doc, "math": math},
    }


def guarded_route(text: str, router=None) -> dict:
    """Apply deterministic safety overrides to a router decision.

    The calibrated router is good at the broad distribution but can be fooled
    by document/math distractors. Structural signals win:

    - an imperative code file/test prompt with at least one code hint -> code;
    - an explicit arithmetic request with no code file signal -> math.
    """
    route = router.predict(text) if router is not None else route_text(text)
    low = str(text or "").lower()
    stripped = low.strip()
    code_hits = sum(marker in low for marker in CODE_HINTS)
    code_primary = bool(CODE_PRIMARY.match(stripped))
    has_math = bool(MATH_EXPR.search(low))
    if code_hits >= 1 and code_primary and route["expert"] != "code":
        return {**route, "expert": "code",
                "guard": "code_file_test_signal"}
    if has_math and code_hits == 0 and route["expert"] != "math":
        if (MATH_TARGET.search(low) or MATH_PRIMARY.match(stripped)) \
                and "before answering" not in low:
            return {**route, "expert": "math",
                    "guard": "numeric_target_signal"}
    return route
