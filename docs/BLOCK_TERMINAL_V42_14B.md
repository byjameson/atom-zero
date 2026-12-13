# BLOCK: 14B-AWQ teacher on Kaggle (transformers 5 incompatibility)

The v42 multi-line teacher batch was intended to run
`Qwen/Qwen2.5-Coder-14B-Instruct-AWQ` on a free Kaggle T4, with a 7B nf4
fallback.

## Attempts

| version | primary load | result |
|---|---|---|
| v1 | `autoawq` install + 14B-AWQ | **ImportError**: transformers 5.x requires `gptqmodel` for AWQ; fell back to 7B |
| v2 | `pip install gptqmodel` + 14B-AWQ | pip resolver changed shared dependencies; 14B still failed and **the 7B fallback failed too** (`ImportError`); 0 transcripts |

v1 produced the only usable data: **3/12 passed** on the multi-line v42 tasks,
all with one-line `sed` edits; no heredoc was used. The 7B teacher can pass
tasks even when the reference fix adds 4-14 lines, by replacing a single
`return` with a list comprehension. So these tasks do not force multi-line
rewrites either.

## Decision

- 14B-AWQ is blocked on Kaggle's transformers 5.20 image; do not spend more
  quota on it without a pinned, isolated environment (e.g. a custom Kaggle
  image with transformers 4.x).
- The usable v42 signal is the 7B-fallback data already committed under
  `data/terminal_tool_v42/attempts/kaggle7b_fallback/` (3 verified passes).
- The Kaggle lane stays available for a **7B multi-attempt** collection or an
  isolated 14B image later; the local/Colab lanes continue.

No Terminal-Bench or release claim is affected by this blocker.
