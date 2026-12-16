# AnswerabilityGate refuses even when it is disabled

`AnswerabilityGate.evaluate` in `src/atomzero/answerability.py` computes
`refused` as `self.mode == "enforce" and probability < self.threshold`
regardless of whether the gate is actually enabled. The constructor sets
`enabled=False` and returns early when the mode is `off`, when no profile is
configured, or when the profile fails to load; `probability()` then returns
0.0. With `mode="enforce"` and no profile, `evaluate()` therefore reports
`applied: false` but `refused: true` with reason `below_threshold`, and the
caller may refuse an answer based on a gate that never ran.

Replace the selected `return { ... }` statement so that a disabled gate
reports `applied=False`, `refused=False` and the gate's own reason
(`disabled`, `no_profile`, `invalid_profile: ...`), while an enabled gate
keeps the existing `below_threshold` / `above_threshold` reason and the
enforce-mode refusal rule. Keep the returned keys and rounding unchanged.
