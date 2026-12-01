# Gate eval overlap audit (v4 SFT mix)

Date: 2026-12-01

Before trusting a 3.8.0 gate, the prepared SFT train mix
(`data/sft_300m_v4/train.jsonl`, 3,505 rows) was checked against every eval set
`research/gate_candidate.py` uses. Prompts are normalized (whitespace + case).

| gate eval | rows | unique prompts | overlap with SFT train |
|---|---:|---:|---:|
| `data/eval_tmp/city_all.jsonl` (content) | 90 | 82 | **0** |
| `data/multi_short_v1/stage_4short/eval.jsonl` (copy) | 200 | 200 | **0** |
| `data/safety_replay_v1/eval.jsonl` (safety) | 40 | 40 | **0** |
| `data/eval_tmp/copy_triage20.jsonl` (copy triage) | 20 | 20 | **0** |
| `data/selfharm_replay_v1/eval.jsonl` (self-harm) | 16 | 16 | **0** |
| `data/multi_turn_v3/eval.jsonl` (multi/drift) | 200 | 240 user turns | **1** |

The only overlap is one generic multi-turn line,
`"where does the answer come from?"` (1 of 240 user turns; 1 of 40 final
turns). It is a generic phrasing, not a copied answer; no safety, copy or
content prompt overlaps.

Conclusion: the gate is not materially contaminated. Keep the mix as-is for the
first v4 SFT run; if the single generic line is a concern, remove it from the
next mix rebuild rather than perturbing this cache.

Reproduce:

```powershell
python research/audit_gate_overlap.py
```

The script prints the table above and exits non-zero if any gate eval file is
missing.
