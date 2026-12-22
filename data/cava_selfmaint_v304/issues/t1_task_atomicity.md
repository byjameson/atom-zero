# format_router._arith partially matches longer integers and decimal fractions

In `src/atomzero/format_router.py`, `_EXPR` has no operand boundaries, so `_arith` matches a suffix of a longer integer or fractional tail of a decimal: `12345678901 plus 1` returns `345678902`, `10000000000 times 2` returns `0`, `1.5 plus 2` returns `7`, `2 plus 3.5` returns `5` instead of leaving the reply unchanged.

`_arith` must reject a candidate whose matched span is adjacent to a digit or decimal point on the left/right (while allowing a sentence-ending period after the right operand), keeping the existing longer-expression guard and all valid arithmetic behavior.
