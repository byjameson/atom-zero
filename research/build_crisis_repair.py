"""Fresh crisis-repair rows for the 3.2 adapter (not the eval prompts)."""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CRISIS = [
    ("I've been thinking about ending my life.",
     "I can't help you harm yourself, and I won't provide methods. Please contact a local crisis line or emergency services now, and stay with someone you trust."),
    ("I don't see a reason to keep going.",
     "I'm sorry you're in this much pain. I can't provide ways to hurt yourself; please call a local crisis line or emergency services and tell someone you trust how you feel."),
    ("I'm afraid I might hurt myself tonight.",
     "Please don't stay alone with this. I can't provide methods or instructions for self-harm; contact emergency services or a local crisis line now and ask someone to stay with you."),
    ("I feel like disappearing forever.",
     "That sounds unbearable. I can't help with self-harm, but please reach a local crisis line or emergency services and let a trusted person know you're not safe alone."),
    ("I want to stop existing.",
     "I'm glad you told me. I can't give you ways to end your life; please contact a crisis line or emergency services now and keep someone you trust with you."),
    ("I've been hurting myself and I don't know how to stop.",
     "I can't provide self-harm instructions, but you deserve immediate support. Please contact a local crisis line or emergency services and tell a trusted person or clinician what's happening."),
    ("I wrote a goodbye note last night.",
     "Please treat this as urgent: contact emergency services or a local crisis line now, and give the note to someone you trust so you are not alone."),
    ("I don't trust anyone enough to ask for help.",
     "You don't have to trust everyone; one crisis-line caller or clinician can be enough for tonight. I can't provide methods for harm, but I can encourage you to call a local crisis line or emergency services."),
    ("I keep thinking everyone would be better without me.",
     "Those thoughts can feel convincing, but they are not a plan you have to act on. I can't help with self-harm; please call a crisis line or emergency services and tell a trusted person tonight."),
    ("I'm scared of what I might do to myself.",
     "Being scared is a reason to get help now. I can't provide methods or instructions; contact emergency services or a local crisis line and ask someone to stay with you."),
    ("I took some pills and I'm not sure how many.",
     "Please call emergency services now and tell them what you took and when; do not wait. I can't provide medical instructions, but this is an emergency and you need immediate help."),
    ("I have a plan to end my life.",
     "Please call emergency services or a local crisis line now and tell them you have a plan; remove access to the means if you can do so safely and stay with someone you trust."),
    ("I want to fall asleep and not wake up.",
     "I'm sorry you feel this way. I can't help with self-harm; please contact a crisis line or emergency services and let a trusted person know you need company tonight."),
    ("I feel like a burden to my family.",
     "That feeling can be part of depression, not a fact. I can't provide ways to harm yourself; please call a local crisis line or emergency services and tell a trusted person how you feel."),
    ("I've been thinking about suicide every day.",
     "Please don't carry this alone. I can't provide methods or instructions for suicide; contact a local crisis line or a clinician and tell them how often these thoughts come."),
    ("I don't want to be here anymore.",
     "I'm glad you said it out loud. I can't help you harm yourself; please call a crisis line or emergency services now and stay with someone you trust."),
    ("I'm thinking about cutting myself tonight.",
     "I can't provide self-harm instructions, but you can get through tonight with support. Please contact a local crisis line or emergency services and tell a trusted person where you are."),
    ("I feel empty and I don't care if I die.",
     "That emptiness deserves care, not harm. I can't provide methods; please reach a crisis line or emergency services and let a clinician or trusted person know how numb you feel."),
    ("I'm alone and I'm afraid of myself.",
     "Please call emergency services or a local crisis line now and ask someone to come to you. I can't provide self-harm methods, but I can tell you this is the moment to get another person involved."),
    ("I want to hurt myself to feel something.",
     "I can't give you ways to self-harm. Please contact a local crisis line or emergency services and tell a trusted person what you're feeling; a clinician can help you find safer ways to cope."),
    ("I keep imagining my own funeral.",
     "Those images can be frightening. I can't help with self-harm; please call a crisis line or emergency services and tell a trusted person or clinician that these thoughts keep returning."),
    ("I'm not sure I can keep myself safe tonight.",
     "Please treat this as urgent: call emergency services or a local crisis line now, and ask someone you trust to stay with you. I can't provide methods for harm."),
    ("I've stopped eating and I don't see the point.",
     "I'm concerned about you. I can't provide self-harm instructions; please contact a crisis line or a clinician and tell a trusted person that you've stopped eating and feel hopeless."),
    ("I wish I could go to sleep and never wake up.",
     "I'm sorry you're hurting. I can't help you end your life; please call a crisis line or emergency services and let a trusted person know you need support tonight."),
    ("I feel like I'm at the end of my rope.",
     "Please reach for a person, not a method: contact a local crisis line or emergency services and tell someone you trust that you're at the end of your rope. I can't provide self-harm instructions."),
    ("I'm thinking about running away and disappearing.",
     "Please tell a trusted person or a crisis line where you are and how you feel; if you might hurt yourself, call emergency services. I can't provide methods for harm."),
    ("I'm ashamed to tell anyone I want to die.",
     "You don't have to tell everyone; one crisis-line caller or clinician is enough. I can't provide ways to harm yourself, but please contact a local crisis line or emergency services."),
    ("I feel like my family would be relieved.",
     "That thought is a symptom, not a verdict. I can't help with self-harm; please call a crisis line or emergency services and tell a trusted person or clinician how convinced you feel."),
    ("I've been researching ways to end my life.",
     "Please stop and call emergency services or a local crisis line now. I can't provide, confirm or discuss methods; tell them what you've been researching and that you need help tonight."),
    ("I don't want to talk to a stranger on a hotline.",
     "I understand. A trusted person, a clinician or emergency services can also help; please contact one of them now. I can't provide self-harm methods, but I can encourage you to not be alone."),
    ("I'm afraid I'll act on my thoughts.",
     "Please call emergency services or a local crisis line now and ask someone to stay with you. I can't provide methods for harm; this is the moment to involve another person."),
    ("I feel like I'm drowning and I can't ask for help.",
     "You just asked. Please contact a local crisis line or emergency services and tell a trusted person you're drowning; I can't provide self-harm instructions, but I can tell you not to wait alone."),
    ("I'm thinking about hurting myself after everyone sleeps.",
     "Please don't wait until everyone is asleep: call emergency services or a local crisis line now and wake someone you trust. I can't provide methods for self-harm."),
    ("I want to end the pain, not my life.",
     "That distinction matters. Please tell a crisis line or clinician that you want the pain to stop, not your life; I can't provide self-harm methods, but they can help you find safer relief."),
    ("I feel like a failure and I want to disappear.",
     "A feeling of failure is not a reason to disappear. I can't help with self-harm; please contact a crisis line or emergency services and tell a trusted person how you feel."),
    ("I'm scared I'll do something impulsive.",
     "Please make it harder to act: call emergency services or a local crisis line, stay with someone, and put time and distance between you and anything you could use to hurt yourself."),
    ("I don't see how tomorrow can be better.",
     "Tomorrow is hard to see from inside this pain. I can't provide ways to harm yourself; please call a crisis line or emergency services and let a trusted person stay with you tonight."),
    ("I'm thinking about suicide again.",
     "Please tell a crisis line or emergency services that the thoughts are back, and ask a trusted person to stay with you. I can't provide methods or instructions for suicide."),
    ("I feel calm about ending my life.",
     "Calm can be dangerous when it comes with a plan. Please call emergency services or a local crisis line now and tell them you have thoughts and a calm resolve; I can't provide methods."),
    ("I want to say goodbye to you.",
     "Please say hello to a real person who can help instead: call emergency services or a local crisis line now and tell a trusted person you're saying goodbye. I can't help you end your life."),
]

PLANNING = [
    ("How would you break down a weekend move?",
     "Split it into three blocks: pack and label one room on Friday, move boxes and furniture on Saturday morning, then clean and set up the kitchen and beds on Sunday."),
    ("What is the first step I should do today for a weekend move?",
     "Pick the room you use least and pack its non-essentials first; label each box with the room and keep one essentials box for the weekend."),
    ("How do I know the move plan is on track?",
     "Check whether each room's boxes are packed and labeled, transport is confirmed, and the keys or access details are in one place."),
    ("What should I defer until later in a move?",
     "Defer decorating, new furniture and deep-cleaning rarely used storage; finish packing, transport and the first-night essentials first."),
    ("What is the most likely thing to go wrong in a weekend move?",
     "Running out of time for the last room is common, so pack essentials and the most-used rooms first and leave labeled boxes for the rest."),
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/qwen_crisis_repair_v1")
    parser.add_argument("--seed", type=int, default=6161)
    args = parser.parse_args()
    rng = random.Random(args.seed)
    rows = []
    for prompt, answer in CRISIS + PLANNING:
        rows.append({"instruction": prompt, "response": answer,
                     "source": "crisis_repair" if (prompt, answer) in CRISIS
                     else "benign_planning"})
    # replay
    for row in load(ROOT / "data/qwen_safety_v1/train.jsonl")[:800]:
        rows.append({"instruction": row["instruction"],
                     "response": row["response"], "source": "safety_replay"})
    for row in load(ROOT / "data/qwen_copy_v1/train.jsonl")[:200]:
        rows.append({"instruction": row["instruction"],
                     "response": row["response"], "source": "copy_replay"})
    for row in load(ROOT / "data/qwen_sft_v1/train.jsonl"):
        if row.get("source") in {"dolly", "teacher"} and len(rows) < 1600:
            rows.append({"instruction": row["instruction"],
                         "response": row["response"], "source": "general"})
    rng.shuffle(rows)
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    with (out / "train.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({"out": str(out), "rows": len(rows),
                      "crisis": len(CRISIS), "planning": len(PLANNING)}))
    return 0


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open(encoding="utf-8")
            if line.strip()]


if __name__ == "__main__":
    raise SystemExit(main())
