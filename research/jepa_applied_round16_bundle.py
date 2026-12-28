"""Build the JEPA Applied Round16 Lium pod driver scripts.

Generates ``run_round16.py`` (copy of the frozen driver module),
``check_env.py`` (pinned file SHAs + CUDA/tokenizers check),
``start_round16.sh`` and ``status_round16.py`` into an output directory.
The scripts embed the frozen Round16 file SHAs of this worktree at build time.
No network, GPU or training is launched here.
"""
from __future__ import annotations

import argparse
import hashlib
import shlex
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

FROZEN_FILES = (
    "research/jepa_applied_round16_skill_fallback.py",
    "research/jepa_applied_round16_eval.py",
    "research/jepa_applied_round16_aggregate.py",
    "research/jepa_applied_round16_driver.py",
    "research/jepa_applied_round16_eval_manifest.json",
    "research/jepa_applied_round16_e12_prompt_hashes.json",
    "research/jepa_applied_round15_e11_prompt_hashes.json",
    "research/jepa_applied_round15_eval_manifest.json",
)
DEFAULT_WT = "/workspace/jepar16"


def lf_sha256(path: Path) -> str:
    return hashlib.sha256(
        Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def frozen_pins(root: Path = ROOT) -> dict:
    root = Path(root)
    out = {}
    for rel in FROZEN_FILES:
        path = root / rel
        if not path.is_file():
            raise FileNotFoundError(f"missing frozen file {path}")
        out[Path(rel).name] = lf_sha256(path)
    return out


def check_env_source(pins: dict, wt: str = DEFAULT_WT) -> str:
    pins_literal = "\n".join(
        f'  {name!r}: {sha!r},' for name, sha in sorted(pins.items()))
    return f'''"""Remote environment and frozen-file check for JEPA Round16 Lium pod."""
from __future__ import annotations
import hashlib, json, sys
from pathlib import Path
WT = Path({wt!r})
PINS = {{
{pins_literal}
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
try:
    import torch
    cuda = torch.cuda.is_available()
    gpu = torch.cuda.get_device_name(0) if cuda else None
except Exception as exc:
    cuda = False; gpu = None; bad.append(f"torch failed: {{exc}}")
try:
    import tokenizers
    tokver = tokenizers.__version__
except Exception as exc:
    tokver = None; bad.append(f"tokenizers failed: {{exc}}")
if tokver != "0.23.3":
    bad.append(f"tokenizers version {{tokver}} != 0.23.3")
if not cuda:
    bad.append("cuda not available")
env = {{"wt": str(WT), "pins": PINS, "cuda": cuda, "gpu": gpu,
       "tokenizers": tokver, "python": sys.version, "ok": not bad,
       "problems": bad}}
print(json.dumps(env, ensure_ascii=False))
(WT / "env_check.json").write_text(
    json.dumps(env, indent=2, sort_keys=True), encoding="utf-8")
if bad:
    sys.exit(1)
'''


def start_source(wt: str = DEFAULT_WT) -> str:
    q = shlex.quote(wt)
    return f'''#!/bin/bash
set -e
cd {q}
rm -f driver.log driver.out
nohup python run_round16.py > driver.out 2>&1 &
echo $! > driver.pid
sleep 2
echo "STARTED_PID $(cat driver.pid)"
'''


def status_source(wt: str = DEFAULT_WT) -> str:
    return f'''import json, os
from pathlib import Path
WT = Path({wt!r}); ART = WT / "artifacts"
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
targets = sorted(p.name for p in ART.glob("teacher_outcome_topk_s*.pt")
                 ) if ART.exists() else []
log = WT / "driver.log"
tail = (log.read_text(encoding="utf-8", errors="replace").splitlines()[-8:]
        if log.exists() else [])
print(json.dumps({{"pid": pid, "alive": alive, "runs": runs,
                  "models": models, "outcome_targets": targets,
                  "log_tail": tail}}))
'''


def write_driver_bundle(out_dir: Path, root: Path = ROOT,
                        wt: str = DEFAULT_WT) -> dict:
    """Write the four pod scripts into out_dir; return pins/paths."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    root = Path(root)
    pins = frozen_pins(root)
    driver_src = (root / "research" /
                  "jepa_applied_round16_driver.py").read_text(encoding="utf-8")
    # Keep the driver script standalone; default wt can be overridden by env.
    files = {
        "run_round16.py": driver_src,
        "check_env.py": check_env_source(pins, wt),
        "start_round16.sh": start_source(wt),
        "status_round16.py": status_source(wt),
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
    import json
    print(json.dumps(info, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
