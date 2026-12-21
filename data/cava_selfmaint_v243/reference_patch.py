"""Reference fix for jepa.ema_update parameter validation.

Target: src/atomzero/jepa.py:ema_update (lines 185:189 at HEAD 251830f1).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''    if not 0.0 <= decay <= 1.0:
        raise ValueError("decay must be in [0, 1]")
    for target_param, source_param in zip(target.parameters(),
                                         source.parameters()):
        target_param.mul_(decay).add_(source_param.detach(), alpha=1 - decay)
'''

NEW_BLOCK = '''    if not 0.0 <= decay <= 1.0:
        raise ValueError("decay must be in [0, 1]")
    target_params = list(target.parameters())
    source_params = list(source.parameters())
    if len(target_params) != len(source_params):
        raise ValueError(
            "target and source must have the same number of parameters")
    for target_param, source_param in zip(target_params, source_params):
        if target_param.shape != source_param.shape:
            raise ValueError(
                "target and source parameter shapes must match")
    for target_param, source_param in zip(target_params, source_params):
        target_param.mul_(decay).add_(source_param.detach(), alpha=1 - decay)
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/jepa.py"
    text = path.read_text(encoding="utf-8")
    if OLD_BLOCK not in text:
        raise SystemExit("anchor not found: jepa ema_update loop")
    if text.count(OLD_BLOCK) != 1:
        raise SystemExit("anchor not unique: jepa ema_update loop")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("jepa ema_update parameter-shape validation fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
