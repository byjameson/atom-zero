"""Verify the ModelScope 1.5B sharded release."""
from __future__ import annotations

import json
import math
import urllib.request

from modelscope.hub.api import HubApi

REPO = "byjameson/atom-zero-1.5b"
WEIGHTS = 3_087_466_808
PART_MB = 8
EXPECTED = math.ceil(WEIGHTS / (PART_MB * 1024 * 1024))


def main() -> int:
    files = HubApi().get_model_files(REPO, revision="master", recursive=True)
    names = {item.get("Path", ""): int(item.get("Size", 0)) for item in files}
    parts = {name: size for name, size in names.items()
             if name.startswith("model.safetensors.part")}
    readme = ""
    try:
        with urllib.request.urlopen(
                f"https://modelscope.cn/models/{REPO}/resolve/master/README.md",
                timeout=30) as response:
            readme = response.read().decode("utf-8", "replace")
    except Exception as exc:
        print("readme_error", type(exc).__name__, getattr(exc, "code", ""))
    total = sum(parts.values())
    report = {
        "files": len(names),
        "parts": len(parts),
        "expected_parts": EXPECTED,
        "part_bytes": total,
        "weights_bytes": WEIGHTS,
        "join_parts": "join_parts.py" in names,
        "card_3_0": "3.0.0" in readme,
        "safetensors_single": "model.safetensors" in names,
    }
    ok = (len(parts) == EXPECTED and total == WEIGHTS
          and report["join_parts"] and report["card_3_0"]
          and not report["safetensors_single"])
    report["ok"] = ok
    print(json.dumps(report, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
