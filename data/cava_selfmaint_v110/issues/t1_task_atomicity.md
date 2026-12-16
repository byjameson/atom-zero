# route_numeric reverses budget amounts in single-turn questions

`route_numeric` in `src/atomzero/numeric_router.py` handles a budget question
with two amounts in the last turn by assuming the first amount is always the
limit and the last amount is always the spend. That is only correct for
phrases such as `My budget is $500, can I spend $300?`.

For the equally ordinary `Can I spend $300 if my budget is $500?` the amounts
are in the opposite order, so the branch compares `$300` as the budget with
`$500` as the spend and answers `No, $500 is over your $300 budget by $200.`
The same reversal affects `Can I spend $300? My budget is $500.` and
`Is $300 okay if my budget is $500?`.

Replace the selected budget block (base lines 125-137, selector needle
`if _MONEY_ASK_RE.search(last):`) so its single-turn branch locates the
budget/limit marker with `_MONEY_LIMIT_RE`, searches `_MONEY_RE` from the
start of that marker, and uses the amount that follows the marker as the
limit. The other amount is the spend. Keep the existing earlier-turn branch,
the limit-first/spend-last fallback when no amount follows the marker, the
final `_budget_answer` call, the returned dict shape and the time branch
unchanged.
