# RESULT: Cava Agent self-maintenance gate v265 - 0/1

Status 2026-12-22: v265 failed **0/1** in the bounded unattended session on the
live Colab T4 endpoint exposed through a Cloudflare quick tunnel. The first edit
added empty/conflicted/insufficient/no_sources/verified checks but omitted the
weak/unsupported guard for `no_sources`, reaching 9 passed / 5 failed; the first
repair also reintroduced the local `status/reason/verified` extraction and
reached 13 passed / 1 failed (remaining failure:
`test_no_sources_rejects_weak_claim`); the second repair resubmitted the same
body and was rejected (`ValueError: edit produced no change`); final hidden
stayed 13 passed / 1 failed. The real reference fix is applied to the product.
No capability claim follows.

- Base commit: `9b66358d` (package commit `f3660b64`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 8 failed / 6 passed,
  reference hidden 14 passed, selector resolved `(227, 233)` 7 lines, targeted
  `tests/test_teacher_verification.py` 42 passed).
- Selector: `--replace-region
  src/atomzero/teacher_verification.py:_validated_result:lines:227:233`
  (counts/verified status checks). Contract:
  `teacher_verification._validated_result` must reject internally inconsistent
  result shapes before `verification_event` builds an event: `empty` must have
  zero claims/conflicts/sources, `conflicted` must have at least one conflict
  and claim, `unverified`/`insufficient_support` must have a weak or
  unsupported claim, `unverified`/`no_sources` must have supported claims with
  zero sources, and `verified` must have at least one claim, while preserving
  every shape `verify_answer` actually produces.
- Hidden tests: 14 collected tests in
  `data/cava_selfmaint_v265/hidden/test_t1.py` (inconsistent empty/conflicted/
  insufficient/no_sources/verified results and valid/control result shapes).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://unlock-cage-ste-reduces.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 273.8 s; wall 291.1 s (run summary 293.0 s); model calls 4,
  edit steps 2, `diff_lines: 30`, errors `["ValueError: edit produced no
  change"]`.
- Trace: baseline `6 passed, 8 failed`; plan; edit `9 passed / 5 failed`;
  repair `13 passed / 1 failed` (`test_no_sources_rejects_weak_claim`);
  repeated repair rejected no-change; final `13 passed / 1 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (all five status shape guards including
  weak/unsupported exclusion for no_sources) applied to
  `src/atomzero/teacher_verification.py`; hidden tests placed in NEW separate
  file `tests/test_teacher_event_status_validation.py`; targeted
  `tests/test_teacher_verification.py tests/test_teacher_event_status_validation.py`
  **56 passed** (14 hidden).
- Real-issue tally after v265: **117/243** (v264 117/242, v265 0/1).

Artifacts: `data/cava_selfmaint_v265/results/`.
