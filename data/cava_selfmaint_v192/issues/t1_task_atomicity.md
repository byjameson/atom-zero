# agent_runtime.calculate bypasses result bounds for literals/unary values and returns complex results

In `src/atomzero/agent_runtime.py`, `_eval_math` enforces
`abs(value) > 10**12` only inside the `ast.BinOp` branch (and exponent limits
only for `ast.Pow`). `ast.Constant` and `ast.UnaryOp` return values with no
bound, and `calculate` stringifies the final value without validation. Bare,
parenthesized, or unary huge literals such as `"9"*13`, `"-" + "9"*13`,
`"+" + "9"*13`, or `"(" + "9"*13 + ")"` therefore return oversized integers
instead of raising `ValueError("result is too large")`. `math_query` accepts
`what is -9999999999999?` because `-` satisfies its operator check, so the
bug is reachable through `AgentSession.chat` as well as direct `calculate`.
Fractional powers with negative bases also leak a Python complex result:
`calculate("(-1) ** 0.5")` returns `"(6.123233995736766e-17+1j)"` instead of
rejecting a non-real result.

Validate the evaluated value in `calculate` before stringifying: reject
non-real/complex results and any result whose magnitude exceeds `10**12`
(including bare literals and unary expressions), while preserving valid
arithmetic, equality at the `10**12` boundary, existing `9 ** 9 ** 9`
rejection, and `1 / 0` raising `ZeroDivisionError`.
