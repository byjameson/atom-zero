"""Reference patch 1: doc_memory.DocMemory.add_blocks_result non-finite page stays digestible."""
from __future__ import annotations

import argparse
from pathlib import Path

TARGET = "src/atomzero/doc_memory.py"
OLD = '                except (TypeError, ValueError):\n'
NEW = '                except (TypeError, ValueError, OverflowError):\n'


def apply(repo: Path) -> None:
    target = repo / TARGET
    raw = target.read_text(encoding="utf-8")
    if OLD not in raw:
        raise SystemExit(f"reference patch 1: OLD block not found in {target}")
    target.write_text(raw.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".", help="repository root")
    args = parser.parse_args()
    apply(Path(args.repo).resolve())


if __name__ == "__main__":
    main()
