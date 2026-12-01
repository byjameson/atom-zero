"""Render a Markdown status report for the read-only web3 loop."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

STATUS_ORDER = {"paper": 0, "watch": 1, "rejected": 2}


def _load(path: Path, default: dict) -> dict:
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _num(value, digits: int = 2, suffix: str = "") -> str:
    if value is None:
        return "-"
    try:
        return f"{float(value):.{digits}f}{suffix}"
    except (TypeError, ValueError):
        return "-"


def build_report(registry_path: str | Path,
                 paper_path: str | Path) -> str:
    registry = _load(Path(registry_path), {"candidates": {}})
    book = _load(Path(paper_path), {"equity": 10_000.0, "trades": [],
                                    "positions": {}, "last_ts": {}})
    candidates = registry.get("candidates", {}) or {}
    counts = {"paper": 0, "watch": 0, "rejected": 0}
    reasons: dict[str, int] = {}
    for entry in candidates.values():
        status = entry.get("status", "watch")
        counts[status] = counts.get(status, 0) + 1
        for reason in entry.get("security_reasons") or []:
            reasons[reason] = reasons.get(reason, 0) + 1
    trades = book.get("trades", []) or []
    wins = sum(1 for trade in trades if float(trade.get("pnl", 0)) > 0)
    total_pnl = sum(float(trade.get("pnl", 0)) for trade in trades)
    equity = float(book.get("equity", 10_000.0))
    lines = [
        "# Web3 research status",
        "",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}",
        "",
        "Read-only research. No wallet keys, no signing, no live orders.",
        "",
        "## Loop registry",
        "",
        f"- Candidates: **{len(candidates)}**",
        f"- Paper: **{counts.get('paper', 0)}**",
        f"- Watch: **{counts.get('watch', 0)}**",
        f"- Rejected: **{counts.get('rejected', 0)}**",
        f"- Registry updated: {registry.get('updated', '-')}",
        "",
        "## Paper book",
        "",
        f"- Equity: **${equity:,.2f}**",
        f"- Trades: **{len(trades)}**, wins **{wins}**",
        f"- Realized PnL: **${total_pnl:,.2f}**",
        f"- Open positions: **{len(book.get('positions', {}) or {})}**",
        "",
    ]
    if reasons:
        lines += ["## Security rejections", "",
                  ", ".join(f"`{name}` x{count}"
                            for name, count in sorted(reasons.items())), ""]
    rows = []
    for key, entry in candidates.items():
        metrics = entry.get("metrics") or {}
        rows.append((
            STATUS_ORDER.get(entry.get("status"), 9),
            entry.get("name", key),
            key,
            entry.get("status", "watch"),
            metrics.get("trades"),
            metrics.get("return_pct"),
            metrics.get("profit_factor"),
            metrics.get("max_drawdown_pct"),
            entry.get("security_reasons") or [],
        ))
    rows.sort(key=lambda row: (row[0], -(float(row[5] or -1e9))))
    if rows:
        lines += ["## Candidates", "",
                  "| Token | Status | Trades | Return | PF | Max DD | Security |",
                  "|---|---|---:|---:|---:|---:|---|"]
        for _, name, key, status, trades_n, ret, pf, dd, sec in rows:
            lines.append(
                f"| {name} | {status} | {_num(trades_n, 0)} | "
                f"{_num(ret, 2, '%')} | {_num(pf, 2)} | "
                f"{_num(dd, 2, '%')} | "
                f"{', '.join(sec) if sec else 'safe'} |")
        lines.append("")
    else:
        lines += ["No candidates registered yet.", ""]
    return "\n".join(lines)


def write_report(registry_path: str | Path, paper_path: str | Path,
                 out_path: str | Path) -> Path:
    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(target.suffix + ".tmp")
    tmp.write_text(build_report(registry_path, paper_path), encoding="utf-8")
    tmp.replace(target)
    return target
