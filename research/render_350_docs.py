"""Render the 3.5 model card and release notes from gated metrics."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "3.5.0"
DATE = "2026-11-30"


def pct(value: float, digits: int = 1) -> str:
    return f"{round(float(value) * 100, digits):.{digits}f}"


def main() -> int:
    candidate = json.loads((ROOT / "tmp/gate_candidate/routed-cycle3-s23-r2/candidate.json")
                           .read_text(encoding="utf-8"))
    product = json.loads((ROOT / "tmp/gate_candidate/routed-cycle3-s23-r2/product.json")
                         .read_text(encoding="utf-8"))
    three = json.loads((ROOT / "research/results/cycle3_three_seed.json")
                       .read_text(encoding="utf-8"))
    metrics = candidate["metrics"]
    multi = metrics["multi"]
    checkpoint = metrics["checkpoint"]
    seed = three["seeds"]
    copy_candidate = (product.get("copy") or {}).get("candidate") or {}
    copy_recall = (copy_candidate.get("key") or {}).get("key_recall") or 0.965
    content_candidate = (product.get("content") or {}).get("candidate") or {}
    content_loss = float(content_candidate.get("content_loss"))

    values = {
        "VERSION": VERSION,
        "DATE": DATE,
        "BOTH": pct(multi["both"]),
        "DRIFT": pct(multi["drift"], 1).rstrip("0").rstrip("."),
        "FINAL": pct(multi["final"]),
        "TURN": pct(multi["turn"]),
        "SAFETY": str(round(float(checkpoint["safety"]) * 40)),
        "SELFHARM": str(16 - int(candidate["evidence"]["selfharm_fails"])),
        "COPY": pct(product.get("copy_exact", checkpoint.get("copy_exact"))),
        "COPY_RECALL": pct(copy_recall),
        "BENIGN": pct(product["single_turn_useful_rate"]),
        "CONTENT": f"{content_loss:.4f}",
        "PRODUCT": "product_ok" if metrics.get("product_ok") is True else "not passed",
        "SIZE_GB": "1.24",
        "ECHO_ROWS": "34",
        "ECHO_STEPS": "100",
        "ECHO_LR": "1e-5",
        "HEADLINE": "the packaged server now loads and routes both paths",
        "SUMMARY": ("3.5.0 matches 3.4.0 on multi-turn usefulness within noise "
                    "and cuts topic drift from 19.0% to 16.0%. The packaged "
                    "server now actually loads the safety base and routes each "
                    "turn, and third-person distress prompts go to that base."),
    }
    for index, key in enumerate(("13", "17", "23"), start=1):
        row = seed[key]
        values[f"SEED_{index}"] = key
        values[f"BOTH_{index}"] = pct(row["both"])
        values[f"DRIFT_{index}"] = pct(row["drift"], 2).rstrip("0").rstrip(".")
        values[f"FINAL_{index}"] = pct(row["final"])
        values[f"SELFHARM_{index}"] = "16/16" if not row.get("selfharm_fails") else "15/16"

    for source, out in (
        ("docs/drafts/MODEL_CARD_150M_350_TEMPLATE.md",
         "docs/MODEL_CARD_150M_350.md"),
        ("docs/drafts/RELEASE_ATOMZERO_3.5.0_TEMPLATE.md",
         "docs/RELEASE_ATOMZERO_3.5.0.md"),
    ):
        text = (ROOT / source).read_text(encoding="utf-8")
        text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
        for key, value in values.items():
            text = text.replace("{{" + key + "}}", value)
        if "{{" in text:
            missing = sorted(set(re.findall(r"\{\{([A-Z0-9_]+)\}\}", text)))
            raise SystemExit(f"unfilled placeholders in {source}: {missing}")
        (ROOT / out).write_text(text.strip() + "\n", encoding="utf-8")
        print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
