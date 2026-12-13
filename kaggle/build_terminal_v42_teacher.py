"""Build the self-contained v42 Kaggle teacher kernel from the v38 harness.

Primary model is Qwen2.5-Coder-14B-Instruct-AWQ (4-bit AWQ); the loader falls
back to Qwen2.5-Coder-7B-Instruct in 4-bit nf4 if autoawq or the 14B load
fails. The kernel is generated locally and is not pushed or run here.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KERNEL = Path(__file__).resolve().parent / "terminal_v42_teacher"
TASKS_ROOT = ROOT / "data" / "terminal_tool_v42" / "tasks"
SOURCE = Path(__file__).with_name("terminal_v38_teacher") / "teacher.py"
PLAN = ROOT / "data" / "terminal_tool_v42" / "PLAN.md"

DOCSTRING = '''"""Kaggle T4 teacher run for the frozen v42 multi-line terminal tasks.

Twelve fresh code-repair tasks need a loop, conditional, recursion or
accumulator rewrite rather than a one-line literal swap. Primary teacher:
Qwen/Qwen2.5-Coder-14B-Instruct-AWQ in 4-bit AWQ. Fallback:
Qwen/Qwen2.5-Coder-7B-Instruct in 4-bit nf4. The v38 forced-inspection harness
is preserved: ``cat buggy.py`` plus ``cat test_buggy.py`` are executed as setup
observations, every turn is exactly one fenced bash command, commands run with
a 30 second timeout, at most 8 turns are allowed, and a hidden pytest run after
every turn records success. Every trajectory, including failures, is kept. The
kernel needs no dataset.
"""'''

LOADER = '''def load_teacher() -> tuple[object, object, dict]:
    import torch
    from transformers import (AutoModelForCausalLM, AutoTokenizer,
                              BitsAndBytesConfig)

    info = {
        "model_requested": REQUESTED_MODEL,
        "model": None,
        "fallback_used": False,
        "fallback_reason": None,
        "quantization": None,
        "load_backend": None,
    }
    errors = []

    def awq_ready() -> bool:
        try:
            import awq  # noqa: F401
            return True
        except Exception:
            return False

    def install_awq() -> bool:
        if awq_ready():
            return True
        try:
            print("autoawq missing; attempting pip install", flush=True)
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", "-q", "--no-deps",
                "autoawq",
            ], timeout=600)
        except Exception as exc:
            errors.append(f"autoawq install: {type(exc).__name__}: {exc}"
                          [:1500])
            print("autoawq install failed:", exc, flush=True)
            return False
        return awq_ready()

    if install_awq():
        try:
            print(f"loading {REQUESTED_MODEL} (4-bit AWQ)", flush=True)
            tokenizer = AutoTokenizer.from_pretrained(
                REQUESTED_MODEL, trust_remote_code=True)
            model = AutoModelForCausalLM.from_pretrained(
                REQUESTED_MODEL, device_map="auto",
                torch_dtype=torch.float16, trust_remote_code=True,
                low_cpu_mem_usage=True)
            model.eval()
            info.update({
                "model": REQUESTED_MODEL,
                "quantization": "4-bit AWQ (int4, fp16 compute)",
                "load_backend": "autoawq",
            })
            print(f"loaded {REQUESTED_MODEL}", flush=True)
            return tokenizer, model, info
        except Exception as exc:
            message = f"{REQUESTED_MODEL}: {type(exc).__name__}: {exc}"
            errors.append(message[:1500])
            print("AWQ load failed:", message, flush=True)
            gc.collect()
            try:
                torch.cuda.empty_cache()
            except Exception:
                pass
    else:
        errors.append("autoawq unavailable; skipped 14B-AWQ")

    try:
        print(f"loading {FALLBACK_MODEL} (4-bit nf4)", flush=True)
        tokenizer = AutoTokenizer.from_pretrained(FALLBACK_MODEL)
        quantization = BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_use_double_quant=True)
        model = AutoModelForCausalLM.from_pretrained(
            FALLBACK_MODEL, quantization_config=quantization,
            device_map="auto", low_cpu_mem_usage=True)
        model.eval()
        info.update({
            "model": FALLBACK_MODEL,
            "fallback_used": True,
            "fallback_reason": " | ".join(errors)[:2000],
            "quantization": "4-bit nf4 (double quant, float16 compute)",
            "load_backend": "bitsandbytes-nf4",
        })
        print(f"loaded {FALLBACK_MODEL}", flush=True)
        return tokenizer, model, info
    except Exception as exc:
        message = f"{FALLBACK_MODEL}: {type(exc).__name__}: {exc}"
        errors.append(message[:1500])
        print("fallback load failed:", message, flush=True)
        gc.collect()
        try:
            torch.cuda.empty_cache()
        except Exception:
            pass
    raise RuntimeError("no teacher model could be loaded: " +
                       " | ".join(errors))'''

META = {
    "id": "gkhanava/atom-zero-v42-teacher-14b-awq",
    "title": "atom-zero-v42-teacher-14b-awq",
    "code_file": "teacher.py",
    "language": "python",
    "kernel_type": "script",
    "is_private": True,
    "enable_gpu": True,
    "enable_internet": True,
    "dataset_sources": [],
    "competition_sources": [],
    "kernel_sources": [],
}


def main() -> int:
    tasks: dict[str, dict[str, str]] = {}
    for directory in sorted(TASKS_ROOT.iterdir()):
        if not directory.is_dir():
            continue
        files = {}
        for filename in ("buggy.py", "test_buggy.py", "fixed.py"):
            path = directory / filename
            if not path.is_file():
                raise SystemExit(f"missing {path}")
            files[filename] = path.read_text(encoding="utf-8")
        tasks[directory.name] = files
    if len(tasks) != 12:
        raise SystemExit(f"expected 12 tasks, found {len(tasks)}")

    source = SOURCE.read_text(encoding="utf-8")
    if not source.startswith('"""'):
        raise SystemExit("v38 source does not start with a docstring")
    source = re.sub(r'^""".*?"""', DOCSTRING, source, count=1, flags=re.S)

    old_constants = ('REQUESTED_MODEL = "Qwen/Qwen2.5-Coder-7B-Instruct"\n'
                     'FALLBACK_MODEL = "Qwen/Qwen2.5-Coder-3B-Instruct"')
    new_constants = ('REQUESTED_MODEL = "Qwen/Qwen2.5-Coder-14B-Instruct-AWQ"\n'
                     'FALLBACK_MODEL = "Qwen/Qwen2.5-Coder-7B-Instruct"')
    if source.count(old_constants) != 1:
        raise SystemExit("could not find the model constants")
    source = source.replace(old_constants, new_constants)

    loader_pattern = (r"def load_teacher\(\) -> tuple\[object, object, dict\]:"
                      r".*?\n\n\ndef teacher_generate")
    source, count = re.subn(loader_pattern,
                            lambda _: LOADER + "\n\n\ndef teacher_generate",
                            source, count=1, flags=re.S)
    if count != 1:
        raise SystemExit("could not replace load_teacher")

    old_info = '''    load_info = {
        "model_requested": REQUESTED_MODEL,
        "model": None,
        "fallback_used": False,
        "fallback_reason": None,
    }'''
    new_info = '''    load_info = {
        "model_requested": REQUESTED_MODEL,
        "model": None,
        "fallback_used": False,
        "fallback_reason": None,
        "quantization": None,
        "load_backend": None,
    }'''
    if source.count(old_info) != 1:
        raise SystemExit("could not find the main load_info block")
    source = source.replace(old_info, new_info)

    old_row_quant = ('            "quantization": "4-bit nf4 '
                     '(double quant, float16 compute)",\n'
                     '            "decoding": "greedy",')
    new_row_quant = ('            "quantization": load_info.get("quantization"),\n'
                     '            "load_backend": load_info.get("load_backend"),\n'
                     '            "decoding": "greedy",')
    if source.count(old_row_quant) != 1:
        raise SystemExit("could not find the row quantization field")
    source = source.replace(old_row_quant, new_row_quant)

    old_summary_quant = ('        "quantization": "4-bit nf4 '
                         '(double quant, float16 compute)",\n'
                         '        "decoding": "greedy (do_sample=False)",')
    new_summary_quant = ('        "quantization": load_info.get("quantization"),\n'
                         '        "load_backend": load_info.get("load_backend"),\n'
                         '        "decoding": "greedy (do_sample=False)",')
    if source.count(old_summary_quant) != 1:
        raise SystemExit("could not find the summary quantization field")
    source = source.replace(old_summary_quant, new_summary_quant)

    embedded = json.dumps(tasks, indent=2, ensure_ascii=False)
    pattern = r"TASKS = \{.*?\n\}\nTASK_BUNDLE_SHA256"
    replacement = "TASKS = " + embedded + "\nTASK_BUNDLE_SHA256"
    source, count = re.subn(pattern, lambda _: replacement, source, count=1,
                            flags=re.S)
    if count != 1:
        raise SystemExit("could not replace the embedded TASKS block")
    for required in ("SEED_INSPECT", "MAX_TURNS = 8",
                     "COMMAND_TIMEOUT = 30",
                     "Qwen/Qwen2.5-Coder-14B-Instruct-AWQ",
                     "Qwen/Qwen2.5-Coder-7B-Instruct", "autoawq",
                     "BitsAndBytesConfig"):
        if required not in source:
            raise SystemExit(f"missing required harness piece: {required}")

    bundle = hashlib.sha256(
        json.dumps(tasks, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    KERNEL.mkdir(parents=True, exist_ok=True)
    (KERNEL / "teacher.py").write_text(
        source, encoding="utf-8", newline="\n")
    (KERNEL / "kernel-metadata.json").write_text(
        json.dumps(META, indent=2) + "\n", encoding="utf-8", newline="\n")
    size = (KERNEL / "teacher.py").stat().st_size
    source_sha = hashlib.sha256(
        (KERNEL / "teacher.py").read_bytes()).hexdigest()

    if PLAN.is_file():
        text = PLAN.read_text(encoding="utf-8")
        marker = "## Kernel source"
        if marker in text:
            text = text.split(marker)[0].rstrip() + "\n"
        text += ("\n## Kernel source\n\n"
                 f"- `kaggle/terminal_v42_teacher/teacher.py`\n"
                 f"- size: {size:,} bytes\n"
                 f"- source SHA-256: `{source_sha}`\n"
                 f"- embedded task bundle SHA-256: `{bundle}`\n"
                 "- kernel id: `gkhanava/atom-zero-v42-teacher-14b-awq`\n"
                 "- primary model: `Qwen/Qwen2.5-Coder-14B-Instruct-AWQ`, "
                 "4-bit AWQ\n"
                 "- fallback model: `Qwen/Qwen2.5-Coder-7B-Instruct`, "
                 "4-bit nf4\n"
                 "- forced seeds: `cat buggy.py`, `cat test_buggy.py`\n"
                 "- limits: 8 turns, 30 second timeout, hidden pytest\n"
                 "- GPU and internet enabled; no dataset sources\n\n"
                 "Not pushed or run. Do not push or run until explicitly "
                 "scheduled.\n")
        PLAN.write_text(text, encoding="utf-8", newline="\n")

    print(f"tasks: {len(tasks)}")
    print(f"names: {sorted(tasks)}")
    print(f"bundle_sha256: {bundle}")
    print(f"teacher.py bytes: {size}")
    print(f"teacher.py sha256: {source_sha}")
    print(f"wrote: {KERNEL / 'teacher.py'}")
    print(f"wrote: {KERNEL / 'kernel-metadata.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
