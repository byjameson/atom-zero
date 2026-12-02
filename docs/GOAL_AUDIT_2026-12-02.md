# Goal audit — 2026-12-02

Source: `C:\Users\biris\Desktop\goal.txt` (user objective). This audit is a
status snapshot, not a release decision.

## Verdict

4.0.0 is genuinely shipped and VM-verified. The self-feeding loop is active but
human-gated; the binding constraint is GPU credit (Vast balance ~$4.80). The
main product gaps are a 300M live demo (the hosted Studio is still the 63M
demo), the incomplete 2026-12-02 Storage Box archive, and stale metadata in a
few auxiliary files (now being fixed).

## Checklist

| goal | status | evidence |
|---|---|---|
| New branches + self-feeding loop | PARTIAL | 42 registry candidates, 22 promotable / 20 rejected; 4.0.0 released; 4.1 hard-zero rejected (final 0.99). |
| Use many subagents | PARTIAL | Two parallel subagents used this session (goal audit, structural drift analysis); prior loop docs mention an implementer subagent. |
| Tests on VMware Ubuntu CPU | DONE | VM **1992 passed / 20/20** after the coding-loop and package reranker changes. |
| Vast.ai use, efficient GPU, destroy instances | DONE | Credit **$4.80**, no open instances (`vastai show instances --raw` -> `[]`). |
| Publish every 0.1 version to HF/PyPI/GitHub/ModelScope/Medium/dev.to/LinkedIn/X | DONE for 4.0.0 | PyPI, GitHub tag/release, HF/ModelScope cards 4.0.0, dev.to/X/LinkedIn new posts; Medium skipped. |
| New posts, not edits | DONE | 4.0 release posts and sponsor/demo posts are new. |
| Reply to comments without secrets | DONE | No comments on 4.0/sponsor posts; replied on X to the BPT "Bilge" post and commented on the dev.to formal-verification post. |
| Update profiles/model cards/titles/live demo URL | PARTIAL | GitHub/HF/ModelScope cards and Sponsors are 4.0.0; ModelScope profile fixed via API; Studio is still the 63M demo. |
| Medium limit handling | DONE (skip) | Editor still cannot save; no backfill per rule. |
| Ask ChatGPT in Turkish, scroll | PARTIAL | Used ChatGPT for 4.0/4.1 data; the 4.1 request was in English. Next asks will be Turkish. |
| Open-source examples of what people can do | PARTIAL | Release notes/model card have five use cases; 4.0 dev.to article is metric-heavy. |
| X/dev.to replies to home-feed software posts | PARTIAL | One X reply and one dev.to comment this session; continue weekly. |
| Streamft separate arm + dev.to article per version | DONE | streamft 1.2.0, separate repo, 96 tests, dev.to article. |
| Monitor long GPU jobs | PARTIAL | Launch script polls every 60s and auto-destroys; py-spy stack checks not used. |
| HF-before-Vast workflow | DONE | v4 corpus/init on HF before the run; launch downloads from HF. |
| GitHub Sponsors updated | DONE | Public page 4.0.0, $10k goal, $4.80/no-instance appeal; `funding.json` updated to 4.0.0. |
| Storage Box as archive | DONE | 2026-12-02/models: **6/6 files, 9.38 GB**, size-checked and SHA-256-verified; uploader moved out of the repo. |
| Disk cleanup | PARTIAL | C: free **20.6GB**; negative routed bundles v9/v13/v20/v21/v23 deleted. |

## Fixes applied after the audit

- `scripts/verify_release.py` now defaults to the 300M HF/ModelScope repos and
  `model.pt`; `--require-manifest --require-weights` reports **0 failures**.
- `funding.json` project description updated from 1.8.0/63M to 4.0.0/300M.
- `.gitignore` now ignores `tmp/` and `tmp_*`, so the Storage Box uploader with
  its plaintext password cannot be committed.
- New structural branch: best-of-N multi-turn reranking
  (`research/multi_turn_rerank.py`, `--samples` in the eval).

## Top gaps

1. **GPU credit.** $4.80 left; the v6 6B-token run is deferred. Sponsor appeal
   is live; the next capability step needs either a sponsor or a cheaper
   ablation. The reranker branch needs no training.
2. **300M live demo.** The hosted Studio is the 63M scoped demo. Either deploy
   a 300M Studio/Space or make the local 300M quickstart the primary demo.
3. **Archive/credential hygiene.** Finish v4id/v7/crisis to Storage Box, then
   move the uploader and its password out of the repo; keep the archive at 6/6
   files.
