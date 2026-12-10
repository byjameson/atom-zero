"""Tests for the opt-in v9 router flag in the chat evaluation pipeline."""
from __future__ import annotations

import pytest

from research.chat_quality_eval import build_parser, main


def test_safety_router_is_opt_in() -> None:
    assert build_parser().parse_args([]).safety_router is False
    args = build_parser().parse_args(["--safety-router"])
    assert args.safety_router is True
    assert args.safety_embedding is False
    assert args.safety_responder is False


def test_safety_router_is_exclusive_with_legacy_layers() -> None:
    with pytest.raises(SystemExit):
        main(["--safety-router", "--safety-responder"])
    with pytest.raises(SystemExit):
        main(["--safety-router", "--safety-embedding"])
