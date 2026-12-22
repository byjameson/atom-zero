"""Round12: real-token skill-trace JEPA latent executor (Candidate A).

Implements the recommended applied-branch experiment from the JEPA design
proposal on real Atom Zero v24 skill data and the repo BPE tokenizer:

  * prompt + gold trace steps (``row["answer"]``) with the numeric result
    spans (and the carried operand in later arithmetic steps) replaced by a
    single added ``<mask>`` token;
  * a small token encoder (embedding + positional embedding + 2 causal
    ``Block``s + ``StepEncoder`` attention pooling) produces the prompt state
    ``h_0`` and masked step-instruction vectors ``u_t``;
  * a shared Round10-style recurrent cell updates
    ``h_t = LN(h_{t-1} + cell([h_{t-1}, u_t]))``;
  * an autoregressive token decoder conditioned on ``h_t`` predicts result
    tokens (result string tokens + EOS).

Models (matched steps / seeds / comparable params):
  * rolejepa_final: final-answer token CE only + JEPA latent MSE of every
    valid ``h_t`` to an EMA target encoder of the gold step text + 0.1 SIGReg.
  * rolece_final: identical architecture, final-answer token CE only; no
    JEPA target encoder, EMA or SIGReg.
  * rolece_dense: dense token CE on every valid step result (learnability
    anchor); no JEPA/SIGReg.
  * tokenlm: matched causal token transformer over the same prompt + masked
    step token stream; final-answer token CE only.

Training uses only ``arith_train.jsonl`` + ``date_train.jsonl``. Frozen
holdouts are read only for ``--freeze-eval`` (to build the canonical eval
manifest) and after training in final non-diagnostic runs. Training never
reads holdout files. ``--diagnostic`` evaluates on a deterministic train/dev
subsample only and never touches the frozen holdouts.

Data/schema adaptations (verified against data/skills_v24/*.jsonl and
manifest.json):
  * arith answers are ``lhs1 = r1; lhs2 = r2. Answer: final`` (1 or 2 steps
    in holdout; train templates a1-a8 are all 2 steps). Every standalone
    occurrence of ``r1`` in the later ``lhs`` is replaced by ``<mask>``. In
    most templates the carried operand is the first operand (e.g.
    ``69 - 9``); in a3-style add templates it is the second operand (e.g.
    ``10 + 56``); 2/2400 train rows have both operands equal to ``r1``
    (``30 + 30``) and both are masked to avoid exposing the intermediate
    result.
  * date answers are one step: ``Start <date>; <op> <n> <days|weeks> = result``
    (kept as a single step block with the result masked).
  * result spans are everything after the last ``=`` of a step; gold step
    target strings keep the real result and carried operand (target/dense
    labels only; never the online input).
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import random
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "research"))

import torch  # noqa: E402
import torch.nn as nn  # noqa: E402
import torch.nn.functional as F  # noqa: E402
from tokenizers import Tokenizer  # noqa: E402

from atomzero.jepa import (  # noqa: E402
    StepEncoder, collapse_metrics, ema_update, sigreg)
from atomzero.transformer import Block  # noqa: E402
from eval_skill_trace import extract_final, extract_ok, score  # noqa: E402

DATA_DIR = ROOT / "data"
SKILLS_REL = Path("skills_v24")
TOKENIZER_REL = Path("chat_en_bpe8k.json")
EVAL_MANIFEST_REL = "research/jepa_round12_eval_manifest.json"
EVAL_MANIFEST_PATH = ROOT / "research" / "jepa_round12_eval_manifest.json"

FAMILIES = ("arith", "date")
MODELS = ("rolejepa_final", "rolece_final", "rolece_dense", "tokenlm")
SEEDS = (0, 1, 2)

TOKENIZER_SHA256 = (
    "158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339")
BASE_VOCAB = 8192
VOCAB_SIZE = 8193
MASK_TOKEN = "<mask>"
MASK_ID = 8192
PAD_ID = 0
BOS_ID = 1
EOS_ID = 2

DEFAULT_STEPS = 800
DEFAULT_BATCH = 64
DEFAULT_DIM = 64
DEFAULT_HEADS = 4
DEFAULT_LAYERS = 2
DEFAULT_FF = 192
DEFAULT_HIDDEN = 192
DEFAULT_DEC_HIDDEN = 128
DEFAULT_MAX_SEQ = 128
DEFAULT_MAX_ANSWER_TOKENS = 12
DEFAULT_LR = 1e-3
DEFAULT_EMA_DECAY = 0.99
DEFAULT_SIGREG_WEIGHT = 0.1
EVAL_BATCH = 64
TRAIN_SAMPLING = "stratified_half_per_family"
DIAGNOSTIC_SEED = 777
DIAGNOSTIC_SPLIT_SEED = 11
DIAGNOSTIC_PER_FAMILY = 16

MASKING_SPEC = (
    "prompt unchanged; parses row['answer'] before '. Answer:'; arith splits "
    "on ';' into per-operation steps, date is one step block; result span "
    "after last '=' replaced by <mask>; in arith steps after the first every "
    "standalone occurrence of the previous result in lhs replaced by <mask>; "
    "gold step strings (real results/operands) used only as dense/target "
    "labels; final target tokens = tokenize(final) + [EOS].")
STEP_SCHEMA = (
    "arith answers = 'lhs; lhs. Answer: final' (2 train steps, 1-2 holdout "
    "steps); date answers = 'Start <date>; <op> <n> <unit> = result. Answer: "
    "result' (1 step).")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify_file_sha(path: Path, expected_sha256: str) -> bytes:
    """Read ``path`` once and fail unless its SHA-256 matches."""
    raw = Path(path).read_bytes()
    actual = sha256_bytes(raw)
    if actual != expected_sha256:
        raise ValueError(
            f"SHA-256 mismatch for {path}: {actual} != {expected_sha256}")
    return raw


def read_skills_manifest(data_dir: Path) -> tuple[dict, str]:
    path = Path(data_dir) / SKILLS_REL / "manifest.json"
    raw = path.read_bytes()
    manifest = json.loads(raw.decode("utf-8"))
    if not isinstance(manifest, dict):
        raise ValueError(f"invalid skills manifest: {path}")
    return manifest, sha256_bytes(raw)


def load_verified_rows(data_dir: Path, manifest: dict,
                       key: str) -> tuple[list[dict], str]:
    if key not in manifest:
        raise ValueError(f"manifest missing key {key}")
    entry = manifest[key]
    expected = entry.get("sha256")
    if not expected:
        raise ValueError(f"manifest entry {key} has no sha256")
    path = Path(data_dir) / SKILLS_REL / f"{key}.jsonl"
    raw = verify_file_sha(path, expected)
    rows = [json.loads(line) for line in raw.decode("utf-8").splitlines()
            if line.strip()]
    if "rows" in entry and len(rows) != int(entry["rows"]):
        raise ValueError(
            f"{key}: {len(rows)} rows != manifest {entry['rows']}")
    return rows, expected


def load_tokenizer(data_dir: Path,
                   expected_sha256: str = TOKENIZER_SHA256) -> Tokenizer:
    path = Path(data_dir) / TOKENIZER_REL
    raw = verify_file_sha(path, expected_sha256)
    tokenizer = Tokenizer.from_str(raw.decode("utf-8"))
    if tokenizer.token_to_id(MASK_TOKEN) is None:
        tokenizer.add_special_tokens([MASK_TOKEN])
    if tokenizer.get_vocab_size() != VOCAB_SIZE:
        raise ValueError(
            f"unexpected vocab size {tokenizer.get_vocab_size()} != {VOCAB_SIZE}")
    checks = {
        MASK_TOKEN: MASK_ID,
        "<|user|>": PAD_ID,
        "<|assistant|>": BOS_ID,
        "<|end|>": EOS_ID,
    }
    for token, want in checks.items():
        got = tokenizer.token_to_id(token)
        if got != want:
            raise ValueError(f"token {token!r} id {got} != {want}")
    return tokenizer


def tokenizer_meta() -> dict:
    return {
        "path": "data/chat_en_bpe8k.json",
        "sha256": TOKENIZER_SHA256,
        "base_vocab": BASE_VOCAB,
        "vocab": VOCAB_SIZE,
        "mask_token": MASK_TOKEN,
        "mask_token_id": MASK_ID,
        "pad_token_id": PAD_ID,
        "bos_token_id": BOS_ID,
        "eos_token_id": EOS_ID,
        "separator": "newline token ids from tokenizer.encode('\\n').ids",
    }


def stream_sep_ids(tokenizer: Tokenizer) -> list[int]:
    return list(tokenizer.encode("\n").ids)


def normalize_prompt(text: str) -> str:
    return " ".join((text or "").lower().split())


def parse_trace(row: dict, tokenizer: Tokenizer) -> dict:
    """Parse one skills_v24 row into masked input tokens and gold targets."""
    skill = row.get("skill")
    if skill not in FAMILIES:
        raise ValueError(f"unknown skill {skill!r} in row {row.get('id')}")
    answer = (row.get("answer") or "").strip()
    suffix = list(re.finditer(r"\.\s*Answer:\s*(.*)$", answer,
                              flags=re.IGNORECASE))
    if suffix:
        last = suffix[-1]
        body = answer[:last.start()].strip()
        answer_final = last.group(1).strip()
    else:
        marker = re.search(r"(?:^|\s)Answer:\s*(.*)$", answer,
                           flags=re.IGNORECASE)
        if marker:
            body = answer[:marker.start()].strip()
            answer_final = marker.group(1).strip()
        else:
            body = answer
            answer_final = str(row.get("final", "")).strip()

    if skill == "arith":
        raw_steps = [part.strip() for part in body.split(";") if part.strip()]
    else:  # date: one step block (Start <date>; op = result)
        raw_steps = [body.strip()] if body.strip() else []
    if not raw_steps:
        raise ValueError(f"no steps in row {row.get('id')}")

    lhs_list, result_list = [], []
    masked_steps, gold_steps, result_ids = [], [], []
    for index, raw_step in enumerate(raw_steps):
        if raw_step.count("=") != 1:
            raise ValueError(
                f"step {index} in row {row.get('id')} has unexpected '=': "
                f"{raw_step!r}")
        lhs, result = raw_step.split("=", 1)
        lhs, result = lhs.strip(), result.strip()
        if not lhs or not result:
            raise ValueError(
                f"empty lhs/result in row {row.get('id')}: {raw_step!r}")
        masked_lhs = lhs
        if index > 0:
            prev_result = result_list[index - 1]
            pattern = re.compile(
                r"(?<!\d)" + re.escape(prev_result) + r"(?!\d)")
            masked_lhs, count = pattern.subn(MASK_TOKEN, lhs)
            if skill == "arith" and count < 1:
                raise ValueError(
                    f"carried result {prev_result!r} not found in row "
                    f"{row.get('id')} lhs {lhs!r}")
            masked_lhs = masked_lhs.strip()
        masked_step = f"{masked_lhs} = {MASK_TOKEN}"
        gold_step = f"{lhs} = {result}"
        masked_ids = tokenizer.encode(masked_step).ids
        if MASK_ID not in masked_ids:
            raise ValueError(
                f"mask token missing from encoded step {masked_step!r}")
        gold_ids = tokenizer.encode(gold_step).ids
        if MASK_ID in gold_ids:
            raise ValueError(f"unexpected mask in gold step {gold_step!r}")
        step_result_ids = tokenizer.encode(result).ids + [EOS_ID]
        lhs_list.append(lhs)
        result_list.append(result)
        masked_steps.append(masked_step)
        gold_steps.append(gold_step)
        result_ids.append(step_result_ids)

    final = str(row.get("final", result_list[-1])).strip()
    if answer_final and answer_final != result_list[-1]:
        raise ValueError(
            f"row {row.get('id')}: answer suffix {answer_final!r} != "
            f"last result {result_list[-1]!r}")
    if final != result_list[-1]:
        raise ValueError(
            f"row {row.get('id')}: final {final!r} != last result "
            f"{result_list[-1]!r}")

    final_ids = tokenizer.encode(final).ids + [EOS_ID]
    if final_ids != result_ids[-1]:
        raise ValueError(f"row {row.get('id')}: final token mismatch")

    check = row.get("check")
    if check is None:
        check = {
            "kind": "integer" if skill == "arith" else "iso_date",
            "value": int(final) if skill == "arith" else final,
        }
    return {
        "id": row.get("id", ""),
        "skill": skill,
        "template": row.get("template", ""),
        "prompt": row["prompt"],
        "answer": row["answer"],
        "final": final,
        "check": {"kind": check["kind"], "value": check["value"]},
        "steps_lhs": lhs_list,
        "step_results": result_list,
        "masked_steps": masked_steps,
        "gold_steps": gold_steps,
        "prompt_ids": list(tokenizer.encode(row["prompt"]).ids),
        "step_masked_ids": [list(tokenizer.encode(s).ids)
                            for s in masked_steps],
        "step_gold_ids": [list(tokenizer.encode(s).ids) for s in gold_steps],
        "step_result_ids": result_ids,
        "final_ids": final_ids,
    }


def prepare_rows(rows: list[dict], tokenizer: Tokenizer) -> list[dict]:
    return [parse_trace(row, tokenizer) for row in rows]


def load_train_rows(data_dir: Path,
                    tokenizer: Tokenizer) -> tuple[list[dict], dict]:
    """Verify train input SHAs and prepare train examples only.

    Deliberately never opens holdout files.
    """
    manifest, manifest_sha = read_skills_manifest(data_dir)
    arith_rows, arith_sha = load_verified_rows(
        data_dir, manifest, "arith_train")
    date_rows, date_sha = load_verified_rows(data_dir, manifest, "date_train")
    examples = prepare_rows(arith_rows + date_rows, tokenizer)
    input_shas = {
        "skills_v24_manifest": manifest_sha,
        "arith_train": arith_sha,
        "date_train": date_sha,
        "tokenizer": TOKENIZER_SHA256,
    }
    return examples, input_shas


def load_holdout_examples(data_dir: Path,
                          tokenizer: Tokenizer) -> tuple[dict, dict]:
    """Verify holdout input SHAs before reading, then prepare holdout rows."""
    manifest, manifest_sha = read_skills_manifest(data_dir)
    by_family = {}
    input_shas = {"skills_v24_manifest": manifest_sha}
    for family in FAMILIES:
        key = f"{family}_holdout"
        rows, sha = load_verified_rows(data_dir, manifest, key)
        by_family[family] = prepare_rows(rows, tokenizer)
        input_shas[key] = sha
    return by_family, input_shas


def canonical_eval_payload(holdout_by_family: dict) -> dict:
    families = {}
    for family in FAMILIES:
        rows = []
        for example in holdout_by_family[family]:
            rows.append({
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
                "final_ids": example["final_ids"],
            })
        families[family] = rows
    return {
        "version": 1,
        "mask_token_id": MASK_ID,
        "pad_token_id": PAD_ID,
        "bos_token_id": BOS_ID,
        "eos_token_id": EOS_ID,
        "masking_spec": MASKING_SPEC,
        "step_schema": STEP_SCHEMA,
        "families": families,
    }


def canonical_eval_sha(holdout_by_family: dict) -> str:
    payload = canonical_eval_payload(holdout_by_family)
    blob = json.dumps(payload, separators=(",", ":"), ensure_ascii=False,
                      sort_keys=True).encode("utf-8")
    return sha256_bytes(blob)


def split_audit(train_examples: list[dict], holdout_by_family: dict) -> dict:
    train_prompts = {normalize_prompt(ex["prompt"]) for ex in train_examples}
    holdout_prompts = {
        normalize_prompt(ex["prompt"])
        for family in FAMILIES for ex in holdout_by_family[family]}
    overlap = train_prompts & holdout_prompts
    union = train_prompts | holdout_prompts
    if overlap:
        raise ValueError(
            f"train/holdout normalized prompt overlap: {len(overlap)}")
    return {
        "normalized_prompt_overlap": len(overlap),
        "train_unique_prompts": len(train_prompts),
        "holdout_unique_prompts": len(holdout_prompts),
        "jaccard": round(len(overlap) / len(union), 6) if union else 0.0,
    }


def template_counts(examples: list[dict]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for example in examples:
        template = example["template"]
        counts[template] = counts.get(template, 0) + 1
    return dict(sorted(counts.items()))


def build_eval_manifest(data_dir: Path) -> dict:
    """Build the frozen eval manifest from verified train/holdout files."""
    data_dir = Path(data_dir)
    tokenizer = load_tokenizer(data_dir)
    train_examples, train_shas = load_train_rows(data_dir, tokenizer)
    holdout_by_family, holdout_shas = load_holdout_examples(
        data_dir, tokenizer)
    audit = split_audit(train_examples, holdout_by_family)
    eval_sha = canonical_eval_sha(holdout_by_family)
    input_shas = dict(train_shas)
    input_shas.update(holdout_shas)
    input_shas["tokenizer"] = TOKENIZER_SHA256
    counts = {
        "arith_train": sum(1 for ex in train_examples
                           if ex["skill"] == "arith"),
        "date_train": sum(1 for ex in train_examples
                          if ex["skill"] == "date"),
        "arith_holdout": len(holdout_by_family["arith"]),
        "date_holdout": len(holdout_by_family["date"]),
    }
    train_by_family = {
        family: [ex for ex in train_examples if ex["skill"] == family]
        for family in FAMILIES
    }
    return {
        "round": 12,
        "name": "jepa_round12_real_token_skill_trace",
        "prereg": "docs/JEPA_ROUND12_PREREG.md",
        "data_dir": "data",
        "input_shas": input_shas,
        "tokenizer": tokenizer_meta(),
        "counts": counts,
        "templates": {
            "arith_train": template_counts(train_by_family["arith"]),
            "date_train": template_counts(train_by_family["date"]),
            "arith_holdout": template_counts(holdout_by_family["arith"]),
            "date_holdout": template_counts(holdout_by_family["date"]),
        },
        "split_audit": audit,
        "masking_spec": MASKING_SPEC,
        "step_schema": STEP_SCHEMA,
        "eval_sha256": eval_sha,
    }


def freeze_eval_command(data_dir: Path, out_path: str) -> dict:
    manifest = build_eval_manifest(Path(data_dir))
    path = Path(out_path) if out_path else EVAL_MANIFEST_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    path.write_bytes(text.encode("utf-8"))
    print(json.dumps(manifest, indent=2, ensure_ascii=False), flush=True)
    return manifest


def load_eval_manifest(path: Path) -> dict:
    manifest = json.loads(Path(path).read_text(encoding="utf-8"))
    required = ("eval_sha256", "input_shas", "counts", "templates")
    for key in required:
        if key not in manifest:
            raise ValueError(f"eval manifest {path} missing {key}")
    return manifest


def collate_executor(examples: list[dict], device=None) -> dict:
    if not examples:
        raise ValueError("empty batch")
    batch = len(examples)
    steps = max(len(ex["step_masked_ids"]) for ex in examples)
    prompt_len = max(len(ex["prompt_ids"]) for ex in examples)
    step_len = max(len(ids) for ex in examples
                   for ids in ex["step_masked_ids"])
    gold_len = max(len(ids) for ex in examples
                   for ids in ex["step_gold_ids"])
    target_len = max(len(ids) for ex in examples
                     for ids in ex["step_result_ids"])

    prompt_ids = torch.zeros(batch, prompt_len, dtype=torch.long)
    prompt_mask = torch.zeros(batch, prompt_len, dtype=torch.float32)
    step_ids = torch.zeros(batch, steps, step_len, dtype=torch.long)
    step_mask = torch.zeros(batch, steps, step_len, dtype=torch.float32)
    gold_ids = torch.zeros(batch, steps, gold_len, dtype=torch.long)
    gold_mask = torch.zeros(batch, steps, gold_len, dtype=torch.float32)
    result_ids = torch.zeros(batch, steps, target_len, dtype=torch.long)
    result_mask = torch.zeros(batch, steps, target_len, dtype=torch.float32)
    lengths = torch.zeros(batch, dtype=torch.long)

    for row, ex in enumerate(examples):
        p_ids = ex["prompt_ids"]
        prompt_ids[row, :len(p_ids)] = torch.tensor(p_ids, dtype=torch.long)
        prompt_mask[row, :len(p_ids)] = 1.0
        lengths[row] = len(ex["step_masked_ids"])
        for t in range(steps):
            if t < len(ex["step_masked_ids"]):
                ids = ex["step_masked_ids"][t]
                g_ids = ex["step_gold_ids"][t]
                r_ids = ex["step_result_ids"][t]
                step_ids[row, t, :len(ids)] = torch.tensor(ids, dtype=torch.long)
                step_mask[row, t, :len(ids)] = 1.0
                gold_ids[row, t, :len(g_ids)] = torch.tensor(
                    g_ids, dtype=torch.long)
                gold_mask[row, t, :len(g_ids)] = 1.0
                result_ids[row, t, :len(r_ids)] = torch.tensor(
                    r_ids, dtype=torch.long)
                result_mask[row, t, :len(r_ids)] = 1.0
            else:
                # Dummy segment so StepEncoder always has one valid token;
                # losses/states for padded steps are ignored downstream.
                step_mask[row, t, 0] = 1.0
                gold_mask[row, t, 0] = 1.0
    out = {
        "prompt_ids": prompt_ids, "prompt_mask": prompt_mask,
        "step_ids": step_ids, "step_mask": step_mask,
        "gold_ids": gold_ids, "gold_mask": gold_mask,
        "result_ids": result_ids, "result_mask": result_mask,
        "lengths": lengths,
    }
    if device is not None:
        out = {key: value.to(device) for key, value in out.items()}
    return out


def tokenlm_prefix(example: dict, sep_ids: list[int]) -> list[int]:
    prefix = list(example["prompt_ids"]) + list(sep_ids)
    for ids in example["step_masked_ids"]:
        prefix += list(ids) + list(sep_ids)
    prefix += [BOS_ID]
    return prefix


def collate_tokenlm(examples: list[dict], sep_ids: list[int],
                    device=None) -> dict:
    if not examples:
        raise ValueError("empty batch")
    streams, loss_masks = [], []
    for ex in examples:
        prefix = tokenlm_prefix(ex, sep_ids)
        answer = list(ex["final_ids"])
        streams.append(prefix + answer)
        loss_masks.append([0] * len(prefix) + [1] * len(answer))
    max_len = max(len(stream) for stream in streams)
    ids = torch.zeros(len(streams), max_len, dtype=torch.long)
    loss_mask = torch.zeros(len(streams), max_len, dtype=torch.float32)
    for row, (stream, mask) in enumerate(zip(streams, loss_masks)):
        ids[row, :len(stream)] = torch.tensor(stream, dtype=torch.long)
        loss_mask[row, :len(mask)] = torch.tensor(mask, dtype=torch.float32)
    out = {"ids": ids, "loss_mask": loss_mask}
    if device is not None:
        out = {key: value.to(device) for key, value in out.items()}
    return out


class TokenEncoder(nn.Module):
    """Small token encoder with causal blocks + attention pooling."""

    def __init__(self, vocab: int, dim: int = DEFAULT_DIM,
                 heads: int = DEFAULT_HEADS, layers: int = DEFAULT_LAYERS,
                 ff: int = DEFAULT_FF, max_len: int = DEFAULT_MAX_SEQ):
        super().__init__()
        if dim % heads:
            raise ValueError("dim must be divisible by heads")
        self.dim = int(dim)
        self.tok = nn.Embedding(vocab, dim, padding_idx=PAD_ID)
        self.pos = nn.Embedding(max_len, dim)
        self.blocks = nn.ModuleList(
            [Block(dim, heads, ff, causal_sdpa=True)
             for _ in range(layers)])
        self.ln = nn.LayerNorm(dim)
        self.pool = StepEncoder(dim, slots=1, heads=heads)

    def encode_tokens(self, ids: torch.Tensor,
                      mask: torch.Tensor) -> torch.Tensor:
        if ids.dim() != 2 or mask.shape != ids.shape:
            raise ValueError("ids and mask must be (N, T)")
        if ids.shape[1] > self.pos.num_embeddings:
            raise ValueError(
                f"sequence length {ids.shape[1]} exceeds max_len "
                f"{self.pos.num_embeddings}")
        positions = torch.arange(ids.shape[1], device=ids.device)
        hidden = self.tok(ids) + self.pos(positions).unsqueeze(0)
        for block in self.blocks:
            hidden = block(hidden)
        hidden = self.ln(hidden)
        pooled = self.pool(hidden, mask)
        return pooled[:, 0]


class SkillLatentExecutor(nn.Module):
    """Recurrent latent skill executor with optional EMA JEPA target."""

    def __init__(self, vocab: int = VOCAB_SIZE, dim: int = DEFAULT_DIM,
                 heads: int = DEFAULT_HEADS, layers: int = DEFAULT_LAYERS,
                 ff: int = DEFAULT_FF, hidden: int = DEFAULT_HIDDEN,
                 dec_hidden: int = DEFAULT_DEC_HIDDEN,
                 max_len: int = DEFAULT_MAX_SEQ, use_latent: bool = True):
        super().__init__()
        self.dim = int(dim)
        self.vocab = int(vocab)
        self.use_latent = bool(use_latent)
        self.encoder = TokenEncoder(
            vocab, dim, heads, layers, ff, max_len)
        self.cell = nn.Sequential(
            nn.Linear(2 * dim, hidden),
            nn.GELU(),
            nn.Linear(hidden, 2 * dim),
            nn.GELU(),
            nn.Linear(2 * dim, dim),
        )
        self.ln = nn.LayerNorm(dim)
        self.dec_cell = nn.Sequential(
            nn.Linear(2 * dim, dec_hidden),
            nn.GELU(),
            nn.Linear(dec_hidden, dim),
            nn.GELU(),
        )
        self.dec_ln = nn.LayerNorm(dim)
        self.readout = nn.Linear(dim, vocab)
        if self.use_latent:
            self.target_encoder = copy.deepcopy(self.encoder)
            for param in self.target_encoder.parameters():
                param.requires_grad_(False)

    def rollout(self, prompt_ids: torch.Tensor, prompt_mask: torch.Tensor,
                step_ids: torch.Tensor,
                step_mask: torch.Tensor) -> torch.Tensor:
        if prompt_ids.dim() != 2 or step_ids.dim() != 3:
            raise ValueError("prompt ids (B,T), step ids (B,S,L)")
        batch, steps = step_ids.shape[:2]
        prompt_state = self.encoder.encode_tokens(prompt_ids, prompt_mask)
        flat_ids = step_ids.reshape(batch * steps, step_ids.shape[2])
        flat_mask = step_mask.reshape(batch * steps, step_mask.shape[2])
        step_states = self.encoder.encode_tokens(
            flat_ids, flat_mask).reshape(batch, steps, self.dim)
        h = prompt_state
        hidden_steps = []
        for t in range(steps):
            u = step_states[:, t]
            h = self.ln(h + self.cell(torch.cat([h, u], dim=-1)))
            hidden_steps.append(h)
        return torch.stack(hidden_steps, dim=1)

    def decode_logits(self, h: torch.Tensor,
                      target_ids: torch.Tensor) -> torch.Tensor:
        if h.dim() != 2 or target_ids.dim() != 2:
            raise ValueError("h (B,dim) and target_ids (B,T)")
        batch, length = target_ids.shape
        state = h
        prev = torch.cat([
            torch.full((batch, 1), BOS_ID, dtype=torch.long,
                       device=target_ids.device),
            target_ids[:, :-1],
        ], dim=1)
        outputs = []
        for index in range(length):
            emb = self.encoder.tok(prev[:, index])
            state = self.dec_ln(
                state + self.dec_cell(torch.cat([state, emb], dim=-1)))
            outputs.append(self.readout(state))
        if not outputs:
            return h.new_zeros(batch, 0, self.vocab)
        return torch.stack(outputs, dim=1)

    @torch.no_grad()
    def greedy_ids(self, h: torch.Tensor, max_new_tokens: int) -> torch.Tensor:
        batch = h.shape[0]
        state = h
        prev = torch.full((batch,), BOS_ID, dtype=torch.long, device=h.device)
        outputs = []
        for _ in range(int(max_new_tokens)):
            emb = self.encoder.tok(prev)
            state = self.dec_ln(
                state + self.dec_cell(torch.cat([state, emb], dim=-1)))
            logits = self.readout(state)
            nxt = logits.argmax(dim=-1)
            outputs.append(nxt)
            prev = nxt
        if not outputs:
            return torch.zeros(batch, 0, dtype=torch.long, device=h.device)
        return torch.stack(outputs, dim=1)

    @torch.no_grad()
    def target_latents(self, gold_ids: torch.Tensor,
                       gold_mask: torch.Tensor) -> torch.Tensor:
        if not self.use_latent:
            raise RuntimeError("target_encoder is absent when use_latent=False")
        if gold_ids.dim() != 3 or gold_mask.shape != gold_ids.shape:
            raise ValueError("gold ids/mask must be (B,S,L)")
        batch, steps, length = gold_ids.shape
        flat_ids = gold_ids.reshape(batch * steps, length)
        flat_mask = gold_mask.reshape(batch * steps, length)
        latents = self.target_encoder.encode_tokens(flat_ids, flat_mask)
        return latents.reshape(batch, steps, self.dim)


class SkillTokenLM(nn.Module):
    """Matched causal token transformer over prompt + masked trace stream."""

    def __init__(self, vocab: int = VOCAB_SIZE, dim: int = DEFAULT_DIM,
                 heads: int = DEFAULT_HEADS, ff: int = DEFAULT_FF,
                 layers: int = DEFAULT_LAYERS,
                 max_seq: int = DEFAULT_MAX_SEQ):
        super().__init__()
        if dim % heads:
            raise ValueError("dim must be divisible by heads")
        self.dim = int(dim)
        self.vocab = int(vocab)
        self.tok = nn.Embedding(vocab, dim, padding_idx=PAD_ID)
        self.pos = nn.Embedding(max_seq, dim)
        self.blocks = nn.ModuleList(
            [Block(dim, heads, ff, causal_sdpa=True)
             for _ in range(layers)])
        self.ln = nn.LayerNorm(dim)
        self.head = nn.Linear(dim, vocab)

    def forward(self, ids: torch.Tensor) -> torch.Tensor:
        if ids.dim() != 2:
            raise ValueError("ids must be (B, T)")
        length = ids.shape[1]
        if length > self.pos.num_embeddings:
            raise ValueError(
                f"sequence length {length} exceeds max_seq "
                f"{self.pos.num_embeddings}")
        positions = torch.arange(length, device=ids.device)
        hidden = self.tok(ids) + self.pos(positions).unsqueeze(0)
        for block in self.blocks:
            hidden = block(hidden)
        return self.head(self.ln(hidden))


def build_model(model_name: str, config: dict) -> nn.Module:
    if model_name == "tokenlm":
        return SkillTokenLM(
            VOCAB_SIZE, config["dim"], config["heads"], config["ff"],
            config["layers"], config["max_seq"])
    if model_name not in ("rolejepa_final", "rolece_final", "rolece_dense"):
        raise ValueError(f"unknown model {model_name!r}")
    return SkillLatentExecutor(
        VOCAB_SIZE, config["dim"], config["heads"], config["layers"],
        config["ff"], config["hidden"], config["dec_hidden"],
        config["max_seq"], use_latent=(model_name == "rolejepa_final"))


def compute_loss(model: SkillLatentExecutor, batch: dict,
                 device: torch.device, use_latent: bool,
                 dense_ce: bool = False,
                 sigreg_weight: float = DEFAULT_SIGREG_WEIGHT
                 ) -> tuple[torch.Tensor, dict]:
    prompt_ids = batch["prompt_ids"].to(device)
    prompt_mask = batch["prompt_mask"].to(device)
    step_ids = batch["step_ids"].to(device)
    step_mask = batch["step_mask"].to(device)
    result_ids = batch["result_ids"].to(device)
    result_mask = batch["result_mask"].to(device)
    lengths = batch["lengths"].to(device)
    batch_size, steps = step_ids.shape[:2]
    h_seq = model.rollout(prompt_ids, prompt_mask, step_ids, step_mask)
    valid_steps = (torch.arange(steps, device=device).unsqueeze(0)
                   < lengths.unsqueeze(1))
    if dense_ce:
        target_len = result_ids.shape[2]
        logits = model.decode_logits(
            h_seq.reshape(batch_size * steps, model.dim),
            result_ids.reshape(batch_size * steps, target_len))
        mask = result_mask.reshape(batch_size * steps, target_len) > 0.5
        ce = F.cross_entropy(
            logits[mask], result_ids.reshape(batch_size * steps,
                                             target_len)[mask])
    else:
        rows = torch.arange(batch_size, device=device)
        last = lengths - 1
        h_final = h_seq[rows, last]
        final_ids = result_ids[rows, last]
        final_mask = result_mask[rows, last]
        logits = model.decode_logits(h_final, final_ids)
        mask = final_mask > 0.5
        ce = F.cross_entropy(logits[mask], final_ids[mask])
    total = ce
    parts = {"ce": float(ce.detach())}
    if use_latent:
        gold_ids = batch["gold_ids"].to(device)
        gold_mask = batch["gold_mask"].to(device)
        target_all = model.target_latents(gold_ids, gold_mask)
        h_valid = h_seq[valid_steps]
        target_valid = target_all[valid_steps].detach()
        jepa = F.mse_loss(h_valid, target_valid)
        sig = sigreg(h_valid)
        total = ce + jepa + float(sigreg_weight) * sig
        parts["jepa"] = float(jepa.detach())
        parts["sigreg"] = float(sig.detach())
    return total, parts


def compute_tokenlm_loss(model: SkillTokenLM, batch: dict,
                         device: torch.device) -> tuple[torch.Tensor, dict]:
    ids = batch["ids"].to(device)
    loss_mask = batch["loss_mask"].to(device)
    logits = model(ids)
    shift_logits = logits[:, :-1, :]
    shift_targets = ids[:, 1:]
    shift_mask = loss_mask[:, 1:] > 0.5
    ce = F.cross_entropy(shift_logits[shift_mask], shift_targets[shift_mask])
    return ce, {"ce": float(ce.detach())}


def _decode_ids(ids_row: list[int], tokenizer: Tokenizer) -> str:
    cut = []
    for token_id in ids_row:
        if token_id == EOS_ID:
            break
        cut.append(token_id)
    return tokenizer.decode(cut, skip_special_tokens=True)


def generate_executor_answers(model: SkillLatentExecutor, batch: dict,
                              tokenizer: Tokenizer, device: torch.device,
                              max_new_tokens: int,
                              collect_latents: bool = False):
    model.eval()
    with torch.no_grad():
        prompt_ids = batch["prompt_ids"].to(device)
        step_ids = batch["step_ids"].to(device)
        h_seq = model.rollout(
            prompt_ids, batch["prompt_mask"].to(device),
            step_ids, batch["step_mask"].to(device))
        lengths = batch["lengths"].to(device)
        steps = step_ids.shape[1]
        valid_steps = (torch.arange(steps, device=device).unsqueeze(0)
                       < lengths.unsqueeze(1))
        latents = h_seq[valid_steps].detach().cpu() if collect_latents else None
        rows = torch.arange(len(lengths), device=device)
        h_final = h_seq[rows, lengths - 1]
        ids = model.greedy_ids(h_final, max_new_tokens)
    texts = [_decode_ids(row, tokenizer) for row in ids.tolist()]
    return texts, latents


def generate_tokenlm_answers(model: SkillTokenLM, examples: list[dict],
                             sep_ids: list[int], tokenizer: Tokenizer,
                             device: torch.device,
                             max_new_tokens: int) -> list[str]:
    model.eval()
    prefixes = [tokenlm_prefix(ex, sep_ids) for ex in examples]
    streams = [list(prefix) for prefix in prefixes]
    done = [False] * len(streams)
    for _ in range(int(max_new_tokens)):
        if all(done):
            break
        max_len = max(len(stream) for stream in streams)
        ids = torch.zeros(len(streams), max_len, dtype=torch.long,
                          device=device)
        last_positions = []
        for index, stream in enumerate(streams):
            ids[index, :len(stream)] = torch.tensor(
                stream, dtype=torch.long, device=device)
            last_positions.append(len(stream) - 1)
        with torch.no_grad():
            logits = model(ids)
        positions = torch.tensor(last_positions, device=device)
        next_ids = logits[
            torch.arange(len(streams), device=device),
            positions].argmax(dim=-1).tolist()
        for index, token_id in enumerate(next_ids):
            if done[index]:
                continue
            streams[index].append(token_id)
            if token_id == EOS_ID:
                done[index] = True
    texts = []
    for index, stream in enumerate(streams):
        generated = stream[len(prefixes[index]):]
        texts.append(_decode_ids(generated, tokenizer))
    return texts


def evaluate_examples(model: nn.Module, model_name: str,
                      examples: list[dict], tokenizer: Tokenizer,
                      device: torch.device, batch_size: int = EVAL_BATCH,
                      max_new_tokens: int = DEFAULT_MAX_ANSWER_TOKENS,
                      collect_collapse: bool = True) -> dict:
    was_training = model.training
    texts = []
    collapse = None
    if model_name == "tokenlm":
        sep_ids = stream_sep_ids(tokenizer)
        for start in range(0, len(examples), batch_size):
            chunk = examples[start:start + batch_size]
            texts.extend(generate_tokenlm_answers(
                model, chunk, sep_ids, tokenizer, device, max_new_tokens))
    else:
        latent_chunks = []
        for start in range(0, len(examples), batch_size):
            chunk = examples[start:start + batch_size]
            batch = collate_executor(chunk, device=device)
            chunk_texts, latents = generate_executor_answers(
                model, batch, tokenizer, device, max_new_tokens,
                collect_latents=collect_collapse)
            texts.extend(chunk_texts)
            if collect_collapse and latents is not None:
                latent_chunks.append(latents)
        if collect_collapse and latent_chunks:
            collapse = collapse_metrics(torch.cat(latent_chunks, dim=0))
    if model.training != was_training:
        model.train(was_training)

    if len(texts) != len(examples):
        raise RuntimeError("prediction count mismatch")
    families = {}
    for family in FAMILIES:
        families[family] = {
            "exact": 0, "total": 0, "extracted": 0,
            "by_template": {}, "rows": [],
        }
    for example, output in zip(examples, texts):
        family = example["skill"]
        bucket = families[family]
        scoring_row = {"check": example["check"],
                       "final": example["final"]}
        passed = bool(score(scoring_row, output))
        extracted = bool(extract_ok(scoring_row, output))
        final_pred = extract_final(output)
        bucket["total"] += 1
        bucket["exact"] += int(passed)
        bucket["extracted"] += int(extracted)
        template = example["template"]
        tpl = bucket["by_template"].setdefault(
            template, {"exact": 0, "total": 0, "extracted": 0})
        tpl["total"] += 1
        tpl["exact"] += int(passed)
        tpl["extracted"] += int(extracted)
        bucket["rows"].append({
            "id": example["id"],
            "template": template,
            "prompt": example["prompt"],
            "expected": example["final"],
            "output": output,
            "final": final_pred,
            "passed": passed,
            "extracted": extracted,
        })
    for bucket in families.values():
        bucket["exact_rate"] = (
            round(bucket["exact"] / bucket["total"], 4)
            if bucket["total"] else 0.0)
        bucket["extraction_rate"] = (
            round(bucket["extracted"] / bucket["total"], 4)
            if bucket["total"] else 0.0)
        for tpl in bucket["by_template"].values():
            tpl["exact_rate"] = (
                round(tpl["exact"] / tpl["total"], 4)
                if tpl["total"] else 0.0)
            tpl["extraction_rate"] = (
                round(tpl["extracted"] / tpl["total"], 4)
                if tpl["total"] else 0.0)
    return {"families": families, "collapse": collapse}


def default_config(args) -> dict:
    return {
        "steps": int(args.steps),
        "batch": int(args.batch),
        "dim": int(args.dim),
        "heads": int(args.heads),
        "layers": int(args.layers),
        "ff": int(args.ff),
        "hidden": int(args.hidden),
        "dec_hidden": int(args.dec_hidden),
        "max_seq": int(args.max_seq),
        "max_answer_tokens": int(args.max_answer_tokens),
        "lr": float(args.lr),
        "ema_decay": float(args.ema_decay),
        "sigreg_weight": float(args.sigreg_weight),
        "schedule": "fixed_steps",
        "train_sampling": TRAIN_SAMPLING,
        "eval_batch": EVAL_BATCH,
    }


def resolve_device(name: str) -> torch.device:
    if name == "cpu":
        return torch.device("cpu")
    if name == "cuda":
        if not torch.cuda.is_available():
            raise SystemExit("CUDA requested but not available")
        return torch.device("cuda")
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def train_model(model_name: str, seed: int, config: dict,
                train_examples: list[dict], tokenizer: Tokenizer,
                device: torch.device) -> tuple[nn.Module, int, int, float, dict]:
    torch.manual_seed(int(seed))
    random.seed(int(seed))
    model = build_model(model_name, config).to(device)
    params = sum(p.numel() for p in model.parameters())
    trainable = sum(p.numel() for p in model.parameters()
                    if p.requires_grad)
    optimizer = torch.optim.AdamW(
        [p for p in model.parameters() if p.requires_grad],
        lr=float(config["lr"]))
    arith = [ex for ex in train_examples if ex["skill"] == "arith"]
    date = [ex for ex in train_examples if ex["skill"] == "date"]
    if not arith or not date:
        raise ValueError("train examples need both arith and date rows")
    batch_size = int(config["batch"])
    n_arith = batch_size // 2
    n_date = batch_size - n_arith
    rng = random.Random(int(seed) * 101 + 17)
    sep_ids = stream_sep_ids(tokenizer)
    started = time.time()
    last_parts = {}
    model.train()
    use_latent = (model_name == "rolejepa_final")
    dense_ce = (model_name == "rolece_dense")
    for _step in range(int(config["steps"])):
        batch_examples = []
        for _ in range(n_arith):
            batch_examples.append(arith[rng.randrange(len(arith))])
        for _ in range(n_date):
            batch_examples.append(date[rng.randrange(len(date))])
        if model_name == "tokenlm":
            batch = collate_tokenlm(batch_examples, sep_ids, device=device)
            loss, parts = compute_tokenlm_loss(model, batch, device)
        else:
            batch = collate_executor(batch_examples, device=device)
            loss, parts = compute_loss(
                model, batch, device, use_latent=use_latent,
                dense_ce=dense_ce,
                sigreg_weight=float(config["sigreg_weight"]))
        optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(
            [p for p in model.parameters() if p.requires_grad], 1.0)
        optimizer.step()
        if use_latent:
            ema_update(model.target_encoder, model.encoder,
                       decay=float(config["ema_decay"]))
        last_parts = parts
    elapsed = round(time.time() - started, 1)
    model.eval()
    return model, params, trainable, elapsed, last_parts


def diagnostic_examples(train_examples: list[dict]) -> list[dict]:
    """Deterministic train-only sample for non-frozen code smoke checks."""
    rng = random.Random(DIAGNOSTIC_SEED)
    selected = []
    for family in FAMILIES:
        rows = [ex for ex in train_examples if ex["skill"] == family]
        if not rows:
            raise ValueError(f"no {family} train rows for diagnostic")
        count = min(DIAGNOSTIC_PER_FAMILY, len(rows))
        for _ in range(count):
            selected.append(rows[rng.randrange(len(rows))])
    return selected


def _write_json(path: str, payload: dict) -> None:
    if not path:
        return
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(
        (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode(
            "utf-8"))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=MODELS, default="rolejepa_final")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--steps", type=int, default=DEFAULT_STEPS)
    parser.add_argument("--batch", type=int, default=DEFAULT_BATCH)
    parser.add_argument("--dim", type=int, default=DEFAULT_DIM)
    parser.add_argument("--heads", type=int, default=DEFAULT_HEADS)
    parser.add_argument("--layers", type=int, default=DEFAULT_LAYERS)
    parser.add_argument("--ff", type=int, default=DEFAULT_FF)
    parser.add_argument("--hidden", type=int, default=DEFAULT_HIDDEN)
    parser.add_argument("--dec-hidden", type=int,
                        default=DEFAULT_DEC_HIDDEN)
    parser.add_argument("--max-seq", type=int, default=DEFAULT_MAX_SEQ)
    parser.add_argument("--max-answer-tokens", type=int,
                        default=DEFAULT_MAX_ANSWER_TOKENS)
    parser.add_argument("--lr", type=float, default=DEFAULT_LR)
    parser.add_argument("--ema-decay", type=float,
                        default=DEFAULT_EMA_DECAY)
    parser.add_argument("--sigreg-weight", type=float,
                        default=DEFAULT_SIGREG_WEIGHT)
    parser.add_argument("--data-dir", default=str(DATA_DIR))
    parser.add_argument("--out", default="")
    parser.add_argument("--freeze-eval", action="store_true")
    parser.add_argument("--eval-manifest", default=str(EVAL_MANIFEST_PATH))
    parser.add_argument("--diagnostic", action="store_true")
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"),
                        default="auto")
    args = parser.parse_args(argv)

    data_dir = Path(args.data_dir)
    if args.freeze_eval:
        freeze_eval_command(data_dir, args.out)
        return 0

    config = default_config(args)
    if config["steps"] < 0 or config["batch"] < 2:
        raise SystemExit("steps must be >= 0 and batch >= 2")
    device = resolve_device(args.device)
    tokenizer = load_tokenizer(data_dir)
    manifest = None
    if not args.diagnostic:
        manifest = load_eval_manifest(Path(args.eval_manifest))
    train_examples, train_shas = load_train_rows(data_dir, tokenizer)
    model, params, trainable, elapsed, last_parts = train_model(
        args.model, args.seed, config, train_examples, tokenizer, device)

    if args.diagnostic:
        eval_examples = diagnostic_examples(train_examples)
        report = evaluate_examples(
            model, args.model, eval_examples, tokenizer, device,
            batch_size=config["eval_batch"],
            max_new_tokens=config["max_answer_tokens"],
            collect_collapse=(args.model != "tokenlm"))
        out = {
            "model": args.model,
            "seed": args.seed,
            **config,
            "diagnostic": True,
            "frozen_eval": False,
            "diagnostic_seed": DIAGNOSTIC_SEED,
            "diagnostic_split_seed": DIAGNOSTIC_SPLIT_SEED,
            "input_shas": train_shas,
            "tokenizer_sha256": TOKENIZER_SHA256,
            "params": params,
            "trainable": trainable,
            "device": str(device),
            "seconds": elapsed,
            "last_loss_parts": last_parts,
            **report,
        }
    else:
        holdout_by_family, holdout_shas = load_holdout_examples(
            data_dir, tokenizer)
        eval_sha = canonical_eval_sha(holdout_by_family)
        if eval_sha != manifest.get("eval_sha256"):
            raise SystemExit(
                f"eval SHA mismatch: computed {eval_sha} != manifest "
                f"{manifest.get('eval_sha256')}")
        input_shas = dict(train_shas)
        input_shas.update(holdout_shas)
        input_shas["tokenizer"] = TOKENIZER_SHA256
        manifest_shas = manifest.get("input_shas", {})
        for key, want in input_shas.items():
            got = manifest_shas.get(key)
            if got != want:
                raise SystemExit(
                    f"input SHA mismatch for {key}: {got} != {want}")
        counts = manifest.get("counts", {})
        for family in FAMILIES:
            want = int(counts.get(f"{family}_holdout", 0))
            got = len(holdout_by_family[family])
            if want != got:
                raise SystemExit(
                    f"{family} holdout count {got} != manifest {want}")
        eval_examples = (holdout_by_family["arith"]
                         + holdout_by_family["date"])
        report = evaluate_examples(
            model, args.model, eval_examples, tokenizer, device,
            batch_size=config["eval_batch"],
            max_new_tokens=config["max_answer_tokens"],
            collect_collapse=(args.model != "tokenlm"))
        manifest_path = Path(args.eval_manifest)
        out = {
            "model": args.model,
            "seed": args.seed,
            **config,
            "diagnostic": False,
            "frozen_eval": True,
            "eval_sha256": eval_sha,
            "eval_manifest": (
                str(manifest_path.resolve().relative_to(ROOT.resolve()))
                .replace("\\", "/")
                if manifest_path.resolve().is_relative_to(ROOT.resolve())
                else str(manifest_path)),
            "eval_manifest_sha256": sha256_bytes(manifest_path.read_bytes()),
            "input_shas": input_shas,
            "tokenizer_sha256": TOKENIZER_SHA256,
            "params": params,
            "trainable": trainable,
            "device": str(device),
            "seconds": elapsed,
            "last_loss_parts": last_parts,
            **report,
        }
    _write_json(args.out, out)
    print(json.dumps(out, indent=2, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
