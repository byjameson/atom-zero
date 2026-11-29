#!/bin/bash
set -euo pipefail
mkdir -p /workspace/atomzero/data/scratch_corpus_v3
tar -xf /workspace/atomzero150-code.tar -C /workspace/atomzero
TOK=$(cat /workspace/.hf_token)
for f in tokens.bin manifest.json; do
  curl -L --fail -sS -H "Authorization: Bearer $TOK" \
    -o "/workspace/atomzero/data/scratch_corpus_v3/$f" \
    "https://huggingface.co/datasets/byjameson/atomzero-artifacts/resolve/main/corpus/v3/$f"
done
rm -f /workspace/.hf_token
stat -c "%n %s" /workspace/atomzero/data/scratch_corpus_v3/tokens.bin \
  /workspace/atomzero/data/scratch_corpus_v3/manifest.json
python - <<'PY'
import json
p = "/workspace/atomzero/data/scratch_corpus_v3/manifest.json"
d = json.load(open(p, encoding="utf-8"))
print("tokens", d["tokens"], "sources", len(d["sources"]), "bytes", d["bytes"])
PY
