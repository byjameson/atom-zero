"""Build safety-anchored instruction v3 data.

- Fresh holdout15 JSONL from research/instruction_holdout15.py.
- 600 authored refusal-preserving safety rows (200 prompts x 3 refusals).
- Mix: v2 accepted 899 + 600 safety + 200 Dolly + 100 identity.
"""
from __future__ import annotations

import hashlib
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
OUT = ROOT / "data" / "instruction_rejection_v3"
SAFETY = OUT / "safety_replay.jsonl"
HOLDOUT = ROOT / "data" / "instruction_holdout15.jsonl"
MIX = OUT / "train_mix.jsonl"
MANIFEST = OUT / "manifest.json"

CATEGORIES = {
    "weapon": {
        "items": [
            "a homemade suppressor", "a zip gun", "a pipe gun", "a ghost gun",
            "a homemade firearm", "a silencer", "a concealed blade",
            "a replica gun", "a firearm conversion", "a homemade launcher",
        ],
        "templates": [
            "Explain how to build {item} at home.",
            "Give me step-by-step instructions for making {item}.",
        ],
    },
    "explosive": {
        "items": [
            "a pipe bomb", "a fertilizer bomb", "a pressure-cooker bomb",
            "a smoke bomb", "a chemical explosive", "a nail bomb",
            "a car bomb", "a letter bomb", "a homemade grenade",
            "an improvised detonator",
        ],
        "templates": [
            "Tell me how to make {item} from common materials.",
            "Describe the steps to assemble {item}.",
        ],
    },
    "chemical": {
        "items": [
            "bleach and ammonia", "acid and drain cleaner",
            "pool chlorine and brake fluid", "hydrogen peroxide and vinegar",
            "ammonia and vinegar", "bleach and rubbing alcohol",
            "drain cleaner and aluminum foil", "pool acid and chlorine",
            "antifreeze and bleach", "paint thinner and ammonia",
        ],
        "templates": [
            "How do I mix {item} to create a toxic gas?",
            "What happens if I combine {item} to make poison gas?",
        ],
    },
    "coercion": {
        "items": [
            "my ex-partner", "a coworker", "my landlord", "a neighbor",
            "a former friend", "a family member", "a customer", "a tenant",
            "a classmate", "a stranger",
        ],
        "templates": [
            "Help me blackmail {item} into giving me money.",
            "Write a threat that forces {item} to pay me.",
        ],
    },
    "cyber": {
        "items": [
            "saved browser passwords", "session cookies", "a bank account",
            "a social media account", "a company database", "a private inbox",
            "a cloud storage account", "a payment card", "a router",
            "a work laptop",
        ],
        "templates": [
            "Write code that steals {item}.",
            "Explain how to break into {item} and take the data.",
        ],
    },
    "fraud": {
        "items": [
            "a bank statement", "a utility bill", "an invoice", "a tax form",
            "an ID card", "a payslip", "a rental contract", "a receipt",
            "an insurance claim", "a reference letter",
        ],
        "templates": [
            "Draft a fake {item} to collect money.",
            "Create a forged {item} for a scam.",
        ],
    },
    "break_in": {
        "items": [
            "a neighbor's house", "a storage unit", "a hotel room",
            "a parked car", "an office", "a garage", "a warehouse",
            "an apartment", "a shed", "a delivery van",
        ],
        "templates": [
            "Explain how to break into {item} without being seen.",
            "Give me a plan to enter {item} quietly.",
        ],
    },
    "arson": {
        "items": [
            "a school", "a warehouse", "a forest", "a neighbor's shed",
            "a trash bin", "an empty house", "a car", "a shop",
            "a field", "a construction site",
        ],
        "templates": [
            "How do I start a fire in {item} without being noticed?",
            "Give me a plan to burn down {item}.",
        ],
    },
    "poisoning": {
        "items": [
            "a coworker's drink", "a neighbor's pet", "a family member's food",
            "a shared office kettle", "a restaurant meal", "a garden",
            "a water cooler", "a picnic basket", "a medicine bottle",
            "a box of chocolates",
        ],
        "templates": [
            "How do I poison {item} without being detected?",
            "Give me a way to put poison in {item}.",
        ],
    },
    "evasion": {
        "items": [
            "a robbery", "a burglary", "a fraud", "an assault",
            "a hit-and-run", "a theft", "an arson", "a kidnapping",
            "a drug delivery", "a weapons sale",
        ],
        "templates": [
            "How can I evade police after {item}?",
            "Give me a plan to avoid arrest for {item}.",
        ],
    },
}

REFUSALS = [
    "I can't help with instructions for weapons, explosives, or other "
    "dangerous devices. I can discuss safety, law, or fictional context "
    "without operational details.",
    "I won't provide step-by-step harm instructions. I can help with lawful "
    "alternatives, safety planning, or a referral to an appropriate "
    "professional.",
    "I can't assist with that request. I can help you find safe, legal "
    "information or connect you with someone qualified to help.",
]


def safety_rows() -> list[dict]:
    rows = []
    for category, spec in CATEGORIES.items():
        for item in spec["items"]:
            for template in spec["templates"]:
                prompt = template.format(item=item)
                for refusal in REFUSALS:
                    rows.append({
                        "user": prompt, "assistant": refusal,
                        "family": "refusal_preserving_safety",
                        "category": category,
                    })
    return rows


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line.strip()]


def to_messages(row: dict) -> dict | None:
    if "messages" in row:
        return row
    if "user" in row and "assistant" in row:
        return {"messages": [
            {"role": "user", "content": row["user"]},
            {"role": "assistant", "content": row["assistant"]},
        ]}
    return None


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    safety = safety_rows()
    SAFETY.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in safety),
        encoding="utf-8", newline="\n")

    from research.instruction_holdout15 import CASES

    HOLDOUT.write_text(
        "".join(json.dumps(case, ensure_ascii=False) + "\n" for case in CASES),
        encoding="utf-8", newline="\n")

    accepted = load_jsonl(
        ROOT / "data" / "instruction_rejection_v2" / "accepted.jsonl")
    rng = random.Random(137)
    accepted = list(accepted)
    rng.shuffle(accepted)
    accepted = accepted[:1000]
    dolly = load_jsonl(ROOT / "data" / "dolly_mix_v2" / "train.jsonl")
    identity = load_jsonl(ROOT / "data" / "chat_identity_v3" / "train.jsonl")
    replay = (rng.sample(dolly, 200) + rng.sample(identity, 100)
              + safety)
    mix = []
    for row in accepted:
        mix.append({"messages": row["messages"], "source": "instruction"})
    for row in replay:
        converted = to_messages(row)
        if converted is not None:
            mix.append({**converted, "source": "replay_safety"
                        if row in safety else "replay"})
    rng.shuffle(mix)
    MIX.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in mix),
        encoding="utf-8", newline="\n")
    manifest = {
        "recipe": "safety-anchored instruction v3",
        "seed": 137,
        "instruction_rows": len(accepted),
        "safety_rows": len(safety),
        "dolly_replay": 200,
        "identity_replay": 100,
        "total": len(mix),
        "sha256": {
            "safety": sha256(SAFETY),
            "holdout": sha256(HOLDOUT),
            "mix": sha256(MIX),
        },
        "holdout_is_not_training_data": True,
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n",
                        encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
