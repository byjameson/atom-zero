"""Execution adapters: dry-run by default; Binance testnet is opt-in.

Live orders require both ``testnet=False`` and ``allow_live=True``. There is no
API key in this repository, and no code path submits an order at import time.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Protocol

FAPI = "https://fapi.binance.com"
TESTNET_FAPI = "https://testnet.binancefuture.com"


@dataclass
class OrderRequest:
    symbol: str
    side: str
    quantity: float
    reduce_only: bool = False
    client_order_id: str = ""


@dataclass
class BrokerState:
    orders: list[dict] = field(default_factory=list)
    positions: dict[str, float] = field(default_factory=dict)


class Broker(Protocol):
    def market_order(self, request: OrderRequest) -> dict: ...
    def set_leverage(self, symbol: str, leverage: int) -> dict: ...


class DryRunBroker:
    """Deterministic paper broker used by tests and the research CLI."""

    def __init__(self) -> None:
        self.state = BrokerState()

    def set_leverage(self, symbol: str, leverage: int) -> dict:
        if leverage < 1:
            raise ValueError("leverage must be >= 1")
        return {"symbol": symbol, "leverage": leverage, "dry_run": True}

    def market_order(self, request: OrderRequest) -> dict:
        if request.side not in ("BUY", "SELL"):
            raise ValueError("side must be BUY or SELL")
        if request.quantity <= 0:
            raise ValueError("quantity must be positive")
        signed_qty = request.quantity if request.side == "BUY" else -request.quantity
        self.state.positions[request.symbol] = (
            self.state.positions.get(request.symbol, 0.0) + signed_qty)
        response = {
            "dry_run": True,
            "symbol": request.symbol,
            "side": request.side,
            "quantity": request.quantity,
            "reduceOnly": request.reduce_only,
            "clientOrderId": request.client_order_id,
            "position": self.state.positions[request.symbol],
        }
        self.state.orders.append(response)
        return response


class BinanceFuturesBroker:
    """Minimal signed USDⓈ-M futures client.

    Testnet is the default. Live trading is blocked unless
    ``QUANT_ALLOW_LIVE=1`` is set in the environment **and** ``allow_live=True``
    is passed explicitly.
    """

    def __init__(self, api_key: str, api_secret: str, *,
                 testnet: bool = True, allow_live: bool = False,
                 timeout: float = 15.0) -> None:
        if not testnet and not (allow_live and
                                os.environ.get("QUANT_ALLOW_LIVE") == "1"):
            raise RuntimeError(
                "live trading is disabled; use testnet or set "
                "QUANT_ALLOW_LIVE=1 and allow_live=True explicitly")
        self.api_key = api_key
        self.api_secret = api_secret
        self.base = TESTNET_FAPI if testnet else FAPI
        self.timeout = timeout

    def _signed(self, method: str, path: str, params: dict) -> dict:
        payload = dict(params)
        payload["timestamp"] = int(time.time() * 1000)
        payload["recvWindow"] = 5000
        query = urllib.parse.urlencode(payload)
        signature = hmac.new(self.api_secret.encode(), query.encode(),
                             hashlib.sha256).hexdigest()
        url = f"{self.base}{path}?{query}&signature={signature}"
        request = urllib.request.Request(
            url, method=method,
            headers={"X-MBX-APIKEY": self.api_key,
                     "User-Agent": "atomzero-quant-research/0.1"})
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            return json.loads(response.read().decode("utf-8"))

    def account(self) -> dict:
        return self._signed("GET", "/fapi/v2/account", {})

    def position(self, symbol: str) -> dict:
        return self._signed("GET", "/fapi/v2/positionRisk",
                            {"symbol": symbol.upper()})

    def set_leverage(self, symbol: str, leverage: int) -> dict:
        if not 1 <= leverage <= 125:
            raise ValueError("leverage must be in [1, 125]")
        return self._signed("POST", "/fapi/v1/leverage",
                            {"symbol": symbol.upper(), "leverage": leverage})

    def market_order(self, request: OrderRequest) -> dict:
        params = {
            "symbol": request.symbol.upper(),
            "side": request.side,
            "type": "MARKET",
            "quantity": request.quantity,
            "reduceOnly": "true" if request.reduce_only else "false",
        }
        if request.client_order_id:
            params["newClientOrderId"] = request.client_order_id
        return self._signed("POST", "/fapi/v1/order", params)

    def cancel_all(self, symbol: str) -> dict:
        return self._signed("DELETE", "/fapi/v1/allOpenOrders",
                            {"symbol": symbol.upper()})
