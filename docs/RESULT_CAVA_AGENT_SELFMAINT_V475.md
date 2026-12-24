# RESULT: Cava Agent self-maintenance gate v475 - 0/1 FAIL

Status 2026-12-24: v475 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates44`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit attempts were rejected with `ValueError: region block must contain statements, not a full function/class` and `ValueError: edit produced no change` (diff_lines 16 recorded in the trace); hidden tests did not pass. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `dc82e97b` (package commit `19448952`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/chat_human.py:_tokens:lines:46:46`.
  Contract: dotted-I/combining-dot text must fold to ASCII 'i' tokens, non-str text must be normalized (None/0 -> empty, truthy -> str), and ascii/empty/len/punctuation/retrieve controls stay unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v475/hidden/test_t1.py` (base 6 failed/4 passed; fixed 10 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates44` / `zesty-hawk-13` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 111.9 s; model calls 4, edit steps 2, errors
  `["ValueError: region block must contain statements, not a full function/class", "ValueError: edit produced no change"]`,
  diff_lines 16.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/chat_human.py`
  (`turkish_lower(text or "")` before the ASCII regex); hidden tests placed
  in new separate file
  `tests/test_chat_human_tokens_turkish_dotted_i_fold.py`.
- Targeted tests: chat_human pattern group (12 existing + 10 hidden)
  **108 passed**.
- Real-issue tally after v475: **217/450**.

Artifacts: `data/cava_selfmaint_v475/results/`; session summary `tmp/unattended_v472_475.json` (2/4 PASS, wall 468.9 s, stopped_reason `completed`).
