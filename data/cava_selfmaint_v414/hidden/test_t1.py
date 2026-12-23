"""Hidden audit63 tests: claims Turkish dotted-I entity fold.

Target: atomzero/claims.py::_comparison_features(). Entity normalization uses
entity.lower(); Turkish capital dotted I (U+0130) lowercases to "i" plus a
combining dot above (U+0307), so "\u0130stanbul" and "Istanbul" are treated as
different entities and a numeric conflict between the claims is missed.
Turkish dotted-I entities must fold to the same ASCII "i" form as the rest of
the repo; ASCII/Arabic/etc. entities and conflict rules stay unchanged.

CPU-only, deterministic, self-contained.
"""
from __future__ import annotations

from atomzero.claims import _comparison_features, compare_claims


# ---------------------------------------------------------------- defects

def test_defect_comparison_features_dotted_i_folds_to_i():
    features = _comparison_features("\u0130stanbul 5")
    assert features["entities"] == ["istanbul"]


def test_defect_comparison_features_uppercase_dotted_i():
    features = _comparison_features("\u0130STANBUL")
    assert features["entities"] == ["istanbul"]


def test_defect_compare_claims_detects_turkish_entity_numeric_conflict():
    result = compare_claims(["\u0130stanbul 5", "Istanbul 7"])
    assert result["conflict_count"] == 1
    conflict = result["conflicts"][0]
    assert conflict["reasons"] == ["numeric_mismatch"]
    assert conflict["shared_entities"] == ["istanbul"]


def test_defect_igd_entity_fold_matches():
    left = _comparison_features("I\u011fd\u0131r 5")
    right = _comparison_features("\u0130\u011fd\u0131r 7")
    assert "i\u011fd\u0131r" in left["entities"]
    assert "i\u011fd\u0131r" in right["entities"]


def test_control_shared_terms_lexical_gate_unchanged():
    result = compare_claims([
        "The \u0130stanbul office has 5 floors today.",
        "The Istanbul office has 7 floors today.",
    ])
    assert result["conflict_count"] == 1
    assert result["counts"]["numeric_mismatch"] == 1


# ---------------------------------------------------------------- controls

def test_control_ascii_entity_numeric_conflict_unchanged():
    result = compare_claims(["Istanbul 5", "Istanbul 7"])
    assert result["conflict_count"] == 1
    assert result["conflicts"][0]["reasons"] == ["numeric_mismatch"]
    assert result["conflicts"][0]["shared_entities"] == ["istanbul"]


def test_control_equal_numbers_no_conflict():
    result = compare_claims(["\u0130stanbul 5", "Istanbul 5"])
    assert result["conflict_count"] == 0


def test_control_unrelated_entities_no_conflict():
    result = compare_claims(["\u0130stanbul 5", "Ankara 7"])
    assert result["conflict_count"] == 0


def test_control_entities_lowercase_and_sorted_unchanged():
    features = _comparison_features("Ankara and Istanbul")
    assert "ankara" in features["entities"]
    assert "istanbul" in features["entities"]
    assert features["entities"] == sorted(features["entities"])


def test_control_identifier_and_date_features_unchanged():
    features = _comparison_features("Release R-42 ships on 2026-05-04.")
    assert "r-42" in features["codes"]
    assert "2026-05-04" in features["dates"]


def test_control_no_entities_for_numbers_only():
    features = _comparison_features("The value is 42.")
    assert "entities" in features
    assert isinstance(features["entities"], list)
