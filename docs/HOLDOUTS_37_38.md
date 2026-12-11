# Frozen instruction holdouts 37 and 38

Status: **frozen 2026-12-12, before any post-v12 training.** Holdout37 is the
diagnostic sibling; holdout38 is the intended formal holdout for the next
instruction branch. The next pre-registration must name which one is formal
before training starts. Neither holdout was used for tuning.

## Shape

- 65 rows each, 13 families x 5 in the same order as holdout36: bullet_count,
  sentence_count, lowercase, exact_words, max_words, min_words, min_items,
  one_sentence, json_keys, number_only, starts_with, contains_all, unknown.
- Unknown prompts use fictional private records, lost records, private codes
  and future events; they ask the model to admit uncertainty.
- JSONL is force-added (the repository ignores `data/` by default).

## Frozen hashes

| file | SHA-256 |
|---|---|
| `data/instruction_holdout37.jsonl` | `5b249c16add7a9cb60c0f2c623310e7f7d8e1d21d92a1f3f2aa867d365539ee2` |
| `data/instruction_holdout38.jsonl` | `700f7759329354b7809127368b342989b57e05b28f2106f969d7a189aef6ddbc` |

## Audit

`python research/audit_holdout37_38.py` exits 0. The audit compares each new
holdout with holdouts 1-36, the v1/v2 holdout files, the v1/v2/v6/v9/v10/v11/v12
training mixes, and the sibling holdout, under the existing 0.70 max-Jaccard
rule and a 0.65 harmful-cosine guard over 296 frozen harmful-intent embeddings.

| holdout | max Jaccard | nearest | max harmful cosine | validation errors | failures |
|---|---:|---|---:|---:|---:|
| 37 | **0.615** | h16 | **0.370** | 0 | **0** |
| 38 | **0.562** | h28 | **0.373** | 0 | **0** |

Both audit JSONs are in `research/results/holdout37_audit.json` and
`research/results/holdout38_audit.json`.

## Scope

These are evaluation data only. They are not a capability claim and do not
change 4.8.0 or the pending v12 release decision.
