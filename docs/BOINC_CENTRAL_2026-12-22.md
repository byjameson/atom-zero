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
