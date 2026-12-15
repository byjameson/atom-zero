# RESULT: Cava Agent self-maintenance gate v16 - 0/1

Status 2026-12-15: the pre-registered v16 real-issue gate observed **0/1**, the
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V16.md`). The hidden tests
failed 3/4 on the base and passed 4/4 with the reference fix; product
doc-memory tests passed 34/34. The 14B model produced a partial edit (the
1280-token budget avoided truncation) that missed the early branch and broke
the truncation split. No capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `ea031409`; one detached worktree under `tmp/cava_gate_v16/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=1280`,
  `--replace`, contract/shape guards.
- Model: Qwen2.5-Coder-14B-Instruct, 4-bit NF4, temperature 0, fresh pinggy
  tunnel; preflight returned `OK`.
- Reference proof: hidden tests **3 failed, 1 passed** on the base;
  **4 passed** after `reference_patch.py`; `tests/test_doc_memory.py`
  **34 passed**.
- Wall time: **530.6 s**; model calls: 4; one run only.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V16-T1 extractive summary char budget | fail | 4 | 520.0 s | partial edit; early branch unchanged; mid-sentence split |

The applied edit:

- changed `STOPWORDS` to `TURKISH_STOPWORDS` (unrelated behavior change);
- left the `len(sentences) <= max_sentences` return untouched;
- changed only the final return to `summary[:max_chars].rsplit(' ', 1)[0]`,
  cutting a sentence mid-word, then filtered sentences by substring.

Hidden tests failed on the untouched early branch and on
`text == " ".join(sentences)`. The repair returned the same body
(`function body unchanged`).

## Interpretation

- The 1280-token budget fixed the v15 truncation problem: the edit applied and
  passed shape validation.
- The failure is now logic/coverage: the model edited one branch and missed
  the sibling branch with the same bug, and introduced an unrelated stopword
  change.
- Real-issue tally is now **5/11**.

## Decision

- Record 0/1 as the v16 result; no capability/ASI claim.
- Do not reuse this task after changing the agent/model.
- Next: require both return branches to be covered (task graph / hidden test
  already shows both; add explicit branch coverage contract per function), and
  add a no-collateral-change guard for unrelated constants.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v16/results/summary.json`
- `data/cava_selfmaint_v16/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v16/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v16/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v16/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v16/run_gate.py`
