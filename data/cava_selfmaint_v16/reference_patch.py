"""Reference fix for the v16 extractive summary char-budget issue."""
from __future__ import annotations

import argparse
from pathlib import Path


def _replace(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise SystemExit(f"anchor not found: {label}")
    return text.replace(old, new, 1)


def apply(repo: Path) -> None:
    path = repo / "src" / "atomzero" / "doc_memory.py"
    text = path.read_text(encoding="utf-8")
    old = '''    if len(sentences) <= max_sentences:
        summary = " ".join(sentences)
        return {"text": summary[:max_chars], "sentences": sentences,
                "method": "extractive", "candidates": len(sentences)}
    frequency = Counter(
        word for word in re.findall(r"[^\\W_]+", text.lower())
        if len(word) > 2 and word not in STOPWORDS)
    scores = []
    for index, sentence in enumerate(sentences):
        terms = _query_terms(sentence)
        if not terms:
            score = 0.0
        else:
            score = sum(frequency[term] for term in terms) / math.sqrt(
                len(terms))
        score += 0.5 / (index + 1)
        score /= 1.0 + len(sentence) / 400.0
        scores.append(score)
    chosen = sorted(
        sorted(range(len(sentences)),
               key=lambda i: (-scores[i], i))[:max_sentences])
    selected = [sentences[index] for index in chosen]
    summary = " ".join(selected)
    return {"text": summary[:max_chars], "sentences": selected,
            "method": "extractive", "candidates": len(sentences)}
'''
    new = '''    def fit(items):
        fitted = []
        used = 0
        for item in items:
            piece = str(item)
            if fitted:
                if used + 1 + len(piece) > max_chars:
                    break
                fitted.append(piece)
                used += 1 + len(piece)
            else:
                if len(piece) > max_chars:
                    fitted.append(piece[:max_chars])
                    used = len(piece[:max_chars])
                    break
                fitted.append(piece)
                used = len(piece)
        return fitted

    if len(sentences) <= max_sentences:
        selected = fit(sentences)
        return {"text": " ".join(selected), "sentences": selected,
                "method": "extractive", "candidates": len(sentences)}
    frequency = Counter(
        word for word in re.findall(r"[^\\W_]+", text.lower())
        if len(word) > 2 and word not in STOPWORDS)
    scores = []
    for index, sentence in enumerate(sentences):
        terms = _query_terms(sentence)
        if not terms:
            score = 0.0
        else:
            score = sum(frequency[term] for term in terms) / math.sqrt(
                len(terms))
        score += 0.5 / (index + 1)
        score /= 1.0 + len(sentence) / 400.0
        scores.append(score)
    chosen = sorted(
        sorted(range(len(sentences)),
               key=lambda i: (-scores[i], i))[:max_sentences])
    selected = fit([sentences[index] for index in chosen])
    return {"text": " ".join(selected), "sentences": selected,
            "method": "extractive", "candidates": len(sentences)}
'''
    text = _replace(text, old, new, "extractive_summary budget")
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("v16 reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
