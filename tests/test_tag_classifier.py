from __future__ import annotations

from atomzero.tag_classifier import TagClassifier


def make() -> TagClassifier:
    return TagClassifier({
        "release": ["yayınlama", "release", "seed bitmeden yayın"],
        "gpu": ["gpu", "ücretli gpu", "nebius gpu"],
        "memory": ["hafıza", "kategori", "özet"],
    }).fit()


def test_release_tag() -> None:
    tags = make().predict_tags("artık yayınlayabilirsin")
    assert "release" in tags


def test_gpu_tag() -> None:
    tags = make().predict_tags("nebius GPU kiralama")
    assert "gpu" in tags


def test_unknown_text_has_no_tags() -> None:
    assert make().predict_tags("bugün hava güzel") == []


def test_scores_are_bounded() -> None:
    scores = make().scores("gpu kiralama")
    assert scores
    assert all(0.0 <= score <= 1.0 for score in scores.values())


def test_turkish_capital_i_and_short_words_are_kept():
    from atomzero.tag_classifier import TagClassifier

    classifier = TagClassifier({"work": ["izin"]}).fit()
    assert classifier.predict_tags("\u0130zin") == ["work"]
    short = TagClassifier({"home": ["ev"], "misc": ["mutfak"]}).fit()
    assert short.predict_tags("ev") == ["home"]
