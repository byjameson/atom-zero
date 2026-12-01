# Corpus v6: EOF / valid-data-length (VDL) anomaly

Investigated: 2026-12-01, while `data/scratch_corpus_v6/tokens.bin` was being
built by process 30724 (`research/make_corpus_v5.py`).

## What was reported

- `dir` / PowerShell reported `Length = 0` for `tokens.bin`.
- `fsutil file queryValidData` reported about 10.67 GB.
- The writer process had 10.5+ GB of write transfer.
- The file was not sparse.

## What was actually observed

The `Length = 0` view was **not reproducible** during this investigation.  The
file, its open handle and NTFS all agreed and kept growing:

| time (local) | path-reported bytes | handle-reported bytes | VDL bytes |
|---|---:|---:|---:|
| 18:40 | 10,926,172,264 | - | - |
| 18:45 | 11,146,906,674 | 11,146,906,674 | 11,146,769,018 |
| 18:49 | 11,197,383,302 | 11,197,390,630 | 11,197,405,942 |
| 18:58 | 11,666,010,458 | - | 11,666,020,384 |
| 19:05 (build finished) | 11,924,701,394 | 11,924,701,394 | 11,924,701,394 |

- Process 30724 was alive (started 14:35:26) and still appending until
  19:05:02.
- `fsutil sparse queryflag` said **NOT sparse**; `fsutil file queryExtents`
  showed allocated clusters.
- Reads at byte offsets 0, 1 MB, 5 GB and 11 GB returned plausible uint16
  token ids, and the final uint16 was `2` (`<|end|>`) at every check.
- `research/validate_corpus.py --dir data/scratch_corpus_v5` and the new
  verifier both pass on corpus v5 (same builder): 3,000,003,220 bytes =
  1,500,001,610 tokens, VDL = EOF.

The small path/handle/VDL differences above are because the three values were
queried a few milliseconds apart while the file was growing.  They are not a
10 GB discrepancy.

### Post-build result

The build finished normally at 19:05:02 and PID 30724 exited.  The final
read-only checks passed with no repair:

- `tokens.bin`: **11,924,701,394 bytes = 5,962,350,697 tokens**
- VDL = EOF = 11,924,701,394; not sparse
- manifest: 5,962,350,697 tokens, same byte count, source sum matches
- `--deep`: 5,962,350,697 tokens, 5,887,076 `<|end|>` tokens, 0 invalid ids,
  final token `2` (14.1 s)
- `research/validate_corpus.py --dir data/scratch_corpus_v6`: 0 failures
- **No file or manifest was modified by this investigation.**

The build is 37,649,303 tokens short of 6,000,000,000, so the existing
`finalize_corpus_v6.py` path will append a FineWeb-Edu top-up before upload
(and rewrite the manifest).  At the time of writing a separate top-up process
was already streaming the next FineWeb-Edu slice; the verifier correctly
refused while that writer had the file open.  Rerun the verifier after the
top-up exits.

One transient detail: the first check immediately after close exited `2`
because an unnamed reader still held the file (likely Windows Search or
Defender scanning the new 12 GB file).  `fsutil file queryProcessesUsing`
reported no holder moments later, and the retry passed.  The verifier now
distinguishes a Python writer from non-writer readers so this does not look
like a live build.

## Diagnosis

There was **no evidence of data loss**.  The reported combination is a
*metadata visibility* problem, not NTFS keeping 10 GB of data behind a real
zero-length file.

### EOF and VDL are different things

- **EOF** is the logical file size (`dir`, `Get-Item`, `Path.stat().st_size`).
- **VDL** is the valid data length: how much of the allocation contains
  initialized bytes (`fsutil file queryValidData`).
- `SetEndOfFile` to a smaller size resets/deallocates data; `SetEndOfFile` to
  a larger size zero-fills the gap beyond VDL.  The two values are normally
  equal after an ordinary buffered write.

A controlled probe with the same `open("wb")` + 8 KiB writes showed EOF, path
size and VDL equal while the handle was open, then the last partial buffer
flushed on close.  A second probe on a 1 MB file showed:

```text
before: EOF 1,048,576  VDL 1,048,576
fsutil file setEOF <file> 2097152
after:  EOF 2,097,152  VDL 1,048,576
```

Setting EOF below VDL is worse: `fsutil file setEOF <file> 0` reset VDL to 0
and removed the file's extents in the probe.  **Never use setEOF to "reset" a
suspect file.**  It can truncate/deallocate real data.

This is why the tool only ever raises EOF, and only to the existing VDL.

### Why a path query can show 0 while the file is fine

`dir`, PowerShell `Get-Item`, and Python `Path.stat()` are path-based metadata
queries.  They can return a cached directory entry or a cached `FileInfo`
object.  A long-lived PowerShell object, Explorer/antivirus filter, or stale
directory enumeration can therefore show an old size (0) while a handle-based
query (`os.fstat`) and `fsutil queryValidData` see the current file.

PowerShell `FileInfo` objects cache their metadata.  If one was captured just
after `open("wb")` truncated the file, it keeps reporting 0 until refreshed:

```powershell
$f = Get-Item data\scratch_corpus_v6\tokens.bin
$f.Length            # may be the old cached value
$f.Refresh(); $f.Length
```

A fresh `Get-Item` or `cmd /c dir` in a new shell is the quickest check.

`research/make_corpus_v5.py` writes with a normal buffered handle (no mmap, no
`SetFileValidData`), so its *actual* EOF advances with each write.  A real MFT
state with EOF 0 cannot have a 10 GB VDL; `setEOF 0` would have reset VDL.
The 0 was therefore a stale view, or a `FileInfo` captured when the file was
first truncated by `open("wb")`, not the on-disk size.

### Why the manifest can still be wrong

The builder does:

```python
with bin_path.open("wb") as handle:
    ... handle.write(...) ...
manifest["bytes"] = bin_path.stat().st_size
```

On a normal close, Python flushes its buffer, `CloseHandle` commits the
metadata, and `stat()` sees the final size.  But if `stat()` itself gets a
stale path view (0), the manifest gets `"bytes": 0` while `"tokens"` is
correct.  That is the likely manifest failure mode, and it is repairable
without touching token data.

### Normal close vs crash

- **Normal close / `with` exit:** the buffered writer flushes (default buffer
  8 KiB), `CloseHandle` flushes cached data and metadata, NTFS updates EOF and
  VDL.  The subsequent `stat()` and manifest are correct.
- **Killed process / Ctrl-C:** Python may not run its final buffer flush; at
  most about 8 KiB (4,096 tokens) that was still in the userspace buffer can
  be missing.  Dirty OS cache pages are generally written even after the
  process dies, and NTFS journals metadata.  If the file later shows
  `EOF < VDL`, the VDL bytes are initialized and can be exposed with
  `setEOF(VDL)`.
- **Power loss:** the last cached writes may be lost.  VDL is the durable
  boundary.  Do not assume the manifest is correct; run the verifier and
  `--deep` before uploading.
- If `EOF > VDL`, bytes past VDL are not initialized (reads return zeros).
  **Do not truncate and do not upload.**  The tool refuses this case.

## The verifier / fixer

`research/verify_corpus_v6.py` (new file; does not modify the builder).

It is read-only by default.  It:

1. uses an exclusive `CreateFileW` probe (share mode 0), then
   `fsutil file queryProcessesUsing` to tell a Python writer from a non-writer
   reader; it refuses to run if a writer is present and refuses any
   modification while any handle is open;
2. reports path size, handle EOF, VDL and manifest fields;
3. validates the manifest structurally (tokens, source sums, dtype `uint16-le`,
   end token) while treating a stale `bytes` field as repairable;
4. checks `bytes == 2 * tokens`, the final uint16 token and head/middle/tail
   samples for invalid ids or an almost-all-zero tail;
5. `--deep` reads every token (3.6 s for the 3 GB v5 file, 14.1 s for the
   12 GB v6 file on this host);
6. `--fix` can only raise EOF to VDL, and only when:
   - no writer/handle is open;
   - `EOF < VDL`, both are uint16-aligned;
   - the manifest is structurally valid and `manifest.tokens * 2 == VDL`;
   - `manifest.bytes` is the current EOF, 0, or VDL;
   - the path-reported size equals the handle EOF.
7. `--fix-manifest` changes **only** `manifest.bytes`, atomically, after the
   file is consistent, the final token matches, and the manifest has no
   `sha256` (editing a finalized manifest would invalidate its hash).

If any condition is ambiguous, the tool prints the reason and exits non-zero
instead of writing.

Tests:

```powershell
python -m pytest tests/test_verify_corpus_v6.py -q
```

## Commands

### 1. Wait for the writer to exit

Do **not** stop PID 30724 from this investigation.  Wait for the build to
finish normally:

```powershell
Get-Process -Id 30724 -ErrorAction SilentlyContinue
```

When that prints nothing, the writer has exited.  Also check that no
`finalize_corpus_v6.py --execute` watcher is running:

```powershell
Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" |
  Where-Object { $_.CommandLine -match 'finalize_corpus_v6|make_corpus_v5' } |
  Select-Object ProcessId, CommandLine
```

### 2. Read-only diagnosis

```powershell
Get-Item data\scratch_corpus_v6\tokens.bin |
  Select-Object Length, LastWriteTime
cmd /c dir data\scratch_corpus_v6\tokens.bin
fsutil file queryValidData data\scratch_corpus_v6\tokens.bin
fsutil sparse queryflag data\scratch_corpus_v6\tokens.bin
```

`fsutil queryValidData` alone is not an EOF check; it reports VDL.

### 3. Dry run (always first)

```powershell
python research/verify_corpus_v6.py --dir data/scratch_corpus_v6
```

Exit codes:

- `0`: file, VDL and manifest agree.
- `1`: issues found; read the `[fail]`/`[hint]` lines.
- `2`: a Python/writer handle is still open, a non-writer reader blocks a
  requested fix, or the tool cannot prove the file is closed.  Do not force
  anything; wait and retry.  For a read-only check, a transient Windows
  Search/Defender reader only adds a warning; the tool reports the holder.

On 2026-12-01 the post-build dry run exited `0` before the top-up started; no
repair command was needed.

### 4. Repair, only if the dry run asks for it

If it reports `repair: safe candidate: setEOF <N>`:

```powershell
python research/verify_corpus_v6.py --dir data/scratch_corpus_v6 --fix
```

If it reports `manifest.bytes ... != EOF ...` after the file is consistent:

```powershell
python research/verify_corpus_v6.py --dir data/scratch_corpus_v6 --fix-manifest
```

Both can be requested together after the writer has exited:

```powershell
python research/verify_corpus_v6.py --dir data/scratch_corpus_v6 --fix --fix-manifest
```

If Windows returns `Access Denied` for `fsutil file setEOF`, rerun that command
in an elevated PowerShell.  On this host the non-elevated probe worked.

### 5. Verify again before finalize/upload

```powershell
python research/verify_corpus_v6.py --dir data/scratch_corpus_v6
python research/validate_corpus.py --dir data/scratch_corpus_v6
# optional full read (about 12 GB):
python research/verify_corpus_v6.py --dir data/scratch_corpus_v6 --deep
```

Only after these pass should the post-build pipeline run:

```powershell
python scripts/vastai/finalize_corpus_v6.py --execute
```

That pipeline will first append the ~37.6M-token FineWeb-Edu top-up (the build
is 5.962B, not 6.0B), rewrite the manifest, and then validate/hash/upload in
the same run.  The post-build checks above describe the 5.962B file.  If you
want the EOF/VDL check between the top-up and the upload, run the top-up step
manually first:

```powershell
python research/topup_corpus_v5.py `
  --corpus data/scratch_corpus_v6/tokens.bin `
  --manifest data/scratch_corpus_v6/manifest.json `
  --target 6000000000 --source fineweb_edu
python research/verify_corpus_v6.py --dir data/scratch_corpus_v6
```

Then `finalize_corpus_v6.py --execute` sees `tokens >= target`, skips its own
top-up, validates, hashes and uploads.  Re-run the dry check after any top-up
as well; the verifier is read-only and safe to run repeatedly.

## Exact recovery sequence if EOF is really 0 after the writer exits

1. Confirm PID 30724 is gone and stop any finalize/upload watcher (not the
   builder).
2. **Do not run `research/topup_corpus_v5.py` or any `open("ab")` append.**
   With EOF 0, append starts at offset 0 and can overwrite valid data.
3. Run the dry check.  If it says `repair: safe candidate: setEOF N`, the
   manifest's token count matches `VDL/2`; run `--fix`.
4. If the manifest's `bytes` is stale, run `--fix-manifest`.
5. Re-run the dry check, `validate_corpus.py`, and optionally `--deep`.
6. Only then run `finalize_corpus_v6.py --execute` (it adds SHA-256 and
   uploads).

If the tool refuses, **stop**.  Do not run `fsutil file setEOF` manually and do
not delete/truncate/copy the file.  Preserve it and report the dry-run output.
In particular:

- `EOF > VDL`: do not set EOF to VDL (that truncates); do not upload.
- `EOF = VDL = 0`: there are no initialized bytes to expose; rebuild.
- `manifest.json` is missing: `--fix` refuses because there is no independent
  token count/end-token proof; do not guess the size. Recover or rebuild the
  manifest first.
- path size != handle EOF: close stale shells/Explorer windows and retry; this
  is the same cached-metadata issue, not a reason to write.
- `sha256` already in the manifest: do not edit `bytes`; rerun the finalizer
  (which recomputes the hash) after the file is consistent.
