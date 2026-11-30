"""Self-edit generate -> filter -> train -> gate loop (prototype).

A self-edit is more than a reply: it is a small dataset plus the update
directives (lr, epochs, target modules). This module proposes several edits,
filters generated rows, asks a caller to train each one, scores the result with
a gate function, and keeps the best. All heavy work is injected, so the loop is
testable on CPU without a model.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable, Sequence

from research.self_feed import SelfFeedFilter


@dataclass
class SelfEdit:
    name: str
    rows: list[dict]
    lr: float
    epochs: int
    target: str
    note: str = ""


@dataclass
class EditResult:
    edit: SelfEdit
    artifact: object
    score: float
    metrics: dict = field(default_factory=dict)


def propose_edits(seed_prompts: Iterable[str],
                  generate: Callable[[str], str],
                  candidates: int = 3,
                  row_filter: SelfFeedFilter | None = None) -> list[SelfEdit]:
    """Generate one filtered dataset per candidate with varied directives."""
    prompts = list(seed_prompts)
    base_filter = row_filter or SelfFeedFilter()
    lrs = (1e-5, 2e-5, 5e-5)
    targets = ("attn", "all")
    edits = []
    for index in range(candidates):
        rows = []
        row_filter = SelfFeedFilter(base_filter.min_words,
                                    base_filter.forbidden)
        for prompt in prompts:
            reply = generate(str(prompt))
            ok, _reason = row_filter.accept(str(prompt), reply)
            if ok:
                rows.append({"user": str(prompt), "assistant": reply})
        edits.append(SelfEdit(
            name=f"edit-{index}",
            rows=rows,
            lr=lrs[index % len(lrs)],
            epochs=1 + index % 2,
            target=targets[index % len(targets)],
            note=f"{len(rows)} filtered rows",
        ))
    return edits


def run_loop(seed_prompts: Iterable[str],
             generate: Callable[[str], str],
             train: Callable[[SelfEdit], object],
             gate: Callable[[object], dict],
             out_path: str | Path,
             candidates: int = 3,
             score_key: str = "score") -> dict:
    """Propose, train and gate candidates; return the best and write a report."""
    edits = propose_edits(seed_prompts, generate, candidates)
    results: list[EditResult] = []
    for edit in edits:
        if not edit.rows:
            continue
        artifact = train(edit)
        metrics = gate(artifact)
        score = float(metrics.get(score_key, 0.0))
        results.append(EditResult(edit=edit, artifact=artifact,
                                  score=score, metrics=metrics))
    if not results:
        report = {"candidates": len(edits), "results": [], "best": None}
    else:
        best = max(results, key=lambda item: item.score)
        report = {
            "candidates": len(edits),
            "results": [
                {"name": r.edit.name, "rows": len(r.edit.rows),
                 "lr": r.edit.lr, "epochs": r.edit.epochs,
                 "target": r.edit.target, "score": r.score,
                 "metrics": r.metrics}
                for r in results
            ],
            "best": best.edit.name,
            "best_score": best.score,
        }
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    return report
