"""DAgger-lite: query the 3B teacher on the 1.5B student's own states.

Input states are the prompts from the v44 student's v45 rollout (including
looping/failed states). For every unique state the 3B teacher (v41 + hint
SYSTEM already embedded in the prompt) produces one fenced command. The output
rows are (student state -> teacher action) pairs for supervised training.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.generate_teacher_loop_v37 import (  # noqa: E402
    parse_fenced, teacher_generate)

STUDENT = (ROOT / "data" / "terminal_tool_v44" / "rollout_v45_holdout"
           / "transcripts.jsonl")
OUT_DIR = ROOT / "data" / "terminal_tool_v49"
FENCE = "```bash\n{command}\n```"


def read_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--student-transcripts", default=str(STUDENT))
    parser.add_argument("--model", default="Qwen/Qwen2.5-Coder-3B-Instruct")
    parser.add_argument("--adapter", default=str(
        ROOT / "tmp" / "hf_v41" / "v41_3b" / "adapter"))
    parser.add_argument("--out-dir", default=str(OUT_DIR))
    parser.add_argument("--max-new", type=int, default=192)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args(argv)

    student_path = Path(args.student_transcripts)
    rows = read_rows(student_path)

    states: list[dict] = []
    seen: set[str] = set()
    student_actions: dict[str, str | None] = {}
    for row in rows:
        for step in row["steps"]:
            prompt = step["prompt"]
            if prompt in seen:
                continue
            seen.add(prompt)
            student_actions[prompt] = step.get("parsed_command")
            states.append({"task": row["task"], "turn": step["turn"],
                           "prompt": prompt})
    if args.limit:
        states = states[:args.limit]

    import torch
    from transformers import (AutoModelForCausalLM, AutoTokenizer,
                              BitsAndBytesConfig)
    from peft import PeftModel

    tokenizer = AutoTokenizer.from_pretrained(args.model)
    quantization = BitsAndBytesConfig(
        load_in_4bit=True, bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_use_double_quant=True)
    model = AutoModelForCausalLM.from_pretrained(
        args.model, quantization_config=quantization, device_map="auto")
    model = PeftModel.from_pretrained(model, args.adapter)
    model.eval()

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    dagger: list[dict] = []
    stats = {"states": len(states), "kept": 0, "parse_errors": 0,
             "changed": 0, "same": 0}
    for index, state in enumerate(states, 1):
        raw = teacher_generate(model, tokenizer, state["prompt"],
                               args.max_new, 0.0)
        command, error, extra, outside = parse_fenced(raw)
        if command is None or error or extra or outside:
            stats["parse_errors"] += 1
            continue
        student = student_actions.get(state["prompt"])
        if student is not None and " ".join(student.split()) == \
                " ".join(command.split()):
            stats["same"] += 1
        else:
            stats["changed"] += 1
        dagger.append({
            "messages": [
                {"role": "user", "content": state["prompt"]},
                {"role": "assistant", "content": FENCE.format(command=command)},
            ],
            "source": "dagger_3b_v41",
            "task": state["task"],
            "turn": state["turn"],
        })
        stats["kept"] += 1
        if index % 10 == 0:
            print(f"{index}/{len(states)} kept={stats['kept']} "
                  f"parse_errors={stats['parse_errors']}", flush=True)

    path = out / "dagger_rows.jsonl"
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n"
                            for row in dagger), encoding="utf-8", newline="\n")
    manifest = {
        "version": "v49-dagger",
        "student_transcripts": rel(student_path),
        "student_transcripts_sha256": sha256(student_path),
        "teacher_model": args.model,
        "teacher_adapter": args.adapter,
        "teacher_adapter_sha256": hashlib.sha256(
            (Path(args.adapter) / "adapter_model.safetensors").read_bytes()
        ).hexdigest() if (Path(args.adapter)
                          / "adapter_model.safetensors").is_file() else None,
        "max_new_tokens": args.max_new,
        "states_total": len(states),
        **stats,
        "path": rel(path),
        "sha256": sha256(path),
    }
    (out / "dagger_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
