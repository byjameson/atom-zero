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
import subprocess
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
- Every test must use pytest's ``tmp_path`` fixture and the given construction
  line. Never use default repository paths.
- Use the exact method signature below; pass valid arguments for this method.
- Import only ``pytest``, the ``atomzero`` module under test and the standard
  library. Do not invent classes or functions.
- Return exactly two fenced blocks and nothing else:

```prereg
<markdown pre-registration>
```
```python
<the complete hidden test file>
```

Sketch to adapt (do not copy names blindly):
```python
import pytest
from atomzero.module import Store

def test_save_failure(tmp_path, monkeypatch):
    store = Store(tmp_path / "store.json")
    before = list(store.items)
    def boom():
        raise OSError("disk full")
    monkeypatch.setattr(store, "_save", boom)
    with pytest.raises(OSError):
        store.add(...)
    assert store.items == before
```

Issue: {issue}

Target: {path} {target}

Construction (use exactly this in every test):
{constructor}

Method signature:
{signature}

Setup (run at the start of a test when non-empty):
{setup}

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
        contract=spec.get("contract", ""),
        constructor=spec.get("constructor", "(use tmp_path and pass it to the "
                                        "object under test)"),
        signature=spec.get("signature", "(see the target code)"),
        setup=spec.get("setup", ""))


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


REPAIR_PROMPT = """The drafted hidden test does not work yet. Fix it.

Rules:
- Keep testing only the described behaviour; no network, no model calls.
- The test must FAIL on the current buggy code (it may not pass).
- Return exactly one fenced python block with the complete test file.

Current test:
```python
{tests}
```

pytest output:
{output}
"""


def parse_repair_block(raw: str) -> str:
    match = re.search(r"```python\s*\n(.*?)```", str(raw), re.DOTALL)
    if not match:
        raise ValueError("repair needs one ```python block")
    text = match.group(1).strip()
    if "def test_" not in text:
        raise ValueError("repair test file has no test_ function")
    compile(text, "<draft-test>", "exec")
    return text


def classify_draft_run(returncode: int, output: str) -> str:
    lowered = str(output).lower()
    if returncode == 5 or "no tests ran" in lowered:
        return "no-tests"
    if ("error collecting" in lowered or "importerror" in lowered
            or "modulenotfound" in lowered or "syntaxerror" in lowered):
        return "invalid"
    if returncode == 0:
        return "passes-on-base"
    if any(tag in lowered for tag in (
            "nameerror", "attributeerror", "typeerror", "keyerror",
            "unboundlocalerror", "indexerror")):
        return "invalid"
    if "failed" in lowered:
        return "base-fail"
    return "invalid"


def _run(command, cwd, timeout: int = 120):
    return subprocess.run(
        command, cwd=str(cwd), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout)


def check_draft(spec: dict, repo: Path, out: Path,
                timeout: int = 120) -> dict:
    work = repo / "tmp" / "gate_author" / "check" / spec["gate"]
    if work.exists():
        _run(["git", "worktree", "remove", "--force", str(work)], repo)
    added = _run(["git", "worktree", "add", "--detach", str(work),
                  spec["base_commit"]], repo)
    if added.returncode != 0:
        return {"returncode": -1, "output": "worktree add failed: "
                + (added.stderr or "")[-200:]}
    try:
        tests = work / "tests"
        tests.mkdir(exist_ok=True)
        target = tests / "test_gatecheck_draft.py"
        target.write_text(
            (out / "hidden" / "test_draft.py").read_text(encoding="utf-8"),
            encoding="utf-8")
        result = _run([sys.executable, "-B", "-m", "pytest", str(target),
                       "-q"], work, timeout)
        return {"returncode": result.returncode,
                "output": (result.stdout or result.stderr or "")[-3000:]}
    finally:
        _run(["git", "worktree", "remove", "--force", str(work)], repo)


def refine_draft(model_fn, spec: dict, repo: Path = ROOT,
                 out_dir: Path | None = None, max_rounds: int = 2) -> dict:
    out = Path(out_dir or (repo / "tmp" / "gate_author" / spec["gate"]))
    author_gate(model_fn, spec, repo, out)
    checks = []
    status = "invalid"
    for round_index in range(max_rounds + 1):
        run = check_draft(spec, repo, out)
        status = classify_draft_run(run["returncode"], run["output"])
        checks.append({"round": round_index, "status": status,
                       "output": run["output"][-1200:]})
        if status == "base-fail" or round_index == max_rounds:
            break
        test_path = out / "hidden" / "test_draft.py"
        try:
            raw = model_fn(REPAIR_PROMPT.format(
                tests=test_path.read_text(encoding="utf-8")[:4000],
                output=run["output"][-4000:]))
        except Exception as exc:  # noqa: BLE001
            status = "model-error"
            break
        (out / f"DRAFT_REPAIR_{round_index}.txt").write_text(
            str(raw), encoding="utf-8")
        try:
            fixed = parse_repair_block(raw)
        except ValueError:
            continue
        test_path.write_text(fixed + "\n", encoding="utf-8")
    return {"out": str(out), "accepted": status == "base-fail",
            "status": status, "rounds": len(checks) - 1,
            "checks": checks}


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
    parser.add_argument("--refine", action="store_true")
    args = parser.parse_args(argv)
    if args.verify:
        report = verify_draft(Path(args.verify), Path(args.repo).resolve())
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["verdict"] == "ok" else 1
    if not args.spec or not args.url:
        parser.error("--spec and --url are required unless --verify is used")
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    model = lambda prompt: _http_model(prompt, args.url)
    if args.refine:
        result = refine_draft(
            model, spec, Path(args.repo).resolve(),
            Path(args.out) if args.out else None)
    else:
        result = author_gate(
            model, spec, Path(args.repo).resolve(),
            Path(args.out) if args.out else None)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
