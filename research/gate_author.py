"""Draft a pre-registration and hidden tests for one gate candidate.

The drafter never runs the gate and never edits the product. It asks a model
for two fenced blocks (``prereg`` and a pytest file), writes them into a draft
directory, and leaves a ``DRAFT.txt`` provenance file. A human must supply
``reference_patch.py`` before ``verify_draft`` can run the independent
base-fail/reference-pass check through ``research/gate_loop.py``.

Usage:
    python research/gate_author.py --spec spec.json --repo . \
        --out tmp/gate_author/v47 --url https://host/generate
    python research/gate_author.py --verify tmp/gate_author/v47
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.cava_function_agent import (  # noqa: E402
    function_source, region_source)
from research.gate_loop import Gate, validate_behavior  # noqa: E402

DRAFT_PROMPT = """You draft a hidden pytest file and a short pre-registration
for one maintenance gate. Read the issue and the target code.

Rules:
- The test must fail on the current code and pass after a correct fix.
- Test only the described behaviour; no network, no model calls.
- Return exactly two fenced blocks and nothing else:

```prereg
<markdown pre-registration>
```
```python
<the complete hidden test file>
```

Issue: {issue}

Target: {path} {target}

Current code:
```python
{code}
```

Extra contract: {contract}
"""


def build_prompt(spec: dict, code: str) -> str:
    target = spec.get("class", "") or ""
    if spec.get("function"):
        target = (target + "." if target else "") + spec["function"]
    return DRAFT_PROMPT.format(
        issue=spec.get("issue", ""), path=spec.get("path", ""),
        target=target, code=code[:6000],
        contract=spec.get("contract", ""))


def parse_draft(raw: str) -> dict:
    prereg = re.search(r"```prereg\s*\n(.*?)```", str(raw), re.DOTALL)
    tests = re.search(r"```python\s*\n(.*?)```", str(raw), re.DOTALL)
    if not prereg or not tests:
        raise ValueError("draft needs ```prereg and ```python blocks")
    text = tests.group(1).strip()
    if "def test_" not in text:
        raise ValueError("draft test file has no test_ function")
    compile(text, "<draft-test>", "exec")
    return {"prereg": prereg.group(1).strip(), "tests": text}


def _target_code(repo: Path, spec: dict) -> str:
    text = (repo / spec["path"]).read_text(encoding="utf-8-sig")
    selector = spec.get("selector", "")
    if selector and spec.get("function"):
        try:
            return region_source(text, spec.get("class", ""),
                                 spec["function"], selector)
        except ValueError:
            pass
    if spec.get("function"):
        return function_source(text, spec["function"], spec.get("class", ""))
    return text


def author_gate(model_fn, spec: dict, repo: Path = ROOT,
                out_dir: Path | None = None) -> dict:
    out = Path(out_dir or (repo / "tmp" / "gate_author" / spec["gate"]))
    code = _target_code(Path(repo), spec)
    raw = model_fn(build_prompt(spec, code))
    draft = parse_draft(raw)
    out.mkdir(parents=True, exist_ok=True)
    (out / "prereg.md").write_text(draft["prereg"] + "\n", encoding="utf-8")
    hidden = out / "hidden"
    hidden.mkdir(exist_ok=True)
    (hidden / "test_draft.py").write_text(draft["tests"] + "\n",
                                          encoding="utf-8")
    issues = out / "issues"
    issues.mkdir(exist_ok=True)
    (issues / "task.md").write_text(
        str(spec.get("issue", "")) + "\n", encoding="utf-8")
    (out / "run_gate.py").write_text(
        f'BASE_COMMIT = "{spec["base_commit"]}"\n', encoding="utf-8")
    (out / "spec.json").write_text(
        json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8")
    (out / "DRAFT.txt").write_text(str(raw), encoding="utf-8")
    return {"out": str(out), "prereg": str(out / "prereg.md"),
            "tests": str(hidden / "test_draft.py"),
            "needs_reference": str(out / "reference_patch.py")}


def draft_gate(out_dir: Path) -> Gate:
    out = Path(out_dir)
    prereg = out / "prereg.md"
    return Gate(name=out.name, path=out, version=0,
                prereg=prereg if prereg.is_file() else None,
                results=out / "results")


def verify_draft(out_dir: Path, repo: Path = ROOT) -> dict:
    out = Path(out_dir)
    if not (out / "reference_patch.py").is_file():
        raise RuntimeError(
            "add a human-reviewed reference_patch.py before --verify")
    return validate_behavior(draft_gate(out), repo=repo)


def _http_model(prompt: str, url: str, max_new: int = 2048) -> str:
    body = json.dumps({"prompt": prompt, "max_new": max_new,
                       "temperature": 0.0}).encode("utf-8")
    request = urllib.request.Request(
        url, data=body, method="POST",
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=240) as response:
        return json.loads(response.read().decode("utf-8"))["text"]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", default="")
    parser.add_argument("--repo", default=str(ROOT))
    parser.add_argument("--out", default="")
    parser.add_argument("--url", default="")
    parser.add_argument("--verify", default="")
    args = parser.parse_args(argv)
    if args.verify:
        report = verify_draft(Path(args.verify), Path(args.repo).resolve())
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["verdict"] == "ok" else 1
    if not args.spec or not args.url:
        parser.error("--spec and --url are required unless --verify is used")
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    result = author_gate(
        lambda prompt: _http_model(prompt, args.url),
        spec, Path(args.repo).resolve(),
        Path(args.out) if args.out else None)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
