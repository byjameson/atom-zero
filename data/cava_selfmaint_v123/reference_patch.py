"""Reference fix for the disabled answerability gate refusal."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = """        return {
            "applied": self.enabled,
            "mode": self.mode,
            "probability": round(probability, 4),
            "threshold": round(self.threshold, 4),
            "refused": (self.mode == "enforce"
                        and probability < self.threshold),
            "reason": ("below_threshold"
                       if probability < self.threshold else "above_threshold"),
            "profile": self.reason,
        }
"""

NEW = """        if not self.enabled:
            return {
                "applied": False,
                "mode": self.mode,
                "probability": round(probability, 4),
                "threshold": round(self.threshold, 4),
                "refused": False,
                "reason": self.reason,
                "profile": self.reason,
            }
        return {
            "applied": True,
            "mode": self.mode,
            "probability": round(probability, 4),
            "threshold": round(self.threshold, 4),
            "refused": (self.mode == "enforce"
                        and probability < self.threshold),
            "reason": ("below_threshold"
                       if probability < self.threshold else "above_threshold"),
            "profile": self.reason,
        }
"""


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/answerability.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit("anchor not found: AnswerabilityGate.evaluate result")
    if text.count(OLD) != 1:
        raise SystemExit("anchor not unique: AnswerabilityGate.evaluate result")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("answerability_disabled_refusal reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
