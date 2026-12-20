# defect_scan.duplicate_dict_keys misses unary-plus and tuple constant keys

In `src/atomzero/defect_scan.py`, `duplicate_dict_keys` extracts literal
dict keys but misses some Python-accepted constant keys: `{+1: "a", 1: "b"}`,
`{+1.5: ..., 1.5: ...}`, `{(1, 2): ..., (1, 2): ...}` and nested/negative
constant tuples are not reported, because the key evaluator only handles a
subset of constant expressions instead of all literal constants (including
unary plus/minus numbers and constant/nested tuples).

Recognize all literal constant keys Python accepts (unary plus/minus numbers
and constant/nested tuples) while ignoring computed/unhashable keys and
preserving existing negative/None-key findings.
