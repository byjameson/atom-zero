"""Build JEPA Applied Round18 pod scripts with frozen SHA pins.

Generates ``run_round18.py`` (copy of frozen driver module), ``check_env.py``
(frozen-file/helper/data SHA pins + CUDA/tokenizers check), ``start_round18.sh``
and ``status_round18.py`` into an output directory.  No network/GPU/training.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

DEFAULT_WT = "/workspace/jepar18"
FROZEN_FILES = (
    "research/jepa_applied_round18_skill_fallback.py",
    "research/jepa_applied_round18_eval.py",
    "research/jepa_applied_round18_aggregate.py",
    "research/jepa_applied_round18_driver.py",
    "research/jepa_applied_round18_preflight.py",
    "research/jepa_applied_round18_eval_manifest.json",
    "research/jepa_applied_round18_e14_prompt_hashes.json",
)
DATA_PINS = {
    "data/skills_v24/arith_train.jsonl":
        "96da686ebcb130345ed22a1bdca0722da2903b789b0c88cc5f0b04c0c5359509",
    "data/skills_v24/date_train.jsonl":
        "2a6792e68a405eb414726804334abe25d66c02d6717c6361088afc3c1bd052c8",
    "data/skills_v24/manifest.json":
        "670692cd30550ba775d25ab5ea2f1dc361642b59aad94140740b37836b8783cf",
    "data/chat_en_bpe8k.json":
        "158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339",
}


def lf_sha256(path: Path) -> str:
    return hashlib.sha256(
        Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def frozen_pins(root: Path = ROOT) -> dict:
    root = Path(root)
    import jepa_applied_round18_eval as r18eval
    out = {}
    for rel in FROZEN_FILES:
        path = root / rel
        if not path.is_file():
            raise FileNotFoundError(f"missing frozen file {path}")
        out[Path(rel).name] = lf_sha256(path)
    # All helper files pinned by evaluator/trainer (LF-normalized SHAs).
    for rel, sha in r18eval.HELPER_FILE_SHAS.items():
        path = root / rel
        if not path.is_file():
            raise FileNotFoundError(f"missing helper file {path}")
        got = lf_sha256(path)
        if got != sha:
            raise ValueError(f"helper sha mismatch {rel}: {got} != {sha}")
        out[Path(rel).name] = sha
    return out


def check_env_source(pins: dict, wt: str = DEFAULT_WT) -> str:
    pins_literal = "\n".join(
        f'  {name!r}: {sha!r},' for name, sha in sorted(pins.items()))
    data_literal = "\n".join(
        f'  {name!r}: {sha!r},' for name, sha in sorted(DATA_PINS.items()))
    return f'''"""Remote environment and frozen-file check for JEPA Round18 Lium pod."""
from __future__ import annotations
import hashlib, json, os, sys
from pathlib import Path
WT = Path(os.environ.get("JEPA_ROUND18_WT", {wt!r}))
PINS = {{
{pins_literal}
}}
DATA_PINS = {{
{data_literal}
}}
bad = []
for name, expected in PINS.items():
    p = WT / "research" / name
    if not p.is_file():
        bad.append(f"missing {{name}}"); continue
    got = hashlib.sha256(
        p.read_bytes().replace(b"\\r\\n", b"\\n")).hexdigest()
    if got != expected:
        bad.append(f"sha mismatch {{name}}: {{got}} != {{expected}}")
for rel, expected in DATA_PINS.items():
    p = WT / rel
    if not p.is_file():
        bad.append(f"missing data {{rel}}"); continue
    got = hashlib.sha256(p.read_bytes()).hexdigest()
    if got != expected:
        bad.append(f"data sha mismatch {{rel}}: {{got}} != {{expected}}")
try:
    import torch
    cuda = torch.cuda.is_available()
    gpu = torch.cuda.get_device_name(0) if cuda else None
except Exception as exc:
    torch = None; cuda = False; gpu = None
    bad.append(f"torch failed: {{exc}}")
try:
    import tokenizers
    tokver = tokenizers.__version__
except Exception as exc:
    tokver = None
    bad.append(f"tokenizers failed: {{exc}}")
if tokver != "0.23.3":
    bad.append(f"tokenizers version {{tokver}} != 0.23.3")
if not cuda:
    bad.append("cuda not available")
# Import closure check for every frozen arm module.
for extra in (str(WT / "src"), str(WT / "research")):
    if extra not in sys.path:
        sys.path.insert(0, extra)
for modname in ("jepa_applied_round18_eval",
                "jepa_applied_round18_skill_fallback",
                "jepa_applied_round18_aggregate",
                "jepa_applied_round18_driver",
                "jepa_applied_round18_preflight"):
    try:
        __import__(modname)
    except Exception as exc:
        bad.append(f"import {{modname}} failed: {{exc}}")
env = {{"wt": str(WT), "pins": PINS, "data_pins": DATA_PINS,
       "cuda": cuda, "gpu": gpu, "torch": getattr(torch, "__version__", None),
       "tokenizers": tokver, "python": sys.version, "ok": not bad,
       "problems": bad}}
print(json.dumps(env, ensure_ascii=False))
(WT / "env_check.json").write_text(
    json.dumps(env, indent=2, sort_keys=True), encoding="utf-8")
if bad:
    sys.exit(1)
'''


def start_source(wt: str = DEFAULT_WT) -> str:
    return f'''#!/bin/bash
set -e
cd {wt}
export JEPA_ROUND18_WT={wt}
export PYTHONPATH={wt}/src:{wt}/research:${{PYTHONPATH:-}}
rm -f driver.log driver.out
nohup python run_round18.py "$@" > driver.out 2>&1 &
echo $! > driver.pid
sleep 2
echo "STARTED_PID $(cat driver.pid)"
'''


def status_source(wt: str = DEFAULT_WT) -> str:
    return f'''import json, os
from pathlib import Path
WT = Path(os.environ.get("JEPA_ROUND18_WT", {wt!r})); ART = WT / "artifacts"
pid_file = WT / "driver.pid"
pid = (int(pid_file.read_text().strip())
       if pid_file.exists() and pid_file.read_text().strip().isdigit()
       else None)
alive = False
if pid:
    try:
        os.kill(pid, 0); alive = True
    except OSError:
        alive = False
runs = sorted(p.name for p in ART.glob("run_*_s*.json")) if ART.exists() else []
models = sorted(p.name for p in ART.glob("model_*.pt")) if ART.exists() else []
log = WT / "driver.log"
tail = (log.read_text(encoding="utf-8", errors="replace").splitlines()[-8:]
        if log.exists() else [])
print(json.dumps({{"pid": pid, "alive": alive, "runs": runs,
                  "models": models, "log_tail": tail}}))
'''


def write_driver_bundle(out_dir: Path, root: Path = ROOT,
                        wt: str = DEFAULT_WT) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    root = Path(root)
    pins = frozen_pins(root)
    driver_src = (root / "research" /
                  "jepa_applied_round18_driver.py").read_text(encoding="utf-8")
    files = {
        "run_round18.py": driver_src,
        "check_env.py": check_env_source(pins, wt),
        "start_round18.sh": start_source(wt),
        "status_round18.py": status_source(wt),
    }
    for name, text in files.items():
        (out_dir / name).write_bytes(text.replace("\r\n", "\n").encode("utf-8"))
    return {"out_dir": str(out_dir), "pins": pins,
            "files": sorted(files)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    parser.add_argument("--wt", default=DEFAULT_WT)
    args = parser.parse_args(argv)
    info = write_driver_bundle(Path(args.out), root=ROOT, wt=args.wt)
    print(json.dumps(info, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
