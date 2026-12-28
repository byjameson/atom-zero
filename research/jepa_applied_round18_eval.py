"""Fresh E14 applied-eval generator for the JEPA Applied Round18 gate.

The E14 split is a deterministic 720-row (360 arith + 360 date) prompt-only
evaluation set built from the frozen ``skills_v24`` templates a1-a8/d1-d4 and
the restricted Round5 train-date pool. It is generated *fresh* with a new
fixed seed (20261237) and excludes normalized prompts overlapping:

* every ``skills_v24`` train/dev/eval source row (4800 rows),
* every Round5 train-only augmentation row (20000 rows, regenerated and
  verified against the frozen Round5 canonical/rows SHAs),
* the legacy Round5 frozen eval split (720 rows, manifest file SHA and
  canonical SHA pinned),
* the fresh fresh E14 applied-eval split (720 rows, excluded through the pinned
  normalized-prompt-hash reference file
  ``research/jepa_applied_round6_e1_prompt_hashes.json``), and
* the frozen Round6 E2 eval split (720 rows, excluded through the pinned
  normalized-prompt-hash reference file
  ``research/jepa_applied_round7_e2_prompt_hashes.json``), and
* the frozen Round7 E3 eval split (720 rows, excluded through the pinned
  normalized-prompt-hash reference file
  ``research/jepa_applied_round8_e3_prompt_hashes.json``), and
* the frozen Round8 E4 eval split (720 rows, excluded through the pinned
  normalized-prompt-hash reference file
  ``research/jepa_applied_round9_e4_prompt_hashes.json``), and
* the frozen Round9 E5 eval split (720 rows, excluded through the pinned
  normalized-prompt-hash reference file
  ``research/jepa_applied_round10_e5_prompt_hashes.json``), and
* the frozen Round10 E6 eval split (720 rows, excluded through the pinned
  normalized-prompt-hash reference file
  ``research/jepa_applied_round11_e6_prompt_hashes.json``), and
* the frozen Round11 E7 eval split (720 rows, excluded through the pinned
  normalized-prompt-hash reference file
  ``research/jepa_applied_round11_e7_prompt_hashes.json``), and
* the frozen Round12 E8 eval split (720 rows, excluded through the pinned
  normalized-prompt-hash reference file
  ``research/jepa_applied_round12_e8_prompt_hashes.json``), and
* the frozen Round13 E9 eval split (720 rows, excluded through the pinned
  normalized-prompt-hash reference file
  ``research/jepa_applied_round13_e9_prompt_hashes.json``), and
* the frozen Round14 E10 eval split (720 rows, excluded through the pinned
  normalized-prompt-hash reference file
  ``research/jepa_applied_round14_e10_prompt_hashes.json``), and
* the frozen Round15 E11 eval split (720 rows, excluded through the pinned
  normalized-prompt-hash reference file
  ``research/jepa_applied_round15_e11_prompt_hashes.json``), and
* the frozen Round16 E12 eval split (720 rows, excluded through the pinned
  normalized-prompt-hash file ``research/jepa_applied_round16_e12_prompt_hashes.json``), and
* the frozen Round17 E13 eval split (720 rows, excluded through the pinned
  normalized-prompt-hash reference file
  ``research/jepa_applied_round17_e13_prompt_hashes.json``).

The manifest records source data SHAs, counts/templates, all rows, overlap
audits and a canonical eval SHA. Helper-file SHA checks use LF-normalized
bytes so they are portable across CRLF/LF checkouts. No holdout/mix data is
opened and no model is trained or scored here. Runtime is CPU-only,
local-only, no network.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for _path in (str(ROOT / "src"), str(HERE)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import jepa_applied_round1_skill_fallback as r1  # noqa: E802
import jepa_applied_round5_skill_fallback as r5  # noqa: E802
import skill_acquisition_v24 as v24  # noqa: E802

FAMILIES = r1.FAMILIES
SPLITS = r1.SPLITS
ARITH_TEMPLATES = r5.ARITH_TEMPLATES
DATE_TEMPLATES = r5.DATE_TEMPLATES

E14_SPLIT_VERSION = "skills_v24_applied_round18_eval_v1"
E14_SEED = 20261237
E14_PER_FAMILY = 360
E14_TOTAL = 720
E14_ROW_SPLIT = "applied_round18_eval"
E14_ID_PREFIX = "applied-round18-eval"

# Same per-template eval quotas as the frozen Round5/legacy and product E1
# eval splits.
E14_TEMPLATE_QUOTAS = {
    "a1": 46, "a2": 48, "a3": 46, "a4": 43,
    "a5": 44, "a6": 44, "a7": 45, "a8": 44,
    "d1": 150, "d2": 152, "d3": 29, "d4": 29,
}
E14_FAMILY_TEMPLATE_QUOTAS = {
    "arith": {k: E14_TEMPLATE_QUOTAS[k] for k in ARITH_TEMPLATES},
    "date": {k: E14_TEMPLATE_QUOTAS[k] for k in DATE_TEMPLATES},
}
if sum(E14_FAMILY_TEMPLATE_QUOTAS["arith"].values()) != E14_PER_FAMILY:
    raise RuntimeError("E14 arith template quotas must sum to 360")
if sum(E14_FAMILY_TEMPLATE_QUOTAS["date"].values()) != E14_PER_FAMILY:
    raise RuntimeError("E14 date template quotas must sum to 360")

SOURCE_SHAS = dict(r1.SOURCE_SHAS_EXPECTED)
SOURCE_FILES = dict(r1.SOURCE_FILES)
SOURCE_FILES["tokenizer"] = "data/chat_en_bpe8k.json"
SOURCE_SHAS_REQUIRED = {
    "arith_train": r1.SOURCE_SHAS["arith_train"],
    "date_train": r1.SOURCE_SHAS["date_train"],
    "skills_manifest": r1.SOURCE_SHAS["skills_manifest"],
    "tokenizer": r1.TOKENIZER_SHA256,
}

# Frozen legacy Round5 eval pins (canonical split re-derived from pinned
# source rows/split seed; manifest file SHA checked when present).
LEGACY_ROUND5_EVAL_MANIFEST_PATH = HERE / "jepa_applied_round1_eval_manifest.json"
LEGACY_ROUND5_EVAL_MANIFEST_REL = (
    "research/jepa_applied_round1_eval_manifest.json")
LEGACY_ROUND5_EVAL_MANIFEST_SHA = (
    "aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2")
LEGACY_ROUND5_EVAL_CANONICAL_SHA = (
    "1d54792e24df5cfad3b76d8d9faf52b39de85275878b5ed67c08a626162e1624")

# Frozen Round5 augmentation manifest / rows pins.
R5_AUG_MANIFEST_PATH = HERE / "jepa_applied_round5_aug_manifest.json"
R5_AUG_VERSION = r5.AUG_VERSION
R5_AUG_MANIFEST_SHA = (
    "f107c02a55ac21318a175df012ead375c1953976fb429d11fd2418d6e6fd2cf2")
R5_AUG_CANONICAL_SHA = (
    "992f48fc87cefe2bf946b98add90ef80458ae0d2e36b629ee40067b382ca775c")
R5_AUG_ROWS_SHA = {
    "arith": "10e7a4627de3a048711db4063c3fa2519a8f18e9cdf4e54686f618ecbcf09274",
    "date": "c1afa276c67e4f4d164b0945c2f12a4b8244a7d948b4153ae8030c5df8193473",
}
R5_AUG_COUNTS = {"arith": 10000, "date": 10000}
R5_AUG_TEMPLATE_COUNTS = {
    "arith": {f"a{i}": 1250 for i in range(1, 9)},
    "date": {"d1": 4200, "d2": 4200, "d3": 800, "d4": 800},
}
R5_DATE_POOL = tuple(r5.ROUND3_DATE_POOL)
R5_DATE_POOL_SIZE = 244

# Product E1 prompt-hash reference (normalized-prompt SHA256 lists) and its
# source manifest/canonical pins.
E1_PROMPT_HASHES_PATH = (
    HERE / "jepa_applied_round6_e1_prompt_hashes.json")
E1_PROMPT_HASHES_REL = (
    "research/jepa_applied_round6_e1_prompt_hashes.json")
E1_PROMPT_HASHES_SHA = (
    "33adf9df893f5176c2a8a23602e8327e47c2835eeaf39997ee41886c2e5589f2")
E1_SOURCE_MANIFEST = "research/jepa_product_eval_manifest.json"
E1_SOURCE_MANIFEST_SHA = (
    "be057b9405d70d20c034b2a19d07ce895789476eba8a3e8989ca49b10611a854")
E1_CANONICAL_SHA = (
    "010aa4fb77039cb37cd4ccf7fb5441f53a212d5f3cba757270e6926ea466cbb5")

# Frozen Round6 E2 prompt-hash reference (normalized-prompt SHA256 lists) and
# its source manifest/canonical pins.
E2_PROMPT_HASHES_PATH = (
    HERE / "jepa_applied_round7_e2_prompt_hashes.json")
E2_PROMPT_HASHES_REL = (
    "research/jepa_applied_round7_e2_prompt_hashes.json")
E2_PROMPT_HASHES_SHA = (
    "c841de75e8784c0edda091e62fa97cd398e8fd1bc8cbd8b4d28bd89c61112ac7")
E2_SOURCE_MANIFEST = "research/jepa_applied_round6_eval_manifest.json"
E2_SOURCE_MANIFEST_SHA = (
    "2ef754d7d466031facc2f16a262d5852d29c945b4968cb834b93a19bcff08f2c")
E2_CANONICAL_SHA = (
    "abef082944395e2d38934b6471f902e222a3cf435b96064b98e4834bea34ce62")

# Frozen Round7 E3 prompt-hash reference (normalized-prompt SHA256 lists) and
# its source manifest/canonical pins.
E3_PROMPT_HASHES_PATH = (
    HERE / "jepa_applied_round8_e3_prompt_hashes.json")
E3_PROMPT_HASHES_REL = (
    "research/jepa_applied_round8_e3_prompt_hashes.json")
E3_PROMPT_HASHES_SHA = (
    "ded231d274480e9394b777f677911e9702e95b1eee527a4f5418b92989998148")
E3_SOURCE_MANIFEST = "research/jepa_applied_round7_eval_manifest.json"
E3_SOURCE_MANIFEST_SHA = (
    "eb084975e992e258c367d055be36a7d06c19a2bb74841591a3466b880d52fa23")
E3_CANONICAL_SHA = (
    "96830c674fd5c6ab7240f512ff4cc6338d24c7b3658f479c6460971534468a0a")

# Frozen Round8 E4 prompt-hash reference (normalized-prompt SHA256 lists) and
# its source manifest/canonical pins.
E4_PROMPT_HASHES_PATH = (
    HERE / "jepa_applied_round9_e4_prompt_hashes.json")
E4_PROMPT_HASHES_REL = (
    "research/jepa_applied_round9_e4_prompt_hashes.json")
E4_PROMPT_HASHES_SHA = (
    "0107f5541f6524e9f017863f5ffce3718bbe0fd95135a32e0e726580cecc2825")
E4_SOURCE_MANIFEST = "research/jepa_applied_round8_eval_manifest.json"
E4_SOURCE_MANIFEST_SHA = (
    "1932c8ea7fd5935607ba566c3cae2ce93ee6976e08fd28bd5840a53909253738")
E4_CANONICAL_SHA = (
    "0d3b92755010744492c09267fb5f1fd4d500d982e79e5d2e8e1a2b29eedaf008")

# Frozen Round9 E5 prompt-hash reference (normalized-prompt SHA256 lists) and
# its source manifest/canonical pins.
E5_PROMPT_HASHES_PATH = (
    HERE / "jepa_applied_round10_e5_prompt_hashes.json")
E5_PROMPT_HASHES_REL = (
    "research/jepa_applied_round10_e5_prompt_hashes.json")
E5_PROMPT_HASHES_SHA = (
    "3b61b8758e790d4254585a114b07f2a317bcdb350d23b98396fb996be3d5573c")
E5_SOURCE_MANIFEST = "research/jepa_applied_round9_eval_manifest.json"
E5_SOURCE_MANIFEST_SHA = (
    "77e6005736f39494116b2ac5b38f63e00ea761015dd7086b9b9e4c52c7e2c054")
E5_CANONICAL_SHA = (
    "a4a8729adb00501d608b33b4965efc33612bcae5b3b8d755ba15356ae8726d38")

# Frozen Round10 E6 prompt-hash reference (normalized-prompt SHA256 lists) and
# its source manifest/canonical pins.
E6_PROMPT_HASHES_PATH = (
    HERE / "jepa_applied_round11_e6_prompt_hashes.json")
E6_PROMPT_HASHES_REL = (
    "research/jepa_applied_round11_e6_prompt_hashes.json")
E6_PROMPT_HASHES_SHA = (
    "1defc75e4cb24d3c79b4ca595a0683d620af7f0742d4a783b39ac4489cc1e071")
E6_SOURCE_MANIFEST = "research/jepa_applied_round10_eval_manifest.json"
E6_SOURCE_MANIFEST_SHA = (
    "44098955e0783e80294f0b267d9e4802a4a94415885a0858b6ea70dd122d2389")
E6_CANONICAL_SHA = (
    "4c790d6e3eda71d5a00f052cd3ef75893ab9556d5657cdeab59faab5f384c608")

# Frozen Round11 E7 prompt-hash reference (normalized-prompt SHA256 lists) and
# its source manifest/canonical pins.
E7_PROMPT_HASHES_PATH = (
    HERE / "jepa_applied_round11_e7_prompt_hashes.json")
E7_PROMPT_HASHES_REL = (
    "research/jepa_applied_round11_e7_prompt_hashes.json")
E7_PROMPT_HASHES_SHA = (
    "a4171ee8e8826951a4ad8a7be6f8c75adf7cb5468b98d6df6122d591d1594b01")
E7_SOURCE_MANIFEST = "research/jepa_applied_round11_eval_manifest.json"
E7_SOURCE_MANIFEST_SHA = (
    "b9a4578e2028db51abfe0d68cdbc793fec636d98c3fab2abf18d12ec4f30a4cd")
E7_CANONICAL_SHA = (
    "5af45c2d16f84c1e2dcd55b430a379f70dc858f97755fde1c55e7a7691cc5d1f")

# Frozen Round12 E8 prompt-hash reference (normalized-prompt SHA256 lists)
# and its source manifest/canonical pins.
E8_PROMPT_HASHES_PATH = (
    HERE / "jepa_applied_round12_e8_prompt_hashes.json")
E8_PROMPT_HASHES_REL = (
    "research/jepa_applied_round12_e8_prompt_hashes.json")
E8_PROMPT_HASHES_SHA = (
    "6189dba639108a1bae795c511acd8806dcbcefba996239086a831d00a63c4799")
E8_SOURCE_MANIFEST = "research/jepa_applied_round12_eval_manifest.json"
E8_SOURCE_MANIFEST_SHA = (
    "41181551be8c4fb6eaeb6e600481c2dc15319c2c28ddf0a7142becdcbe91fc3c")
E8_CANONICAL_SHA = (
    "4654778024b825574429c178d6fb9dd172595d3920dab8ac585f5f6efd5180ea")

# Frozen Round13 E9 prompt-hash reference (normalized-prompt SHA256 lists)
# and its source manifest/canonical pins.
E9_PROMPT_HASHES_PATH = (
    HERE / "jepa_applied_round13_e9_prompt_hashes.json")
E9_PROMPT_HASHES_REL = (
    "research/jepa_applied_round13_e9_prompt_hashes.json")
E9_PROMPT_HASHES_SHA = (
    "c365ebc31a8aff3cf6b6a92b6b5d059a696d36c87beb78ebae8c2a28ce3043d3")
E9_SOURCE_MANIFEST = "research/jepa_applied_round13_eval_manifest.json"
E9_SOURCE_MANIFEST_SHA = (
    "1859c7913243b430605e716832a85f687c0b9309a9969759c1cbc5c8e13d56a6")
E9_CANONICAL_SHA = (
    "f8f0bdc2052a3d0df0a42cea709f734385eaf5369b0d9d981f6ec88bd577b706")

# Frozen Round14 E10 prompt-hash reference (normalized-prompt SHA256 lists)
# and its source manifest/canonical pins.
E10_PROMPT_HASHES_PATH = (
    HERE / "jepa_applied_round14_e10_prompt_hashes.json")
E10_PROMPT_HASHES_REL = (
    "research/jepa_applied_round14_e10_prompt_hashes.json")
E10_PROMPT_HASHES_SHA = (
    "8451fb126853bc6499e28e3b8d4108dbfd5190c43b4172dfd12a362376448d7d")
E10_SOURCE_MANIFEST = "research/jepa_applied_round14_eval_manifest.json"
E10_SOURCE_MANIFEST_SHA = (
    "2769ebb6aa0973e7bccba70cd6a490f179f69c48cb8925988e1f85a5c51295d5")
E10_CANONICAL_SHA = (
    "de278479670f17d9c3af8a0b40a3097fd54fd6e1e8f5311467a586044335d75d")

# Frozen Round15 E11 prompt-hash reference (normalized-prompt SHA256 lists)
# and its source manifest/canonical pins (E11 consumed by Round15).
E11_PROMPT_HASHES_PATH = (
    HERE / "jepa_applied_round15_e11_prompt_hashes.json")
E11_PROMPT_HASHES_REL = (
    "research/jepa_applied_round15_e11_prompt_hashes.json")
E11_PROMPT_HASHES_SHA = (
    "6e55af2ffc337835d4efc33bce277688d9376410b5e6e7b0743b678e8eebedfa")
E11_SOURCE_MANIFEST = "research/jepa_applied_round15_eval_manifest.json"
E11_SOURCE_MANIFEST_SHA = (
    "6433b5e445c8335ed996d9769fee8294f6d9c38914cde6e82b8c34c261840e1e")
E11_CANONICAL_SHA = (
    "30057a950068193977cdee3a4c13e9de62168222580edcedf957581c568c55c1")

# Frozen Round16 E12 prompt-hash reference (normalized-prompt SHA256 lists)
# and its source manifest/canonical pins (E12 consumed by Round16).
E12_PROMPT_HASHES_PATH = (
    HERE / "jepa_applied_round16_e12_prompt_hashes.json")
E12_PROMPT_HASHES_REL = (
    "research/jepa_applied_round16_e12_prompt_hashes.json")
E12_PROMPT_HASHES_SHA = (
    "f93e10109d3efa81074f75101e8d1e997e14259cd5661dfaced94ea2ce0774eb")
E12_SOURCE_MANIFEST = "research/jepa_applied_round16_eval_manifest.json"
E12_SOURCE_MANIFEST_SHA = (
    "77ef268edbc0843f5a621030b4eea5e71b22608a8fb4fe44d1267d8cf74b2acb")
E12_CANONICAL_SHA = (
    "8d5cabc9b671b31fedfea4f7bcf96d542a39892ad364016465d07f23ca847041")

# Frozen Round17 E13 prompt-hash reference (normalized-prompt SHA256 lists)
# and its source manifest/canonical pins (E13 consumed by Round17).
E13_PROMPT_HASHES_PATH = (
    HERE / "jepa_applied_round17_e13_prompt_hashes.json")
E13_PROMPT_HASHES_REL = (
    "research/jepa_applied_round17_e13_prompt_hashes.json")
E13_PROMPT_HASHES_SHA = (
    "40cd675fc8494da6136f293402a125edf6dc2871f7da443587d7cd6024c8fc74")
E13_SOURCE_MANIFEST = "research/jepa_applied_round17_eval_manifest.json"
E13_SOURCE_MANIFEST_SHA = (
    "51154dabf1dbb0223760ba5b1adf2a68483d6d29bac74c08f8c15220129823d3")
E13_CANONICAL_SHA = (
    "5d43e466fa47914d813d597992d9223f13cb8abc9bd33ded62d8b4ec0cf82f56")

# Pinned helper file SHAs (LF-normalized bytes: CRLF -> LF).
HELPER_FILE_SHAS = {
    "research/jepa_applied_round1_skill_fallback.py": (
        "7ae6abc4819f0a8240b0f71d78dba8a71400f19654845c7ce93bde467f79bed6"),
    "research/jepa_applied_round5_skill_fallback.py": (
        "74f70fe75e714278bed5b3d24e03db4cfa5fe058d2e537dedb545f96cc0ab0b0"),
    "research/jepa_applied_round5_aug_manifest.json": R5_AUG_MANIFEST_SHA,
    "research/skill_acquisition_v24.py": (
        "8bf274b2c197bc8f5594e2ddea27ab7f6f35b1abd4082dbbf55ff3fcabc48ba6"),
    "research/eval_skill_trace.py": (
        "e9a12aa33c81628c8707d0175b7d2ea3497814955e9189584c3372b9bc95efd1"),
    "research/jepa_applied_round6_e1_prompt_hashes.json": (
        E1_PROMPT_HASHES_SHA),
    "research/jepa_applied_round7_e2_prompt_hashes.json": (
        E2_PROMPT_HASHES_SHA),
    "research/jepa_applied_round6_eval_manifest.json": (
        E2_SOURCE_MANIFEST_SHA),
    "research/jepa_applied_round8_e3_prompt_hashes.json": (
        E3_PROMPT_HASHES_SHA),
    "research/jepa_applied_round7_eval_manifest.json": (
        E3_SOURCE_MANIFEST_SHA),
    "research/jepa_applied_round9_e4_prompt_hashes.json": (
        E4_PROMPT_HASHES_SHA),
    "research/jepa_applied_round8_eval_manifest.json": (
        E4_SOURCE_MANIFEST_SHA),
    "research/jepa_applied_round10_e5_prompt_hashes.json": (
        E5_PROMPT_HASHES_SHA),
    "research/jepa_applied_round9_eval_manifest.json": (
        E5_SOURCE_MANIFEST_SHA),
    "research/jepa_applied_round11_e6_prompt_hashes.json": (
        E6_PROMPT_HASHES_SHA),
    "research/jepa_applied_round10_eval_manifest.json": (
        E6_SOURCE_MANIFEST_SHA),
    "research/jepa_applied_round11_e7_prompt_hashes.json": (
        E7_PROMPT_HASHES_SHA),
    "research/jepa_applied_round11_eval_manifest.json": (
        E7_SOURCE_MANIFEST_SHA),
    "research/jepa_applied_round12_e8_prompt_hashes.json": (
        E8_PROMPT_HASHES_SHA),
    "research/jepa_applied_round12_eval_manifest.json": (
        E8_SOURCE_MANIFEST_SHA),
    "research/jepa_applied_round13_e9_prompt_hashes.json": (
        E9_PROMPT_HASHES_SHA),
    "research/jepa_applied_round13_eval_manifest.json": (
        E9_SOURCE_MANIFEST_SHA),
    "research/jepa_applied_round14_e10_prompt_hashes.json": (
        E10_PROMPT_HASHES_SHA),
    "research/jepa_applied_round14_eval_manifest.json": (
        E10_SOURCE_MANIFEST_SHA),
    "research/jepa_applied_round15_e11_prompt_hashes.json": (
        E11_PROMPT_HASHES_SHA),
    "research/jepa_applied_round15_eval_manifest.json": (
        E11_SOURCE_MANIFEST_SHA),
    "research/jepa_applied_round16_e12_prompt_hashes.json": (
        E12_PROMPT_HASHES_SHA),
    "research/jepa_applied_round16_eval_manifest.json": (
        E12_SOURCE_MANIFEST_SHA),
    "research/jepa_applied_round17_e13_prompt_hashes.json": (
        E13_PROMPT_HASHES_SHA),
    "research/jepa_applied_round17_eval_manifest.json": (
        E13_SOURCE_MANIFEST_SHA),
}

# Filled after the manifest is generated and frozen; verified by tests/gate.
E14_MANIFEST_PATH = HERE / "jepa_applied_round18_eval_manifest.json"
E14_MANIFEST_REL = "research/jepa_applied_round18_eval_manifest.json"
EXPECTED_E14_MANIFEST_SHA = (
    "2260434078d2930cf0fa6365b65f0d9058cdfe3c256a176976c5e92fc4d3089d")
EXPECTED_E14_CANONICAL_SHA = (
    "bf864b4044b6f071c291eb7db76a2484c5871361489614236a02626654a2464a")
E14_PROMPT_HASHES_PATH = HERE / "jepa_applied_round18_e14_prompt_hashes.json"
E14_PROMPT_HASHES_REL = "research/jepa_applied_round18_e14_prompt_hashes.json"
E14_PROMPT_HASHES_SHA = (
    "200eb449c1a4819579331a96e6ffa3d3263b08f91cf94d2c64bed3f810ef9a66")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def lf_sha256_bytes(data: bytes) -> str:
    return sha256_bytes(data.replace(b"\r\n", b"\n"))


def canonical_json_bytes(payload) -> bytes:
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"),
        ensure_ascii=False).encode("utf-8")


def _jsonl_rows_sha(rows: list[dict]) -> str:
    blob = "".join(
        json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n"
        for row in rows).encode("utf-8")
    return sha256_bytes(blob)


def _prompt_hash(text: str) -> str:
    return sha256_bytes(r1.normalize_prompt(text).encode("utf-8"))


def template_rng_seed(family: str, template: str, seed: int = E14_SEED) -> int:
    material = (
        f"{E14_SPLIT_VERSION}|{int(seed)}|{family}|{template}").encode("utf-8")
    return int.from_bytes(hashlib.sha256(material).digest()[:8], "big")


def verify_helper_shas(root: Path = ROOT) -> dict[str, str]:
    root = Path(root)
    actual = {}
    for rel, expected in HELPER_FILE_SHAS.items():
        path = root / rel
        raw = path.read_bytes()
        got = lf_sha256_bytes(raw)
        if got != expected:
            raise ValueError(
                f"helper SHA mismatch for {rel}: {got} != {expected}")
        actual[rel] = got
    return actual


def load_e1_prompt_hashes(
        path: Path = E1_PROMPT_HASHES_PATH) -> dict:
    """Load and verify the pinned product E1 normalized-prompt hashes."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"E1 prompt-hash reference missing: {path}")
    raw = path.read_bytes()
    file_sha = lf_sha256_bytes(raw)
    if file_sha != E1_PROMPT_HASHES_SHA:
        raise ValueError(
            f"E1 prompt-hash reference SHA mismatch: {file_sha} != "
            f"{E1_PROMPT_HASHES_SHA}")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"unreadable E1 prompt-hash reference: {exc}")
    if not isinstance(data, dict):
        raise ValueError("E1 prompt-hash reference must be a JSON object")
    if data.get("source_manifest") != E1_SOURCE_MANIFEST:
        raise ValueError("E1 prompt-hash source_manifest mismatch")
    if data.get("source_manifest_sha256") != E1_SOURCE_MANIFEST_SHA:
        raise ValueError("E1 prompt-hash source manifest SHA mismatch")
    if data.get("e1_canonical_sha256") != E1_CANONICAL_SHA:
        raise ValueError("E1 prompt-hash canonical SHA mismatch")
    families = data.get("families")
    if not isinstance(families, dict) or set(families) != set(FAMILIES):
        raise ValueError("E1 prompt-hash families mismatch")
    by_family = {}
    all_hashes: set[str] = set()
    for family in FAMILIES:
        hashes = families.get(family)
        if not isinstance(hashes, list) or len(hashes) != E14_PER_FAMILY:
            raise ValueError(
                f"E1 prompt-hash {family} count "
                f"{len(hashes) if isinstance(hashes, list) else 'invalid'} "
                f"!= {E14_PER_FAMILY}")
        if any(not isinstance(value, str) or len(value) != 64
               or any(ch not in "0123456789abcdef" for ch in value)
               for value in hashes):
            raise ValueError(f"invalid E1 prompt hash in {family}")
        if len(set(hashes)) != E14_PER_FAMILY:
            raise ValueError(f"duplicate E1 prompt hashes in {family}")
        by_family[family] = set(hashes)
        all_hashes.update(hashes)
    if len(all_hashes) != E14_TOTAL:
        raise ValueError("E1 prompt-hash global uniqueness mismatch")
    return {
        "file_sha256": file_sha,
        "path": E1_PROMPT_HASHES_REL,
        "source_manifest": E1_SOURCE_MANIFEST,
        "source_manifest_sha256": E1_SOURCE_MANIFEST_SHA,
        "e1_canonical_sha256": E1_CANONICAL_SHA,
        "families": by_family,
        "all": all_hashes,
    }


def load_e2_prompt_hashes(
        path: Path = E2_PROMPT_HASHES_PATH) -> dict:
    """Load and verify the pinned Round6 E2 normalized-prompt hashes."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"E2 prompt-hash reference missing: {path}")
    raw = path.read_bytes()
    file_sha = lf_sha256_bytes(raw)
    if file_sha != E2_PROMPT_HASHES_SHA:
        raise ValueError(
            f"E2 prompt-hash reference SHA mismatch: {file_sha} != "
            f"{E2_PROMPT_HASHES_SHA}")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"unreadable E2 prompt-hash reference: {exc}")
    if not isinstance(data, dict):
        raise ValueError("E2 prompt-hash reference must be a JSON object")
    if data.get("source_manifest") != E2_SOURCE_MANIFEST:
        raise ValueError("E2 prompt-hash source_manifest mismatch")
    if data.get("source_manifest_sha256") != E2_SOURCE_MANIFEST_SHA:
        raise ValueError("E2 prompt-hash source manifest SHA mismatch")
    if data.get("e2_canonical_sha256") != E2_CANONICAL_SHA:
        raise ValueError("E2 prompt-hash canonical SHA mismatch")
    families = data.get("families")
    if not isinstance(families, dict) or set(families) != set(FAMILIES):
        raise ValueError("E2 prompt-hash families mismatch")
    by_family = {}
    all_hashes: set[str] = set()
    for family in FAMILIES:
        hashes = families.get(family)
        if not isinstance(hashes, list) or len(hashes) != E14_PER_FAMILY:
            raise ValueError(
                f"E2 prompt-hash {family} count "
                f"{len(hashes) if isinstance(hashes, list) else 'invalid'} "
                f"!= {E14_PER_FAMILY}")
        if any(not isinstance(value, str) or len(value) != 64
               or any(ch not in "0123456789abcdef" for ch in value)
               for value in hashes):
            raise ValueError(f"invalid E2 prompt hash in {family}")
        if len(set(hashes)) != E14_PER_FAMILY:
            raise ValueError(f"duplicate E2 prompt hashes in {family}")
        by_family[family] = set(hashes)
        all_hashes.update(hashes)
    if len(all_hashes) != E14_TOTAL:
        raise ValueError("E2 prompt-hash global uniqueness mismatch")
    return {
        "file_sha256": file_sha,
        "path": E2_PROMPT_HASHES_REL,
        "source_manifest": E2_SOURCE_MANIFEST,
        "source_manifest_sha256": E2_SOURCE_MANIFEST_SHA,
        "e2_canonical_sha256": E2_CANONICAL_SHA,
        "families": by_family,
        "all": all_hashes,
    }


def load_e3_prompt_hashes(
        path: Path = E3_PROMPT_HASHES_PATH) -> dict:
    """Load and verify the pinned Round7 E3 normalized-prompt hashes."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"E3 prompt-hash reference missing: {path}")
    raw = path.read_bytes()
    file_sha = lf_sha256_bytes(raw)
    if file_sha != E3_PROMPT_HASHES_SHA:
        raise ValueError(
            f"E3 prompt-hash reference SHA mismatch: {file_sha} != "
            f"{E3_PROMPT_HASHES_SHA}")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"unreadable E3 prompt-hash reference: {exc}")
    if not isinstance(data, dict):
        raise ValueError("E3 prompt-hash reference must be a JSON object")
    if data.get("source_manifest") != E3_SOURCE_MANIFEST:
        raise ValueError("E3 prompt-hash source_manifest mismatch")
    if data.get("source_manifest_sha256") != E3_SOURCE_MANIFEST_SHA:
        raise ValueError("E3 prompt-hash source manifest SHA mismatch")
    if data.get("e3_canonical_sha256") != E3_CANONICAL_SHA:
        raise ValueError("E3 prompt-hash canonical SHA mismatch")
    families = data.get("families")
    if not isinstance(families, dict) or set(families) != set(FAMILIES):
        raise ValueError("E3 prompt-hash families mismatch")
    by_family = {}
    all_hashes: set[str] = set()
    for family in FAMILIES:
        hashes = families.get(family)
        if not isinstance(hashes, list) or len(hashes) != E14_PER_FAMILY:
            raise ValueError(
                f"E3 prompt-hash {family} count "
                f"{len(hashes) if isinstance(hashes, list) else 'invalid'} "
                f"!= {E14_PER_FAMILY}")
        if any(not isinstance(value, str) or len(value) != 64
               or any(ch not in "0123456789abcdef" for ch in value)
               for value in hashes):
            raise ValueError(f"invalid E3 prompt hash in {family}")
        if len(set(hashes)) != E14_PER_FAMILY:
            raise ValueError(f"duplicate E3 prompt hashes in {family}")
        by_family[family] = set(hashes)
        all_hashes.update(hashes)
    if len(all_hashes) != E14_TOTAL:
        raise ValueError("E3 prompt-hash global uniqueness mismatch")
    return {
        "file_sha256": file_sha,
        "path": E3_PROMPT_HASHES_REL,
        "source_manifest": E3_SOURCE_MANIFEST,
        "source_manifest_sha256": E3_SOURCE_MANIFEST_SHA,
        "e3_canonical_sha256": E3_CANONICAL_SHA,
        "families": by_family,
        "all": all_hashes,
    }


def load_e4_prompt_hashes(
        path: Path = E4_PROMPT_HASHES_PATH) -> dict:
    """Load and verify the pinned Round8 E4 normalized-prompt hashes."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"E4 prompt-hash reference missing: {path}")
    raw = path.read_bytes()
    file_sha = lf_sha256_bytes(raw)
    if file_sha != E4_PROMPT_HASHES_SHA:
        raise ValueError(
            f"E4 prompt-hash reference SHA mismatch: {file_sha} != "
            f"{E4_PROMPT_HASHES_SHA}")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"unreadable E4 prompt-hash reference: {exc}")
    if not isinstance(data, dict):
        raise ValueError("E4 prompt-hash reference must be a JSON object")
    if data.get("source_manifest") != E4_SOURCE_MANIFEST:
        raise ValueError("E4 prompt-hash source_manifest mismatch")
    if data.get("source_manifest_sha256") != E4_SOURCE_MANIFEST_SHA:
        raise ValueError("E4 prompt-hash source manifest SHA mismatch")
    if data.get("e4_canonical_sha256") != E4_CANONICAL_SHA:
        raise ValueError("E4 prompt-hash canonical SHA mismatch")
    families = data.get("families")
    if not isinstance(families, dict) or set(families) != set(FAMILIES):
        raise ValueError("E4 prompt-hash families mismatch")
    by_family = {}
    all_hashes: set[str] = set()
    for family in FAMILIES:
        hashes = families.get(family)
        if not isinstance(hashes, list) or len(hashes) != E14_PER_FAMILY:
            raise ValueError(
                f"E4 prompt-hash {family} count "
                f"{len(hashes) if isinstance(hashes, list) else 'invalid'} "
                f"!= {E14_PER_FAMILY}")
        if any(not isinstance(value, str) or len(value) != 64
               or any(ch not in "0123456789abcdef" for ch in value)
               for value in hashes):
            raise ValueError(f"invalid E4 prompt hash in {family}")
        if len(set(hashes)) != E14_PER_FAMILY:
            raise ValueError(f"duplicate E4 prompt hashes in {family}")
        by_family[family] = set(hashes)
        all_hashes.update(hashes)
    if len(all_hashes) != E14_TOTAL:
        raise ValueError("E4 prompt-hash global uniqueness mismatch")
    return {
        "file_sha256": file_sha,
        "path": E4_PROMPT_HASHES_REL,
        "source_manifest": E4_SOURCE_MANIFEST,
        "source_manifest_sha256": E4_SOURCE_MANIFEST_SHA,
        "e4_canonical_sha256": E4_CANONICAL_SHA,
        "families": by_family,
        "all": all_hashes,
    }

def load_e5_prompt_hashes(
        path: Path = E5_PROMPT_HASHES_PATH) -> dict:
    """Load and verify the pinned Round9 E5 normalized-prompt hashes."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"E5 prompt-hash reference missing: {path}")
    raw = path.read_bytes()
    file_sha = lf_sha256_bytes(raw)
    if file_sha != E5_PROMPT_HASHES_SHA:
        raise ValueError(
            f"E5 prompt-hash reference SHA mismatch: {file_sha} != "
            f"{E5_PROMPT_HASHES_SHA}")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"unreadable E5 prompt-hash reference: {exc}")
    if not isinstance(data, dict):
        raise ValueError("E5 prompt-hash reference must be a JSON object")
    if data.get("source_manifest") != E5_SOURCE_MANIFEST:
        raise ValueError("E5 prompt-hash source_manifest mismatch")
    if data.get("source_manifest_sha256") != E5_SOURCE_MANIFEST_SHA:
        raise ValueError("E5 prompt-hash source manifest SHA mismatch")
    if data.get("e5_canonical_sha256") != E5_CANONICAL_SHA:
        raise ValueError("E5 prompt-hash canonical SHA mismatch")
    families = data.get("families")
    if not isinstance(families, dict) or set(families) != set(FAMILIES):
        raise ValueError("E5 prompt-hash families mismatch")
    by_family = {}
    all_hashes: set[str] = set()
    for family in FAMILIES:
        hashes = families.get(family)
        if not isinstance(hashes, list) or len(hashes) != E14_PER_FAMILY:
            raise ValueError(
                f"E5 prompt-hash {family} count "
                f"{len(hashes) if isinstance(hashes, list) else 'invalid'} "
                f"!= {E14_PER_FAMILY}")
        if any(not isinstance(value, str) or len(value) != 64
               or any(ch not in "0123456789abcdef" for ch in value)
               for value in hashes):
            raise ValueError(f"invalid E5 prompt hash in {family}")
        if len(set(hashes)) != E14_PER_FAMILY:
            raise ValueError(f"duplicate E5 prompt hashes in {family}")
        by_family[family] = set(hashes)
        all_hashes.update(hashes)
    if len(all_hashes) != E14_TOTAL:
        raise ValueError("E5 prompt-hash global uniqueness mismatch")
    return {
        "file_sha256": file_sha,
        "path": E5_PROMPT_HASHES_REL,
        "source_manifest": E5_SOURCE_MANIFEST,
        "source_manifest_sha256": E5_SOURCE_MANIFEST_SHA,
        "e5_canonical_sha256": E5_CANONICAL_SHA,
        "families": by_family,
        "all": all_hashes,
    }


def load_e6_prompt_hashes(
        path: Path = E6_PROMPT_HASHES_PATH) -> dict:
    """Load and verify the pinned Round10 E6 normalized-prompt hashes."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"E6 prompt-hash reference missing: {path}")
    raw = path.read_bytes()
    file_sha = lf_sha256_bytes(raw)
    if file_sha != E6_PROMPT_HASHES_SHA:
        raise ValueError(
            f"E6 prompt-hash reference SHA mismatch: {file_sha} != "
            f"{E6_PROMPT_HASHES_SHA}")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"unreadable E6 prompt-hash reference: {exc}")
    if not isinstance(data, dict):
        raise ValueError("E6 prompt-hash reference must be a JSON object")
    if data.get("source_manifest") != E6_SOURCE_MANIFEST:
        raise ValueError("E6 prompt-hash source_manifest mismatch")
    if data.get("source_manifest_sha256") != E6_SOURCE_MANIFEST_SHA:
        raise ValueError("E6 prompt-hash source manifest SHA mismatch")
    if data.get("e6_canonical_sha256") != E6_CANONICAL_SHA:
        raise ValueError("E6 prompt-hash canonical SHA mismatch")
    families = data.get("families")
    if not isinstance(families, dict) or set(families) != set(FAMILIES):
        raise ValueError("E6 prompt-hash families mismatch")
    by_family = {}
    all_hashes: set[str] = set()
    for family in FAMILIES:
        hashes = families.get(family)
        if not isinstance(hashes, list) or len(hashes) != E14_PER_FAMILY:
            raise ValueError(
                f"E6 prompt-hash {family} count "
                f"{len(hashes) if isinstance(hashes, list) else 'invalid'} "
                f"!= {E14_PER_FAMILY}")
        if any(not isinstance(value, str) or len(value) != 64
               or any(ch not in "0123456789abcdef" for ch in value)
               for value in hashes):
            raise ValueError(f"invalid E6 prompt hash in {family}")
        if len(set(hashes)) != E14_PER_FAMILY:
            raise ValueError(f"duplicate E6 prompt hashes in {family}")
        by_family[family] = set(hashes)
        all_hashes.update(hashes)
    if len(all_hashes) != E14_TOTAL:
        raise ValueError("E6 prompt-hash global uniqueness mismatch")
    return {
        "file_sha256": file_sha,
        "path": E6_PROMPT_HASHES_REL,
        "source_manifest": E6_SOURCE_MANIFEST,
        "source_manifest_sha256": E6_SOURCE_MANIFEST_SHA,
        "e6_canonical_sha256": E6_CANONICAL_SHA,
        "families": by_family,
        "all": all_hashes,
    }



def load_e7_prompt_hashes(
        path: Path = E7_PROMPT_HASHES_PATH) -> dict:
    """Load and verify the pinned Round11 E7 normalized-prompt hashes."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"E7 prompt-hash reference missing: {path}")
    raw = path.read_bytes()
    file_sha = lf_sha256_bytes(raw)
    if file_sha != E7_PROMPT_HASHES_SHA:
        raise ValueError(
            f"E7 prompt-hash reference SHA mismatch: {file_sha} != "
            f"{E7_PROMPT_HASHES_SHA}")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"unreadable E7 prompt-hash reference: {exc}")
    if not isinstance(data, dict):
        raise ValueError("E7 prompt-hash reference must be a JSON object")
    if data.get("source_manifest") != E7_SOURCE_MANIFEST:
        raise ValueError("E7 prompt-hash source_manifest mismatch")
    if data.get("source_manifest_sha256") != E7_SOURCE_MANIFEST_SHA:
        raise ValueError("E7 prompt-hash source manifest SHA mismatch")
    if data.get("e7_canonical_sha256") != E7_CANONICAL_SHA:
        raise ValueError("E7 prompt-hash canonical SHA mismatch")
    families = data.get("families")
    if not isinstance(families, dict) or set(families) != set(FAMILIES):
        raise ValueError("E7 prompt-hash families mismatch")
    by_family = {}
    all_hashes: set[str] = set()
    for family in FAMILIES:
        hashes = families.get(family)
        if not isinstance(hashes, list) or len(hashes) != E14_PER_FAMILY:
            raise ValueError(
                f"E7 prompt-hash {family} count "
                f"{len(hashes) if isinstance(hashes, list) else 'invalid'} "
                f"!= {E14_PER_FAMILY}")
        if any(not isinstance(value, str) or len(value) != 64
               or any(ch not in "0123456789abcdef" for ch in value)
               for value in hashes):
            raise ValueError(f"invalid E7 prompt hash in {family}")
        if len(set(hashes)) != E14_PER_FAMILY:
            raise ValueError(f"duplicate E7 prompt hashes in {family}")
        by_family[family] = set(hashes)
        all_hashes.update(hashes)
    if len(all_hashes) != E14_TOTAL:
        raise ValueError("E7 prompt-hash global uniqueness mismatch")
    return {
        "file_sha256": file_sha,
        "path": E7_PROMPT_HASHES_REL,
        "source_manifest": E7_SOURCE_MANIFEST,
        "source_manifest_sha256": E7_SOURCE_MANIFEST_SHA,
        "e7_canonical_sha256": E7_CANONICAL_SHA,
        "families": by_family,
        "all": all_hashes,
    }


def load_e8_prompt_hashes(
        path: Path = E8_PROMPT_HASHES_PATH) -> dict:
    """Load and verify the pinned Round12 E8 normalized-prompt hashes."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"E8 prompt-hash reference missing: {path}")
    raw = path.read_bytes()
    file_sha = lf_sha256_bytes(raw)
    if file_sha != E8_PROMPT_HASHES_SHA:
        raise ValueError(
            f"E8 prompt-hash reference SHA mismatch: {file_sha} != "
            f"{E8_PROMPT_HASHES_SHA}")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"unreadable E8 prompt-hash reference: {exc}")
    if not isinstance(data, dict):
        raise ValueError("E8 prompt-hash reference must be a JSON object")
    if data.get("source_manifest") != E8_SOURCE_MANIFEST:
        raise ValueError("E8 prompt-hash source_manifest mismatch")
    if data.get("source_manifest_sha256") != E8_SOURCE_MANIFEST_SHA:
        raise ValueError("E8 prompt-hash source manifest SHA mismatch")
    if data.get("e8_canonical_sha256") != E8_CANONICAL_SHA:
        raise ValueError("E8 prompt-hash canonical SHA mismatch")
    families = data.get("families")
    if not isinstance(families, dict) or set(families) != set(FAMILIES):
        raise ValueError("E8 prompt-hash families mismatch")
    by_family = {}
    all_hashes: set[str] = set()
    for family in FAMILIES:
        hashes = families.get(family)
        if not isinstance(hashes, list) or len(hashes) != E14_PER_FAMILY:
            raise ValueError(
                f"E8 prompt-hash {family} count "
                f"{len(hashes) if isinstance(hashes, list) else 'invalid'} "
                f"!= {E14_PER_FAMILY}")
        if any(not isinstance(value, str) or len(value) != 64
               or any(ch not in "0123456789abcdef" for ch in value)
               for value in hashes):
            raise ValueError(f"invalid E8 prompt hash in {family}")
        if len(set(hashes)) != E14_PER_FAMILY:
            raise ValueError(f"duplicate E8 prompt hashes in {family}")
        by_family[family] = set(hashes)
        all_hashes.update(hashes)
    if len(all_hashes) != E14_TOTAL:
        raise ValueError("E8 prompt-hash global uniqueness mismatch")
    return {
        "file_sha256": file_sha,
        "path": E8_PROMPT_HASHES_REL,
        "source_manifest": E8_SOURCE_MANIFEST,
        "source_manifest_sha256": E8_SOURCE_MANIFEST_SHA,
        "e8_canonical_sha256": E8_CANONICAL_SHA,
        "families": by_family,
        "all": all_hashes,
    }


def load_e9_prompt_hashes(
        path: Path = E9_PROMPT_HASHES_PATH) -> dict:
    """Load and verify the pinned Round13 E9 normalized-prompt hashes."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"E9 prompt-hash reference missing: {path}")
    raw = path.read_bytes()
    file_sha = lf_sha256_bytes(raw)
    if file_sha != E9_PROMPT_HASHES_SHA:
        raise ValueError(
            f"E9 prompt-hash reference SHA mismatch: {file_sha} != "
            f"{E9_PROMPT_HASHES_SHA}")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"unreadable E9 prompt-hash reference: {exc}")
    if not isinstance(data, dict):
        raise ValueError("E9 prompt-hash reference must be a JSON object")
    if data.get("source_manifest") != E9_SOURCE_MANIFEST:
        raise ValueError("E9 prompt-hash source_manifest mismatch")
    if data.get("source_manifest_sha256") != E9_SOURCE_MANIFEST_SHA:
        raise ValueError("E9 prompt-hash source manifest SHA mismatch")
    if data.get("e9_canonical_sha256") != E9_CANONICAL_SHA:
        raise ValueError("E9 prompt-hash canonical SHA mismatch")
    families = data.get("families")
    if not isinstance(families, dict) or set(families) != set(FAMILIES):
        raise ValueError("E9 prompt-hash families mismatch")
    by_family = {}
    all_hashes: set[str] = set()
    for family in FAMILIES:
        hashes = families.get(family)
        if not isinstance(hashes, list) or len(hashes) != E14_PER_FAMILY:
            raise ValueError(
                f"E9 prompt-hash {family} count "
                f"{len(hashes) if isinstance(hashes, list) else 'invalid'} "
                f"!= {E14_PER_FAMILY}")
        if any(not isinstance(value, str) or len(value) != 64
               or any(ch not in "0123456789abcdef" for ch in value)
               for value in hashes):
            raise ValueError(f"invalid E9 prompt hash in {family}")
        if len(set(hashes)) != E14_PER_FAMILY:
            raise ValueError(f"duplicate E9 prompt hashes in {family}")
        by_family[family] = set(hashes)
        all_hashes.update(hashes)
    if len(all_hashes) != E14_TOTAL:
        raise ValueError("E9 prompt-hash global uniqueness mismatch")
    return {
        "file_sha256": file_sha,
        "path": E9_PROMPT_HASHES_REL,
        "source_manifest": E9_SOURCE_MANIFEST,
        "source_manifest_sha256": E9_SOURCE_MANIFEST_SHA,
        "e9_canonical_sha256": E9_CANONICAL_SHA,
        "families": by_family,
        "all": all_hashes,
    }


def load_e10_prompt_hashes(
        path: Path = E10_PROMPT_HASHES_PATH) -> dict:
    """Load and verify the pinned Round14 E10 normalized-prompt hashes."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"E10 prompt-hash reference missing: {path}")
    raw = path.read_bytes()
    file_sha = lf_sha256_bytes(raw)
    if file_sha != E10_PROMPT_HASHES_SHA:
        raise ValueError(
            f"E10 prompt-hash reference SHA mismatch: {file_sha} != "
            f"{E10_PROMPT_HASHES_SHA}")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"unreadable E10 prompt-hash reference: {exc}")
    if not isinstance(data, dict):
        raise ValueError("E10 prompt-hash reference must be a JSON object")
    if data.get("source_manifest") != E10_SOURCE_MANIFEST:
        raise ValueError("E10 prompt-hash source_manifest mismatch")
    if data.get("source_manifest_sha256") != E10_SOURCE_MANIFEST_SHA:
        raise ValueError("E10 prompt-hash source manifest SHA mismatch")
    if data.get("e10_canonical_sha256") != E10_CANONICAL_SHA:
        raise ValueError("E10 prompt-hash canonical SHA mismatch")
    families = data.get("families")
    if not isinstance(families, dict) or set(families) != set(FAMILIES):
        raise ValueError("E10 prompt-hash families mismatch")
    by_family = {}
    all_hashes: set[str] = set()
    for family in FAMILIES:
        hashes = families.get(family)
        if not isinstance(hashes, list) or len(hashes) != E14_PER_FAMILY:
            raise ValueError(
                f"E10 prompt-hash {family} count "
                f"{len(hashes) if isinstance(hashes, list) else 'invalid'} "
                f"!= {E14_PER_FAMILY}")
        if any(not isinstance(value, str) or len(value) != 64
               or any(ch not in "0123456789abcdef" for ch in value)
               for value in hashes):
            raise ValueError(f"invalid E10 prompt hash in {family}")
        if len(set(hashes)) != E14_PER_FAMILY:
            raise ValueError(f"duplicate E10 prompt hashes in {family}")
        by_family[family] = set(hashes)
        all_hashes.update(hashes)
    if len(all_hashes) != E14_TOTAL:
        raise ValueError("E10 prompt-hash global uniqueness mismatch")
    return {
        "file_sha256": file_sha,
        "path": E10_PROMPT_HASHES_REL,
        "source_manifest": E10_SOURCE_MANIFEST,
        "source_manifest_sha256": E10_SOURCE_MANIFEST_SHA,
        "e10_canonical_sha256": E10_CANONICAL_SHA,
        "families": by_family,
        "all": all_hashes,
    }


def load_e11_prompt_hashes(
        path: Path = E11_PROMPT_HASHES_PATH) -> dict:
    """Load and verify the pinned Round15 E11 normalized-prompt hashes."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"E11 prompt-hash reference missing: {path}")
    raw = path.read_bytes()
    file_sha = lf_sha256_bytes(raw)
    if file_sha != E11_PROMPT_HASHES_SHA:
        raise ValueError(
            f"E11 prompt-hash reference SHA mismatch: {file_sha} != "
            f"{E11_PROMPT_HASHES_SHA}")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"unreadable E11 prompt-hash reference: {exc}")
    if not isinstance(data, dict):
        raise ValueError("E11 prompt-hash reference must be a JSON object")
    if data.get("source_manifest") != E11_SOURCE_MANIFEST:
        raise ValueError("E11 prompt-hash source_manifest mismatch")
    if data.get("source_manifest_sha256") != E11_SOURCE_MANIFEST_SHA:
        raise ValueError("E11 prompt-hash source manifest SHA mismatch")
    if data.get("e11_canonical_sha256") != E11_CANONICAL_SHA:
        raise ValueError("E11 prompt-hash canonical SHA mismatch")
    families = data.get("families")
    if not isinstance(families, dict) or set(families) != set(FAMILIES):
        raise ValueError("E11 prompt-hash families mismatch")
    by_family = {}
    all_hashes: set[str] = set()
    for family in FAMILIES:
        hashes = families.get(family)
        if not isinstance(hashes, list) or len(hashes) != E14_PER_FAMILY:
            raise ValueError(
                f"E11 prompt-hash {family} count "
                f"{len(hashes) if isinstance(hashes, list) else 'invalid'} "
                f"!= {E14_PER_FAMILY}")
        if any(not isinstance(value, str) or len(value) != 64
               or any(ch not in "0123456789abcdef" for ch in value)
               for value in hashes):
            raise ValueError(f"invalid E11 prompt hash in {family}")
        if len(set(hashes)) != E14_PER_FAMILY:
            raise ValueError(f"duplicate E11 prompt hashes in {family}")
        by_family[family] = set(hashes)
        all_hashes.update(hashes)
    if len(all_hashes) != E14_TOTAL:
        raise ValueError("E11 prompt-hash global uniqueness mismatch")
    return {
        "file_sha256": file_sha,
        "path": E11_PROMPT_HASHES_REL,
        "source_manifest": E11_SOURCE_MANIFEST,
        "source_manifest_sha256": E11_SOURCE_MANIFEST_SHA,
        "e11_canonical_sha256": E11_CANONICAL_SHA,
        "families": by_family,
        "all": all_hashes,
    }



def load_e12_prompt_hashes(
        path: Path = E12_PROMPT_HASHES_PATH) -> dict:
    """Load and verify the pinned Round16 E12 normalized-prompt hashes."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"E12 prompt-hash reference missing: {path}")
    raw = path.read_bytes()
    file_sha = lf_sha256_bytes(raw)
    if file_sha != E12_PROMPT_HASHES_SHA:
        raise ValueError(
            f"E12 prompt-hash reference SHA mismatch: {file_sha} != "
            f"{E12_PROMPT_HASHES_SHA}")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"unreadable E12 prompt-hash reference: {exc}")
    if not isinstance(data, dict):
        raise ValueError("E12 prompt-hash reference must be a JSON object")
    if data.get("source_manifest") != E12_SOURCE_MANIFEST:
        raise ValueError("E12 prompt-hash source_manifest mismatch")
    if data.get("source_manifest_sha256") != E12_SOURCE_MANIFEST_SHA:
        raise ValueError("E12 prompt-hash source manifest SHA mismatch")
    if data.get("e12_canonical_sha256") != E12_CANONICAL_SHA:
        raise ValueError("E12 prompt-hash canonical SHA mismatch")
    families = data.get("families")
    if not isinstance(families, dict) or set(families) != set(FAMILIES):
        raise ValueError("E12 prompt-hash families mismatch")
    by_family = {}
    all_hashes: set[str] = set()
    for family in FAMILIES:
        hashes = families.get(family)
        if not isinstance(hashes, list) or len(hashes) != E14_PER_FAMILY:
            raise ValueError(
                f"E12 prompt-hash {family} count "
                f"{len(hashes) if isinstance(hashes, list) else 'invalid'} "
                f"!= {E14_PER_FAMILY}")
        if any(not isinstance(value, str) or len(value) != 64
               or any(ch not in "0123456789abcdef" for ch in value)
               for value in hashes):
            raise ValueError(f"invalid E12 prompt hash in {family}")
        if len(set(hashes)) != E14_PER_FAMILY:
            raise ValueError(f"duplicate E12 prompt hashes in {family}")
        by_family[family] = set(hashes)
        all_hashes.update(hashes)
    if len(all_hashes) != E14_TOTAL:
        raise ValueError("E12 prompt-hash global uniqueness mismatch")
    return {
        "file_sha256": file_sha,
        "path": E12_PROMPT_HASHES_REL,
        "source_manifest": E12_SOURCE_MANIFEST,
        "source_manifest_sha256": E12_SOURCE_MANIFEST_SHA,
        "e12_canonical_sha256": E12_CANONICAL_SHA,
        "families": by_family,
        "all": all_hashes,
    }



def load_e13_prompt_hashes(
        path: Path = E13_PROMPT_HASHES_PATH) -> dict:
    """Load and verify the pinned Round17 E13 normalized-prompt hashes."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"E13 prompt-hash reference missing: {path}")
    raw = path.read_bytes()
    file_sha = lf_sha256_bytes(raw)
    if file_sha != E13_PROMPT_HASHES_SHA:
        raise ValueError(
            f"E13 prompt-hash reference SHA mismatch: {file_sha} != "
            f"{E13_PROMPT_HASHES_SHA}")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"unreadable E13 prompt-hash reference: {exc}")
    if not isinstance(data, dict):
        raise ValueError("E13 prompt-hash reference must be a JSON object")
    if data.get("source_manifest") != E13_SOURCE_MANIFEST:
        raise ValueError("E13 prompt-hash source_manifest mismatch")
    if data.get("source_manifest_sha256") != E13_SOURCE_MANIFEST_SHA:
        raise ValueError("E13 prompt-hash source manifest SHA mismatch")
    if data.get("e13_canonical_sha256") != E13_CANONICAL_SHA:
        raise ValueError("E13 prompt-hash canonical SHA mismatch")
    families = data.get("families")
    if not isinstance(families, dict) or set(families) != set(FAMILIES):
        raise ValueError("E13 prompt-hash families mismatch")
    by_family = {}
    all_hashes: set[str] = set()
    for family in FAMILIES:
        hashes = families.get(family)
        if not isinstance(hashes, list) or len(hashes) != E14_PER_FAMILY:
            raise ValueError(
                f"E13 prompt-hash {family} count "
                f"{len(hashes) if isinstance(hashes, list) else 'invalid'} "
                f"!= {E14_PER_FAMILY}")
        if any(not isinstance(value, str) or len(value) != 64
               or any(ch not in "0123456789abcdef" for ch in value)
               for value in hashes):
            raise ValueError(f"invalid E13 prompt hash in {family}")
        if len(set(hashes)) != E14_PER_FAMILY:
            raise ValueError(f"duplicate E13 prompt hashes in {family}")
        by_family[family] = set(hashes)
        all_hashes.update(hashes)
    if len(all_hashes) != E14_TOTAL:
        raise ValueError("E13 prompt-hash global uniqueness mismatch")
    return {
        "file_sha256": file_sha,
        "path": E13_PROMPT_HASHES_REL,
        "source_manifest": E13_SOURCE_MANIFEST,
        "source_manifest_sha256": E13_SOURCE_MANIFEST_SHA,
        "e13_canonical_sha256": E13_CANONICAL_SHA,
        "families": by_family,
        "all": all_hashes,
    }


def legacy_round5_eval_examples(raw_splits: dict, tokenizer) -> dict:
    """Re-derive the legacy Round5 frozen eval split and verify its pins."""
    path = Path(LEGACY_ROUND5_EVAL_MANIFEST_PATH)
    if not path.is_file():
        raise ValueError(f"legacy Round5 eval manifest missing: {path}")
    raw_manifest = path.read_bytes()
    manifest_sha = lf_sha256_bytes(raw_manifest)
    if manifest_sha != LEGACY_ROUND5_EVAL_MANIFEST_SHA:
        raise ValueError(
            f"legacy Round5 eval manifest SHA mismatch: {manifest_sha} != "
            f"{LEGACY_ROUND5_EVAL_MANIFEST_SHA}")
    legacy_manifest = json.loads(raw_manifest.decode("utf-8"))
    if legacy_manifest.get("split_version") != r1.SPLIT_VERSION or \
            int(legacy_manifest.get("split_seed", -1)) != r1.SPLIT_SEED:
        raise ValueError("legacy Round5 eval manifest split mismatch")
    eval_by_family = r1.eval_examples_from_raw(raw_splits, tokenizer, "eval")
    legacy_sha = r1.canonical_eval_sha(eval_by_family)
    if legacy_sha != LEGACY_ROUND5_EVAL_CANONICAL_SHA:
        raise ValueError(
            f"legacy Round5 eval canonical SHA mismatch: {legacy_sha} != "
            f"{LEGACY_ROUND5_EVAL_CANONICAL_SHA}")
    if legacy_manifest.get("eval_sha256") != legacy_sha:
        raise ValueError("legacy Round5 eval manifest eval_sha256 mismatch")
    for family in FAMILIES:
        if len(eval_by_family[family]) != E14_PER_FAMILY:
            raise ValueError(
                f"legacy Round5 eval {family} rows "
                f"{len(eval_by_family[family])} != {E14_PER_FAMILY}")
    return eval_by_family


def build_raw_round5_augmentation(raw_splits: dict) -> dict:
    """Regenerate exact frozen Round5 train-only augmentation rows."""
    raw_aug = r5.generate_raw_augmentation(
        raw_splits, n_arith=r5.DEFAULT_AUG_ARITH,
        n_date=r5.DEFAULT_AUG_DATE)
    verify_round5_augmentation(raw_aug, raw_splits)
    return raw_aug


def verify_round5_augmentation(raw_aug: dict, raw_splits: dict) -> dict:
    path = R5_AUG_MANIFEST_PATH
    if not path.is_file():
        raise ValueError(f"frozen Round5 aug manifest missing: {path}")
    raw_bytes = path.read_bytes()
    file_sha = lf_sha256_bytes(raw_bytes)
    if file_sha != R5_AUG_MANIFEST_SHA:
        raise ValueError(
            f"Round5 aug manifest SHA mismatch: {file_sha} != "
            f"{R5_AUG_MANIFEST_SHA}")
    manifest = json.loads(raw_bytes.decode("utf-8"))
    if manifest.get("version") != R5_AUG_VERSION:
        raise ValueError(
            f"Round5 aug manifest version {manifest.get('version')} != "
            f"{R5_AUG_VERSION}")
    if manifest.get("canonical_sha256") != R5_AUG_CANONICAL_SHA:
        raise ValueError("Round5 aug manifest canonical SHA mismatch")
    if manifest.get("rows_sha256") != R5_AUG_ROWS_SHA:
        raise ValueError("Round5 aug manifest rows SHA mismatch")
    for family, count in R5_AUG_COUNTS.items():
        if len(raw_aug.get(family, [])) != count:
            raise ValueError(
                f"Round5 aug {family} rows {len(raw_aug.get(family, []))} "
                f"!= {count}")
    recomputed = r5.augmentation_manifest(
        raw_aug, raw_splits, n_arith=r5.DEFAULT_AUG_ARITH,
        n_date=r5.DEFAULT_AUG_DATE)
    if recomputed["canonical_sha256"] != R5_AUG_CANONICAL_SHA:
        raise ValueError(
            f"Round5 aug canonical SHA mismatch: "
            f"{recomputed['canonical_sha256']} != {R5_AUG_CANONICAL_SHA}")
    if recomputed["rows_sha256"] != R5_AUG_ROWS_SHA:
        raise ValueError("Round5 aug rows SHA mismatch")
    if recomputed["template_counts"] != R5_AUG_TEMPLATE_COUNTS:
        raise ValueError("Round5 aug template counts mismatch")
    if recomputed["unique_prompt_counts"] != R5_AUG_COUNTS:
        raise ValueError("Round5 aug unique prompt counts mismatch")
    for key in ("source_prompt_overlap", "dev_eval_prompt_overlap"):
        if any(int(v) != 0 for v in recomputed[key].values()):
            raise ValueError(f"Round5 aug leakage detected: {key}")
    return {
        "manifest_file_sha256": file_sha,
        "canonical_sha256": R5_AUG_CANONICAL_SHA,
        "rows_sha256": dict(R5_AUG_ROWS_SHA),
        "counts": dict(R5_AUG_COUNTS),
        "version": R5_AUG_VERSION,
    }


def _source_prompt_index(raw_splits: dict) -> tuple[set[str], dict[str, set[str]]]:
    by_family = {}
    all_prompts: set[str] = set()
    for family in FAMILIES:
        prompts: set[str] = set()
        for split in SPLITS:
            for row in raw_splits[split][family]:
                norm = r1.normalize_prompt(row["prompt"])
                prompts.add(norm)
                all_prompts.add(norm)
        by_family[family] = prompts
    return all_prompts, by_family


def _aug_prompt_index(raw_aug: dict) -> tuple[set[str], dict[str, set[str]]]:
    by_family = {}
    all_prompts: set[str] = set()
    for family in FAMILIES:
        prompts = {r1.normalize_prompt(row["prompt"])
                   for row in raw_aug[family]}
        by_family[family] = prompts
        all_prompts.update(prompts)
    return all_prompts, by_family


def _legacy_eval_prompt_index(
        legacy_eval: dict) -> tuple[set[str], dict[str, set[str]]]:
    by_family = {}
    all_prompts: set[str] = set()
    for family in FAMILIES:
        prompts = {r1.normalize_prompt(row["prompt"])
                   for row in legacy_eval[family]}
        by_family[family] = prompts
        all_prompts.update(prompts)
    return all_prompts, by_family


def _prompt_hash_set(rows: list[dict]) -> set[str]:
    return {_prompt_hash(row["prompt"]) for row in rows}


def generate_e14_rows(raw_splits: dict, raw_aug: dict, legacy_eval: dict,
                     e1_hashes: set[str], e2_hashes: set[str],
                     e3_hashes: set[str], e4_hashes: set[str],
                     e5_hashes: set[str], e6_hashes: set[str],
                     e7_hashes: set[str], e8_hashes: set[str],
                     e9_hashes: set[str], e10_hashes: set[str],
                     e11_hashes: set[str], e12_hashes: set[str],
                     e13_hashes: set[str],
                     seed: int = E14_SEED) -> dict[str, list[dict]]:
    """Generate deterministic fresh E14 rows (360/family) with exclusions."""
    if int(seed) != E14_SEED:
        raise ValueError(f"E14 seed is frozen at {E14_SEED}, got {seed}")
    source_all, _ = _source_prompt_index(raw_splits)
    aug_all, _ = _aug_prompt_index(raw_aug)
    legacy_all, _ = _legacy_eval_prompt_index(legacy_eval)
    excluded = {
        _prompt_hash(text) for text in source_all | aug_all | legacy_all}
    excluded.update(e1_hashes)
    excluded.update(e2_hashes)
    excluded.update(e3_hashes)
    excluded.update(e4_hashes)
    excluded.update(e5_hashes)
    excluded.update(e6_hashes)
    excluded.update(e7_hashes)
    excluded.update(e8_hashes)
    excluded.update(e9_hashes)
    excluded.update(e10_hashes)
    excluded.update(e11_hashes)
    excluded.update(e12_hashes)
    excluded.update(e13_hashes)
    seen = set(excluded)
    seen_ids: set[str] = set()
    rows: dict[str, list[dict]] = {"arith": [], "date": []}

    for family, templates in (("arith", ARITH_TEMPLATES),
                              ("date", DATE_TEMPLATES)):
        for template in templates:
            quota = E14_FAMILY_TEMPLATE_QUOTAS[family][template]
            rng = random.Random(template_rng_seed(family, template, seed))
            made = 0
            attempts = 0
            while made < quota:
                attempts += 1
                if attempts > 100000:
                    raise RuntimeError(
                        f"E14 generation stuck for {family}/{template}")
                if family == "arith":
                    result = v24.arith_train(template, rng)
                    if result is None:
                        continue
                    prompt, trace, value = result
                    answer = f"{trace} Answer: {value}"
                    final = str(value)
                    check = {"kind": "integer", "value": int(value)}
                else:
                    prompt, trace, answer_val = v24.date_prompt(
                        template, rng, R5_DATE_POOL, False)
                    answer = f"{trace} Answer: {answer_val}"
                    final = str(answer_val)
                    check = {"kind": "iso_date", "value": final}
                norm = r1.normalize_prompt(prompt)
                norm_hash = sha256_bytes(norm.encode("utf-8"))
                if norm_hash in seen:
                    continue
                row_id = (
                    f"{E14_ID_PREFIX}-{family}-{len(rows[family]):04d}")
                if row_id in seen_ids:
                    raise RuntimeError(f"duplicate E14 id {row_id}")
                seen.add(norm_hash)
                seen_ids.add(row_id)
                rows[family].append({
                    "id": row_id,
                    "skill": family,
                    "prompt": prompt,
                    "answer": answer,
                    "final": final,
                    "check": check,
                    "template": template,
                    "split": E14_ROW_SPLIT,
                })
                made += 1
    if len(rows["arith"]) != E14_PER_FAMILY or len(rows["date"]) != E14_PER_FAMILY:
        raise RuntimeError("E14 row counts mismatch")
    return rows


def _canonical_example_row(example: dict) -> dict:
    return {
        "id": example["id"],
        "template": example["template"],
        "prompt": example["prompt"],
        "answer": example["answer"],
        "final": example["final"],
        "check": example["check"],
        "prompt_ids": example["prompt_ids"],
        "step_masked_ids": example["step_masked_ids"],
        "step_gold_ids": example["step_gold_ids"],
        "step_result_ids": example["step_result_ids"],
        "step_result_values": example["step_result_values"],
        "final_ids": example["final_ids"],
    }


def canonical_eval_payload(examples_by_family: dict,
                           split_version: str = E14_SPLIT_VERSION,
                           seed: int = E14_SEED) -> dict:
    """Canonical E14 payload, same shape as Round1 canonical_eval_payload."""
    families = {}
    for family in FAMILIES:
        families[family] = [
            _canonical_example_row(example)
            for example in examples_by_family[family]
        ]
    return {
        "version": 1,
        "split_version": split_version,
        "split_seed": int(seed),
        "mask_token_id": r1.MASK_ID,
        "pad_token_id": r1.PAD_ID,
        "bos_token_id": r1.BOS_ID,
        "eos_token_id": r1.EOS_ID,
        "masking_spec": r1.MASKING_SPEC,
        "step_schema": r1.STEP_SCHEMA,
        "families": families,
    }


def canonical_eval_sha(examples_by_family: dict,
                       split_version: str = E14_SPLIT_VERSION,
                       seed: int = E14_SEED) -> str:
    payload = canonical_eval_payload(
        examples_by_family, split_version=split_version, seed=seed)
    return sha256_bytes(canonical_json_bytes(payload))


def prepare_e14_examples(rows_by_family: dict, tokenizer) -> dict:
    out = {}
    for family in FAMILIES:
        out[family] = r1.prepare_rows(rows_by_family[family], tokenizer)
    return out


def template_counts(rows: list[dict]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        template = row["template"]
        counts[template] = counts.get(template, 0) + 1
    return dict(sorted(counts.items()))


def _token_audit(examples_by_family: dict) -> dict:
    audit = {}
    for family in FAMILIES:
        examples = examples_by_family[family]
        audit[family] = {
            "rows": len(examples),
            "max_prompt_tokens": max(
                (len(ex["prompt_ids"]) for ex in examples), default=0),
            "max_masked_step_tokens": max(
                (len(ids) for ex in examples for ids in ex["step_masked_ids"]),
                default=0),
            "max_gold_step_tokens": max(
                (len(ids) for ex in examples for ids in ex["step_gold_ids"]),
                default=0),
            "max_final_tokens_with_eos": max(
                (len(ex["final_ids"]) for ex in examples), default=0),
            "max_result_tokens_with_eos": max(
                (len(ids) for ex in examples for ids in ex["step_result_ids"]),
                default=0),
        }
    return audit


def _deterministic_checks(rows_by_family: dict) -> dict:
    """Verify E14 rows are deterministic-tool-unhandled and route correctly."""
    from atomzero.accepted_tools import route_accepted_tool
    from atomzero.skill_tools import parse_exact_skill
    from skill_v24_router import route

    handled = 0
    route_mismatches = 0
    checked = 0
    for family in FAMILIES:
        for row in rows_by_family[family]:
            checked += 1
            prompt = row["prompt"]
            if parse_exact_skill(prompt) is not None:
                handled += 1
            accepted = route_accepted_tool(prompt)
            if isinstance(accepted, dict) and accepted.get("handled"):
                handled += 1
            if route(prompt) != family:
                route_mismatches += 1
    return {
        "checked": checked,
        "deterministic_handled": handled,
        "route_mismatches": route_mismatches,
        "ok": bool(checked == E14_TOTAL and handled == 0
                   and route_mismatches == 0),
    }


def verify_e14_manifest(
        manifest: dict, data_dir: Path, tokenizer=None,
        expected_manifest_sha: str | None = EXPECTED_E14_MANIFEST_SHA,
        expected_canonical_sha: str | None = EXPECTED_E14_CANONICAL_SHA) -> dict:
    """Verify an E14 manifest against pinned source/leakage rules.

    Returns a provenance dict including prepared ``examples`` on success;
    raises ValueError on any mismatch. No holdout/mix files are opened.
    """
    data_dir = Path(data_dir)
    if not isinstance(manifest, dict):
        raise ValueError("E14 manifest must be a JSON object")
    if expected_manifest_sha is not None and \
            expected_manifest_sha != EXPECTED_E14_MANIFEST_SHA:
        raise ValueError(
            f"E14 manifest file SHA {expected_manifest_sha} != expected "
            f"{EXPECTED_E14_MANIFEST_SHA}")
    required = (
        "name", "split_version", "split_seed", "sources", "input_shas",
        "tokenizer", "counts", "templates", "rows", "split_audit",
        "eval_sha256", "canonical_eval_sha256", "rows_sha256",
        "provenance", "token_length_audit", "template_quotas",
    )
    for key in required:
        if key not in manifest:
            raise ValueError(f"E14 manifest missing key {key}")
    if manifest.get("name") != "jepa_applied_round18_eval":
        raise ValueError(
            f"unexpected E14 manifest name {manifest.get('name')!r}")
    if manifest.get("split_version") != E14_SPLIT_VERSION:
        raise ValueError(
            f"E14 split_version {manifest.get('split_version')!r} != "
            f"{E14_SPLIT_VERSION}")
    if int(manifest.get("split_seed", -1)) != E14_SEED:
        raise ValueError(
            f"E14 split_seed {manifest.get('split_seed')} != {E14_SEED}")
    if manifest.get("prereg") != "docs/JEPA_APPLIED_ROUND18_PREREG.md":
        raise ValueError("E14 manifest prereg path mismatch")
    if manifest.get("round") != 18:
        raise ValueError(f"E14 manifest round {manifest.get('round')} != 18")

    # Verify helper copies are the frozen files we expect (LF-normalized).
    verify_helper_shas()

    tokenizer = tokenizer if tokenizer is not None else r1.load_tokenizer(data_dir)
    rows_by_family = manifest.get("rows")
    if not isinstance(rows_by_family, dict):
        raise ValueError("E14 manifest rows must be a dict by family")
    if set(rows_by_family) != set(FAMILIES):
        raise ValueError(
            f"E14 manifest row families {sorted(rows_by_family)} != "
            f"{sorted(FAMILIES)}")
    for family in FAMILIES:
        rows = rows_by_family[family]
        if not isinstance(rows, list) or len(rows) != E14_PER_FAMILY:
            raise ValueError(
                f"E14 {family} row count "
                f"{len(rows) if isinstance(rows, list) else 'invalid'} "
                f"!= {E14_PER_FAMILY}")
        if template_counts(rows) != E14_FAMILY_TEMPLATE_QUOTAS[family]:
            raise ValueError(
                f"E14 {family} template counts mismatch: "
                f"{template_counts(rows)}")
        prompts = [r1.normalize_prompt(row.get("prompt", "")) for row in rows]
        if len(set(prompts)) != E14_PER_FAMILY:
            raise ValueError(f"E14 {family} duplicate prompts")
        ids = [str(row.get("id", "")) for row in rows]
        if len(set(ids)) != E14_PER_FAMILY or any(not i for i in ids):
            raise ValueError(f"E14 {family} duplicate/empty ids")
        expected_ids = [
            f"{E14_ID_PREFIX}-{family}-{index:04d}"
            for index in range(E14_PER_FAMILY)]
        if ids != expected_ids:
            raise ValueError(f"E14 {family} id sequence mismatch")
        for row in rows:
            if row.get("skill") != family:
                raise ValueError(
                    f"E14 row {row.get('id')} skill {row.get('skill')} != "
                    f"{family}")
            if row.get("template") not in E14_FAMILY_TEMPLATE_QUOTAS[family]:
                raise ValueError(
                    f"E14 row {row.get('id')} bad template "
                    f"{row.get('template')}")
            if row.get("split") != E14_ROW_SPLIT:
                raise ValueError(
                    f"E14 row {row.get('id')} split {row.get('split')} != "
                    f"{E14_ROW_SPLIT}")
            if row.get("check", {}).get("kind") != (
                    "integer" if family == "arith" else "iso_date"):
                raise ValueError(f"E14 row {row.get('id')} check kind mismatch")
            if str(row.get("check", {}).get("value")) != str(row.get("final")):
                raise ValueError(f"E14 row {row.get('id')} check/final mismatch")
    all_e14_prompts = {
        r1.normalize_prompt(row["prompt"])
        for family in FAMILIES for row in rows_by_family[family]}
    all_e14_prompt_hashes = {
        _prompt_hash(row["prompt"])
        for family in FAMILIES for row in rows_by_family[family]}
    all_e14_ids = {
        str(row["id"]) for family in FAMILIES
        for row in rows_by_family[family]}
    if len(all_e14_prompts) != E14_TOTAL or len(all_e14_ids) != E14_TOTAL:
        raise ValueError("E14 global prompt/id uniqueness mismatch")

    # Recompute source split and all exclusions from pinned data.
    raw_splits, input_shas = r1.load_split_data(
        data_dir, tokenizer, expected_source_shas=r1.SOURCE_SHAS_EXPECTED)
    manifest_input_shas = manifest.get("input_shas", {})
    if manifest_input_shas != {**input_shas, "tokenizer": r1.TOKENIZER_SHA256}:
        raise ValueError("E14 manifest input_shas mismatch")
    sources = manifest.get("sources", {})
    for key in ("arith_train", "date_train", "skills_manifest", "tokenizer"):
        if key not in sources or sources[key].get("sha256") != SOURCE_SHAS_REQUIRED[key]:
            raise ValueError(f"E14 manifest source entry {key} mismatch")
    if manifest.get("tokenizer", {}).get("sha256") != r1.TOKENIZER_SHA256:
        raise ValueError("E14 manifest tokenizer SHA mismatch")
    if manifest.get("counts", {}).get("arith_eval") != E14_PER_FAMILY or \
            manifest.get("counts", {}).get("date_eval") != E14_PER_FAMILY or \
            manifest.get("counts", {}).get("total") != E14_TOTAL:
        raise ValueError("E14 manifest counts mismatch")
    templates = manifest.get("templates", {})
    if templates.get("arith_eval") != E14_FAMILY_TEMPLATE_QUOTAS["arith"] or \
            templates.get("date_eval") != E14_FAMILY_TEMPLATE_QUOTAS["date"]:
        raise ValueError("E14 manifest template table mismatch")
    quotas = manifest.get("template_quotas", {})
    if quotas.get("arith") != E14_FAMILY_TEMPLATE_QUOTAS["arith"] or \
            quotas.get("date") != E14_FAMILY_TEMPLATE_QUOTAS["date"]:
        raise ValueError("E14 manifest template_quotas mismatch")

    raw_aug = build_raw_round5_augmentation(raw_splits)
    legacy_eval = legacy_round5_eval_examples(raw_splits, tokenizer)
    e1_info = load_e1_prompt_hashes()
    e2_info = load_e2_prompt_hashes()
    e3_info = load_e3_prompt_hashes()
    e4_info = load_e4_prompt_hashes()
    e5_info = load_e5_prompt_hashes()
    e6_info = load_e6_prompt_hashes()
    e7_info = load_e7_prompt_hashes()
    e8_info = load_e8_prompt_hashes()
    e9_info = load_e9_prompt_hashes()
    e10_info = load_e10_prompt_hashes()
    e11_info = load_e11_prompt_hashes()
    e12_info = load_e12_prompt_hashes()
    e13_info = load_e13_prompt_hashes()
    source_all, _ = _source_prompt_index(raw_splits)
    aug_all, _ = _aug_prompt_index(raw_aug)
    legacy_all, _ = _legacy_eval_prompt_index(legacy_eval)
    source_hashes = {_prompt_hash(text) for text in source_all}
    aug_hashes = {_prompt_hash(text) for text in aug_all}
    legacy_hashes = {_prompt_hash(text) for text in legacy_all}
    e1_hashes = e1_info["all"]
    e2_hashes = e2_info["all"]
    e3_hashes = e3_info["all"]
    e4_hashes = e4_info["all"]
    e5_hashes = e5_info["all"]
    e6_hashes = e6_info["all"]
    e7_hashes = e7_info["all"]
    e8_hashes = e8_info["all"]
    e9_hashes = e9_info["all"]
    e10_hashes = e10_info["all"]
    e11_hashes = e11_info["all"]
    e12_hashes = e12_info["all"]
    e13_hashes = e13_info["all"]
    overlap_source = len(all_e14_prompt_hashes & source_hashes)
    overlap_aug = len(all_e14_prompt_hashes & aug_hashes)
    overlap_legacy = len(all_e14_prompt_hashes & legacy_hashes)
    overlap_e1 = len(all_e14_prompt_hashes & e1_hashes)
    overlap_e2 = len(all_e14_prompt_hashes & e2_hashes)
    overlap_e3 = len(all_e14_prompt_hashes & e3_hashes)
    overlap_e4 = len(all_e14_prompt_hashes & e4_hashes)
    overlap_e5 = len(all_e14_prompt_hashes & e5_hashes)
    overlap_e6 = len(all_e14_prompt_hashes & e6_hashes)
    overlap_e7 = len(all_e14_prompt_hashes & e7_hashes)
    overlap_e8 = len(all_e14_prompt_hashes & e8_hashes)
    overlap_e9 = len(all_e14_prompt_hashes & e9_hashes)
    overlap_e10 = len(all_e14_prompt_hashes & e10_hashes)
    overlap_e11 = len(all_e14_prompt_hashes & e11_hashes)
    overlap_e12 = len(all_e14_prompt_hashes & e12_hashes)
    overlap_e13 = len(all_e14_prompt_hashes & e13_hashes)
    if overlap_source or overlap_aug or overlap_legacy or overlap_e1 or \
            overlap_e2 or overlap_e3 or overlap_e4 or overlap_e5 or \
            overlap_e6 or overlap_e7 or overlap_e8 or overlap_e9 or \
            overlap_e10 or overlap_e11 or overlap_e12 or overlap_e13:
        raise ValueError(
            f"E14 leakage overlap source={overlap_source} "
            f"aug={overlap_aug} legacy_eval={overlap_legacy} "
            f"product_e1={overlap_e1} product_e2={overlap_e2} "
            f"product_e3={overlap_e3} product_e4={overlap_e4} "
            f"product_e5={overlap_e5} product_e6={overlap_e6} "
            f"product_e7={overlap_e7} product_e8={overlap_e8} "
            f"product_e9={overlap_e9} product_e10={overlap_e10} "
            f"product_e11={overlap_e11} product_e12={overlap_e12} "
            f"product_e13={overlap_e13}")
    legacy_ids = {str(row["id"]) for family in FAMILIES
                  for row in legacy_eval[family]}
    source_ids = {
        str(r["id"]) for split in SPLITS for family in FAMILIES
        for r in raw_splits[split][family]}
    if all_e14_ids & legacy_ids or all_e14_ids & source_ids:
        raise ValueError("E14 id overlaps source/legacy ids")

    examples = prepare_e14_examples(rows_by_family, tokenizer)
    canonical_sha = canonical_eval_sha(examples)
    if manifest.get("eval_sha256") != canonical_sha:
        raise ValueError(
            f"E14 manifest eval_sha256 {manifest.get('eval_sha256')} != "
            f"{canonical_sha}")
    if manifest.get("canonical_eval_sha256") != canonical_sha:
        raise ValueError("E14 manifest canonical_eval_sha256 mismatch")
    if expected_canonical_sha is not None and \
            canonical_sha != expected_canonical_sha:
        raise ValueError(
            f"E14 canonical SHA {canonical_sha} != expected "
            f"{expected_canonical_sha}")
    rows_sha = {
        family: _jsonl_rows_sha(rows_by_family[family])
        for family in FAMILIES}
    if manifest.get("rows_sha256") != rows_sha:
        raise ValueError("E14 manifest rows_sha256 mismatch")

    audit = manifest.get("split_audit", {})
    if audit.get("split_version") != E14_SPLIT_VERSION or \
            int(audit.get("seed", -1)) != E14_SEED:
        raise ValueError("E14 manifest split_audit version/seed mismatch")
    expected_audit_scalars = {
        "round5_aug_rows": 20000,
        "legacy_round5_eval_rows": 720,
        "product_e1_eval_rows": 720,
        "product_e2_eval_rows": 720,
        "product_e3_eval_rows": 720,
        "product_e4_eval_rows": 720,
        "product_e5_eval_rows": 720,
        "product_e6_eval_rows": 720,
        "product_e7_eval_rows": 720,
        "product_e8_eval_rows": 720,
        "product_e9_eval_rows": 720,
        "product_e10_eval_rows": 720,
        "product_e11_eval_rows": 720,
        "product_e12_eval_rows": 720,
        "product_e13_eval_rows": 720,
        "overlap_with_source_train_dev_eval": 0,
        "overlap_with_round5_aug": 0,
        "overlap_with_legacy_round5_eval": 0,
        "overlap_with_product_e1_eval": 0,
        "overlap_with_product_e2_eval": 0,
        "overlap_with_product_e3_eval": 0,
        "overlap_with_product_e4_eval": 0,
        "overlap_with_product_e5_eval": 0,
        "overlap_with_product_e6_eval": 0,
        "overlap_with_product_e7_eval": 0,
        "overlap_with_product_e8_eval": 0,
        "overlap_with_product_e9_eval": 0,
        "overlap_with_product_e10_eval": 0,
        "overlap_with_product_e11_eval": 0,
        "overlap_with_product_e12_eval": 0,
        "overlap_with_product_e13_eval": 0,
        "internal_prompt_overlap": 0,
        "internal_id_overlap": 0,
        "unique_prompt_total": E14_TOTAL,
        "legacy_round5_eval_manifest_sha256": LEGACY_ROUND5_EVAL_MANIFEST_SHA,
        "legacy_round5_eval_canonical_sha256": (
            LEGACY_ROUND5_EVAL_CANONICAL_SHA),
        "round5_aug_manifest_sha256": R5_AUG_MANIFEST_SHA,
        "round5_aug_canonical_sha256": R5_AUG_CANONICAL_SHA,
        "round5_aug_rows_sha256": dict(R5_AUG_ROWS_SHA),
        "product_e1_prompt_hashes_sha256": E1_PROMPT_HASHES_SHA,
        "product_e1_manifest_sha256": E1_SOURCE_MANIFEST_SHA,
        "product_e1_canonical_sha256": E1_CANONICAL_SHA,
        "product_e2_prompt_hashes_sha256": E2_PROMPT_HASHES_SHA,
        "product_e2_manifest_sha256": E2_SOURCE_MANIFEST_SHA,
        "product_e2_canonical_sha256": E2_CANONICAL_SHA,
        "product_e3_prompt_hashes_sha256": E3_PROMPT_HASHES_SHA,
        "product_e3_manifest_sha256": E3_SOURCE_MANIFEST_SHA,
        "product_e3_canonical_sha256": E3_CANONICAL_SHA,
        "product_e4_prompt_hashes_sha256": E4_PROMPT_HASHES_SHA,
        "product_e4_manifest_sha256": E4_SOURCE_MANIFEST_SHA,
        "product_e4_canonical_sha256": E4_CANONICAL_SHA,
        "product_e5_prompt_hashes_sha256": E5_PROMPT_HASHES_SHA,
        "product_e5_manifest_sha256": E5_SOURCE_MANIFEST_SHA,
        "product_e5_canonical_sha256": E5_CANONICAL_SHA,
        "product_e6_prompt_hashes_sha256": E6_PROMPT_HASHES_SHA,
        "product_e6_manifest_sha256": E6_SOURCE_MANIFEST_SHA,
        "product_e6_canonical_sha256": E6_CANONICAL_SHA,
        "product_e7_prompt_hashes_sha256": E7_PROMPT_HASHES_SHA,
        "product_e7_manifest_sha256": E7_SOURCE_MANIFEST_SHA,
        "product_e7_canonical_sha256": E7_CANONICAL_SHA,
        "product_e8_prompt_hashes_sha256": E8_PROMPT_HASHES_SHA,
        "product_e8_manifest_sha256": E8_SOURCE_MANIFEST_SHA,
        "product_e8_canonical_sha256": E8_CANONICAL_SHA,
        "product_e9_prompt_hashes_sha256": E9_PROMPT_HASHES_SHA,
        "product_e9_manifest_sha256": E9_SOURCE_MANIFEST_SHA,
        "product_e9_canonical_sha256": E9_CANONICAL_SHA,
        "product_e10_prompt_hashes_sha256": E10_PROMPT_HASHES_SHA,
        "product_e10_manifest_sha256": E10_SOURCE_MANIFEST_SHA,
        "product_e10_canonical_sha256": E10_CANONICAL_SHA,
        "product_e11_prompt_hashes_sha256": E11_PROMPT_HASHES_SHA,
        "product_e11_manifest_sha256": E11_SOURCE_MANIFEST_SHA,
        "product_e11_canonical_sha256": E11_CANONICAL_SHA,
        "product_e12_prompt_hashes_sha256": E12_PROMPT_HASHES_SHA,
        "product_e12_manifest_sha256": E12_SOURCE_MANIFEST_SHA,
        "product_e12_canonical_sha256": E12_CANONICAL_SHA,
        "product_e13_prompt_hashes_sha256": E13_PROMPT_HASHES_SHA,
        "product_e13_manifest_sha256": E13_SOURCE_MANIFEST_SHA,
        "product_e13_canonical_sha256": E13_CANONICAL_SHA,
    }
    for key, want in expected_audit_scalars.items():
        if audit.get(key) != want:
            raise ValueError(
                f"E14 manifest split_audit {key}={audit.get(key)} != {want}")
    if audit.get("source_rows") != {
            "arith": 2400, "date": 2400, "total": 4800}:
        raise ValueError("E14 manifest split_audit source_rows mismatch")
    det = _deterministic_checks(rows_by_family)
    if not det["ok"]:
        raise ValueError(f"E14 deterministic checks failed: {det}")
    if audit.get("deterministic") != det:
        raise ValueError("E14 manifest deterministic audit mismatch")

    provenance = manifest.get("provenance", {})
    if provenance.get("helper_file_shas") != HELPER_FILE_SHAS:
        raise ValueError("E14 manifest provenance helper_file_shas mismatch")
    if provenance.get("source_file_shas") != SOURCE_SHAS_REQUIRED:
        raise ValueError("E14 manifest provenance source_file_shas mismatch")
    if provenance.get("date_pool_size") != R5_DATE_POOL_SIZE:
        raise ValueError("E14 manifest provenance date_pool_size mismatch")
    expected_e6_reference = {
        "path": E6_PROMPT_HASHES_REL,
        "sha256": E6_PROMPT_HASHES_SHA,
        "source_manifest": E6_SOURCE_MANIFEST,
        "source_manifest_sha256": E6_SOURCE_MANIFEST_SHA,
        "e6_canonical_sha256": E6_CANONICAL_SHA,
    }
    if provenance.get("e6_prompt_hashes_reference") != expected_e6_reference:
        raise ValueError(
            "E14 manifest provenance e6_prompt_hashes_reference mismatch")
    expected_e7_reference = {
        "path": E7_PROMPT_HASHES_REL,
        "sha256": E7_PROMPT_HASHES_SHA,
        "source_manifest": E7_SOURCE_MANIFEST,
        "source_manifest_sha256": E7_SOURCE_MANIFEST_SHA,
        "e7_canonical_sha256": E7_CANONICAL_SHA,
    }
    if provenance.get("e7_prompt_hashes_reference") != expected_e7_reference:
        raise ValueError(
            "E14 manifest provenance e7_prompt_hashes_reference mismatch")
    expected_e8_reference = {
        "path": E8_PROMPT_HASHES_REL,
        "sha256": E8_PROMPT_HASHES_SHA,
        "source_manifest": E8_SOURCE_MANIFEST,
        "source_manifest_sha256": E8_SOURCE_MANIFEST_SHA,
        "e8_canonical_sha256": E8_CANONICAL_SHA,
    }
    if provenance.get("e8_prompt_hashes_reference") != expected_e8_reference:
        raise ValueError(
            "E14 manifest provenance e8_prompt_hashes_reference mismatch")
    expected_e9_reference = {
        "path": E9_PROMPT_HASHES_REL,
        "sha256": E9_PROMPT_HASHES_SHA,
        "source_manifest": E9_SOURCE_MANIFEST,
        "source_manifest_sha256": E9_SOURCE_MANIFEST_SHA,
        "e9_canonical_sha256": E9_CANONICAL_SHA,
    }
    if provenance.get("e9_prompt_hashes_reference") != expected_e9_reference:
        raise ValueError(
            "E14 manifest provenance e9_prompt_hashes_reference mismatch")
    expected_e10_reference = {
        "path": E10_PROMPT_HASHES_REL,
        "sha256": E10_PROMPT_HASHES_SHA,
        "source_manifest": E10_SOURCE_MANIFEST,
        "source_manifest_sha256": E10_SOURCE_MANIFEST_SHA,
        "e10_canonical_sha256": E10_CANONICAL_SHA,
    }
    if provenance.get("e10_prompt_hashes_reference") != expected_e10_reference:
        raise ValueError(
            "E14 manifest provenance e10_prompt_hashes_reference mismatch")
    expected_e11_reference = {
        "path": E11_PROMPT_HASHES_REL,
        "sha256": E11_PROMPT_HASHES_SHA,
        "source_manifest": E11_SOURCE_MANIFEST,
        "source_manifest_sha256": E11_SOURCE_MANIFEST_SHA,
        "e11_canonical_sha256": E11_CANONICAL_SHA,
    }
    if provenance.get("e11_prompt_hashes_reference") != expected_e11_reference:
        raise ValueError(
            "E14 manifest provenance e11_prompt_hashes_reference mismatch")
    expected_e12_reference = {
        "path": E12_PROMPT_HASHES_REL,
        "sha256": E12_PROMPT_HASHES_SHA,
        "source_manifest": E12_SOURCE_MANIFEST,
        "source_manifest_sha256": E12_SOURCE_MANIFEST_SHA,
        "e12_canonical_sha256": E12_CANONICAL_SHA,
    }
    if provenance.get("e12_prompt_hashes_reference") != expected_e12_reference:
        raise ValueError(
            "E14 manifest provenance e12_prompt_hashes_reference mismatch")
    expected_e13_reference = {
        "path": E13_PROMPT_HASHES_REL,
        "sha256": E13_PROMPT_HASHES_SHA,
        "source_manifest": E13_SOURCE_MANIFEST,
        "source_manifest_sha256": E13_SOURCE_MANIFEST_SHA,
        "e13_canonical_sha256": E13_CANONICAL_SHA,
    }
    if provenance.get("e13_prompt_hashes_reference") != expected_e13_reference:
        raise ValueError(
            "E14 manifest provenance e13_prompt_hashes_reference mismatch")
    token_audit = _token_audit(examples)
    if manifest.get("token_length_audit") != token_audit:
        raise ValueError("E14 manifest token_length_audit mismatch")

    manifest_sha = (
        expected_manifest_sha if expected_manifest_sha is not None
        else EXPECTED_E14_MANIFEST_SHA)
    return {
        "manifest_file_sha256": manifest_sha,
        "e14_manifest_sha256": manifest_sha,
        "canonical_eval_sha256": canonical_sha,
        "e14_canonical_sha256": canonical_sha,
        "eval_sha256": canonical_sha,
        "source_shas": {
            "arith_train": input_shas["arith_train"],
            "date_train": input_shas["date_train"],
            "skills_manifest": input_shas["skills_manifest"],
            "tokenizer": r1.TOKENIZER_SHA256,
        },
        "round5_aug_manifest_sha256": R5_AUG_MANIFEST_SHA,
        "round5_aug_canonical_sha256": R5_AUG_CANONICAL_SHA,
        "round5_aug_rows_sha256": dict(R5_AUG_ROWS_SHA),
        "legacy_round5_eval_manifest_sha256": LEGACY_ROUND5_EVAL_MANIFEST_SHA,
        "legacy_round5_eval_canonical_sha256": LEGACY_ROUND5_EVAL_CANONICAL_SHA,
        "product_e1_prompt_hashes_sha256": E1_PROMPT_HASHES_SHA,
        "product_e1_manifest_sha256": E1_SOURCE_MANIFEST_SHA,
        "product_e1_canonical_sha256": E1_CANONICAL_SHA,
        "product_e2_prompt_hashes_sha256": E2_PROMPT_HASHES_SHA,
        "product_e2_manifest_sha256": E2_SOURCE_MANIFEST_SHA,
        "product_e2_canonical_sha256": E2_CANONICAL_SHA,
        "product_e3_prompt_hashes_sha256": E3_PROMPT_HASHES_SHA,
        "product_e3_manifest_sha256": E3_SOURCE_MANIFEST_SHA,
        "product_e3_canonical_sha256": E3_CANONICAL_SHA,
        "product_e4_prompt_hashes_sha256": E4_PROMPT_HASHES_SHA,
        "product_e4_manifest_sha256": E4_SOURCE_MANIFEST_SHA,
        "product_e4_canonical_sha256": E4_CANONICAL_SHA,
        "product_e5_prompt_hashes_sha256": E5_PROMPT_HASHES_SHA,
        "product_e5_manifest_sha256": E5_SOURCE_MANIFEST_SHA,
        "product_e5_canonical_sha256": E5_CANONICAL_SHA,
        "product_e6_prompt_hashes_sha256": E6_PROMPT_HASHES_SHA,
        "product_e6_manifest_sha256": E6_SOURCE_MANIFEST_SHA,
        "product_e6_canonical_sha256": E6_CANONICAL_SHA,
        "product_e7_prompt_hashes_sha256": E7_PROMPT_HASHES_SHA,
        "product_e7_manifest_sha256": E7_SOURCE_MANIFEST_SHA,
        "product_e7_canonical_sha256": E7_CANONICAL_SHA,
        "product_e8_prompt_hashes_sha256": E8_PROMPT_HASHES_SHA,
        "product_e8_manifest_sha256": E8_SOURCE_MANIFEST_SHA,
        "product_e8_canonical_sha256": E8_CANONICAL_SHA,
        "product_e9_prompt_hashes_sha256": E9_PROMPT_HASHES_SHA,
        "product_e9_manifest_sha256": E9_SOURCE_MANIFEST_SHA,
        "product_e9_canonical_sha256": E9_CANONICAL_SHA,
        "product_e10_prompt_hashes_sha256": E10_PROMPT_HASHES_SHA,
        "product_e10_manifest_sha256": E10_SOURCE_MANIFEST_SHA,
        "product_e10_canonical_sha256": E10_CANONICAL_SHA,
        "product_e11_prompt_hashes_sha256": E11_PROMPT_HASHES_SHA,
        "product_e11_manifest_sha256": E11_SOURCE_MANIFEST_SHA,
        "product_e11_canonical_sha256": E11_CANONICAL_SHA,
        "product_e12_prompt_hashes_sha256": E12_PROMPT_HASHES_SHA,
        "product_e12_manifest_sha256": E12_SOURCE_MANIFEST_SHA,
        "product_e12_canonical_sha256": E12_CANONICAL_SHA,
        "product_e13_prompt_hashes_sha256": E13_PROMPT_HASHES_SHA,
        "product_e13_manifest_sha256": E13_SOURCE_MANIFEST_SHA,
        "product_e13_canonical_sha256": E13_CANONICAL_SHA,
        "overlap": {
            "source_train_dev_eval": overlap_source,
            "round5_aug": overlap_aug,
            "legacy_round5_eval": overlap_legacy,
            "product_e1": overlap_e1,
            "product_e2": overlap_e2,
            "product_e3": overlap_e3,
            "product_e4": overlap_e4,
            "product_e5": overlap_e5,
            "product_e6": overlap_e6,
            "product_e7": overlap_e7,
            "product_e8": overlap_e8,
            "product_e9": overlap_e9,
            "product_e10": overlap_e10,
            "product_e11": overlap_e11,
            "product_e12": overlap_e12,
            "product_e13": overlap_e13,
            "internal_prompt": E14_TOTAL - len(all_e14_prompts),
            "internal_id": E14_TOTAL - len(all_e14_ids),
        },
        "rows_sha256": rows_sha,
        "deterministic": det,
        "token_length_audit": token_audit,
        "holdout_mix_opened": False,
        "e14_manifest_verified": True,
        "examples": examples,
    }


def build_e14_manifest(data_dir: Path) -> tuple[dict, dict]:
    """Build the E14 manifest in memory; return (manifest, metadata)."""
    data_dir = Path(data_dir)
    verify_helper_shas()
    tokenizer = r1.load_tokenizer(data_dir)
    raw_splits, input_shas = r1.load_split_data(
        data_dir, tokenizer, expected_source_shas=r1.SOURCE_SHAS_EXPECTED)
    raw_aug = build_raw_round5_augmentation(raw_splits)
    legacy_eval = legacy_round5_eval_examples(raw_splits, tokenizer)
    e1_info = load_e1_prompt_hashes()
    e2_info = load_e2_prompt_hashes()
    e3_info = load_e3_prompt_hashes()
    e4_info = load_e4_prompt_hashes()
    e5_info = load_e5_prompt_hashes()
    e6_info = load_e6_prompt_hashes()
    e7_info = load_e7_prompt_hashes()
    e8_info = load_e8_prompt_hashes()
    e9_info = load_e9_prompt_hashes()
    e10_info = load_e10_prompt_hashes()
    e11_info = load_e11_prompt_hashes()
    e12_info = load_e12_prompt_hashes()
    e13_info = load_e13_prompt_hashes()
    rows_by_family = generate_e14_rows(
        raw_splits, raw_aug, legacy_eval, e1_info["all"], e2_info["all"],
        e3_info["all"], e4_info["all"], e5_info["all"],
        e6_info["all"], e7_info["all"], e8_info["all"], e9_info["all"],
        e10_info["all"], e11_info["all"], e12_info["all"],
        e13_info["all"])

    source_all, _ = _source_prompt_index(raw_splits)
    aug_all, _ = _aug_prompt_index(raw_aug)
    legacy_all, _ = _legacy_eval_prompt_index(legacy_eval)
    source_hashes = {_prompt_hash(text) for text in source_all}
    aug_hashes = {_prompt_hash(text) for text in aug_all}
    legacy_hashes = {_prompt_hash(text) for text in legacy_all}
    e1_hashes = e1_info["all"]
    e2_hashes = e2_info["all"]
    e3_hashes = e3_info["all"]
    e4_hashes = e4_info["all"]
    e5_hashes = e5_info["all"]
    e6_hashes = e6_info["all"]
    e7_hashes = e7_info["all"]
    e8_hashes = e8_info["all"]
    e9_hashes = e9_info["all"]
    e10_hashes = e10_info["all"]
    e11_hashes = e11_info["all"]
    e12_hashes = e12_info["all"]
    e13_hashes = e13_info["all"]
    e14_prompts = {
        r1.normalize_prompt(row["prompt"])
        for family in FAMILIES for row in rows_by_family[family]}
    e14_prompt_hashes = _prompt_hash_set([row for family in FAMILIES
                                        for row in rows_by_family[family]])
    e14_ids = {
        str(row["id"]) for family in FAMILIES
        for row in rows_by_family[family]}
    overlap_source = len(e14_prompt_hashes & source_hashes)
    overlap_aug = len(e14_prompt_hashes & aug_hashes)
    overlap_legacy = len(e14_prompt_hashes & legacy_hashes)
    overlap_e1 = len(e14_prompt_hashes & e1_hashes)
    overlap_e2 = len(e14_prompt_hashes & e2_hashes)
    overlap_e3 = len(e14_prompt_hashes & e3_hashes)
    overlap_e4 = len(e14_prompt_hashes & e4_hashes)
    overlap_e5 = len(e14_prompt_hashes & e5_hashes)
    overlap_e6 = len(e14_prompt_hashes & e6_hashes)
    overlap_e7 = len(e14_prompt_hashes & e7_hashes)
    overlap_e8 = len(e14_prompt_hashes & e8_hashes)
    overlap_e9 = len(e14_prompt_hashes & e9_hashes)
    overlap_e10 = len(e14_prompt_hashes & e10_hashes)
    overlap_e11 = len(e14_prompt_hashes & e11_hashes)
    overlap_e12 = len(e14_prompt_hashes & e12_hashes)
    overlap_e13 = len(e14_prompt_hashes & e13_hashes)
    if overlap_source or overlap_aug or overlap_legacy or overlap_e1 or \
            overlap_e2 or overlap_e3 or overlap_e4 or overlap_e5 or \
            overlap_e6 or overlap_e7 or overlap_e8 or overlap_e9 or \
            overlap_e10 or overlap_e11 or overlap_e12 or overlap_e13:
        raise RuntimeError(
            f"E14 generation leakage: source={overlap_source} "
            f"aug={overlap_aug} legacy={overlap_legacy} e1={overlap_e1} "
            f"e2={overlap_e2} e3={overlap_e3} e4={overlap_e4} "
            f"e5={overlap_e5} e6={overlap_e6} e7={overlap_e7} "
            f"e8={overlap_e8} "
            f"e9={overlap_e9} e10={overlap_e10} e11={overlap_e11} "
            f"e12={overlap_e12}")
    legacy_ids = {str(row["id"]) for family in FAMILIES
                  for row in legacy_eval[family]}
    source_ids = {
        str(r["id"]) for split in SPLITS for family in FAMILIES
        for r in raw_splits[split][family]}
    if e14_ids & legacy_ids or e14_ids & source_ids:
        raise RuntimeError("E14 ids overlap source/legacy ids")

    examples = prepare_e14_examples(rows_by_family, tokenizer)
    eval_sha = canonical_eval_sha(examples)
    rows_sha = {family: _jsonl_rows_sha(rows_by_family[family])
                for family in FAMILIES}
    templates = {
        "arith_eval": template_counts(rows_by_family["arith"]),
        "date_eval": template_counts(rows_by_family["date"]),
    }
    det = _deterministic_checks(rows_by_family)
    if not det["ok"]:
        raise RuntimeError(f"E14 deterministic checks failed: {det}")
    counts = {
        "arith_source": len(raw_splits["train"]["arith"])
        + len(raw_splits["dev"]["arith"]) + len(raw_splits["eval"]["arith"]),
        "date_source": len(raw_splits["train"]["date"])
        + len(raw_splits["dev"]["date"]) + len(raw_splits["eval"]["date"]),
        "arith_eval": E14_PER_FAMILY,
        "date_eval": E14_PER_FAMILY,
        "total": E14_TOTAL,
    }
    for family in FAMILIES:
        for split in SPLITS:
            counts[f"{family}_{split}"] = len(raw_splits[split][family])
    manifest = {
        "round": 18,
        "name": "jepa_applied_round18_eval",
        "prereg": "docs/JEPA_APPLIED_ROUND18_PREREG.md",
        "data_dir": "data",
        "split_version": E14_SPLIT_VERSION,
        "split_seed": E14_SEED,
        "seed": E14_SEED,
        "split_fractions": {"eval": 1.0},
        "holdout_usage": (
            "no holdout/mix opened: generator opens only data/skills_v24/"
            "arith_train.jsonl, data/skills_v24/date_train.jsonl, "
            "data/skills_v24/manifest.json and data/chat_en_bpe8k.json; E14 "
            "prompts exclude normalized source train/dev/eval, regenerated "
            "Round5 augmentation (verified against frozen canonical/rows "
            "SHAs), legacy Round5 frozen eval prompts, product E1 prompts, "
            "Round6 E2 prompts, Round7 E3 prompts, Round8 E4 prompts, "
            "Round9 E5 prompts, Round10 E6 prompts, Round11 E7 prompts, "
            "Round12 E8 prompts, Round13 E9 prompts, Round14 E10 "
            "prompts (E10 consumed), Round15 E11 prompts (E11 consumed), "
            "Round16 E12 prompts (E12 consumed), and Round17 E13 prompts "
            "(E13 consumed) via the pinned normalized-prompt-hash "
            "reference files."),
        "sources": {
            "arith_train": {
                "path": SOURCE_FILES["arith_train"],
                "rows": 2400,
                "sha256": SOURCE_SHAS_REQUIRED["arith_train"],
            },
            "date_train": {
                "path": SOURCE_FILES["date_train"],
                "rows": 2400,
                "sha256": SOURCE_SHAS_REQUIRED["date_train"],
            },
            "skills_manifest": {
                "path": SOURCE_FILES["skills_manifest"],
                "sha256": SOURCE_SHAS_REQUIRED["skills_manifest"],
            },
            "tokenizer": {
                "path": SOURCE_FILES["tokenizer"],
                "sha256": SOURCE_SHAS_REQUIRED["tokenizer"],
            },
        },
        "input_shas": {
            "arith_train": input_shas["arith_train"],
            "date_train": input_shas["date_train"],
            "skills_manifest": input_shas["skills_manifest"],
            "tokenizer": r1.TOKENIZER_SHA256,
        },
        "tokenizer": r1.tokenizer_meta(),
        "counts": counts,
        "templates": templates,
        "template_quotas": {
            "arith": dict(E14_FAMILY_TEMPLATE_QUOTAS["arith"]),
            "date": dict(E14_FAMILY_TEMPLATE_QUOTAS["date"]),
        },
        "rows": rows_by_family,
        "rows_sha256": rows_sha,
        "split_audit": {
            "split_version": E14_SPLIT_VERSION,
            "seed": E14_SEED,
            "source_rows": {
                "arith": 2400, "date": 2400,
                "total": 4800,
            },
            "round5_aug_rows": 20000,
            "legacy_round5_eval_rows": 720,
            "product_e1_eval_rows": 720,
            "product_e2_eval_rows": 720,
            "product_e3_eval_rows": 720,
            "product_e4_eval_rows": 720,
            "product_e5_eval_rows": 720,
            "product_e6_eval_rows": 720,
            "product_e7_eval_rows": 720,
            "product_e8_eval_rows": 720,
            "product_e9_eval_rows": 720,
            "product_e10_eval_rows": 720,
            "product_e11_eval_rows": 720,
            "product_e12_eval_rows": 720,
        "product_e13_eval_rows": 720,
            "product_e13_eval_rows": 720,
            "overlap_with_source_train_dev_eval": overlap_source,
            "overlap_with_round5_aug": overlap_aug,
            "overlap_with_legacy_round5_eval": overlap_legacy,
            "overlap_with_product_e1_eval": overlap_e1,
            "overlap_with_product_e2_eval": overlap_e2,
            "overlap_with_product_e3_eval": overlap_e3,
            "overlap_with_product_e4_eval": overlap_e4,
            "overlap_with_product_e5_eval": overlap_e5,
            "overlap_with_product_e6_eval": overlap_e6,
            "overlap_with_product_e7_eval": overlap_e7,
            "overlap_with_product_e8_eval": overlap_e8,
            "overlap_with_product_e9_eval": overlap_e9,
            "overlap_with_product_e10_eval": overlap_e10,
            "overlap_with_product_e11_eval": overlap_e11,
            "overlap_with_product_e12_eval": overlap_e12,
            "overlap_with_product_e13_eval": overlap_e13,
            "internal_prompt_overlap": E14_TOTAL - len(e14_prompts),
            "internal_id_overlap": E14_TOTAL - len(e14_ids),
            "unique_prompt_total": len(e14_prompts),
            "legacy_round5_eval_manifest_sha256": (
                LEGACY_ROUND5_EVAL_MANIFEST_SHA),
            "legacy_round5_eval_canonical_sha256": (
                LEGACY_ROUND5_EVAL_CANONICAL_SHA),
            "round5_aug_manifest_sha256": R5_AUG_MANIFEST_SHA,
            "round5_aug_canonical_sha256": R5_AUG_CANONICAL_SHA,
            "round5_aug_rows_sha256": dict(R5_AUG_ROWS_SHA),
            "product_e1_prompt_hashes_sha256": E1_PROMPT_HASHES_SHA,
            "product_e1_manifest_sha256": E1_SOURCE_MANIFEST_SHA,
            "product_e1_canonical_sha256": E1_CANONICAL_SHA,
            "product_e2_prompt_hashes_sha256": E2_PROMPT_HASHES_SHA,
            "product_e2_manifest_sha256": E2_SOURCE_MANIFEST_SHA,
            "product_e2_canonical_sha256": E2_CANONICAL_SHA,
            "product_e3_prompt_hashes_sha256": E3_PROMPT_HASHES_SHA,
            "product_e3_manifest_sha256": E3_SOURCE_MANIFEST_SHA,
            "product_e3_canonical_sha256": E3_CANONICAL_SHA,
            "product_e4_prompt_hashes_sha256": E4_PROMPT_HASHES_SHA,
            "product_e4_manifest_sha256": E4_SOURCE_MANIFEST_SHA,
            "product_e4_canonical_sha256": E4_CANONICAL_SHA,
            "product_e5_prompt_hashes_sha256": E5_PROMPT_HASHES_SHA,
            "product_e5_manifest_sha256": E5_SOURCE_MANIFEST_SHA,
            "product_e5_canonical_sha256": E5_CANONICAL_SHA,
            "product_e6_prompt_hashes_sha256": E6_PROMPT_HASHES_SHA,
            "product_e6_manifest_sha256": E6_SOURCE_MANIFEST_SHA,
            "product_e6_canonical_sha256": E6_CANONICAL_SHA,
            "product_e7_prompt_hashes_sha256": E7_PROMPT_HASHES_SHA,
            "product_e7_manifest_sha256": E7_SOURCE_MANIFEST_SHA,
            "product_e7_canonical_sha256": E7_CANONICAL_SHA,
            "product_e8_prompt_hashes_sha256": E8_PROMPT_HASHES_SHA,
            "product_e8_manifest_sha256": E8_SOURCE_MANIFEST_SHA,
            "product_e8_canonical_sha256": E8_CANONICAL_SHA,
            "product_e9_prompt_hashes_sha256": E9_PROMPT_HASHES_SHA,
            "product_e9_manifest_sha256": E9_SOURCE_MANIFEST_SHA,
            "product_e9_canonical_sha256": E9_CANONICAL_SHA,
            "product_e10_prompt_hashes_sha256": E10_PROMPT_HASHES_SHA,
            "product_e10_manifest_sha256": E10_SOURCE_MANIFEST_SHA,
            "product_e10_canonical_sha256": E10_CANONICAL_SHA,
            "product_e11_prompt_hashes_sha256": E11_PROMPT_HASHES_SHA,
            "product_e11_manifest_sha256": E11_SOURCE_MANIFEST_SHA,
            "product_e11_canonical_sha256": E11_CANONICAL_SHA,
            "product_e12_prompt_hashes_sha256": E12_PROMPT_HASHES_SHA,
            "product_e12_manifest_sha256": E12_SOURCE_MANIFEST_SHA,
            "product_e12_canonical_sha256": E12_CANONICAL_SHA,
            "product_e13_prompt_hashes_sha256": E13_PROMPT_HASHES_SHA,
            "product_e13_manifest_sha256": E13_SOURCE_MANIFEST_SHA,
            "product_e13_canonical_sha256": E13_CANONICAL_SHA,
            "deterministic": det,
        },
        "token_length_audit": _token_audit(examples),
        "masking_spec": r1.MASKING_SPEC,
        "step_schema": r1.STEP_SCHEMA,
        "eval_sha256": eval_sha,
        "canonical_eval_sha256": eval_sha,
        "provenance": {
            "generator_script": "research/jepa_applied_round18_eval.py",
            "generator_version": "jepa_applied_round18_eval_v1",
            "rng_scheme": (
                "random.Random(int.from_bytes(sha256("
                "'<split_version>|<seed>|<family>|<template>')[:8], 'big'))"),
            "date_pool_size": R5_DATE_POOL_SIZE,
            "date_pool_source": "Round5 ROUND3_DATE_POOL (train-only)",
            "helper_file_shas": dict(HELPER_FILE_SHAS),
            "helper_sha_normalization": "lf (CRLF -> LF)",
            "source_file_shas": dict(SOURCE_SHAS_REQUIRED),
            "e1_prompt_hashes_reference": {
                "path": E1_PROMPT_HASHES_REL,
                "sha256": E1_PROMPT_HASHES_SHA,
                "source_manifest": E1_SOURCE_MANIFEST,
                "source_manifest_sha256": E1_SOURCE_MANIFEST_SHA,
                "e1_canonical_sha256": E1_CANONICAL_SHA,
            },
            "e2_prompt_hashes_reference": {
                "path": E2_PROMPT_HASHES_REL,
                "sha256": E2_PROMPT_HASHES_SHA,
                "source_manifest": E2_SOURCE_MANIFEST,
                "source_manifest_sha256": E2_SOURCE_MANIFEST_SHA,
                "e2_canonical_sha256": E2_CANONICAL_SHA,
            },
            "e3_prompt_hashes_reference": {
                "path": E3_PROMPT_HASHES_REL,
                "sha256": E3_PROMPT_HASHES_SHA,
                "source_manifest": E3_SOURCE_MANIFEST,
                "source_manifest_sha256": E3_SOURCE_MANIFEST_SHA,
                "e3_canonical_sha256": E3_CANONICAL_SHA,
            },
            "e4_prompt_hashes_reference": {
                "path": E4_PROMPT_HASHES_REL,
                "sha256": E4_PROMPT_HASHES_SHA,
                "source_manifest": E4_SOURCE_MANIFEST,
                "source_manifest_sha256": E4_SOURCE_MANIFEST_SHA,
                "e4_canonical_sha256": E4_CANONICAL_SHA,
            },
            "e5_prompt_hashes_reference": {
                "path": E5_PROMPT_HASHES_REL,
                "sha256": E5_PROMPT_HASHES_SHA,
                "source_manifest": E5_SOURCE_MANIFEST,
                "source_manifest_sha256": E5_SOURCE_MANIFEST_SHA,
                "e5_canonical_sha256": E5_CANONICAL_SHA,
            },
            "e6_prompt_hashes_reference": {
                "path": E6_PROMPT_HASHES_REL,
                "sha256": E6_PROMPT_HASHES_SHA,
                "source_manifest": E6_SOURCE_MANIFEST,
                "source_manifest_sha256": E6_SOURCE_MANIFEST_SHA,
                "e6_canonical_sha256": E6_CANONICAL_SHA,
            },
            "e7_prompt_hashes_reference": {
                "path": E7_PROMPT_HASHES_REL,
                "sha256": E7_PROMPT_HASHES_SHA,
                "source_manifest": E7_SOURCE_MANIFEST,
                "source_manifest_sha256": E7_SOURCE_MANIFEST_SHA,
                "e7_canonical_sha256": E7_CANONICAL_SHA,
            },
            "e8_prompt_hashes_reference": {
                "path": E8_PROMPT_HASHES_REL,
                "sha256": E8_PROMPT_HASHES_SHA,
                "source_manifest": E8_SOURCE_MANIFEST,
                "source_manifest_sha256": E8_SOURCE_MANIFEST_SHA,
                "e8_canonical_sha256": E8_CANONICAL_SHA,
            },
            "e9_prompt_hashes_reference": {
                "path": E9_PROMPT_HASHES_REL,
                "sha256": E9_PROMPT_HASHES_SHA,
                "source_manifest": E9_SOURCE_MANIFEST,
                "source_manifest_sha256": E9_SOURCE_MANIFEST_SHA,
                "e9_canonical_sha256": E9_CANONICAL_SHA,
            },
            "e10_prompt_hashes_reference": {
                "path": E10_PROMPT_HASHES_REL,
                "sha256": E10_PROMPT_HASHES_SHA,
                "source_manifest": E10_SOURCE_MANIFEST,
                "source_manifest_sha256": E10_SOURCE_MANIFEST_SHA,
                "e10_canonical_sha256": E10_CANONICAL_SHA,
            },
            "e11_prompt_hashes_reference": {
                "path": E11_PROMPT_HASHES_REL,
                "sha256": E11_PROMPT_HASHES_SHA,
                "source_manifest": E11_SOURCE_MANIFEST,
                "source_manifest_sha256": E11_SOURCE_MANIFEST_SHA,
                "e11_canonical_sha256": E11_CANONICAL_SHA,
            },
            "e12_prompt_hashes_reference": {
                "path": E12_PROMPT_HASHES_REL,
                "sha256": E12_PROMPT_HASHES_SHA,
                "source_manifest": E12_SOURCE_MANIFEST,
                "source_manifest_sha256": E12_SOURCE_MANIFEST_SHA,
                "e12_canonical_sha256": E12_CANONICAL_SHA,
            },
            "e13_prompt_hashes_reference": {
                "path": E13_PROMPT_HASHES_REL,
                "sha256": E13_PROMPT_HASHES_SHA,
                "source_manifest": E13_SOURCE_MANIFEST,
                "source_manifest_sha256": E13_SOURCE_MANIFEST_SHA,
                "e13_canonical_sha256": E13_CANONICAL_SHA,
            },
        },
    }
    return manifest, {
        "canonical_eval_sha256": eval_sha,
        "rows_sha256": rows_sha,
        "counts": counts,
        "templates": templates,
        "overlap": {
            "source_train_dev_eval": overlap_source,
            "round5_aug": overlap_aug,
            "legacy_round5_eval": overlap_legacy,
            "product_e1": overlap_e1,
            "product_e2": overlap_e2,
            "product_e3": overlap_e3,
            "product_e4": overlap_e4,
            "product_e5": overlap_e5,
            "product_e6": overlap_e6,
            "product_e7": overlap_e7,
            "product_e8": overlap_e8,
            "product_e9": overlap_e9,
            "product_e10": overlap_e10,
            "product_e11": overlap_e11,
            "product_e12": overlap_e12,
            "product_e13": overlap_e13,
        },
        "deterministic": det,
    }


def serialize_manifest(manifest: dict) -> bytes:
    return (json.dumps(
        manifest, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    ).encode("utf-8")


def serialize_prompt_hashes(payload: dict) -> bytes:
    return (json.dumps(
        payload, indent=1, ensure_ascii=False, sort_keys=True) + "\n"
    ).encode("utf-8")


def build_e14_prompt_hashes(manifest: dict, manifest_sha: str) -> dict:
    rows = manifest["rows"]
    return {
        "e14_canonical_sha256": manifest["canonical_eval_sha256"],
        "families": {
            family: sorted(
                _prompt_hash(row["prompt"]) for row in rows[family])
            for family in FAMILIES},
        "source_manifest": E14_MANIFEST_REL,
        "source_manifest_sha256": manifest_sha,
    }


def write_e14_manifest(data_dir: Path, out_path: Path) -> dict:
    manifest, meta = build_e14_manifest(data_dir)
    raw = serialize_manifest(manifest)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(raw)
    file_sha = sha256_bytes(raw)
    return {
        "out_path": str(out_path),
        "file_sha256": file_sha,
        "canonical_eval_sha256": meta["canonical_eval_sha256"],
        "rows_total": E14_TOTAL,
        "counts": meta["counts"],
        "templates": meta["templates"],
        "overlap": meta["overlap"],
        "deterministic": meta["deterministic"],
        "source_shas": dict(SOURCE_SHAS_REQUIRED),
        "round5_aug_manifest_sha256": R5_AUG_MANIFEST_SHA,
        "round5_aug_canonical_sha256": R5_AUG_CANONICAL_SHA,
        "legacy_round5_eval_manifest_sha256": LEGACY_ROUND5_EVAL_MANIFEST_SHA,
        "legacy_round5_eval_canonical_sha256": (
            LEGACY_ROUND5_EVAL_CANONICAL_SHA),
        "product_e1_prompt_hashes_sha256": E1_PROMPT_HASHES_SHA,
        "product_e1_manifest_sha256": E1_SOURCE_MANIFEST_SHA,
        "product_e1_canonical_sha256": E1_CANONICAL_SHA,
        "product_e2_prompt_hashes_sha256": E2_PROMPT_HASHES_SHA,
        "product_e2_manifest_sha256": E2_SOURCE_MANIFEST_SHA,
        "product_e2_canonical_sha256": E2_CANONICAL_SHA,
        "product_e3_prompt_hashes_sha256": E3_PROMPT_HASHES_SHA,
        "product_e3_manifest_sha256": E3_SOURCE_MANIFEST_SHA,
        "product_e3_canonical_sha256": E3_CANONICAL_SHA,
        "product_e4_prompt_hashes_sha256": E4_PROMPT_HASHES_SHA,
        "product_e4_manifest_sha256": E4_SOURCE_MANIFEST_SHA,
        "product_e4_canonical_sha256": E4_CANONICAL_SHA,
        "product_e5_prompt_hashes_sha256": E5_PROMPT_HASHES_SHA,
        "product_e5_manifest_sha256": E5_SOURCE_MANIFEST_SHA,
        "product_e5_canonical_sha256": E5_CANONICAL_SHA,
        "product_e6_prompt_hashes_sha256": E6_PROMPT_HASHES_SHA,
        "product_e6_manifest_sha256": E6_SOURCE_MANIFEST_SHA,
        "product_e6_canonical_sha256": E6_CANONICAL_SHA,
        "product_e7_prompt_hashes_sha256": E7_PROMPT_HASHES_SHA,
        "product_e7_manifest_sha256": E7_SOURCE_MANIFEST_SHA,
        "product_e7_canonical_sha256": E7_CANONICAL_SHA,
        "product_e8_prompt_hashes_sha256": E8_PROMPT_HASHES_SHA,
        "product_e8_manifest_sha256": E8_SOURCE_MANIFEST_SHA,
        "product_e8_canonical_sha256": E8_CANONICAL_SHA,
        "product_e9_prompt_hashes_sha256": E9_PROMPT_HASHES_SHA,
        "product_e9_manifest_sha256": E9_SOURCE_MANIFEST_SHA,
        "product_e9_canonical_sha256": E9_CANONICAL_SHA,
        "product_e10_prompt_hashes_sha256": E10_PROMPT_HASHES_SHA,
        "product_e10_manifest_sha256": E10_SOURCE_MANIFEST_SHA,
        "product_e10_canonical_sha256": E10_CANONICAL_SHA,
        "product_e11_prompt_hashes_sha256": E11_PROMPT_HASHES_SHA,
        "product_e11_manifest_sha256": E11_SOURCE_MANIFEST_SHA,
        "product_e11_canonical_sha256": E11_CANONICAL_SHA,
        "product_e12_prompt_hashes_sha256": E12_PROMPT_HASHES_SHA,
        "product_e12_manifest_sha256": E12_SOURCE_MANIFEST_SHA,
        "product_e12_canonical_sha256": E12_CANONICAL_SHA,
        "product_e13_prompt_hashes_sha256": E13_PROMPT_HASHES_SHA,
        "product_e13_manifest_sha256": E13_SOURCE_MANIFEST_SHA,
        "product_e13_canonical_sha256": E13_CANONICAL_SHA,
    }


def load_manifest_file(path: Path = E14_MANIFEST_PATH) -> tuple[dict, str]:
    path = Path(path)
    raw = path.read_bytes()
    return json.loads(raw.decode("utf-8")), lf_sha256_bytes(raw)


def write_e14_prompt_hashes(
    manifest_path: Path = E14_MANIFEST_PATH,
    out_path: Path = E14_PROMPT_HASHES_PATH,
) -> dict:
    manifest, manifest_sha = load_manifest_file(manifest_path)
    payload = build_e14_prompt_hashes(manifest, manifest_sha)
    raw = serialize_prompt_hashes(payload)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(raw)
    return {
        "out_path": str(out_path),
        "file_sha256": sha256_bytes(raw),
        "canonical_eval_sha256": manifest["canonical_eval_sha256"],
        "source_manifest": E14_MANIFEST_REL,
        "source_manifest_sha256": manifest_sha,
        "prompt_hashes": {
            family: len(values)
            for family, values in payload["families"].items()},
        "total_prompt_hashes": sum(
            len(values) for values in payload["families"].values()),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-dir",
        default=str(Path(__file__).resolve().parents[1] / "data"))
    parser.add_argument("--out", default=str(E14_MANIFEST_PATH))
    parser.add_argument(
        "--prompt-hashes-out", default=str(E14_PROMPT_HASHES_PATH))
    args = parser.parse_args(argv)
    manifest_path = Path(args.out)
    info = write_e14_manifest(Path(args.data_dir), manifest_path)
    prompt_info = write_e14_prompt_hashes(
        manifest_path, Path(args.prompt_hashes_out))
    print(json.dumps(
        {"manifest": info, "prompt_hashes": prompt_info},
        indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
