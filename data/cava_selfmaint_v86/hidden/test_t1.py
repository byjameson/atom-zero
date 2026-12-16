import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from atomzero.tag_classifier import TagClassifier


def test_init_snapshots_caller_examples():
    examples = {
        "release": ["release", "publish"],
        "gpu": ["gpu", "nebius gpu"],
    }
    expected = {
        "release": ["release", "publish"],
        "gpu": ["gpu", "nebius gpu"],
    }
    clf = TagClassifier(examples)
    examples["gpu"].append("memory hafiza")
    examples["memory"] = ["memory", "hafiza"]

    assert clf.examples == expected
    clf.fit()
    assert set(clf.centroids) == {"release", "gpu"}
    assert "memory" not in clf.centroids
    assert clf.predict_tags("memory hafiza") == []


def test_threshold_and_fit_predict_behavior_unchanged():
    clf = TagClassifier(
        {"release": ["release", "publish"],
         "gpu": ["gpu", "nebius gpu"]},
        threshold=0.25,
    )
    assert clf.threshold == 0.25
    assert clf.fit() is clf
    assert "gpu" in clf.predict_tags("nebius gpu")
    assert "release" in clf.predict_tags("release publish")
