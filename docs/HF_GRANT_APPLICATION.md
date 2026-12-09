# Hugging Face ZeroGPU / Community GPU grant application

Status 2026-12-06: **submitted, pending review.**

- Static landing Space: <https://huggingface.co/spaces/byjameson/atom-zero-demo>
- Application discussion:
  <https://huggingface.co/spaces/byjameson/atom-zero-demo/discussions/1>
- Program docs: <https://huggingface.co/docs/hub/spaces-gpus> and
  <https://huggingface.co/docs/hub/spaces-zerogpu>

## What the grant is

Hugging Face Community GPU Grants provide **ZeroGPU** hardware for **public
Gradio Spaces** (inference/demo workloads). They are not a training-credit
program; the 6B pretrain still runs on Vast/Kaggle. ZeroGPU currently backs
NVIDIA RTX Pro 6000 Blackwell GPUs (48GB `large`, 96GB `xlarge`) with a daily
quota; grants assign ZeroGPU to a Space.

## Current blocker

The account is on the free plan. Creating a Gradio Space returns **402 Payment
Required**; a static Space can be created for free. The application therefore
uses the static Space as the public landing page and asks whether the grant can
enable the Gradio Space or whether PRO is required.

## Ready demo code (not deployed)

`tmp/space_atomzero_1p5b/` contains a Gradio app for the public
`byjameson/atom-zero-1.5b` Qwen2 checkpoint with `@spaces.GPU`, chat template,
and a concise system prompt. It was not deployed because of the 402.
The 63M research tier also works locally; the 300M routed bundle needs the
`RoutedModel` loader and is a later step.

## Next step

- If the grant is approved or the account gets PRO: create the Gradio Space,
  upload the app, set ZeroGPU hardware, verify generation and quota.
- Do not claim a grant or a capability improvement until it is approved and the
  Space is measured.
