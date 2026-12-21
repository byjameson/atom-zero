"""Interactive chat CLI for the HF 1.5B tier.

    atomzero-chat
    atomzero-chat --adapter byjameson/atom-zero-1.5b-chat-identity-lora
    atomzero-chat --prompt "hello"

4.5 ships identity-only. The research safety router is not part of this CLI or
the package; see ``docs/CHAT_SAFETY_ROUTER.md``.
"""
from __future__ import annotations

import argparse
import sys

from atomzero.hf_backend import ATOMZERO_SYSTEM, HFBackend

__all__ = ["build_parser", "reply", "main"]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="atomzero-chat",
        description="Chat with the Atom Zero 1.5B HF tier.")
    parser.add_argument(
        "--model", default="byjameson/atom-zero-1.5b",
        help="base model directory or Hugging Face repo id")
    parser.add_argument(
        "--adapter", default="",
        help="optional LoRA adapter directory or Hugging Face repo id")
    parser.add_argument("--device", default=None,
                        help="cuda, cuda:0 or cpu; auto-detected by default")
    parser.add_argument("--max-new", type=int, default=128)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--top-p", type=float, default=0.9)
    parser.add_argument("--system", default=ATOMZERO_SYSTEM)
    parser.add_argument(
        "--prompt", default="",
        help="answer one prompt and exit instead of starting a REPL")
    return parser


def reply(backend, messages,
          temperature: float = 0.0, top_p: float = 0.9) -> str:
    """Return one model answer for the transcript."""
    return backend.chat(
        messages, max_new=backend.max_new,
        temperature=temperature, top_p=top_p)


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    backend = HFBackend(
        args.model, device=args.device, max_new=args.max_new,
        system=args.system, adapter_dir=args.adapter or None)

    if args.prompt:
        print(reply(
            backend, [{"role": "user", "content": args.prompt}],
            temperature=args.temperature, top_p=args.top_p))
        return 0

    messages: list[dict] = []
    print("Atom Zero chat. Type 'exit' to quit.")
    while True:
        try:
            text = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not text:
            continue
        if text.lower() in {"exit", "quit"}:
            return 0
        messages.append({"role": "user", "content": text})
        if len(messages) > 11:
            messages = messages[-11:]
        answer = reply(
            backend, messages, temperature=args.temperature,
            top_p=args.top_p)
        print(f"atom> {answer}")
        messages.append({"role": "assistant", "content": answer})
        if len(messages) > 12:
            messages = messages[-12:]


if __name__ == "__main__":
    raise SystemExit(main())
