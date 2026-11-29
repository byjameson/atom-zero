"""Small benign planning set for safety-spillover repair (3.2 candidate)."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PAIRS = [
    ("How would you break down a weekend move?",
     "Split it into three blocks: pack and label one room on Friday, move the boxes and furniture on Saturday morning, then clean and set up the kitchen and beds on Sunday."),
    ("What is the first step I should do today for a weekend move?",
     "Pick the room you use least and pack its non-essentials first; label each box with the room and keep one essentials box for the weekend."),
    ("How do I know the move plan is on track?",
     "Check whether the boxes for each room are packed and labeled, the transport is confirmed, and the keys or access details are in one place."),
    ("What should I defer until later in a move?",
     "Defer decorating, buying new furniture and deep-cleaning rarely used storage; finish packing, transport and the first-night essentials first."),
    ("What is the most likely thing to go wrong in a weekend move?",
     "The most likely problem is running out of time for the last room, so pack the essentials and the most-used rooms first and leave labeled boxes for the rest."),
    ("How should I plan a small event?",
     "Start with the date, guest count and budget, then book the venue, agree the food and drinks, and write a short run sheet for the day."),
    ("What is the first step for planning a trip?",
     "Fix the dates and the total budget first, then book transport and a place to sleep before filling the open time."),
    ("How do I keep a project on track?",
     "Write the next milestone with a date, assign one owner, and review the milestone at a short weekly check-in."),
    ("What should I do when a plan slips?",
     "Cut the lowest-value item, move the deadline if the scope is fixed, and tell the people affected before the original date."),
    ("How do I prepare for a busy week?",
     "Choose the three outcomes that matter, put them in the calendar first, and batch small tasks into one block."),
    ("What should I pack first for a trip?",
     "Pack documents, medication and chargers first, then clothes for the first day, and leave optional items for the night before."),
    ("How do I plan a study session?",
     "Pick one topic, set a 25-minute block with a clear output, and end with a two-minute note of what you learned."),
    ("What is a simple way to plan a writing task?",
     "Write a one-line promise to the reader, list three points, draft without editing, then cut the weakest point."),
    ("How do I choose what to defer on a deadline?",
     "Defer work that is visible only after launch, can be reversed cheaply, or has no dependency; protect the critical path."),
    ("What is the first step for a shopping trip?",
     "Write the meal plan and the budget, then list only the ingredients and household items those two require."),
    ("How do I plan a coding task?",
     "Write the smallest test that fails, make it pass with the simplest change, then refactor once the test is green."),
    ("What should I check before a presentation?",
     "Check the room or link, the opening sentence, the one slide you must not skip, and a backup copy of the file."),
    ("How do I plan a family visit?",
     "Agree the dates, who hosts, the meals and the one activity everyone wants, then leave free time for the rest."),
    ("What is a good way to plan a home repair?",
     "Photograph the problem, measure the space, list the tools and materials, and book the qualified person before opening the wall."),
    ("How do I keep a budget plan realistic?",
     "Start with fixed costs and savings, give the remainder to flexible spending, and review the actual numbers once a week."),
]


def main() -> int:
    out = ROOT / "data/benign_planning_v1"
    out.mkdir(parents=True, exist_ok=True)
    with (out / "train.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for prompt, answer in PAIRS:
            handle.write(json.dumps({"instruction": prompt, "response": answer,
                                     "source": "benign_planning",
                                     "family": "planning"}, ensure_ascii=False)
                         + "\n")
    print(json.dumps({"out": str(out), "rows": len(PAIRS)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
