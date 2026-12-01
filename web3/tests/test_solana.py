"""Solana/Jupiter quote parsing (no live execution)."""
from __future__ import annotations

import pytest

from dexresearch.solana import (JupiterQuote, SOL_MINT, USDC_MINT,
                                parse_jupiter_quote)


def sample_quote() -> dict:
    return {
        "inputMint": SOL_MINT,
        "outputMint": USDC_MINT,
        "inAmount": "1000000000",
        "outAmount": "150000000",
        "otherAmountThreshold": "149250000",
        "priceImpactPct": "0.0012",
        "slippageBps": 50,
        "routePlan": [
            {"swapInfo": {"label": "Raydium"}},
            {"swapInfo": {"label": "Orca"}},
            {"swapInfo": {"label": "Raydium"}},
        ],
    }


def test_parse_jupiter_quote() -> None:
    quote = parse_jupiter_quote(sample_quote())
    assert isinstance(quote, JupiterQuote)
    assert quote.in_amount == 1_000_000_000
    assert quote.out_amount == 150_000_000
    assert quote.price_impact_pct == pytest.approx(0.0012)
    assert quote.routes == ("Raydium", "Orca")


def test_parse_rejects_missing_fields() -> None:
    with pytest.raises(KeyError):
        parse_jupiter_quote({})
