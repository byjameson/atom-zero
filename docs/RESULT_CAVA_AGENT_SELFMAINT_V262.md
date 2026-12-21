# RESULT: Cava Agent self-maintenance gate v262 - 0/1

Status 2026-12-22: v262 failed **0/1** in the bounded unattended session on the
live Colab T4 endpoint exposed through a Cloudflare quick tunnel. The first
model edit compared the first `_KILL_BENIGN.search(value)` start against
`pattern.search(value).start()`, reaching 9 passed / 1 failed (the unrelated
benign-prefix kill request case stayed wrong); repair 1 flipped the comparison
to `!=` and regressed to 6 passed / 4 failed; repair 2 returned to the first
variant (9 passed / 1 failed) and final hidden stayed 9 passed / 1 failed. The
real reference fix is applied to the product. No capability claim follows.

- Base commit: `b58c7ce2` (package commit `98fd63d4`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4 failed / 6 passed,
  reference hidden 10 passed, selector resolved `(259, 269)` 11 lines, targeted
  `tests/test_safety.py` 86 passed).
- Selector: `--replace-region
  src/atomzero/safety.py:SafetyFilter.check:lines:259:269` (violence loop).
  Contract: `safety.SafetyFilter.check` must only exempt a violence-pattern
  match when the benign `how to kill <process/time/...>` phrase starts at that
  same match, so an unrelated benign phrase cannot suppress a harmful match,
  while preserving benign process/time exemptions, direct violence refusals,
  `filter_reply`, and all other categories.
- Hidden tests: 10 collected tests in
  `data/cava_selfmaint_v262/hidden/test_t1.py` (benign process must not hide
  later kill/murder/stab/attack requests; benign process/time/direct
  refusals/bomb/benign reporting/other-category controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://unlock-cage-ste-reduces.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 157.5 s; wall 174.4 s (run summary 182.0 s); model calls 4,
  edit steps 1, `diff_lines: 18`, errors `[]`.
- Trace: baseline `6 passed, 4 failed`; plan; edit compared
  `_KILL_BENIGN.search(value)` start to first match start -> `9 passed / 1
  failed`; repair `!=` -> `6 passed / 4 failed`; repair returned to first
  variant -> `9 passed / 1 failed`; final false.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (per-match `pattern.finditer(value)` with
  `_KILL_BENIGN.search(value, match.start())` anchored at the same match) is
  applied to `src/atomzero/safety.py`; hidden tests placed in NEW separate file
  `tests/test_safety_benign_kill_bypass.py`; targeted
  `tests/test_safety.py tests/test_safety_benign_kill_bypass.py` **96 passed**
  (10 hidden).
- Real-issue tally after v262: **116/240** (v261 116/239, v262 0/1).

Artifacts: `data/cava_selfmaint_v262/results/`.
