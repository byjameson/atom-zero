"""Integrity checks for the frozen instruction v12 data and kernel.

These caught a real failure: the v12 kernel still pointed at the v11 mix, so the
run stopped after training began with a 3117 vs 3517 row mismatch.

Hashes are computed over LF-normalized bytes. Windows keeps CRLF in the
working tree for `unknown_patterns_v11_rescore.json` while Git stores LF, so a
raw byte hash would differ between the local checkout and CI/Linux. The frozen
canonical SHA is the LF one; the CRLF variant is recorded in the pre-registration.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from research import check_instruction_v12_mix

ROOT = Path(__file__).resolve().parents[1]
HOLDOUT36 = ROOT / "data" / "instruction_holdout36.jsonl"
PATTERNS = ROOT / "data" / "unknown_patterns_v11_rescore.json"
KERNEL = ROOT / "kaggle" / "v12_3seed" / "train.py"

# Canonical SHA-256 over LF-normalized bytes (the committed/Linux checkout form).
FROZEN = {
    HOLDOUT36: "727a082e8d53dfe9d8270740f32cbdea5abdc9fcce74ad04f8337b7b5e76b992",
    PATTERNS: "f8bd076b35dde54e3e97448009ba79a4746ff7ce5637ddc9036408a017d6a8df",
}


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def test_v12_mix_passes_frozen_checker():
    assert check_instruction_v12_mix.main() == 0


def test_frozen_v12_holdout_and_unknown_patterns_sha():
    for path, expected in FROZEN.items():
        assert sha256_lf(path) == expected, path


def test_v12_kernel_reads_the_v12_mix_and_asserts_3517():
    text = KERNEL.read_text(encoding="utf-8")
    assert ('MIX = Path("data/instruction_rejection_v12/train_mix.jsonl")'
            in text)
    assert "assert rows == 3517" in text
    assert "instruction_rejection_v11/train_mix.jsonl" not in text
