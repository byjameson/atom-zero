"""Deterministic task graph for the Cava repair agent.

The graph links issue requirements, test assertions and code regions by
lexical overlap. It is a small semantic prompt layer: the model sees which
requirement each assertion checks and which code region the requirement names.
No model call is made here.
"""
from __future__ import annotations

import ast
import re

STOPWORDS = frozenset({
    "the", "and", "for", "from", "with", "that", "this", "must", "should",
    "return", "returns", "value", "values", "record", "records", "list",
    "dict", "string", "strings", "empty", "when", "then", "than", "into",
    "valid", "invalid", "only", "same", "each", "keep", "adds", "added",
    "using", "use", "used", "call", "calls", "function", "method",
})


def _tokens(text: str) -> list[str]:
    return [token for token in
            re.findall(r"[A-Za-z_][A-Za-z0-9_]{2,}", str(text or "").lower())
            if token not in STOPWORDS]


def _overlap(left: str, right: str) -> float:
    a, b = set(_tokens(left)), set(_tokens(right))
    return len(a & b) / max(len(a | b), 1)


def _lines(text: str) -> list[str]:
    out = []
    for raw in str(text or "").splitlines():
        line = raw.strip()
        line = re.sub(r"^[-*]\s+", "", line)
        line = re.sub(r"^\d+[.)]\s+", "", line)
        if line:
            out.append(line)
    return out


def extract_requirements(issue: str) -> list[str]:
    """Return issue lines that state a required behavior."""
    out = []
    for line in _lines(issue):
        if re.search(
                r"\b(must|should|return|returns|add|keep|ignore|never|"
                r"required|raise|validate|ensure|must not)\b",
                line, re.IGNORECASE):
            out.append(line)
    return out


def extract_assertions(test_text: str) -> list[str]:
    """Return each assert line with its two preceding context lines."""
    lines = str(test_text or "").splitlines()
    out = []
    for index, line in enumerate(lines):
        if "assert" not in line:
            continue
        start = max(0, index - 2)
        block = "\n".join(
            item.strip() for item in lines[start:index + 1] if item.strip())
        out.append(block)
    return out


def _function_node(source: str):
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return node
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    return child
    return None


def code_regions(source: str) -> list[dict]:
    """Return the top-level statements of the target function as regions."""
    node = _function_node(source)
    if node is None:
        return []
    regions = []
    for index, stmt in enumerate(node.body, 1):
        text = ast.get_source_segment(source, stmt) or ""
        regions.append({
            "index": index,
            "kind": type(stmt).__name__,
            "line": stmt.lineno,
            "end": stmt.end_lineno,
            "text": text[:400],
        })
    return regions


def build_graph(issue: str, test_text: str, function_source: str,
                error: str = "", requires=(), require_new=()) -> dict:
    """Build the requirement/assertion/region graph and a compact context."""
    requirements = extract_requirements(issue)
    assertions = extract_assertions(test_text)
    regions = code_regions(function_source)
    edges = []
    for ri, requirement in enumerate(requirements, 1):
        for ai, assertion in enumerate(assertions, 1):
            score = _overlap(requirement, assertion)
            if score >= 0.10:
                edges.append({
                    "src": f"R{ri}", "dst": f"A{ai}",
                    "kind": "requirement_assertion",
                    "score": round(score, 2)})
        for gi, region in enumerate(regions, 1):
            score = _overlap(requirement, region["text"])
            if score >= 0.10:
                edges.append({
                    "src": f"R{ri}", "dst": f"G{gi}",
                    "kind": "requirement_region",
                    "score": round(score, 2)})
    for ai, assertion in enumerate(assertions, 1):
        for gi, region in enumerate(regions, 1):
            score = _overlap(assertion, region["text"])
            if score >= 0.12:
                edges.append({
                    "src": f"A{ai}", "dst": f"G{gi}",
                    "kind": "assertion_region",
                    "score": round(score, 2)})
    lines = ["TASK GRAPH"]
    if requirements:
        lines.append("Requirements:")
        for ri, requirement in enumerate(requirements[:10], 1):
            lines.append(f"- R{ri}: {requirement[:220]}")
            linked = [edge for edge in edges
                      if edge["src"] == f"R{ri}"][:4]
            for edge in linked:
                if edge["kind"] == "requirement_assertion":
                    lines.append(
                        f"  -> A{edge['dst'][1:]}: "
                        f"{assertions[int(edge['dst'][1:]) - 1][:200]}")
                else:
                    region = regions[int(edge["dst"][1:]) - 1]
                    lines.append(
                        f"  -> G{edge['dst'][1:]} {region['kind']} "
                        f"line {region['line']}: "
                        f"{region['text'].splitlines()[0][:160]}")
    if assertions:
        lines.append("Assertions:")
        for ai, assertion in enumerate(assertions[:10], 1):
            lines.append(f"- A{ai}: {assertion[:220]}")
    if regions:
        lines.append("Code regions:")
        for gi, region in enumerate(regions[:12], 1):
            first = region["text"].splitlines()[0] if region["text"] else ""
            lines.append(
                f"- G{gi} {region['kind']} line {region['line']}: "
                f"{first[:160]}")
    if requires:
        lines.append("Required calls: " + ", ".join(requires))
    if require_new:
        lines.append("Required new text: " + ", ".join(require_new))
    if error:
        first = next((line.strip() for line in str(error).splitlines()
                      if line.strip()), "")
        if first:
            lines.append(f"Failure: {first[:240]}")
    return {
        "requirements": requirements,
        "assertions": assertions,
        "regions": regions,
        "edges": edges,
        "context": "\n".join(lines)[:3500],
    }
