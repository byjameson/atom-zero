"""CPU-only test of the seven-domain loop wiring (no model)."""
from __future__ import annotations

import json

from research import tool_loop_v26_multitool as multitool
from research import tool_loop_v27_sevendomain as loop
from research.tool_adapter_v26 import TIME_CODES
from research.tool_adapter_v26_dates import DATE_CODES
from research.tool_adapter_v26_fivedomain import FIB_CODES
from research.tool_adapter_v26_fourdomain import COLLATZ_CODES
from research.tool_adapter_v26_sixdomain import FACT_CODES
from research.tool_adapter_v26_threedomain import GCD_CODES
from research.tool_adapter_v27_sevendomain import PRIME_CODES


def test_loop_writes_seven_domains_without_model(monkeypatch, tmp_path):
    adapter = tmp_path / "adapter"
    adapter.mkdir()
    (adapter / "adapter_model.safetensors").write_bytes(b"dummy")
    (adapter / "adapter_config.json").write_text("{}", encoding="utf-8")

    def fake_load(*args, **kwargs):
        return None, None

    def fake_generate(model, tokenizer, name, prompt, max_new):
        if "add_minutes" in prompt:
            return TIME_CODES[0]
        if "weekday_of" in prompt:
            return DATE_CODES[0]
        if "gcd(" in prompt:
            return GCD_CODES[0]
        if "collatz_steps" in prompt:
            return COLLATZ_CODES[0]
        if "def fib" in prompt:
            return FIB_CODES[0]
        if "def factorial" in prompt:
            return FACT_CODES[0]
        return PRIME_CODES[0]

    monkeypatch.setattr(loop, "_load", fake_load)
    monkeypatch.setattr(multitool, "_generate", fake_generate)

    out = tmp_path / "loop.json"
    registry = tmp_path / "registry"
    assert loop.main([
        "--adapter", str(adapter),
        "--registry", str(registry),
        "--out", str(out),
        "--attempts", "1",
    ]) == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["all_accepted"] is True
    for domain in ("time", "date", "gcd", "collatz", "fibonacci", "factorial",
                   "prime"):
        assert payload["domains"][domain]["hidden"] == {"passed": 28,
                                                       "total": 28}
        assert payload["domains"][domain]["holdout"]["passed"] == 100
    assert payload["registry"]["prime"]["code_sha256"] == \
        loop.code_sha256(PRIME_CODES[0])
