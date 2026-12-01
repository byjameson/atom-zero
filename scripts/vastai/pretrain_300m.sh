#!/usr/bin/env bash
# 300M from-scratch pilot on a rented GPU.
#
# Expected layout:
#   /workspace/atomzero            unpacked code bundle
#   /workspace/corpus/tokens.bin   uint16 corpus v3
#   /workspace/out                 logs and checkpoints
set -euo pipefail

WORKSPACE="${WORKSPACE:-/workspace}"
OUT="${OUT:-$WORKSPACE/out}"
RUN_NAME="${RUN_NAME:-atom-zero-300m-pilot}"
INIT="${INIT:-}"
STEPS="${STEPS:-18311}"
LR="${LR:-3e-4}"
WARMUP="${WARMUP:-300}"
BATCH="${BATCH:-8}"
GRAD_ACCUM="${GRAD_ACCUM:-8}"
SEQ="${SEQ:-512}"
SAVE_EVERY="${SAVE_EVERY:-500}"
VAL_EVERY="${VAL_EVERY:-500}"
PY="${PYTHON:-python3}"

mkdir -p "$OUT/checkpoints"
exec > >(tee -a "$OUT/job.log") 2>&1
echo "=== atomzero 300m pretrain $(date -u +%Y-%m-%dT%H:%M:%SZ) ==="
echo "steps=$STEPS lr=$LR batch=$BATCH accum=$GRAD_ACCUM seq=$SEQ"
nvidia-smi || true

fail() {
  echo "FAILED: $*" >&2
  echo "$*" > "$OUT/FAILED"
  exit 1
}

cd "$WORKSPACE/atomzero" || fail "code bundle missing"
export PYTHONPATH="$PWD:$PWD/src"
export PYTHONIOENCODING=utf-8
"$PY" -m pip install -q -e . || fail "pip install failed"

CORPUS="$WORKSPACE/corpus/tokens.bin"
[ -f "$CORPUS" ] || fail "corpus missing at $CORPUS"
echo "corpus bytes: $(stat -c%s "$CORPUS")"

EXTRA=()
if [ -n "$INIT" ]; then
  EXTRA+=(--init "$INIT")
fi

"$PY" research/train_dense_lm.py \
  --corpus "$CORPUS" \
  --out "$OUT/checkpoints/$RUN_NAME" \
  --dim 1280 --layers 14 --heads 16 --ff 5120 \
  --seq "$SEQ" --batch "$BATCH" --grad-accum "$GRAD_ACCUM" \
  --steps "$STEPS" --lr "$LR" --warmup "$WARMUP" \
  --save-every "$SAVE_EVERY" --log-every 25 --val-every "$VAL_EVERY" \
  "${EXTRA[@]}" \
  || fail "training failed"

echo "=== done $(date -u +%Y-%m-%dT%H:%M:%SZ) ==="
