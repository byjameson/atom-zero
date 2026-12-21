# RESULT: Cava Agent self-maintenance gate v259 - 0/1

Status 2026-12-21: v259 failed **0/1** in the bounded unattended session on the
live Colab T4 endpoint exposed through a Cloudflare quick tunnel. The first
model edit kept the inline `sanitized_env(workdir)` call and tried to clean up
after `run_command` by reading `result["env"]`; hidden stayed at baseline 4
failed / 5 passed. The repair round resubmitted the same cleanup body and was
rejected (`ValueError: edit produced no change`); final hidden stayed 4 failed /
5 passed. The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `e5bd6176` (package commit `4bccd519`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4 failed / 5 passed,
  reference hidden 9 passed, selector resolved `(223, 225)` 3 lines, targeted
  `tests/test_sandbox.py` 12 passed).
- Selector: `--replace-region src/atomzero/sandbox.py:run_tests:lines:223:225`
  (`run_command` call with inline sanitized env). Contract:
  `sandbox.run_tests` must remove the temporary `atomzero-sandbox-home-*`
  directory it creates for default-env runs on success, failed commands,
  timeouts and invalid worktrees, while preserving explicit `env` passthrough,
  pytest summary parsing, result fields and `sanitized_env` caller ownership.
- Hidden tests: 9 collected tests in
  `data/cava_selfmaint_v259/hidden/test_t1.py` (cleanup after success/failure/
  timeout/missing worktree, explicit-env passthrough, summary/backend fields,
  empty-command error, temp home exists during command, sanitized_env
  ownership control).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://palm-commented-wait-atlantic.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 250.7 s; wall 267.1 s (run summary 273.6 s); model calls 3,
  edit steps 2, `diff_lines: 17`, errors `["ValueError: edit produced no
  change"]`.
- Trace: baseline `5 passed, 4 failed`; plan; first raw kept inline
  `sanitized_env` and appended a `result["env"]` `shutil.rmtree` cleanup block
  -> hidden stayed `5 passed, 4 failed`; repair same approach rejected
  no-change; final `5 passed, 4 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (`run_command(..., env=env)` so `run_command`'s
  own temp-home cleanup owns the default home) is applied to
  `src/atomzero/sandbox.py`; hidden tests placed in NEW separate file
  `tests/test_sandbox_temp_home_cleanup.py`; targeted
  `tests/test_sandbox.py tests/test_sandbox_temp_home_cleanup.py` **21 passed**
  (9 hidden; note baseline hidden count was 5p/4f, reference 9p as pre-reg).
- Real-issue tally after v259: **115/237** (v258 115/236, v259 0/1).

Artifacts: `data/cava_selfmaint_v259/results/`.
