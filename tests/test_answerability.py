from benchmarks.answerability_eval import features


def test_features_extract_lexical_and_type_signals():
    hit = {
        "chunk": "The launch code is L-7781. It was set in 2024.",
        "title": "Launch",
        "section": "Codes",
        "rerank_score": 0.8,
        "embedding_score": 0.7,
    }
    result = features("what is the launch code?", hit)
    assert result["terms"] >= 2
    assert result["coverage_chunk"] > 0
    assert result["top_score"] == 0.8
    assert result["embedding"] == 0.7
    assert result["novel_numbers"] >= 1
    assert result["novel_years"] >= 1


def test_features_flag_answer_type_mismatch():
    hit = {
        "chunk": "The meeting happened in 2024.",
        "title": "Meeting",
        "section": "",
        "rerank_score": 0.4,
        "embedding_score": 0.2,
    }
    result = features("who attended the meeting?", hit)
    assert result["who"] is True
    assert result["type_answer"] is False


def test_dict_profile_is_validated_like_a_file():
    from atomzero.answerability import AnswerabilityGate

    gate = AnswerabilityGate(
        profile={"coefficients": [1.0], "intercept": 0.0}, mode="shadow",
        env={})
    assert gate.enabled is False
    assert gate.reason.startswith("invalid_profile")


def test_non_object_calibration_is_an_invalid_profile(tmp_path):
    import json

    import pytest

    from atomzero.answerability import (
        FEATURE_NAMES, AnswerabilityGate, load_profile)

    path = tmp_path / "profile.json"
    path.write_text(json.dumps({
        "features": list(FEATURE_NAMES),
        "coefficients": [0.0] * len(FEATURE_NAMES),
        "intercept": 0.0,
        "calibration": [1, 2],
    }))
    with pytest.raises(ValueError):
        load_profile(path)
    gate = AnswerabilityGate(env={
        "ATOMZERO_ANSWERABILITY_GATE": "shadow",
        "ATOMZERO_ANSWERABILITY_PROFILE": str(path)})
    assert gate.enabled is False


def test_coverage_does_not_match_substrings():
    from atomzero.answerability import extract_features

    features = extract_features(
        "cat", [{"chunk": "education", "rerank_score": 0.9}])
    assert features["snippet_coverage"] == 0.0
    assert features["top_coverage"] == 0.0


def test_null_threshold_falls_back_to_default():
    from atomzero.answerability import FEATURE_NAMES, AnswerabilityGate

    gate = AnswerabilityGate(
        profile={"features": list(FEATURE_NAMES),
                 "coefficients": [0.0] * len(FEATURE_NAMES),
                 "intercept": 0.0, "threshold": None},
        mode="shadow", env={})
    assert gate.threshold == 0.5


def test_year_alignment_reads_the_year_inside_a_date():
    from atomzero.answerability import extract_features

    features = extract_features(
        "When did it happen in 1990?",
        [{"chunk": "It happened on January 5, 1990.", "rerank_score": 0.9}])
    assert features["year_alignment"] == 1.0
