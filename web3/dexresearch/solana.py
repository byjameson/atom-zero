"""Read-only Solana/Jupiter quote helper (no wallet, no signing)."""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

JUPITER_QUOTE = "https://lite-api.jup.ag/swap/v1/quote"
SOL_MINT = "So11111111111111111111111111111111111111112"
USDC_MINT = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
USDT_MINT = "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB"


@dataclass(frozen=True)
class JupiterQuote:
    input_mint: str
    output_mint: str
    in_amount: int
    out_amount: int
    other_amount_threshold: int
    price_impact_pct: float
    slippage_bps: int
    routes: tuple[str, ...]


def parse_jupiter_quote(data: dict) -> JupiterQuote:
    routes = []
    for step in data.get("routePlan", []):
        label = (step.get("swapInfo") or {}).get("label")
        if label and label not in routes:
            routes.append(str(label))
    return JupiterQuote(
        input_mint=str(data["inputMint"]),
        output_mint=str(data["outputMint"]),
        in_amount=int(data["inAmount"]),
        out_amount=int(data["outAmount"]),
        other_amount_threshold=int(data.get("otherAmountThreshold", 0)),
        price_impact_pct=float(data.get("priceImpactPct", 0) or 0),
        slippage_bps=int(data.get("slippageBps", 0) or 0),
        routes=tuple(routes),
    )


def fetch_jupiter_quote(input_mint: str, output_mint: str, amount: int,
                        slippage_bps: int = 50,
                        base_url: str = JUPITER_QUOTE,
                        timeout: float = 20.0) -> JupiterQuote:
    if amount <= 0:
        raise ValueError("amount must be positive")
    params = urllib.parse.urlencode({
        "inputMint": input_mint,
        "outputMint": output_mint,
        "amount": amount,
        "slippageBps": slippage_bps,
    })
    request = urllib.request.Request(
        f"{base_url}?{params}",
        headers={"User-Agent": "atomzero-dexresearch/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"Jupiter HTTP {exc.code}: {body}") from exc
    if "error" in data:
        raise RuntimeError(f"Jupiter error: {data['error']}")
    return parse_jupiter_quote(data)
