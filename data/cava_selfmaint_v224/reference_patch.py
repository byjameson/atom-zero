"""Reference fix for evaluation.archive_report boolean ok validation.

Target: src/atomzero/evaluation.py:archive_report (top-level function),
complete function lines 169:210 at HEAD 170ff509 / 69aadd5b.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''def archive_report(report: dict, now=None) -> dict:
    """Build a content-free archive entry from an evaluation report."""
    if not isinstance(report, dict) or not isinstance(report.get("checks"), list):
        raise ValueError("report.checks must be a list")
    checks = []
    for index, item in enumerate(report["checks"]):
        if not isinstance(item, dict):
            raise ValueError(f"report.checks[{index}] must be a mapping")
        checks.append({
            "name": str(item.get("name") or ""),
            "kind": str(item.get("kind") or ""),
            "status": str(item.get("status") or ""),
            "ok": bool(item.get("ok")),
            "duration_ms": int(item.get("duration_ms") or 0),
        })
    summary = report.get("summary") if isinstance(
        report.get("summary"), dict) else {}
    material = json.dumps({
        "method": report.get("method", ""),
        "checks": checks,
        "summary": summary,
    }, sort_keys=True, separators=(",", ":"))
    gate_id = hashlib.sha256(material.encode("utf-8")).hexdigest()[:16]
    moment = now or datetime.now(timezone.utc)
    if isinstance(moment, datetime):
        at = moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    else:
        at = str(moment)
    return {
        "version": 1,
        "at": at,
        "gate_id": gate_id,
        "ok": bool(report.get("ok")),
        "total": int(summary.get("total", len(checks))),
        "passed": int(summary.get(
            "passed", sum(1 for check in checks if check["ok"]))),
        "failed": int(summary.get(
            "failed", sum(1 for check in checks if not check["ok"]))),
        "manual_required": int(summary.get("manual_required", 0)),
        "method": str(report.get("method", ""))[:80],
        "checks": checks,
    }
'''

NEW_BLOCK = '''def archive_report(report: dict, now=None) -> dict:
    """Build a content-free archive entry from an evaluation report."""
    if not isinstance(report, dict) or not isinstance(report.get("checks"), list):
        raise ValueError("report.checks must be a list")
    report_ok = report.get("ok", False)
    if not isinstance(report_ok, bool):
        raise ValueError("report.ok must be a boolean")
    checks = []
    for index, item in enumerate(report["checks"]):
        if not isinstance(item, dict):
            raise ValueError(f"report.checks[{index}] must be a mapping")
        check_ok = item.get("ok", False)
        if not isinstance(check_ok, bool):
            raise ValueError(
                f"report.checks[{index}].ok must be a boolean")
        checks.append({
            "name": str(item.get("name") or ""),
            "kind": str(item.get("kind") or ""),
            "status": str(item.get("status") or ""),
            "ok": check_ok,
            "duration_ms": int(item.get("duration_ms") or 0),
        })
    summary = report.get("summary") if isinstance(
        report.get("summary"), dict) else {}
    material = json.dumps({
        "method": report.get("method", ""),
        "checks": checks,
        "summary": summary,
    }, sort_keys=True, separators=(",", ":"))
    gate_id = hashlib.sha256(material.encode("utf-8")).hexdigest()[:16]
    moment = now or datetime.now(timezone.utc)
    if isinstance(moment, datetime):
        at = moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    else:
        at = str(moment)
    return {
        "version": 1,
        "at": at,
        "gate_id": gate_id,
        "ok": report_ok,
        "total": int(summary.get("total", len(checks))),
        "passed": int(summary.get(
            "passed", sum(1 for check in checks if check["ok"]))),
        "failed": int(summary.get(
            "failed", sum(1 for check in checks if not check["ok"]))),
        "manual_required": int(summary.get("manual_required", 0)),
        "method": str(report.get("method", ""))[:80],
        "checks": checks,
    }
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/evaluation.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: archive_report")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: archive_report")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("evaluation archive_report ok boolean fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
