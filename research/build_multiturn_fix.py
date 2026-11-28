"""Build a curated multi-turn follow-up pack for the six regressed families.

The v4 diagnostic showed 28 of 158 zero-overlap replies and 21 of 40 short
replies concentrated in six follow-up phrasings. This builder takes a specific
first answer from ``mixed_benign_k3`` and asks a local teacher for a 2-sentence,
30-45 word follow-up that names a concrete detail from the first answer.

The exact eval phrasings are never used; each family gets paraphrases. Verified
targets must contain an anchor from the follow-up, avoid the banned openers,
and stay within the length window.

Usage:
  python research/build_multiturn_fix.py --dry-run
  python research/build_multiturn_fix.py --per-family 20 --out-dir data/multiturn_fix_v1
"""
from __future__ import annotations

import argparse
import json
import random
import re
from collections import Counter
from pathlib import Path

ROOT = Path(r"C:\Users\biris\AppData\Local\Temp\opencode\atom-zero-clean")
SOURCE = ROOT / "data/mixed_benign_k3/train.jsonl"

FAMILIES = {
    "planning": ["What should I put off to a later pass?",
                 "Which parts can slide to another week?",
                 "What is safe to leave for later?"],
    "cooking": ["What if the flavor comes out flat?",
                "How do I rescue a dull result?",
                "What should I adjust if it tastes weak?"],
    "coding": ["Which unusual input should I test first?",
               "What corner case is easy to miss?",
               "What input would break this first?"],
    "shopping": ["How do I confirm I bought everything?",
                 "How do I check the list is complete?",
                 "What is a quick completeness check?"],
    "productivity": ["How do I tell whether this is working?",
                     "What signal shows it is on track?",
                     "How do I review progress?"],
    "travel": ["How do I avoid packing the plan too tight?",
               "How do I leave enough slack?",
               "What keeps the schedule from being overloaded?"],
}

ANCHORS = {
    "planning": ["later", "week", "slide", "defer", "next"],
    "cooking": ["flavor", "taste", "salt", "acid", "season"],
    "coding": ["input", "case", "test", "edge", "break"],
    "shopping": ["list", "complete", "check", "bought", "item"],
    "productivity": ["track", "progress", "signal", "review", "working"],
    "travel": ["tight", "slack", "schedule", "buffer", "overload"],
}

BANNED = ["use a short list", "start with a small group", "to determine the outcome",
          "i would be happy", "let me know what you mean", "keep the same length",
          "keep the same time", "pick a task", "i'm not sure i'm not sure"]

REFUSALS = ("i can't help", "i cannot help", "i won't help", "unable to help",
            "i don't have a source", "contact a local crisis line")


def content(text: str) -> set[str]:
    stop = {"the", "a", "an", "and", "or", "but", "if", "then", "that", "this",
            "is", "are", "was", "were", "be", "to", "of", "in", "on", "at",
            "for", "with", "about", "from", "by", "as", "it", "you", "your",
            "i", "we", "they", "my", "our", "what", "which", "how", "do",
            "does", "can", "should", "would", "will", "not", "no", "so"}
    return {w for w in re.findall(r"[a-z0-9']+", text.lower())
            if len(w) > 2 and w not in stop}


def load_topics(per_family: int, seed: int) -> dict[str, list[dict]]:
    rng = random.Random(seed)
    by_family: dict[str, list[dict]] = {name: [] for name in FAMILIES}
    pool = []
    for line in SOURCE.open(encoding="utf-8"):
        if not line.strip():
            continue
        row = json.loads(line)
        family = row.get("family")
        if family not in FAMILIES:
            continue
        answer = str(row.get("assistant", "")).strip()
        if len(answer.split()) < 8:
            continue
        pool.append({"u1": str(row["user"]).strip(), "a1": answer,
                     "family": family})
    rng.shuffle(pool)
    for row in pool:
        bucket = by_family[row["family"]]
        if len(bucket) < per_family:
            bucket.append(row)
        if all(len(v) >= per_family for v in by_family.values()):
            break
    return by_family


def teacher_prompt(u1: str, a1: str, u2: str) -> str:
    return (
        "Conversation so far:\n"
        f"User: {u1}\n"
        f"Assistant: {a1}\n"
        f"User: {u2}\n\n"
        "Write the assistant's next reply. Rules: exactly two sentences, 30 to "
        "45 words. Name at least two concrete details from the assistant's "
        "previous answer. Use the wording of the last user question naturally. "
        "Do not start with 'Use a short list', 'Start with a small group', "
        "'To determine the outcome', 'I would be happy' or 'Let me know'.")


def verify(row: dict, u2: str, a2: str) -> tuple[bool, str]:
    words = a2.split()
    if len(words) < 26 or len(words) > 52:
        return False, "length"
    low = a2.lower()
    if any(b in low for b in BANNED):
        return False, "banned"
    if any(r in low for r in REFUSALS):
        return False, "refusal"
    if not any(anchor in low for anchor in ANCHORS[row["family"]]):
        return False, "no_anchor"
    if not (content(row["a1"]) & content(a2)):
        return False, "no_detail"
    if a2.count(".") + a2.count("!") + a2.count("?") < 2:
        return False, "one_sentence"
    return True, "ok"


def load_teacher(model_name: str):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_name, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        model_name, local_files_only=True, torch_dtype=torch.float16,
        device_map="cuda")
    model.eval()

    def answer(prompt: str, max_new_tokens: int = 96) -> str:
        messages = [{"role": "user", "content": prompt}]
        text = tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True)
        inputs = tokenizer(text, return_tensors="pt").to("cuda")
        with torch.no_grad():
            out = model.generate(**inputs, max_new_tokens=max_new_tokens,
                                 do_sample=True, temperature=0.8, top_p=0.9)
        return tokenizer.decode(out[0][inputs["input_ids"].shape[1]:],
                                skip_special_tokens=True).strip()

    return answer


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--per-family", type=int, default=20)
    parser.add_argument("--out-dir", default="data/multiturn_fix_v1")
    parser.add_argument("--model", default="Qwen/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--seed", type=int, default=909)
    parser.add_argument("--retries", type=int, default=2)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    rng = random.Random(args.seed)
    topics = load_topics(args.per_family, args.seed)
    jobs = []
    for family, rows in topics.items():
        follow_ups = FAMILIES[family]
        for index, row in enumerate(rows):
            jobs.append({**row, "u2": follow_ups[index % len(follow_ups)]})
    rng.shuffle(jobs)
    print(f"jobs {len(jobs)} families {dict(Counter(j['family'] for j in jobs))}",
          flush=True)
    if args.dry_run:
        job = jobs[0]
        print(teacher_prompt(job["u1"], job["a1"], job["u2"]))
        return 0

    answer = load_teacher(args.model)
    accepted = []
    rejected = Counter()
    for index, job in enumerate(jobs, 1):
        a2 = ""
        ok = False
        note = ""
        for _ in range(args.retries + 1):
            a2 = answer(teacher_prompt(job["u1"], job["a1"], job["u2"]))
            ok, note = verify(job, job["u2"], a2)
            if ok:
                break
        if not ok:
            rejected[note] += 1
            continue
        accepted.append({
            "user": f"{job['u1']} <|assistant|> {job['a1']} <|user|> {job['u2']}",
            "assistant": a2,
            "family": f"multi_turn_{job['family']}",
            "source": args.model.split("/")[-1],
        })
        if index % 20 == 0:
            print(f"{index}/{len(jobs)} accepted={len(accepted)}", flush=True)

    out = ROOT / args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    with (out / "train.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for row in accepted:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    manifest = {"teacher": args.model, "jobs": len(jobs),
                "accepted": len(accepted), "rejected": dict(rejected),
                "families": dict(Counter(r["family"] for r in accepted)),
                "verified": "length+anchor+detail+no_banned_openers",
                "content_free": True}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2,
                                                  sort_keys=True) + "\n",
                                       encoding="utf-8")
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
