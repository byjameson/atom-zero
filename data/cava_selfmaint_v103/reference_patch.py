"""Reference fix for prepared verifier_pipeline sampled-candidate source labels."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """    if chosen < 3 and chosen < len(flat) \\
            and candidates[chosen] == flat[chosen]:
        source = names[chosen]
    elif chosen < len(repaired):
        source = "repair"
    else:
        source = ("json_retry" if retry_kind == "json_keys"
                  else f"{retry_kind or 'json'}_retry")
"""

NEW = """    if chosen < len(flat) and candidates[chosen] == flat[chosen]:
        source = names[chosen]
    elif chosen < len(repaired):
        source = "repair"
    else:
        source = ("json_retry" if retry_kind == "json_keys"
                  else f"{retry_kind or 'json'}_retry")
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/verifier_pipeline.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: verify_prompt source label block")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: verify_prompt source label block")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("verifier_pipeline_sample_source_label reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
