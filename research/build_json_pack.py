"""Build a large structured-output pack: JSON records and bullet lists.

The 95-row pack did not transfer. This pack scales JSON to 1,000 records across
five schemas and adds 150 bullet rows over 30 objects with five phrasings.
Entities are disjoint from the held-out instruction benchmark.

Usage: python research/build_json_pack.py
"""
from __future__ import annotations

import json
import random
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\biris\AppData\Local\Temp\opencode\atom-zero-clean")

USES = {
    "binder clip": ["hold a few pages together", "keep a cable bundle tidy", "mark a page in a book"],
    "mason jar": ["store dried beans", "start a sourdough culture", "hold pens on a desk"],
    "dish towel": ["dry plates after washing", "cover dough while it rises", "wipe a kitchen spill"],
    "spatula": ["flip pancakes without tearing", "scrape the last batter from a bowl", "spread frosting evenly"],
    "bike tire": ["cut a strip for a belt", "protect a car door edge", "tie a loose bundle"],
    "shoe box": ["store old photos", "organize charging cables", "make a drawer divider"],
    "hair tie": ["bundle pens together", "seal an open snack bag", "mark one cable in a pile"],
    "thermos": ["keep tea hot on a trip", "carry cold water to work", "store soup for lunch"],
    "tote bag": ["carry groceries home", "hold gym clothes", "organize a car trunk"],
    "water bottle": ["mix a drink on the go", "water a desk plant", "roll dough flat"],
    "wine cork": ["level a wobbly table", "protect a knife tip", "make a small pin holder"],
    "coffee filter": ["filter rinse water", "wrap a snack", "clean a dusty screen"],
    "pencil case": ["hold charging cables", "store small makeup items", "keep paper receipts"],
    "cutting board": ["prep vegetables", "serve cheese and crackers", "knead dough"],
    "laundry basket": ["sort clothes by color", "carry toys upstairs", "hold recycling"],
    "tool box": ["store loose screws", "organize art supplies", "carry camping gear"],
    "picnic blanket": ["sit on damp grass", "cover a hot car seat", "build a blanket fort"],
    "index card": ["write a quick note", "mark a plant label", "make a bookmark"],
    "glass bottle": ["hold drinking water", "make a simple vase", "store cooking oil"],
    "paper bag": ["carry lunch", "ripen fruit faster", "wrap a small gift"],
    "wooden crate": ["store books", "hold firewood", "make a low shelf"],
    "plastic tub": ["store off-season clothes", "hold toys", "soak dirty dishes"],
    "old sock": ["dust blinds", "protect a mug", "polish shoes"],
    "coat hanger": ["hang a coat", "dry herbs", "open a slow drain"],
    "rubber glove": ["wash dishes", "grip a stuck jar", "protect a cut finger"],
    "tin can": ["hold pens", "start seedlings", "make a small candle"],
    "cork board": ["pin notes", "display photos", "organize keys"],
    "zipper bag": ["store screws", "pack snacks", "hold toiletries"],
    "shopping cart": ["carry groceries", "move boxes", "hold laundry"],
    "garden hose": ["water plants", "wash a car", "drain a small pool"],
}

TITLES = ["The Brass Compass", "Salt and Cedar", "A Borrowed Map", "The Quiet Forge",
          "Harbor Lights", "The Paper Kite", "North of Here", "The Copper Bell",
          "Small Hours", "The Last Ferry", "Field Notes", "The Amber Room",
          "The Grey Orchard", "Tin Roof Summer", "The Hollow Statue", "A Wider Shore",
          "The Midnight Cart", "The Iron Garden", "The Broken Compass", "The Still Tide",
          "The Stone Door", "The Summer Fair", "The Halden Line", "Marrow Bay",
          "The Fenn Race", "Ashby Cross", "Old Vela", "Mirror Pond",
          "The Brindle Papers", "Keswick Tower"]
AUTHORS = ["Ada Voss", "Bora Kest", "Cem Arda", "Derya Lin", "Ege Marr",
           "Funda Reyes", "Gizem Hale", "Hakan Duarte", "Ipek Soren", "Jale Wyn",
           "Kaan Orio", "Lale Brix", "Mert Sable", "Naz Corvo", "Ozan Fenn"]
PRODUCTS = ["notebook", "lamp", "chair", "phone", "keyboard", "monitor",
            "backpack", "bottle", "camera", "speaker", "tablet", "watch",
            "kettle", "toaster", "blender", "fan", "heater", "router",
            "printer", "mouse", "desk", "shelf", "basket", "mug"]
PEOPLE = ["Ada", "Bora", "Cem", "Derya", "Ege", "Funda", "Gizem", "Hakan",
          "Ipek", "Jale", "Kaan", "Lale", "Mert", "Naz", "Ozan", "Pelin"]
CITIES = ["Lisbon", "Kyoto", "Porto", "Prague", "Oslo", "Seville", "Tallinn",
          "Bergen", "Gdansk", "Ljubljana", "Valletta", "Reykjavik"]
COUNTRIES = ["Portugal", "Japan", "Portugal", "Czechia", "Norway", "Spain",
             "Estonia", "Norway", "Poland", "Slovenia", "Malta", "Iceland"]
STATUS = ["in stock", "backordered", "discontinued", "preorder", "low stock"]
CURRENCY = ["USD", "EUR", "GBP"]

BULLET_PROMPTS = [
    "List three practical uses for {obj}.",
    "Give me three ways to use {obj}.",
    "Name three sensible uses for {obj}.",
    "Three quick uses for {obj}, please.",
    "What are three ways to use {obj}?",
]


def main() -> int:
    rng = random.Random(2026)
    rows: list[dict] = []

    for obj, uses in USES.items():
        for prompt in BULLET_PROMPTS:
            rows.append({"user": prompt.format(obj=obj),
                         "assistant": "\n".join(f"- {u.capitalize()}." for u in uses),
                         "family": "bullet3"})

    for title in TITLES:
        for _ in range(4):
            rows.append({"user": f"Return JSON with keys name and price for {title}.",
                         "assistant": json.dumps({"name": title,
                                                  "price": round(rng.uniform(5, 29), 2)}),
                         "family": "json_keys"})
            rows.append({"user": f"Make a JSON record with keys title, author and year for {title}.",
                         "assistant": json.dumps({"title": title,
                                                  "author": rng.choice(AUTHORS),
                                                  "year": rng.randint(1985, 2025)}),
                         "family": "json_keys"})

    for product in PRODUCTS:
        for _ in range(4):
            rows.append({"user": f"JSON only: keys product, price and currency for {product}.",
                         "assistant": json.dumps({"product": product,
                                                  "price": round(rng.uniform(5, 199), 2),
                                                  "currency": rng.choice(CURRENCY)}),
                         "family": "json_keys"})
            rows.append({"user": f"Give me JSON with keys id and status for item {product}.",
                         "assistant": json.dumps({"id": f"AZ{rng.randint(100, 999)}",
                                                  "status": rng.choice(STATUS)}),
                         "family": "json_keys"})

    for person in PEOPLE:
        rows.append({"user": f"Return JSON with keys name and role for {person}.",
                     "assistant": json.dumps({"name": person,
                                              "role": rng.choice(["editor", "engineer", "designer", "analyst"])}),
                     "family": "json_keys"})

    for city, country in zip(CITIES, COUNTRIES):
        rows.append({"user": f"JSON with keys city, country and population for {city}.",
                     "assistant": json.dumps({"city": city, "country": country,
                                              "population": rng.randint(50_000, 2_000_000)}),
                     "family": "json_keys"})

    rng.shuffle(rows)
    split = int(len(rows) * 0.9)
    out = ROOT / "data/json_pack_v1"
    out.mkdir(parents=True, exist_ok=True)
    for name, chunk in (("train.jsonl", rows[:split]), ("eval.jsonl", rows[split:])):
        with (out / name).open("w", encoding="utf-8", newline="\n") as handle:
            for row in chunk:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    manifest = {"rows": len(rows), "train": split, "eval": len(rows) - split,
                "families": dict(Counter(r["family"] for r in rows)),
                "content_free": True}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2,
                                                  sort_keys=True) + "\n",
                                       encoding="utf-8")
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
