# Endpoint status - 2026-12-14 (v4 gate blocker)

The v3 gate is **3/6 meaningful**; Streamft **1.5.4** is published; v4 is
verified in the Storage Box. The next gate (v4) needs a capable, stable model
endpoint. This file records why that endpoint is the current blocker.

## Attempts

| endpoint | result |
|---|---|
| Colab T4 + Cloudflare quick tunnel | 7B worked, but quick tunnels hit 524 and 429; the 100 s origin limit cuts long generations |
| Colab T4 + pinggy SSH tunnel | 7B worked at 1-2 s/call, but tunnels expire after 60 min and dropped repeatedly; closing the Colab tab reset the runtime and the model had to reload |
| Colab T4 + 14B | download stalled at "Fetching 6 files: 0%" under 12.7 GB RAM; reverted to 7B, no 14B result |
| Local RTX 3050 + 1.5B Atom Zero | stable server (`/health`, `/generate` 1.5 s), but T3 dev produced no code block and the wrong target; too weak for the gate |
| Local 7B 4-bit | not attempted: 6 GB VRAM is tight, the model is not in the local HF cache, and a download is ~1.5 h at the current link |
| Kaggle T4 x2 | GPU is real (`torch.cuda.is_available() -> True 2`, 40 h quota left), but the notebook's pip/HF DNS fails even with "internet on"; no model could be downloaded |
| AWS EC2 (eu-north-1) | CloudShell works, account `146319282458`, GPU quota **8 vCPU**. Launch attempts for g4dn.xlarge, g5.xlarge and g5.2xlarge in eu-north-1b and eu-north-1c all returned **Insufficient capacity**; no instance was left running and no GPU cost was incurred. |

## Live endpoint (2026-12-14, expired)

Colab 7B was serving through a fresh pinggy tunnel:

- `https://sxzzx-34-55-123-240.free.pinggy.net`
- health `{"ok":true,"model":"Qwen/Qwen2.5-Coder-7B-Instruct"}`; `/generate`
  returned in 1.4 s.

The tunnel expired during the v3 follow-up rerun: T3 waited 907 s for an SSL
handshake and T4-T6 got connection resets. No endpoint is live now. Kaggle
would be the more stable option if its notebook DNS is fixed; AWS would be the
stable paid option (g4dn.xlarge, $0.526/h) if a launch/key path is chosen.

The local 1.5B server was stopped; the GPU is idle (0 MiB used).

## Why v4 tasks are not authored yet

A fresh six-task set is a frozen evaluation resource. Authoring it now would
burn it on infrastructure failures rather than measure the agent. The set will
be written when a capable endpoint is available, then pre-registered, reference
validated, and run once.

## What would unblock it

Any one of these:

1. **AWS** `$100` credit: credentials are not configured on this machine.
2. **Vast.ai** balance/top-up: the account has no balance.
3. **Paid Colab** runtime kept alive for the run (the free runtime is
   ephemeral).
4. Approval to try the **local 7B 4-bit** slow path: ~4.5 GB weights, 6 GB
   VRAM, small context, several tok/s, plus the download.

## Current artifacts

- v3 result: `docs/RESULT_CAVA_AGENT_SELFMAINT_V3.md` (3/6 meaningful)
- prompt/fallback follow-up: `docs/CAVA_FUNCTION_AGENT_FOLLOWUP.md`
- Streamft 1.5.4: `docs/RELEASE_1.5.4.md`
- v4 archive: remote 3,000,047,934 bytes, local removed
- v5 archive: remote 2.003 / 3.000 GB, local present, upload running
