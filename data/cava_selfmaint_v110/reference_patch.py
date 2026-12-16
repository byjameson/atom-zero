"""Reference fix for prepared budget amount ordering."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    if _MONEY_ASK_RE.search(last):
        limit = None
        spend = None
        earlier_money = _MONEY_RE.findall(earlier)
        last_money = _MONEY_RE.findall(last)
        if earlier_money and _MONEY_LIMIT_RE.search(earlier) and last_money:
            limit = _amount(earlier_money[-1])
            spend = _amount(last_money[-1])
        elif len(last_money) >= 2 and _MONEY_LIMIT_RE.search(last):
            limit = _amount(last_money[0])
            spend = _amount(last_money[-1])
        if limit is not None and spend is not None:
            return _budget_answer(limit, spend)
"""

NEW = """    if _MONEY_ASK_RE.search(last):
        limit = None
        spend = None
        earlier_money = _MONEY_RE.findall(earlier)
        last_money = _MONEY_RE.findall(last)
        if earlier_money and _MONEY_LIMIT_RE.search(earlier) and last_money:
            limit = _amount(earlier_money[-1])
            spend = _amount(last_money[-1])
        elif len(last_money) >= 2 and _MONEY_LIMIT_RE.search(last):
            marker = _MONEY_LIMIT_RE.search(last)
            after = _MONEY_RE.search(last, marker.start())
            if after is not None:
                limit = _amount(after.group(1))
                spend = _amount(last_money[-1]
                                if last_money[0] == after.group(1)
                                else last_money[0])
            else:
                limit = _amount(last_money[0])
                spend = _amount(last_money[-1])
        if limit is not None and spend is not None:
            return _budget_answer(limit, spend)
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/numeric_router.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: route_numeric budget block")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: route_numeric budget block")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("numeric_router_budget_amount_order reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
