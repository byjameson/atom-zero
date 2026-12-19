"""Reference fix for recommend_threshold candidate probabilities."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_FUNCTION = '''def recommend_threshold(scores, labels, mapping=None,
                        target_precision: float = 0.9,
                        min_recall: float = 0.0) -> dict:
    """Pick the highest-recall threshold meeting the precision target."""
    scores = [_as_score(value) for value in scores]
    labels = [_as_label(value) for value in labels]
    mapping = mapping or fit_isotonic(scores, labels)
    candidates = {round(index / 100, 2) for index in range(101)}
    candidates.update(round(predict(mapping, score), 4) for score in scores)
    reports = [threshold_report(scores, labels, mapping, threshold)
               for threshold in sorted(candidates)]
    feasible = [report for report in reports
                if report["precision"] >= target_precision
                and report["recall"] >= min_recall
                and report["accepted"] > 0]
    if feasible:
        chosen = max(feasible,
                     key=lambda report: (report["recall"],
                                         report["precision"],
                                         -report["threshold"]))
        chosen["matched_target"] = True
    else:
        chosen = max(reports,
                     key=lambda report: (report["precision"],
                                         report["recall"],
                                         -report["threshold"]))
        chosen["matched_target"] = chosen["precision"] >= target_precision
    return chosen
'''

NEW_FUNCTION = '''def recommend_threshold(scores, labels, mapping=None,
                        target_precision: float = 0.9,
                        min_recall: float = 0.0) -> dict:
    """Pick the highest-recall threshold meeting the precision target."""
    scores = [_as_score(value) for value in scores]
    labels = [_as_label(value) for value in labels]
    mapping = mapping or fit_isotonic(scores, labels)
    candidates = {round(index / 100, 2) for index in range(101)}
    candidates.update(predict(mapping, score) for score in scores)
    reports = [threshold_report(scores, labels, mapping, threshold)
               for threshold in sorted(candidates)]
    feasible = [report for report in reports
                if report["precision"] >= target_precision
                and report["recall"] >= min_recall
                and report["accepted"] > 0]
    if feasible:
        chosen = max(feasible,
                     key=lambda report: (report["recall"],
                                         report["precision"],
                                         -report["threshold"]))
        chosen["matched_target"] = True
    else:
        chosen = max(reports,
                     key=lambda report: (report["precision"],
                                         report["recall"],
                                         -report["threshold"]))
        chosen["matched_target"] = chosen["precision"] >= target_precision
    return chosen
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/calibrate.py"
    text = path.read_text(encoding="utf-8")
    if OLD_FUNCTION not in text:
        raise SystemExit("anchor not found: recommend_threshold")
    if text.count(OLD_FUNCTION) != 1:
        raise SystemExit("anchor not unique: recommend_threshold")
    path.write_text(text.replace(OLD_FUNCTION, NEW_FUNCTION, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("calibrate_threshold_candidates reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
