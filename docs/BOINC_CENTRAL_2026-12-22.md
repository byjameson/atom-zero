# BOINC Central evaluation (2026-12-22)

User granted access to BOINC Central (`https://boinc.berkeley.edu/central/`).

## Access / account state

- Main Chrome browser `chrome-this-computer-2` is logged in as user `atomzero`;
  the account is registered as a **job submitter**.
- Job submission menu: File sandbox (`sandbox.php`), Submit jobs
  (`submit.php` / `buda_submit.php`), Job status, Manage BUDA apps (`buda.php`).
- BUDA = BOINC Universal Docker app: submit batches described by a zip with one
  directory per job (`input files` + optional `cmdline`); outputs are defined by
  the science app (`output file names`), downloaded from the batch page.
- Science app fields: internal name, long name, input file names, output file
  names, max output MB, gzip flag, max turnaround days, description, science
  keywords. Variant fields: CPU type (intel/arm), optional plan class, Dockerfile
  from sandbox, app files from sandbox. Jobs per batch limit: up to 10,000 in
  progress.

## Volunteer pool snapshot (2026-12-22 ~20:44 UTC)

- Active computers: **731** with recent credit (2976 with credit all-time);
  652 Windows, 139 Linux, 74 macOS in OS breakdown.
- Aggregate current throughput: **~3431.81 GigaFLOPS (~3.4 TFLOPS)**.
- No GPU tasks reported (`gpu_list.php`: "No GPU tasks reported" for
  NVIDIA/ATI/Intel/Apple); existing BUDA science apps have only intel/arm CPU
  variants. BOINC Central is therefore a **CPU batch fleet**, not a GPU pool.
- Server queue at snapshot: **32,424 unsent tasks**, 4,631 in progress; BUDA
  recent task runtime average 30.00 min (min 0 s, max 16.3 h); 172 users in last
  24 hours. Transitioner backlog 0.00 h.
- Implication: good for **embarrassingly parallel CPU research batches**
  (JEPA tiny-model hyperparameter/seed sweeps, evaluation/data-generation
  tasks), not for large-model GPU training or interactive endpoints. Long
  queue/backlog means batch turnaround is variable; submit small volumes first.

## Probe created (pipeline validation)

- Science app `atomzero_probe` ("Atom Zero JEPA probe", keyword Artificial
  Intelligence and Cognitive Science; input `input.json`, output `output.json`,
  max output 1 MB, max turnaround 2 days).
- Variant `intel_cpu`: Dockerfile `Dockerfile_atomzero_probe_v1`
  (`FROM python:3.13-slim`, WORKDIR /app, ENV ARGS="", CMD /bin/sh ./main.sh
  ${ARGS}); app files `main.sh`, `atomzero_probe_main.py` (reads input.json and
  writes deterministic checksum output.json).
- Batch file `batch2.zip` with one job `job1/input.json` (PowerShell
  Compress-Archive produced a zip rejected with `unzip error: 1` due to
  backslash path separators; Python `zipfile` with `job1/input.json` worked).
- **Batch 295** (`buda_40248_1797971974`) submitted 20:39:34 UTC; job sent to a
  volunteer 20:41:11 UTC (`wuid=2443883`, result 2891572, host Computer ID
  12728, Windows x86_64, 6.09 GFLOPS, Docker app v1.30); server state In
  progress, client state New at snapshot (host had not yet started/reported;
  volunteer availability is sporadic).
- **Batch 296** (`buda_40248_1797972328`, `probe50.zip`) submitted 20:45:28 UTC
  with 50 tiny jobs to measure volunteer dispatch/completion throughput; at
  20:45 UTC all 50 were unsent behind the ~32k global unsent queue. NOTE:
  submitting batch 296 produced PHP notices/warnings on the BUDA submit page
  (headers already sent) but the batch was created successfully; use the
  batches page to confirm batch IDs.

## Planned use

- If probe completes cleanly, build a CPU-friendly JEPA sweep app (Dockerfile
  with CPU-only PyTorch or a lighter dependency footprint) and submit batches of
  independent tiny-model runs (seeds / hyperparameters / synthetic task
  variants) in parallel across volunteer CPUs.
- Keep batch inputs/outputs small, use only non-sensitive research data, and
  retire batches after collecting outputs.


## Verdict (2026-12-22, after probe dispatch)

- BOINC Central is **not a GPU resource in practice**: no GPU tasks have been
  reported, existing BUDA apps have only CPU variants, and the aggregate CPU
  throughput is only ~3.4 TFLOPS across ~731 active sporadic hosts with a large
  (~32k unsent) queue. Our probe jobs were assigned to hosts (`client state:
  New`/in progress) but did not complete quickly; host availability is
  sporadic.
- For our current priorities (14B LLM gate endpoints, JEPA GPU training,
  Lium/Colab/local RTX 3050 experiments) BOINC Central provides **little or no
  speedup** and should not be relied on. Its only plausible niche is
  embarrassingly parallel, CPU-cheap research batches (tiny synthetic sweeps,
  dataset generation, evaluations, search) rewritten to run on ~4-6 GFLOPS
  single-CPU Docker jobs; that would be a separate engineering effort.
- Probe batches 295 (1 job) and 296 (50 jobs) were **aborted** after evaluation
  to avoid wasting volunteer compute; no BOINC jobs are left in progress.
  Science app/variant `atomzero_probe`/`intel_cpu` remain in the account for
  possible future CPU-batch tests. No GPU-variant capability was verified;
  BUDA allows a plan class field technically, but there is no evidence of
  Docker-GPU volunteers on BOINC Central.


## CUDA / GPU probe (2026-12-22 21:03 UTC, after BOINC team note)

BOINC team told the user GPU tasks are experimental with a small number of
compatible client hosts, so a CUDA-plan-class probe was created to test actual
GPU allocation:

- App `atomzero_gpu_probe` ("Atom Zero JEPA GPU probe"), input `input.json`,
  output `output.json` (1 MB, 2 days, keyword 16).
- Variant `intel_cuda` created with plan_class `cuda`: Dockerfile
  `Dockerfile_gpu_probe_v1` (`FROM python:3.13-slim`, WORKDIR /app, CMD
  `/bin/sh ./gpu_main.sh ${ARGS}`); app files `gpu_main.sh`,
  `gpu_probe_main.py`. The script reports platform/env, `/dev/nvidia*`,
  `nvidia-smi -L` / query output, `/proc/driver/nvidia/version`, and
  ctypes `libcuda.so.1` `cuInit`/`cuDeviceGetCount`/device names, plus input
  echo, into `output.json`.
- Batch **297** (`buda_40248_1797973367`, `gpu_probe10.zip`, 10 jobs)
  submitted 21:02:47 UTC. At 21:03 UTC all 10 were unsent; by ~21:04 UTC all 10
  moved to **in progress** and were sent within ~20 s to a Linux x86_64 host
  (result 2891625, Computer ID 46218, Device peak FLOPS 227.29 GFLOPS,
  application version Universal Docker app v1.30 (docker)); client state New
  at 21:07 UTC. **Result: all 10 jobs failed with Computation error** (no
  output.json). Scheduler/GPU dispatch worked (plan class `cuda` matched GPU
  hosts), but client-side Podman GPU setup failed on both hosts:
  - Computer 46218 (3 jobs): wrapper ran `podman create ... --gpus all` and got
    `create command failed: -1` (podman Podman create rejected GPU flags; no
    container started; runtimes 4-6 s).
  - Computer 57988 (7 jobs): `podman create ... --gpus all` succeeded and built
    the image, but `podman start` failed with `setting up CDI devices:
    unresolvable CDI devices nvidia.com/gpu=all` (NVIDIA Container Toolkit CDI
    spec missing/broken on the volunteer WSL/Podman host); runtimes 5-14 s.
  - All 10 jobs priority 1 / Compute error; batch 297 was aborted after
    collecting evidence.
  **Conclusion:** BOINC Central GPU path exists at scheduler level and reaches
  GPU-capable volunteers (2 hosts matched), but actual GPU containers fail on
  current volunteer clients (experimental GPU setup). No GPU compute obtained;
  need BOINC team / volunteer client fix (Podman CDI/nvidia-container-toolkit or
  updated docker_wrapper) before retesting. CPU-only conclusion still holds for
  usable compute today.


## Suggested message to BOINC Central team

We created a CUDA-plan-class BUDA probe (`atomzero_gpu_probe`, variant
`intel_cuda`, plan_class `cuda`, batch 297). The scheduler dispatched all 10
jobs within ~20 s to two Linux x86_64 GPU-capable hosts (Computers 46218 and
57988; the jobs used Universal Docker app v1.30 (docker), `docker_wrapper`
reported `use GPU: yes`, device peak 227.29 GFLOPS). All 10 jobs failed before
running our program:

- Computer 46218: `podman create ... --gpus all ...` -> `create command failed:
  -1` (no container created; 4-6 s runtimes).
- Computer 57988: Podman image build/create succeeded, then `podman start` ->
  `Error: unable to start container ...: setting up CDI devices: unresolvable
  CDI devices nvidia.com/gpu=all` (5-14 s runtimes).

Questions: (1) is `plan_class=cuda` the correct/current variant plan class for
BUDA Docker GPU jobs? (2) Are there currently any GPU-capable BUDA volunteer
hosts with working NVIDIA Container Toolkit/CDI or Docker GPU support, or is a
newer docker_wrapper / client-side Podman CDI setup needed? We can re-run the
tiny probe batch after a fix or with a host hint.


## Final disposition (2026-12-23, user decision)

User clarified (2026-12-23) the decision is delegated to the assistant: use
BOINC only if it is clearly worthwhile. Current assessment remains: BOINC
Central CPU pool is inefficient and the GPU container path is broken on
current volunteers, so all probe batches (295, 296, 297) were aborted and no
BOINC jobs are active. Revisit only if the BOINC team fixes/points to working
GPU hosts or a clearly useful CPU-cheap batch need arises. Continue with local
RTX 3050 + Lium (~$100 GPU credit) + Colab/Kaggle for GPU work.
