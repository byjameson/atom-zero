# AWS Stockholm GPU capacity (2026-12-09)

## Verified account state

- **Region:** `eu-north-1` (Stockholm)
- **Approved quota:** 8 vCPU, On-Demand **G and VT** instances
- **Quota request:** Case Closed, 9 Dec 2026, requested value 8
- **Credits:** **$100.00** AWS Free Tier credit, **$0 used**, expires
  8 Dec 2027
- **Plan:** Free plan, **182 days remaining** (until 8 Jun 2027)
- **Billing:** “No charges while on the free plan”; all usage covered by
  AWS Free Tier credits
- **Credit applicability:** Amazon Elastic Compute Cloud is in the applicable
  services list

The quota counts **vCPUs, not GPUs**:

| instance | vCPU | GPU | instances under 8 vCPU |
|---|---:|---|---:|
| g5.xlarge | 4 | 1× A10G 24 GB | 2 |
| g5.2xlarge | 8 | 1× A10G 24 GB | 1 |
| g4dn.xlarge | 4 | 1× T4 16 GB | 2 |
| g6.xlarge | 4 | 1× L4 24 GB | 2 |
| g6.2xlarge | 8 | 1× L4 24 GB | 1 |
| vt1.3xlarge | 12 | video | does **not** fit 8 vCPU |

## Approximate Linux on-demand prices (Stockholm)

| instance | USD/hour | ~hours on $100 |
|---|---:|---:|
| g5.xlarge | 1.067 | ~94 (one) / ~47 (two) |
| g5.2xlarge | 1.285 | ~78 |
| g4dn.xlarge | 0.558 | ~179 (one) / ~90 (two) |
| g6.xlarge | 0.854 | ~117 (one) / ~59 (two) |
| g6.2xlarge | 1.037 | ~96 |

Prices are approximate and exclude EBS/data transfer; confirm in the console
before launch.

## Recommended use

- **Single 1.5B LoRA training / larger eval:** `g5.2xlarge` (8 vCPU, 32 GB RAM,
  A10G 24 GB) or `g6.2xlarge` (L4 24 GB). One instance uses the full quota.
- **Cheap parallel small evals:** 2× `g4dn.xlarge` (T4 16 GB) or 2×
  `g5.xlarge` (A10G 24 GB), total 8 vCPU.
- **Before launching:** set a budget/auto-stop tag, choose a key pair, and
  destroy the instance immediately after the job. Do not leave it running.

## Caveats

- GPU On-Demand capacity is not guaranteed; confirm availability at launch.
- VT1 needs at least 12 vCPU, so the 8-vCPU quota is effectively G-only.
- The free plan ends before the credit expiration; use the credit before
  8 Jun 2027 to avoid plan/billing changes.
- If AWS asks for a payment method at launch, that is a user-only step.
