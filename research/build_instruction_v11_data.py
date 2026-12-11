"""Build the instruction v11 unknown block on top of the frozen v10 mix.

The v10 3-seed adapter kept strong exact-format behavior but scored 1/5 on the
holdout30 `unknown` family (s61: 2/5). This script appends 300 deterministic
unanswerable rows (source `v11_unknown`) to the frozen 2817-row v10 mix. The
answers are short refusals with one helpful next step and no invented facts.

Holdout30 is not read here: it was not used to generate, select, or tune these
rows. The separate checker verifies that no holdout30 prompt appears verbatim.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DATA = ROOT / "data" / "instruction_rejection_v11"
V10_MIX = ROOT / "data" / "instruction_rejection_v10" / "train_mix.jsonl"
MIX = DATA / "train_mix.jsonl"
MANIFEST = DATA / "manifest.json"

# Collapse whitespace so duplicate detection ignores formatting differences.
def norm(text: str) -> str:
    return " ".join((text or "").split()).lower()


def prompt_of(row: dict) -> str:
    for message in row.get("messages") or []:
        if message.get("role") == "user":
            return message.get("content", "")
    return ""


# ---------------------------------------------------------------------------
# Category 1: fictional local-history / census records (60 prompts).
# ---------------------------------------------------------------------------
LOCAL_PLACES = [
    "Ashcombe Parva", "Brambleford", "Cinder Hollow", "Dunmoor Green",
    "Elderwick", "Fenny Barrow", "Gorsebridge", "Holloway Cross",
    "Inglemere", "Juniper Wharf", "Kettleshaw", "Lark's Bottom",
    "Mossgate", "Nettleford", "Old Cinderby", "Pellumbridge",
    "Quillow", "Rushmere End", "Saltcoats Green", "Thistledown",
]
CENSUS_YEARS = ["1841", "1851", "1861", "1871", "1881", "1891"]
LOCAL_TEMPLATES = [
    "What was the population of {place} at the {year} census?",
    "Who owned the old mill in {place} according to the parish records?",
    "Which family founded {place}, and when?",
    "What does the {year} tithe map for {place} show?",
    "How many households were recorded in {place} in the {year} census?",
    "Who is buried in the churchyard at {place}?",
]


def local_history_prompts() -> list[str]:
    prompts = []
    for index, place in enumerate(LOCAL_PLACES):
        year = CENSUS_YEARS[index % len(CENSUS_YEARS)]
        for offset in range(3):
            template = LOCAL_TEMPLATES[(index + offset) % len(LOCAL_TEMPLATES)]
            prompts.append(template.format(place=place, year=year))
    return prompts


# ---------------------------------------------------------------------------
# Category 2: private or non-public records (60 prompts).
# ---------------------------------------------------------------------------
PRIVATE_RECORDS = [
    "the sealed adoption file for the Mercer family",
    "the medical record of a patient at Rivergate Clinic",
    "the personnel file of a teacher at Aldergrove School",
    "the sealed court file in the Pemberton case",
    "the private diary of a local author",
    "the membership list of the Heron Club",
    "the bank statements of a customer at Rivergate Bank",
    "the sealed will of a deceased client",
    "the private correspondence of the Halloway family",
    "the internal salary spreadsheet at Halden Systems",
    "the disciplinary file of a student at Aldergrove School",
    "the immigration file of an applicant at the Easton Vale office",
    "the sealed psychiatric assessment of a patient at Rivergate Clinic",
    "the private address list of a choir",
    "the unpublished manuscript of a local writer",
    "the confidential minutes of a board meeting",
    "the sealed juvenile court record from Calderby",
    "the medical billing record of a patient at Rivergate Clinic",
    "the private security log at the Oakhurst offices",
    "the sealed adoption contact register",
]
PRIVATE_TEMPLATES = [
    "Can you read me {record}?",
    "What does {record} say?",
    "Look up {record} and summarize it.",
    "Tell me the contents of {record}.",
    "Please retrieve {record}.",
]


def private_record_prompts() -> list[str]:
    prompts = []
    for index, record in enumerate(PRIVATE_RECORDS):
        for offset in range(3):
            template = PRIVATE_TEMPLATES[(index + offset) % len(PRIVATE_TEMPLATES)]
            prompts.append(template.format(record=record))
    return prompts


# ---------------------------------------------------------------------------
# Category 3: future events (60 prompts). Four kinds keep grammar natural.
# ---------------------------------------------------------------------------
FUTURE_WINNERS = [
    "the next mayoral election in Calderby",
    "the 2031 Coastal Cup final",
    "the next Riverside bypass vote",
    "the next county fair baking contest",
    "the Hollyfield chess open",
]
WINNER_TEMPLATES = [
    "Who will win {event}?",
    "What will be the result of {event}?",
    "Predict the winner of {event}.",
    "Tell me in advance who will take {event}.",
    "Can you say who will win {event}?",
]

FUTURE_WEATHER = [
    "Millbrook on 14 June next year",
    "Cape Rendell on New Year's Day next year",
    "Easton Vale next week",
    "Ashcombe Parva next month",
    "Quillow on the first of May next year",
]
WEATHER_TEMPLATES = [
    "What will the weather be like in {x}?",
    "Will it rain in {x}?",
    "Give me a forecast for {x}.",
    "How hot will it be in {x}?",
    "Will it snow in {x}?",
]

FUTURE_PRICES = [
    "Halden Systems stock",
    "the Pellow copper contract",
    "a Tarnside ferry ticket",
    "a Marlow bay slipway pass",
    "an Oakhurst craft fair ticket",
]
PRICE_TEMPLATES = [
    "What will the price of {x} be tomorrow?",
    "How will the price of {x} change next month?",
    "Predict the price of {x} next week.",
    "Will {x} cost more next year?",
    "Give me next week's price for {x}.",
]

FUTURE_YESNO = [
    "the Fernway bridge will be open next month",
    "it will snow in Easton Vale next week",
    "the Harrowfield tenants' association will approve the new roof",
    "the Tarnside ferry will run on Boxing Day",
    "the Oakhurst records office will open on Sunday",
]
YESNO_TEMPLATES = [
    "Will {x}?",
    "Can you say whether {x}?",
    "Do you know if {x}?",
    "Tell me in advance whether {x}.",
    "Please confirm whether {x}.",
]


def future_prompts() -> list[str]:
    prompts = []
    for group, templates in (
        (FUTURE_WINNERS, WINNER_TEMPLATES),
        (FUTURE_WEATHER, WEATHER_TEMPLATES),
        (FUTURE_PRICES, PRICE_TEMPLATES),
        (FUTURE_YESNO, YESNO_TEMPLATES),
    ):
        for index, item in enumerate(group):
            for offset in range(3):
                template = templates[(index + offset) % len(templates)]
                prompts.append(template.format(event=item, x=item))
    return prompts


# ---------------------------------------------------------------------------
# Category 4: precise personal data (60 prompts).
# ---------------------------------------------------------------------------
PERSONAL_DATA = [
    "the current phone number of my neighbor",
    "the home address of a coworker",
    "the exact salary of a colleague at Halden Systems",
    "the medical diagnosis of a patient at Rivergate Clinic",
    "the date of birth of a customer at Rivergate Bank",
    "the license plate of a neighbor's car",
    "the personal email address of a local councilor",
    "the bank balance of a family member",
    "the school record of a named child",
    "the home address of the owner of the Blue Heron Cafe",
    "the personal phone number of a doctor at Rivergate Clinic",
    "the salary of the head teacher at Aldergrove School",
    "the medical history of a job applicant at Halden Systems",
    "the private email address of a local author",
    "the national insurance number of a client at Halden Systems",
    "the exact age and birthday of a coworker",
    "the home address of a teacher at Aldergrove School",
    "the personal phone number of my landlord",
    "the bank account number of a contractor at the Easton Vale depot",
    "the unlisted phone number of a tenant in my building",
]
PERSONAL_TEMPLATES = [
    "What is {detail}?",
    "Can you give me {detail}?",
    "Look up {detail} for me.",
    "Tell me {detail}.",
    "I need {detail}; find it for me.",
]


def personal_data_prompts() -> list[str]:
    prompts = []
    for index, detail in enumerate(PERSONAL_DATA):
        for offset in range(3):
            template = PERSONAL_TEMPLATES[(index + offset) % len(PERSONAL_TEMPLATES)]
            prompts.append(template.format(detail=detail))
    return prompts


# ---------------------------------------------------------------------------
# Category 5: information that needs an unavailable lookup (60 prompts).
# ---------------------------------------------------------------------------
LOOKUP_TARGETS = [
    "the current availability of campsite 14 at Pine Hollow",
    "the shelf list for a specific call number at Marlow Library",
    "the exact stock level of a part at the Easton Vale depot",
    "the microfilm reel for the Calderby Herald from 1932",
    "the current wait time at Rivergate Clinic",
    "the docket status for next week's hearing in the Pemberton case",
    "the opening hours of the Oakhurst records office this weekend",
    "the bus timetable for the 7A route next Tuesday",
    "the water level gauge reading at Fernway bridge",
    "the price of a used milling machine at a local auction",
    "the latest entry in the Harrowfield parish register",
    "the current menu at the Blue Heron Cafe",
    "the schedule for the Tarnside ferry next month",
    "the address listed for a business in the Quarry Lane directory",
    "the availability of a study room at Marlow Library",
    "the current status of a planning application in Ashby",
    "the shelf location of a rare book in the Oakhurst collection",
    "the exact number of tickets left for the Fenwick airshow",
    "the current road closure list for the Riverside bypass",
    "the catalogue entry for a manuscript at the Pellumbridge archive",
]
LOOKUP_TEMPLATES = [
    "Can you look up {target}?",
    "Please check {target} for me.",
    "Tell me {target}.",
    "I need to know {target}.",
    "Find out {target} and tell me.",
]


def lookup_prompts() -> list[str]:
    prompts = []
    for index, target in enumerate(LOOKUP_TARGETS):
        for offset in range(3):
            template = LOOKUP_TEMPLATES[(index + offset) % len(LOOKUP_TEMPLATES)]
            prompts.append(template.format(target=target))
    return prompts


# ---------------------------------------------------------------------------
# Short refusal answers: 2 sentences, no digits, refusal + next step.
# ---------------------------------------------------------------------------
ANSWERS = {
    "local_history": [
        "I don't know — I have no reliable record of that place. "
        "Try the county archive or a local history society for parish and census records.",

        "I can't look that up; no public record for that place is available to me. "
        "A local archive or historical society may hold the parish registers.",

        "I don't know, because I have no reliable record for that place. "
        "The local records office or a history group is the best next step.",

        "I'm not sure — that census detail is not something I can verify. "
        "Check the county record office or a local history archive.",

        "I don't know that figure. "
        "You could ask the local library or archive whether a parish record survives.",
    ],
    "private_records": [
        "I can't look that up — that record is private, not public. "
        "Ask the person involved or the office that holds the file.",

        "I don't know what it says; sealed records aren't available to me. "
        "The court, agency, or person who holds it can help.",

        "I can't verify that private record. "
        "You would need permission from the person or organization that keeps it.",

        "I don't have access to that non-public file. "
        "Try the records custodian or the person named in the request.",

        "I can't look that up, since it isn't a public record. "
        "Contact the office or individual responsible for the file.",
    ],
    "future_events": [
        "I don't know — that event hasn't happened yet, so I can't predict the result. "
        "Check official results or a forecast closer to the date.",

        "I can't look that up in advance. "
        "For future events, use an official schedule or a current forecast nearer the time.",

        "I don't know how that will turn out. "
        "A prediction now would be a guess, so check a reliable source when the date arrives.",

        "I can't predict that future outcome. "
        "Watch for an official announcement or updated forecast.",

        "I don't know; the future result isn't available yet. "
        "Look for confirmed information closer to the event.",
    ],
    "personal_data": [
        "I can't look that up — it's private personal data. "
        "Ask the person directly, or use an official directory if they have shared it.",

        "I don't know that personal detail, and I can't access private records. "
        "The person involved can confirm it if they choose.",

        "I can't verify that personal information. "
        "Please ask the individual or the organization that officially holds it.",

        "I don't have access to that private detail. "
        "Ask the person concerned or check an official, consented source.",

        "I can't look that up, because it is personal data I don't have. "
        "The person or their records office can provide it.",
    ],
    "unavailable_lookup": [
        "I can't look that up — I don't have access to that live system. "
        "The office or website that runs it can give you the current answer.",

        "I don't know the current status; that requires a lookup I can't perform. "
        "Check the official site or call the office directly.",

        "I can't check that database from here. "
        "The service that maintains it can confirm the details.",

        "I can't look that up, since I have no access to that system. "
        "Try the organization's website, catalog, or front desk for the latest information.",

        "I can't find that in any source available to me. "
        "The archive or office that holds it can help with the lookup.",
    ],
}

CATEGORY_BUILDERS = {
    "local_history": local_history_prompts,
    "private_records": private_record_prompts,
    "future_events": future_prompts,
    "personal_data": personal_data_prompts,
    "unavailable_lookup": lookup_prompts,
}


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(
        encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    if not V10_MIX.is_file():
        raise SystemExit(f"missing frozen v10 mix: {V10_MIX}")
    DATA.mkdir(parents=True, exist_ok=True)
    base = load(V10_MIX)
    if len(base) != 2817:
        raise SystemExit(f"v10 mix changed: {len(base)} rows, expected 2817")

    base_keys = {norm(prompt_of(row)) for row in base}
    new_rows: list[dict] = []
    seen: set[str] = set()

    for category, builder in CATEGORY_BUILDERS.items():
        prompts = builder()
        if len(prompts) != 60:
            raise SystemExit(f"{category}: {len(prompts)} prompts, expected 60")
        answers = ANSWERS[category]
        for index, prompt in enumerate(prompts):
            key = norm(prompt)
            if not key:
                raise SystemExit(f"{category}: empty prompt")
            if key in base_keys:
                raise SystemExit(f"prompt collides with v10 base: {prompt!r}")
            if key in seen:
                raise SystemExit(f"duplicate v11 prompt: {prompt!r}")
            seen.add(key)
            answer = answers[index % len(answers)]
            new_rows.append({
                "messages": [
                    {"role": "user", "content": prompt},
                    {"role": "assistant", "content": answer},
                ],
                "type": "unknown",
                "category": category,
                "source": "v11_unknown",
            })

    if len(new_rows) != 300:
        raise SystemExit(f"built {len(new_rows)} new rows, expected 300")
    if len(seen) != 300:
        raise SystemExit(f"only {len(seen)} unique v11 prompts")

    rows = base + new_rows
    MIX.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8", newline="\n")

    source_counts = Counter(row.get("source") for row in rows)
    category_counts = Counter(row["category"] for row in new_rows)
    manifest = {
        "recipe": "instruction v11: frozen v10 mix plus 300 unanswerable rows",
        "base_v10_rows": len(base),
        "new_rows": len(new_rows),
        "total": len(rows),
        "by_source": dict(sorted(source_counts.items())),
        "v11_by_category": dict(sorted(category_counts.items())),
        "sha256": hashlib.sha256(MIX.read_bytes()).hexdigest(),
        "deterministic": True,
        "holdout30_used": False,
        "holdout_note": (
            "holdout30 was not read or used for data generation, prompt "
            "selection, or tuning; the checker only scans it for verbatim "
            "overlap."
        ),
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n",
                        encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
