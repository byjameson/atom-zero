# Restart checkpoint - 2026-12-14

The PC is being restarted. This file records the exact resume point.

## Completed

- **4.14.0 published** on PyPI, GitHub, Hugging Face, ModelScope.cn/.ai, the
  site, dev.to, X, LinkedIn, r/LLMDevs, r/LocalLLM. Links are in
  `docs/RELEASE_4.14.0_RECORD.md`.
- **Storage cleanup**: C: went from 2.88 GB to **16.39 GB free**. Details in
  `docs/STORAGE_2026-12-14.md`.
- **Cava Agent harness**: `research/cava_repo_agent.py`; synthetic two-file
  dev task passed **3/3 tests** in 5 model calls.
- **Self-maintenance pre-registration**:
  `docs/PREREG_CAVA_AGENT_SELFMAINT_V1.md` (six tasks, hidden tests,
  isolation, decision bands).
- **T1 task written**: issue `data/cava_selfmaint_v1/issues/t1_tools_describe.md`,
  hidden test `data/cava_selfmaint_v1/hidden/test_t1.py`.

## Interrupted by the restart

The Storage Box uploads of `scratch_corpus_v4` and `scratch_corpus_v5` were
stopped cleanly. Local files are intact. Remote partials (will be overwritten
by `sftp.put` on rerun):

- `scratch_corpus_v4/tokens.bin`: 706,740,224 bytes
- `scratch_corpus_v5/tokens.bin`: 683,737,088 bytes

Rerun after boot:

```powershell
python scripts/storage_box.py --upload data\scratch_corpus_v4 /atomzero-archive/2026-12-14/scratch_corpus_v4 --remove-local
python scripts/storage_box.py --upload data\scratch_corpus_v5 /atomzero-archive/2026-12-14/scratch_corpus_v5 --remove-local
```

Do not delete the two local `tokens.bin` files until the upload prints
`removed local` or the remote size equals 2,861,000,000+ bytes.

## Cava Agent gate - exact resume point

Base commit for the six isolated worktrees: **0cfa8bd** (the commit that adds
the pre-registration). Worktrees must not include the hidden-test directory
from later commits; the runner copies the tests in.

Done:

- T1 issue and hidden test.

Still to do:

1. T2 `agent_bridge.check_summary` - issue and hidden test.
2. T3 `CavaAgent.snapshot` + `ConversationMemory.counts` - issue and test.
3. T4 `sandbox.run_tests` `duration_seconds` + `ToolSession` propagation.
4. T5 `priority.due_tasks` + `CavaAgent.due_tasks`.
5. T6 `claims.export_claims(claims, path)`.
6. Runner `data/cava_selfmaint_v1/run_gate.py`:
   - `git worktree add --detach tmp/cava_gate/<task> 0cfa8bd`;
   - copy issue + hidden test into the worktree;
   - run `python research/cava_repo_agent.py ... --test-cmd
     "python -m pytest tests/test_cava_<task>.py -q"`;
   - record pass, calls, wall time, trace; remove the worktree.
7. Validate every hidden test against a reference implementation in a scratch
   worktree before the real run.
8. Run the six tasks once, record results in
   `docs/RESULT_CAVA_AGENT_SELFMAINT_V1.md`.

Known API facts for the remaining tests:

- `ConversationMemory.add_record(..., state="open")` for tasks; default
  `active` is invalid for tasks.
- Two observations (`"3. seed bitmeden yayınlama"`, `"artık
  yayınlayabilirsin"`) leave one **superseded** constraint and one active
  decision; `counts["constraint"] == {"total": 1, "active": 0}`.
- `claims.extract_claims` returns dicts with `claim_id`, `text`, `start`,
  `end`.
- `sandbox.run_tests` already returns `timed_out` and `elapsed_seconds`; the
  task adds the `duration_seconds` alias and propagates both fields through
  `research/structured_controller.py::ToolSession.run_tests`.
- `priority` already has `_due_bonus`; the task adds the public
  `due_tasks(records, now=None)` list.

## Model endpoint

- URL: `https://cant-actress-telecharger-solomon.trycloudflare.com/generate`
- Health: `GET /health` reports `Qwen/Qwen2.5-Coder-7B-Instruct`.
- After a PC restart, Chrome and the Colab tab close. The tunnel may stay up
  while the Colab runtime survives; check health first.
- If it is down, open
  `https://colab.research.google.com/github/byjameson/atom-zero/blob/main/kaggle/v58_7b_server_colab.ipynb`
  in the main Chrome, run all cells, and replace the URL with the new
  `trycloudflare.com` address.

## Working tree

Current branch `main`; latest commits before this checkpoint: `13d3abd`
(storage doc), `0cfa8bd` (Cava plan + prereg). T1 files are committed with this
checkpoint.
