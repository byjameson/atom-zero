# fit_isotonic crashes on NumPy array inputs with an ambiguous truth value

`fit_isotonic` in `src/atomzero/calibrate.py` checks emptiness with
`if not scores:` after `len(scores) != len(labels)`. `metrics` and
`threshold_report` materialize their inputs to lists and accept NumPy arrays,
and numpy is declared as a dependency, but for a multi-element NumPy array
`not scores` raises `ValueError: The truth value of an array with more than
one element is ambiguous`, which also reaches `calibrate`.

Use a length check instead of truthiness for the empty guard, so NumPy array
inputs work through `fit_isotonic` and `calibrate`; empty input must still
raise `ValueError`.
