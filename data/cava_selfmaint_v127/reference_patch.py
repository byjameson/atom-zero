"""Reference fix for merge_lora dropping the QKV bias adapter."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """                    if module.base.in_proj_bias is not None:
                        module.base.in_proj_bias.add_(
                            delta.to(module.base.in_proj_bias.dtype))
"""

NEW = """                    if module.base.in_proj_bias is None:
                        module.base.in_proj_bias = nn.Parameter(
                            delta.detach().clone())
                    else:
                        module.base.in_proj_bias.add_(
                            delta.to(module.base.in_proj_bias.dtype))
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/lora.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: merge_lora bias merge")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: merge_lora bias merge")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("lora_merge_bias_adapter reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
