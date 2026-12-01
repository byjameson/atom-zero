#!/usr/bin/env bash
# Vast.ai teacher-generation runner for the one-time 7B teacher arm.
#
# Expected layout on the instance:
#   /workspace/atomzero-bundle.tar.gz        (built with bundle.py --teacher)
#   /workspace/atomzero                      (unpacked bundle; created if absent)
#
# The script installs only transformers + accelerate on top of the PyTorch
# image, generates answers for the fixed 260-prompt set with Qwen2.5-7B-
# Instruct, and optionally swaps those answers into the K3 mix with
# research/build_teacher_mix.py.
#
# Logs are content-free: they contain counts, hashes and file names, never
# prompts or answers. Nothing is uploaded anywhere.
set -euo pipefail

WORKSPACE="${WORKSPACE:-/workspace}"
REPO="${REPO:-$WORKSPACE/atomzero}"
PY="${PYTHON:-python3}"

MODEL="${MODEL:-Qwen/Qwen2.5-7B-Instruct}"
DEVICE="${DEVICE:-cuda}"
PROMPTS_FILE="${PROMPTS_FILE:-data/teacher_benign_7b_v1/prompts_260.jsonl}"
ROWS="${ROWS:-260}"
BATCH_SIZE="${BATCH_SIZE:-8}"
MAX_NEW_TOKENS="${MAX_NEW_TOKENS:-96}"
SEED="${SEED:-41}"
TEACHER_OUT="${TEACHER_OUT:-out/teacher_benign_7b_v1/train.jsonl}"
TEACHER_MANIFEST="${TEACHER_MANIFEST:-out/teacher_benign_7b_v1/manifest.json}"
BASE_MIX="${BASE_MIX:-}"
MIX_OUT="${MIX_OUT:-out/mixed_benign_k3_7b/train.jsonl}"
MIX_MANIFEST="${MIX_MANIFEST:-out/mixed_benign_k3_7b/manifest.json}"
export HF_HOME="${HF_HOME:-$WORKSPACE/hf_cache}"
export PYTHONIOENCODING=utf-8

OUT="${OUT:-$REPO/out}"
mkdir -p "$OUT" || { echo "FAILED: cannot create $OUT" >&2; exit 1; }
rm -f "$OUT/DONE" "$OUT/FAILED"
exec > >(tee -a "$OUT/job.log") 2>&1
trap 'code=$?; echo "FAILED: unexpected error (exit $code) at line $LINENO" >&2; echo "unexpected error (exit $code) at line $LINENO" > "$OUT/FAILED"; exit "$code"' ERR
echo "=== atomzero teacher job $(date -u +%Y-%m-%dT%H:%M:%SZ) ==="
echo "model=$MODEL device=$DEVICE prompts=$PROMPTS_FILE batch=$BATCH_SIZE tokens=$MAX_NEW_TOKENS seed=$SEED"
echo "base_mix=${BASE_MIX:-none}"
nvidia-smi || true

fail() {
  echo "FAILED: $*" >&2
  echo "$*" > "$OUT/FAILED"
  exit 1
}

if [ ! -f "$REPO/pyproject.toml" ]; then
  mkdir -p "$REPO"
  tar -xzf "$WORKSPACE/atomzero-bundle.tar.gz" -C "$REPO" \
    || fail "could not unpack the bundle"
fi
cd "$REPO" || fail "bundle did not unpack to $REPO"

export PYTHONPATH="$PWD:$PWD/src"

[ -f "$PROMPTS_FILE" ] || fail "prompts file not found: $PROMPTS_FILE"

echo "=== install minimal teacher deps ==="
# The runtime image has torch but no transformers. The latest transformers
# requires a newer torch, which upgraded torch to 2.15.0 and broke the
# torchvision 0.20.1 pair. Pin the whole CUDA/torch stack and use a
# Qwen2.5-capable transformers; only-if-needed avoids gratuitous upgrades.
"$PY" -m pip install -q --disable-pip-version-check \
  --upgrade-strategy only-if-needed \
  "torch==2.5.1" "torchvision==0.20.1" "torchaudio==2.5.1" \
  "transformers==4.46.3" "accelerate==1.0.1" \
  || fail "pip install teacher deps failed"
"$PY" -c "import torch, torchvision, transformers, accelerate; print('torch', torch.__version__, 'torchvision', torchvision.__version__, 'transformers', transformers.__version__, 'accelerate', accelerate.__version__)" \
  || fail "torch/vision/transformers/accelerate import failed"

"$PY" - <<'PY' || fail "CUDA/VRAM check failed"
import torch
print("torch", torch.__version__, "cuda", torch.cuda.is_available())
if not torch.cuda.is_available():
    raise SystemExit(1)
vram_gb = round(torch.cuda.get_device_properties(0).total_memory / 1024**3, 1)
print("gpu", torch.cuda.get_device_name(0))
print("vram_gb", vram_gb)
if vram_gb < 20:
    raise SystemExit(
        f"need at least 20 GB VRAM for 7B bf16; found {vram_gb} GB")
PY

echo "=== teacher generation ==="
"$PY" research/build_teacher_benign_chat.py \
  --model "$MODEL" \
  --device "$DEVICE" \
  --prompts-file "$PROMPTS_FILE" \
  --rows "$ROWS" \
  --batch-size "$BATCH_SIZE" \
  --max-new-tokens "$MAX_NEW_TOKENS" \
  --seed "$SEED" \
  --out "$TEACHER_OUT" \
  --manifest "$TEACHER_MANIFEST" \
  --no-local-files-only \
  --force || fail "teacher generation failed"

# The mix builder needs one answer per fixed prompt. A shortfall or a
# substitution means the strict row-for-row replacement cannot work, so stop
# with counts only instead of producing a misleading mixed file.
"$PY" - "$TEACHER_MANIFEST" <<'PY' || fail "teacher manifest validation failed"
import json
import sys
from pathlib import Path

manifest = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
accepted = int(manifest.get("accepted", -1))
requested = int(manifest.get("requested", -1))
substitutions = int(manifest.get("substitutions", 0))
if not manifest.get("content_free"):
    raise SystemExit("teacher manifest is not content_free")
if accepted != requested:
    raise SystemExit(
        f"teacher shortfall accepted={accepted} requested={requested}")
if substitutions:
    raise SystemExit(f"teacher substitutions={substitutions}")
print("teacher manifest ok", {
    "accepted": accepted,
    "requested": requested,
    "substitutions": substitutions,
    "sha256": manifest.get("sha256"),
})
PY

if [ -n "$BASE_MIX" ]; then
  [ -f "$BASE_MIX" ] || fail "base mix not found: $BASE_MIX"
  echo "=== teacher mix ==="
  "$PY" research/build_teacher_mix.py \
    --base "$BASE_MIX" \
    --answers "$TEACHER_OUT" \
    --out "$MIX_OUT" \
    --manifest "$MIX_MANIFEST" \
    --force || fail "teacher mix failed"
else
  echo "base mix not provided; skipping research/build_teacher_mix.py"
fi

echo "DONE $(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$OUT/DONE"
echo "=== finished ==="
