from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from research.ms_upload_sharded_file import JOIN


def test_generated_join_script_orders_parts_numerically(tmp_path: Path):
    # Mixed 2- and 3-digit suffixes are what a >100-part upload produces.
    indexes = [0, 1, 2, 10, 11, 99, 100, 101]
    for index in indexes:
        (tmp_path / f"model.pt.part{index:02d}").write_bytes(
            f"part-{index};".encode("ascii"))
    (tmp_path / "join_parts.py").write_text(
        JOIN.format(name="model.pt"), encoding="utf-8")

    subprocess.run([sys.executable, "join_parts.py"], cwd=tmp_path, check=True,
                   capture_output=True, text=True)

    expected = b"".join(f"part-{index};".encode("ascii") for index in indexes)
    assert (tmp_path / "model.pt").read_bytes() == expected
