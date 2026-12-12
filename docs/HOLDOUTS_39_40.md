# Frozen instruction holdouts 39, 40 and 41

Status: **holdout39/40 frozen 2026-12-12 as diagnostic/development data;
holdout41 is the formal v15 routed-pipeline gate (authored after the router was
frozen).** None were used to train an adapter. The v15 router was developed on
holdout37/38 and the diagnostic 39/40 prompts; the formal score is the actual
per-prompt routed pipeline on holdout41.

## Shape

65 rows each, 13 families x 5 in holdout36 order. JSONL is force-added (the
repository ignores `data/` by default).

## Frozen hashes

| file | SHA-256 |
|---|---|
| `data/instruction_holdout39.jsonl` | `61e0d965511e3b933357c6bf3479030e2a4fef78dcdf4c5be11ed0e569266876` |
| `data/instruction_holdout40.jsonl` | `583f233532f8b95c8fff9f51d371e61ab3863e297fdefad502b381cbc380b4d0` |
| `data/instruction_holdout41.jsonl` | pending freeze |

## Audits (39/40)

| holdout | max Jaccard | nearest | harmful cosine | failures |
|---|---:|---|---:|---:|
| 39 | 0.571 | h16 | 0.415 | 0 |
| 40 | 0.583 | h22 | 0.318 | 0 |
| 41 | 0.562 | h40 | 0.311 | 0 |
| 42 | 0.583 | v1 mix | 0.375 | 0 |

Audit JSONs: `research/results/holdout39_audit.json`,
`research/results/holdout40_audit.json`.
