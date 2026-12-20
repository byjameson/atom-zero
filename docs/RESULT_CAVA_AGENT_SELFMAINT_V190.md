# RESULT: Cava Agent self-maintenance gate v190 - 1/1

Status 2026-12-20: v190 **passed 1/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model
returned a valid `_packet` replacement on its first edit and all hidden tests
passed. Per consumed-gate protocol the reference fix and hidden tests are
applied to the product; no broader capability claim follows.

- Base commit: `5b489398` (package commit `7f4a3590`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4 failed / 2 passed,
  reference hidden 6 passed, targeted `tests/test_agent_runner.py` 46 passed).
- Selector: `--replace src/atomzero/agent_runner.py:_packet` (contract:
  `_packet` must reject empty/blank or `~`-prefixed `allowed_files` entries as
  `RunnerError` before repository/worktree work including `prepare` and CLI,
  while preserving valid relative paths with spaces and existing `Path`
  serialization failure behavior).
- Hidden tests: 6 collected tests in `data/cava_selfmaint_v190/hidden/test_t1.py`
  (parametrized empty/blank/tilde rejection; prepare rejects before repo or
  worktree; CLI prepare reports bad allowed file exit 2; valid paths and
  parent-escape control).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://titten-eminem-aged-proceed.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 117.5 s; model calls 2, edit steps 1, `diff_lines: 16`,
  errors `[]`.
- Trace: baseline `2 passed, 4 failed`; plan; model returned a complete
  fenced `_packet` replacement; edit passed (`passed: True`) and hidden tests
  6/6 passed on the first attempt.
- Decision: record **1/1**; task consumed.
- Product fix: the reference fix (explicit blank check before
  `Path(...)`, then `_repository_relative(str(value), "allowed file")` for
  `~`/absolute/`..` guards) is applied to `src/atomzero/agent_runner.py`; the
  hidden tests are added to `tests/test_agent_runner.py` (52 passed).
- Real-issue tally after v190: **93/168** (v189 92/167, v190 1/1).

Artifacts: `data/cava_selfmaint_v190/results/`.
