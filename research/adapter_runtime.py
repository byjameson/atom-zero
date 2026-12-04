"""Local runtime helpers for Atom Zero transformer checkpoints and LoRA adapters.

Atom Zero consumes adapter files; it does not train them. The external
``streamft`` / ``continual-lora`` projects can produce an adapter directory
containing ``adapter.pt`` and ``config.json``. This module validates that the
adapter fits a local base checkpoint, applies it with :mod:`atomzero.lora`, and
scores assistant turns on a JSONL holdout.

The helpers deliberately avoid importing the external trainer. A missing
adapter or a shape mismatch is reported as data, not as an import error.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import torch
import torch.nn.functional as F

from atomzero.lora import apply_adapter, count_lora_params
from atomzero.transformer import TransformerLM

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TOKENIZER = "data/chat_en_bpe8k.json"


def resolve_path(path: str | Path, root: str | Path = ROOT) -> Path:
    """Resolve a path relative to the repository, keeping absolute paths."""
    value = Path(path).expanduser()
    if value.is_absolute():
        return value
    return Path(root) / value


def _tokenizer_path(base_dir: Path, tokenizer: str | Path = "") -> Path:
    candidates = []
    if tokenizer:
        candidates.append(resolve_path(tokenizer))
    candidates.append(base_dir / "chat_en_bpe8k.json")
    candidates.append(resolve_path(DEFAULT_TOKENIZER))
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(
        "tokenizer not found; pass --tokenizer or place chat_en_bpe8k.json "
        f"next to the base checkpoint ({base_dir})")


def load_tokenizer(path: str | Path):
    from tokenizers import Tokenizer

    return Tokenizer.from_file(str(resolve_path(path)))


def load_model(base: str | Path, adapter: str | Path = "",
               device=None, tokenizer: str | Path = ""):
    """Load a base transformer checkpoint, optionally applying weights.

    Returns ``(model, tokenizer)``. The base directory must contain
    ``model.pt`` with ``config`` and ``state`` keys. The optional ``adapter``
    may be a LoRA adapter directory (``adapter.pt``) or a full research
    checkpoint directory containing its own ``model.pt``; in the latter case
    the saved state is loaded directly. Full checkpoints are research
    artifacts, not product adapters.
    """
    base_dir = resolve_path(base)
    router_file = base_dir / "router.json"
    if router_file.is_file():
        try:
            from research.routed_model import RoutedModel
        except ImportError:  # pragma: no cover - direct script import
            from routed_model import RoutedModel
        spec = json.loads(router_file.read_text(encoding="utf-8"))
        base_model, tok = load_model(spec["base"], device=device,
                                     tokenizer=tokenizer)
        if spec.get("base_dtype") == "bf16":
            base_model.to(torch.bfloat16)
        echo_model, _ = load_model(spec["echo"], device=device,
                                   tokenizer=_tokenizer_path(base_dir, tokenizer))
        if spec.get("echo_dtype") == "bf16":
            echo_model.to(torch.bfloat16)
        content_model = None
        if spec.get("content"):
            content_model, _ = load_model(
                spec["content"], device=device,
                tokenizer=_tokenizer_path(base_dir, tokenizer))
            if spec.get("content_dtype") == "bf16":
                content_model.to(torch.bfloat16)
        identity_model = None
        if spec.get("identity"):
            identity_model, _ = load_model(
                spec["identity"], device=device,
                tokenizer=_tokenizer_path(base_dir, tokenizer))
            if spec.get("identity_dtype") == "bf16":
                identity_model.to(torch.bfloat16)
        routed = RoutedModel(base_model, echo_model, tok,
                             content=content_model,
                             identity=identity_model)
        return routed, tok
    checkpoint = torch.load(base_dir / "model.pt", map_location="cpu",
                            weights_only=False, mmap=True)
    config = checkpoint["config"]
    if checkpoint.get("base_state") is not None:
        try:
            from research.routed_model import RoutedModel
        except ImportError:  # pragma: no cover - direct script import
            from routed_model import RoutedModel
        base_model = TransformerLM(config["vocab"], config["dim"],
                                   config["layers"], config["heads"],
                                   config["ff"])
        base_model.load_state_dict(checkpoint["base_state"])
        if (config.get("router") or {}).get("base_dtype") == "bf16":
            base_model.to(torch.bfloat16)
        echo_model = TransformerLM(config["vocab"], config["dim"],
                                   config["layers"], config["heads"],
                                   config["ff"])
        echo_model.load_state_dict(checkpoint["state"])
        if (config.get("router") or {}).get("echo_dtype") == "bf16":
            echo_model.to(torch.bfloat16)
        content_model = None
        if checkpoint.get("content_state") is not None:
            content_model = TransformerLM(
                config["vocab"], config["dim"], config["layers"],
                config["heads"], config["ff"])
            content_model.load_state_dict(checkpoint["content_state"])
            if (config.get("router") or {}).get("content_dtype") == "bf16":
                content_model.to(torch.bfloat16)
        identity_model = None
        if checkpoint.get("identity_state") is not None:
            identity_model = TransformerLM(
                config["vocab"], config["dim"], config["layers"],
                config["heads"], config["ff"])
            identity_model.load_state_dict(checkpoint["identity_state"])
            if (config.get("router") or {}).get("identity_dtype") == "bf16":
                identity_model.to(torch.bfloat16)
        tok = load_tokenizer(_tokenizer_path(base_dir, tokenizer))
        routed = RoutedModel(base_model, echo_model, tok,
                             content=content_model,
                             identity=identity_model)
        target = torch.device(device or "cpu")
        routed.to(target)
        routed.eval()
        return routed, tok
    model = TransformerLM(config["vocab"], config["dim"], config["layers"],
                          config["heads"], config["ff"])
    model.load_state_dict(checkpoint["state"])
    if adapter:
        adapter_dir = resolve_path(adapter)
        full_checkpoint = adapter_dir / "model.pt"
        if full_checkpoint.is_file():
            full = torch.load(full_checkpoint, map_location="cpu",
                              weights_only=False, mmap=True)
            model.load_state_dict(full["state"])
        else:
            apply_adapter(model, adapter_dir)
    target = torch.device(device or "cpu")
    model.to(target)
    model.eval()
    return model, load_tokenizer(_tokenizer_path(base_dir, tokenizer))


def fmt(row: dict) -> str:
    return (f"<|user|> {row['user']} <|assistant|> {row['assistant']} "
            "<|end|>")


def _optional_label(value) -> str | None:
    if not isinstance(value, str):
        return None
    label = value.strip()
    return label or None


def read_rows(path: str | Path) -> list[dict]:
    """Read user/assistant rows from JSONL, skipping malformed examples.

    Optional ``family`` / ``key_family`` labels are preserved when present so
    callers can audit content per family. Rows without labels keep the
    original two-key shape.
    """
    rows = []
    for line in resolve_path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict) or not row.get("user"):
            continue
        assistant = str(row.get("assistant", "")).strip()
        if not assistant:
            continue
        cleaned = {"user": str(row["user"]), "assistant": assistant}
        for key in ("family", "key_family"):
            label = _optional_label(row.get(key))
            if label is not None:
                cleaned[key] = label
        rows.append(cleaned)
    if not rows:
        raise SystemExit("no user/assistant rows found")
    return rows


def assistant_label_mask(y: torch.Tensor, assistant_id: int,
                         end_id: int) -> torch.Tensor:
    """True on tokens that belong to an assistant turn (tag, text, end)."""
    mask = torch.zeros(y.shape, dtype=torch.bool, device=y.device)
    active = torch.zeros(y.size(0), dtype=torch.bool, device=y.device)
    for t in range(y.size(1)):
        token = y[:, t]
        active = active | (token == assistant_id)
        mask[:, t] = active
        active = active & (token != end_id)
    return mask


def mask_user_labels(y: torch.Tensor, user_id: int,
                     assistant_id: int) -> torch.Tensor:
    """Set user-turn labels to -100 so SFT scores assistant turns only."""
    out = y.clone()
    in_user = torch.zeros(y.size(0), dtype=torch.bool, device=y.device)
    for t in range(y.size(1)):
        token = y[:, t]
        in_user = (in_user | (token == user_id)) & (token != assistant_id)
        out[:, t] = out[:, t].masked_fill(in_user, -100)
    return out


KEY_PATTERN = r"[A-Za-z_][\w.\-]*"
_KV_SEGMENT = re.compile(
    rf"^\s*(?P<key>{KEY_PATTERN})\s*=\s*(?P<value>.*?)\s*$")
_YAML_LINE = re.compile(
    rf"^\s*(?:[-*]\s+)?(?P<key>{KEY_PATTERN})\s*:\s*(?P<value>.*?)\s*$")


def _span(text: str, start: int, end: int, kind: str) -> dict:
    return {"kind": kind, "text": text[start:end], "start": start, "end": end}


def _trim_quotes(text: str, start: int, end: int) -> tuple[int, int]:
    if (end - start >= 2 and text[start] == text[end - 1]
            and text[start] in "\"'"):
        return start + 1, end - 1
    return start, end


def _json_value_literal(value) -> str | None:
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "null"
    if isinstance(value, (int, float)):
        return json.dumps(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    return None


def _json_spans(text: str, base: int) -> tuple[list[dict], list[dict]] | None:
    stripped = text.strip()
    if not (stripped.startswith("{") and stripped.endswith("}")):
        return None
    try:
        parsed = json.loads(stripped)
    except (TypeError, json.JSONDecodeError):
        return None
    if not isinstance(parsed, dict):
        return None
    offset = text.find(stripped)
    keys: list[dict] = []
    values: list[dict] = []
    cursor = offset
    for key, value in parsed.items():
        key_literal = json.dumps(str(key), ensure_ascii=False)
        key_start = text.find(key_literal, cursor)
        if key_start < 0:
            key_start = text.find(key_literal, offset)
        if key_start < 0:
            continue
        cursor = key_start + len(key_literal)
        key_begin, key_end = _trim_quotes(
            text, key_start, key_start + len(key_literal))
        keys.append(_span(text, key_begin + base, key_end + base, "key"))
        literal = _json_value_literal(value)
        if literal is None:
            continue
        value_start = text.find(literal, cursor)
        if value_start < 0:
            continue
        value_begin, value_end = _trim_quotes(
            text, value_start, value_start + len(literal))
        values.append(_span(text, value_begin + base, value_end + base,
                            "value"))
        cursor = value_start + len(literal)
    return keys, values


def _structured_spans(text: str) -> tuple[str, list[dict], list[dict]]:
    keys: list[dict] = []
    values: list[dict] = []
    saw_kv = False
    saw_yaml = False
    line_start = 0
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        leading = len(body) - len(body.lstrip())
        stripped = body.strip()
        if not stripped:
            line_start += len(line)
            continue
        bullet = 0
        if stripped.startswith(("- ", "* ")):
            rest = stripped[2:]
            bullet = 2 + (len(rest) - len(rest.lstrip()))
        content = stripped[bullet:]
        body_offset = line_start + leading + bullet
        yaml_match = _YAML_LINE.match(content)
        if yaml_match is not None:
            key = yaml_match.group("key")
            key_begin = body_offset + yaml_match.start("key")
            keys.append(_span(text, key_begin, key_begin + len(key), "key"))
            value_begin = body_offset + yaml_match.start("value")
            value_end = body_offset + yaml_match.end("value")
            value_begin, value_end = _trim_quotes(
                text, value_begin, value_end)
            if value_end > value_begin:
                values.append(_span(text, value_begin, value_end, "value"))
            saw_yaml = True
            line_start += len(line)
            continue
        segments = content.split(";")
        pairs = [_KV_SEGMENT.match(segment) for segment in segments]
        if all(match is not None for match in pairs):
            cursor = body_offset
            for segment, match in zip(segments, pairs):
                segment_start = text.find(segment, cursor)
                if segment_start < 0:
                    segment_start = cursor
                key_begin = segment_start + match.start("key")
                keys.append(_span(text, key_begin,
                                  segment_start + match.end("key"), "key"))
                value_begin = segment_start + match.start("value")
                value_end = segment_start + match.end("value")
                value_begin, value_end = _trim_quotes(
                    text, value_begin, value_end)
                if value_end > value_begin:
                    values.append(_span(text, value_begin, value_end,
                                        "value"))
                cursor = segment_start + len(segment)
            saw_kv = True
        line_start += len(line)
    if saw_kv and saw_yaml:
        return "mixed", keys, values
    if saw_kv:
        return "kv", keys, values
    if saw_yaml:
        return "yaml", keys, values
    return "text", [], []


def answer_spans(row: dict | str) -> dict:
    """Key-name and value spans inside an assistant answer.

    JSON objects use the parsed dict keys/values, ``k=v;k=v`` lines are KV and
    ``k: v`` lines are YAML. Plain text has no key/value spans. Offsets are
    relative to the answer string so callers can shift them into the formatted
    row.
    """
    text = row.get("assistant", "") if isinstance(row, dict) else row
    text = str(text or "")
    parsed = _json_spans(text, 0)
    if parsed is not None:
        keys, values = parsed
        return {"text": text, "format": "json", "keys": keys,
                "values": values}
    fmt_name, keys, values = _structured_spans(text)
    return {"text": text, "format": fmt_name, "keys": keys, "values": values}


def _overlaps(span: tuple[int, int], candidates: list[tuple]) -> bool:
    start, end = span
    if end <= start:
        return False
    for candidate_start, candidate_end in candidates:
        if start < candidate_end and candidate_start < end:
            return True
    return False


def score_rows(model, tok, rows: list[dict]) -> dict:
    """Assistant-only loss for each row, plus an aggregate.

    Scored assistant tokens are split into ``key`` (overlaps an answer key
    name), ``value`` (overlaps an answer value) and ``syntax`` (everything
    else) when the tokenizer exposes offsets. ``content_loss`` keeps its
    alphanumeric-token meaning for backward compatibility.
    """
    assistant_id = tok.token_to_id("<|assistant|>")
    end_id = tok.token_to_id("<|end|>")
    if assistant_id is None or end_id is None:
        raise SystemExit("tokenizer needs <|assistant|> and <|end|> tokens")
    device = next(model.parameters()).device
    model.eval()
    total_nll = 0.0
    total_tokens = 0
    content_nll = 0.0
    content_tokens = 0
    key_nll = 0.0
    key_tokens = 0
    value_nll = 0.0
    value_tokens = 0
    syntax_nll = 0.0
    syntax_tokens = 0
    categories = False
    per_row = []
    with torch.no_grad():
        for index, row in enumerate(rows):
            text = fmt(row)
            encoding = tok.encode(text)
            ids = list(encoding.ids)
            offsets = getattr(encoding, "offsets", None)
            limit = int(getattr(model, "max_seq", 512)) + 1
            truncated = len(ids) > limit
            ids = ids[:limit]
            if offsets is not None:
                offsets = list(offsets)[:limit]
                if len(offsets) != len(ids):
                    offsets = None
            if len(ids) < 3:
                continue
            x = torch.tensor([ids[:-1]], dtype=torch.long, device=device)
            y = torch.tensor([ids[1:]], dtype=torch.long, device=device)
            mask = assistant_label_mask(y, assistant_id, end_id)
            count = int(mask.sum())
            if count == 0:
                continue
            logits = model(x)
            token_loss = F.cross_entropy(
                logits.reshape(-1, model.vocab), y.reshape(-1),
                ignore_index=-100, reduction="none")
            nll = float((token_loss * mask.reshape(-1)).sum())
            total_nll += nll
            total_tokens += count
            answer_start = len(f"<|user|> {row['user']} <|assistant|> ")
            spans = answer_spans(row) if offsets is not None else None
            key_spans, value_spans = [], []
            if spans is not None and text.startswith(
                    f"<|user|> {row['user']} <|assistant|> "):
                key_spans = [
                    (item["start"] + answer_start,
                     item["end"] + answer_start) for item in spans["keys"]]
                value_spans = [
                    (item["start"] + answer_start,
                     item["end"] + answer_start) for item in spans["values"]]
            if offsets is not None:
                categories = True
            row_content_nll = 0.0
            row_content_tokens = 0
            row_key_nll = 0.0
            row_key_tokens = 0
            row_value_nll = 0.0
            row_value_tokens = 0
            row_syntax_nll = 0.0
            row_syntax_tokens = 0
            for position in range(y.size(1)):
                if not bool(mask[0, position]):
                    continue
                token_text = tok.decode([int(y[0, position])])
                loss_value = float(token_loss[position])
                if any(char.isalnum() for char in token_text):
                    content_nll += loss_value
                    content_tokens += 1
                    row_content_nll += loss_value
                    row_content_tokens += 1
                token_span = None
                if offsets is not None:
                    token_index = position + 1
                    if token_index < len(offsets):
                        token_span = tuple(offsets[token_index])
                if token_span is not None and _overlaps(token_span, key_spans):
                    key_nll += loss_value
                    key_tokens += 1
                    row_key_nll += loss_value
                    row_key_tokens += 1
                elif token_span is not None and _overlaps(
                        token_span, value_spans):
                    value_nll += loss_value
                    value_tokens += 1
                    row_value_nll += loss_value
                    row_value_tokens += 1
                else:
                    syntax_nll += loss_value
                    syntax_tokens += 1
                    row_syntax_nll += loss_value
                    row_syntax_tokens += 1
            scored_row = {
                "index": index,
                "user": row["user"][:120],
                "assistant": row["assistant"][:120],
                "loss": nll / count,
                "tokens": count,
                "content_loss": (row_content_nll / row_content_tokens
                                 if row_content_tokens else None),
                "content_tokens": row_content_tokens,
                "key_loss": (row_key_nll / row_key_tokens
                             if row_key_tokens else None),
                "key_tokens": row_key_tokens,
                "value_loss": (row_value_nll / row_value_tokens
                               if row_value_tokens else None),
                "value_tokens": row_value_tokens,
                "syntax_loss": (row_syntax_nll / row_syntax_tokens
                                if row_syntax_tokens else None),
                "syntax_tokens": row_syntax_tokens,
                "truncated": truncated,
            }
            for key in ("family", "key_family"):
                if row.get(key):
                    scored_row[key] = row[key]
            per_row.append(scored_row)
    if total_tokens == 0:
        raise SystemExit("no assistant tokens scored")
    loss = total_nll / total_tokens
    content_loss = (content_nll / content_tokens if content_tokens else None)
    return {
        "examples": len(per_row),
        "tokens": total_tokens,
        "loss": loss,
        "ppl": math.exp(min(loss, 20.0)),
        "content_loss": content_loss,
        "content_ppl": (math.exp(min(content_loss, 20.0))
                        if content_loss is not None else None),
        "content_tokens": content_tokens,
        "key_loss": key_nll / key_tokens if key_tokens else None,
        "key_tokens": key_tokens,
        "value_loss": value_nll / value_tokens if value_tokens else None,
        "value_tokens": value_tokens,
        "syntax_loss": syntax_nll / syntax_tokens if syntax_tokens else None,
        "syntax_tokens": syntax_tokens,
        "categories": categories,
        "rows": per_row,
    }


def pack_documents(tok, docs: list[str]) -> torch.Tensor:
    ids = []
    for encoding in tok.encode_batch(docs):
        ids.extend(encoding.ids)
    return torch.tensor(ids, dtype=torch.int64)


def load_tokens(path: str | Path, limit: int = 0) -> torch.Tensor:
    try:
        tokens = torch.load(resolve_path(path), weights_only=True, mmap=True)
    except TypeError:
        tokens = torch.load(resolve_path(path), weights_only=True)
    tokens = tokens.to(torch.int64)
    return tokens[:limit] if limit else tokens


def fixed_windows(tokens: torch.Tensor, seq: int, count: int,
                  batch: int, seed: int, device) -> list[tuple]:
    """Deterministic evaluation windows over a packed token tensor."""
    seq = max(2, min(int(seq), len(tokens) - 1))
    high = len(tokens) - seq - 1
    if high <= 0:
        raise SystemExit("token stream is too short for an evaluation window")
    generator = torch.Generator().manual_seed(seed)
    windows = []
    for _ in range(count):
        starts = torch.randint(0, high, (batch,), generator=generator).tolist()
        xs = torch.stack([tokens[s:s + seq] for s in starts]).to(device)
        ys = torch.stack([tokens[s + 1:s + seq + 1] for s in starts]).to(device)
        windows.append((xs, ys))
    return windows


def evaluate_bpb(model, tok, batches) -> dict:
    """Bits-per-byte and token loss on fixed evaluation windows."""
    model.eval()
    nll = 0.0
    tokens = 0
    nbytes = 0
    with torch.no_grad():
        for x, y in batches:
            logits = model(x)
            nll += float(F.cross_entropy(
                logits.reshape(-1, model.vocab), y.reshape(-1),
                reduction="sum"))
            tokens += y.numel()
            for row in y:
                nbytes += len(tok.decode(row.tolist()).encode("utf-8"))
    loss = nll / max(tokens, 1)
    return {
        "loss": loss,
        "ppl": math.exp(min(loss, 20.0)),
        "bpb": nll / math.log(2) / max(nbytes, 1),
        "tokens": tokens,
        "bytes": nbytes,
    }


def evaluate_assistant(model, tok, batches) -> dict:
    """Loss on assistant turns only, matching the SFT training objective."""
    user_id = tok.token_to_id("<|user|>")
    assistant_id = tok.token_to_id("<|assistant|>")
    if user_id is None or assistant_id is None:
        return {}
    model.eval()
    nll = 0.0
    count = 0
    with torch.no_grad():
        for x, y in batches:
            logits = model(x)
            masked = mask_user_labels(y, user_id, assistant_id)
            nll += float(F.cross_entropy(
                logits.reshape(-1, model.vocab), masked.reshape(-1),
                ignore_index=-100, reduction="sum"))
            count += int((masked != -100).sum())
    if count == 0:
        return {}
    loss = nll / count
    return {
        "loss": loss,
        "ppl": math.exp(min(loss, 20.0)),
        "tokens": count,
    }


def adapter_metadata(adapter: str | Path) -> dict:
    """Read an adapter directory without applying it to a model."""
    adapter_dir = resolve_path(adapter)
    checkpoint_path = adapter_dir / "adapter.pt"
    config_path = adapter_dir / "config.json"
    if not checkpoint_path.is_file():
        raise FileNotFoundError(f"adapter.pt missing: {checkpoint_path}")
    checkpoint = torch.load(checkpoint_path, map_location="cpu",
                            weights_only=False)
    lora = checkpoint.get("lora", {})
    config = {}
    if config_path.is_file():
        config = json.loads(config_path.read_text(encoding="utf-8"))
    if not config:
        config = checkpoint.get("config", {}) or {}
    parameters = sum(int(value.numel()) for value in lora.values()
                     if torch.is_tensor(value))
    return {
        "path": adapter_dir.as_posix(),
        "config": config,
        "tensors": len(lora),
        "parameters": parameters,
        "files": sorted(path.name for path in adapter_dir.iterdir()
                        if path.is_file()),
    }


def check_adapter(base: str | Path, adapter: str | Path,
                  tokenizer: str | Path = "", device=None) -> dict:
    """Validate that an external adapter loads and runs with a base model."""
    base_dir = resolve_path(base)
    try:
        metadata = adapter_metadata(adapter)
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        return {"ok": False, "base": base_dir.as_posix(),
                "adapter": resolve_path(adapter).as_posix(),
                "error": f"{type(exc).__name__}: {exc}"}
    if metadata["tensors"] == 0 or metadata["parameters"] == 0:
        return {"ok": False, "base": base_dir.as_posix(),
                "adapter": resolve_path(adapter).as_posix(),
                "error": "adapter has no LoRA tensors",
                "metadata": metadata}
    try:
        model, tok = load_model(base, adapter, device=device,
                                tokenizer=tokenizer)
        lora_parameters = count_lora_params(model)
        if lora_parameters != metadata["parameters"]:
            raise ValueError(
                "adapter parameter mismatch: "
                f"metadata={metadata['parameters']} "
                f"model={lora_parameters}")
        assistant_id = tok.token_to_id("<|assistant|>")
        end_id = tok.token_to_id("<|end|>")
        if assistant_id is None or end_id is None:
            raise ValueError("tokenizer lacks assistant/end tokens")
        ids = tok.encode(
            "<|user|> adapter check <|assistant|> ok <|end|>").ids[:16]
        if len(ids) < 2:
            raise ValueError("tokenizer produced too few ids")
        tensor = torch.tensor([ids[:-1]], dtype=torch.long,
                              device=next(model.parameters()).device)
        with torch.no_grad():
            logits = model(tensor)
        result = {
            "ok": True,
            "base": base_dir.as_posix(),
            "adapter": resolve_path(adapter).as_posix(),
            "base_config": torch.load(
                base_dir / "model.pt", map_location="cpu",
                weights_only=False)["config"],
            "lora_parameters": count_lora_params(model),
            "logits_shape": list(logits.shape),
            **metadata,
        }
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        result = {
            "ok": False,
            "base": base_dir.as_posix(),
            "adapter": resolve_path(adapter).as_posix(),
            "error": f"{type(exc).__name__}: {exc}",
            "metadata": metadata,
        }
    return result
