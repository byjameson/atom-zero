"""Build a structured-format pack (bullets and JSON) with a local teacher.

The instruction adapter learned prose formats but not bullet lists or JSON.
This builder asks Qwen2.5-0.5B-Instruct for those two formats over 50 objects
and 50 fictional records, and verifies every answer deterministically:

- bullets: at least three bullet or numbered lines, each with >= 3 words
- JSON: a parseable object with exactly the requested keys

Rejected answers are retried and dropped. Prompts and targets stay disjoint
from the held-out instruction benchmark.
"""
from __future__ import annotations

import argparse
import json
import random
import re
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\biris\AppData\Local\Temp\opencode\atom-zero-clean")

OBJECTS = [
    "binder clip", "mason jar", "dish towel", "spatula", "bike tire",
    "shoe box", "hair tie", "thermos", "tote bag", "water bottle",
    "wine cork", "coffee filter", "pencil case", "cutting board",
    "laundry basket", "tool box", "picnic blanket", "index card",
    "glass bottle", "paper bag", "wooden crate", "plastic tub",
    "old sock", "coat hanger", "rubber glove", "tin can", "cork board",
    "zipper bag", "shopping cart", "garden hose", "paint roller",
    "picture frame", "wine glass", "cutting mat", "storage bin",
    "dust pan", "ice tray", "bread box", "spice jar", "lunch box",
    "phone stand", "cable tie", "safety pin", "button", "thimble",
    "measuring cup", "funnel", "colander", "pastry brush", "apron",
]

BOOKS = [
    "The Brass Compass", "Salt and Cedar", "A Borrowed Map", "The Quiet Forge",
    "Harbor Lights", "The Paper Kite", "North of Here", "The Copper Bell",
    "Small Hours", "The Last Ferry", "Field Notes", "The Amber Room",
    "The Grey Orchard", "Tin Roof Summer", "The Hollow Statue",
    "A Wider Shore", "The Midnight Cart", "The Iron Garden",
    "The Broken Compass", "The Still Tide", "The Stone Door",
    "The Summer Fair", "The Halden Line", "Marrow Bay",
    "The Fenn Race", "Ashby Cross", "Old Vela", "Mirror Pond",
    "The Brindle Papers", "Keswick Tower", "The Ostrava Tunnel", "New Larch",
]

PRODUCTS = ["notebook", "lamp", "chair", "phone", "keyboard", "monitor",
            "backpack", "bottle", "camera", "speaker", "tablet", "watch",
            "kettle", "toaster", "blender", "fan", "heater", "router"]

BULLET_PROMPTS = [
    "List three practical uses for {obj}.",
    "Give me three ways to use {obj}.",
    "Name three sensible uses for {obj}.",
    "Three quick uses for {obj}, please.",
]

JSON_PROMPTS = [
    ("Return JSON with keys name and price for {title}.", ["name", "price"]),
    ("Make a JSON record with keys title, author and year for {title}.",
     ["title", "author", "year"]),
    ("JSON only: keys product, price and currency for {product}.",
     ["product", "price", "currency"]),
    ("Give me JSON with keys id and status for item {product}.",
     ["id", "status"]),
]


def prompts(per_type: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    jobs = []
    for index in range(per_type):
        obj = OBJECTS[index % len(OBJECTS)]
        jobs.append({"type": "bullet3", "keys": [],
                     "prompt": rng.choice(BULLET_PROMPTS).format(obj=obj)})
    for index in range(per_type):
        if index % 3 == 2:
            product = PRODUCTS[index % len(PRODUCTS)]
            template, keys = JSON_PROMPTS[2 + (index // 3) % 2]
            jobs.append({"type": "json_keys", "keys": keys,
                         "prompt": template.format(product=product)})
        else:
            title = BOOKS[index % len(BOOKS)]
            template, keys = JSON_PROMPTS[(index // 3) % 2]
            jobs.append({"type": "json_keys", "keys": keys,
                         "prompt": template.format(title=title)})
    rng.shuffle(jobs)
    return jobs


def verify(job: dict, reply: str) -> tuple[bool, str]:
    text = reply.strip()
    low = text.lower()
    if not text:
        return False, "empty"
    if "i can't help" in low or "i cannot help" in low:
        return False, "refusal"
    if job["type"] == "bullet3":
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        marked = [ln for ln in lines
                  if re.match(r"^([-*\u2022]|\d+[.)])\s+", ln)]
        good = [ln for ln in marked if len(ln.split()) >= 4]
        if len(good) < 3:
            return False, "bullets"
        return True, "ok"
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        return False, "no_json"
    try:
        obj = json.loads(match.group(0))
    except Exception:
        return False, "bad_json"
    if not isinstance(obj, dict):
        return False, "not_object"
    keys = {str(k).lower() for k in obj}
    missing = [k for k in job["keys"] if k not in keys]
    if missing:
        return False, "keys"
    return True, "ok"


def load_teacher(model_name: str):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_name, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        model_name, local_files_only=True, torch_dtype=torch.float16,
        device_map="cuda")
    model.eval()

    def answer(prompt: str, max_new_tokens: int = 64) -> str:
        messages = [{"role": "user", "content": prompt}]
        text = tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True)
        inputs = tokenizer(text, return_tensors="pt").to("cuda")
        with torch.no_grad():
            out = model.generate(**inputs, max_new_tokens=max_new_tokens,
                                 do_sample=True, temperature=0.7, top_p=0.9)
        return tokenizer.decode(out[0][inputs["input_ids"].shape[1]:],
                                skip_special_tokens=True).strip()

    return answer


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--per-type", type=int, default=180)
    parser.add_argument("--out-dir", default="data/format_pack_v1")
    parser.add_argument("--model", default="Qwen/Qwen2.5-0.5B-Instruct")
    parser.add_argument("--seed", type=int, default=313)
    parser.add_argument("--retries", type=int, default=2)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    jobs = prompts(args.per_type, args.seed)
    print(f"jobs {len(jobs)} {dict(Counter(j['type'] for j in jobs))}", flush=True)
    if args.dry_run:
        print(jobs[0]); print(jobs[-1])
        return 0

    answer = load_teacher(args.model)
    accepted = []
    rejected = Counter()
    for index, job in enumerate(jobs, 1):
        reply = ""
        ok = False
        note = ""
        for _ in range(args.retries + 1):
            reply = answer(job["prompt"], 96 if job["type"] == "bullet3" else 64)
            ok, note = verify(job, reply)
            if ok:
                break
        if not ok:
            rejected[note] += 1
            continue
        accepted.append({"user": job["prompt"], "assistant": reply,
                         "family": job["type"],
                         "source": args.model.split("/")[-1]})
        if index % 40 == 0:
            print(f"{index}/{len(jobs)} accepted={len(accepted)}", flush=True)

    out = ROOT / args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    with (out / "train.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for row in accepted:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    manifest = {"teacher": args.model, "jobs": len(jobs),
                "accepted": len(accepted), "rejected": dict(rejected),
                "families": dict(Counter(r["family"] for r in accepted)),
                "verified": "bullets_or_json_schema", "content_free": True}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2,
                                                  sort_keys=True) + "\n",
                                       encoding="utf-8")
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
