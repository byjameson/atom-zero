"""Minimal Harbor agent for Atom Zero's plain-text chat endpoint.

Harbor normally expects tool-calling agents. This adapter asks the local Atom
Zero endpoint for exactly one bash command per turn and executes it through the
task environment. It is an evaluation adapter, not a product claim.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import time
from pathlib import Path

import httpx

from harbor.agents.base import BaseAgent
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext

SYSTEM = """You are Atom Zero, a terminal agent.
Respond with exactly one bash command for the next step.
Put the command inside a ```bash fenced block, with no other text.
Inspect files and run tests before editing. When the task is complete, run:
echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT
Do not use network access. Never use placeholders such as "$@" or "<path>";
use discovered real paths."""

HEREDOC_HINT = """First inspect the repository: list files, read the relevant sources
and tests, and run the test command. Only after that, when a fix changes more
than one line, rewrite the whole file with a quoted heredoc:
cat > <file> <<'PY'
<entire corrected file>
PY
Prefer one complete rewrite over several sed edits when two or more lines must
change, and run the tests again after the rewrite."""

SCAFFOLD = os.environ.get("ATOMZERO_SCAFFOLD") == "1"
SCAFFOLD_COMMANDS = (
    "ls -la",
    "find . -maxdepth 2 -type f | head -40",
)

MAX_TURNS = 8
COMMAND_TIMEOUT = 120
MAX_NEW = int(os.environ.get("ATOMZERO_MAX_NEW", "768"))


def extract_command(text: str) -> str | None:
    matches = re.findall(r"```(?:bash|sh)?\s*\n?(.*?)```", text,
                         re.DOTALL | re.IGNORECASE)
    if matches:
        command = matches[0].strip()
    else:
        command = text.strip()
        if not command or command.startswith(("I ", "We ", "The ", "Here")):
            return None
    if command.startswith("$ "):
        command = command[2:].strip()
    return command or None


class AtomZeroAgent(BaseAgent):
    @staticmethod
    def name() -> str:
        return "atomzero"

    def version(self) -> str | None:
        return "4.13.0"

    async def setup(self, environment: BaseEnvironment) -> None:
        return None

    async def run(self, instruction: str, environment: BaseEnvironment,
                  context: AgentContext) -> None:
        base_url = (os.environ.get("ATOMZERO_BASE_URL")
                    or self._base_url
                    or "http://192.168.121.1:8000/v1").rstrip("/")
        if not base_url.endswith("/v1"):
            base_url += "/v1"
        system = SYSTEM
        if os.environ.get("ATOMZERO_HEREDOC_HINT") == "1":
            system = SYSTEM + "\n" + HEREDOC_HINT
        model = self.model_name or "atomzero"
        history: list[str] = []
        transcript: list[str] = []
        input_tokens = 0
        output_tokens = 0
        started = time.time()
        if SCAFFOLD:
            for command in SCAFFOLD_COMMANDS:
                safe = ("timeout 30s bash -c "
                        + shlex.quote(command) + " < /dev/null")
                try:
                    result = await environment.exec(
                        safe, timeout_sec=COMMAND_TIMEOUT)
                    return_code = result.return_code
                    output = (result.stdout or "") + (result.stderr or "")
                except Exception as exc:
                    return_code = 124
                    output = (f"scaffold failed: "
                              f"{type(exc).__name__}: {exc}")
                output = output[-3000:]
                transcript.append(f"--- scaffold command ---\n{command}")
                transcript.append(
                    f"--- output (exit {return_code}) ---\n{output}")
                history.append(f"Command:\n{command}\nOutput:\n{output}")
        async with httpx.AsyncClient(timeout=600.0) as client:
            for turn in range(MAX_TURNS):
                prompt = system + "\n\nTask:\n" + instruction.strip()
                if history:
                    prompt += "\n\nPrevious steps:\n" + "\n\n".join(history[-6:])
                prompt += "\n\nAssistant:"
                response = await client.post(
                    f"{base_url}/chat/completions",
                    json={"model": model,
                          "messages": [{"role": "user", "content": prompt}],
                          "max_tokens": MAX_NEW, "temperature": 0.0})
                response.raise_for_status()
                payload = response.json()
                usage = payload.get("usage") or {}
                input_tokens += int(usage.get("prompt_tokens") or 0)
                output_tokens += int(usage.get("completion_tokens") or 0)
                text = payload["choices"][0]["message"]["content"]
                transcript.append(f"--- turn {turn} model ---\n{text}")
                command = extract_command(text)
                if not command:
                    history.append("Your previous reply had no bash command. "
                                   "Reply with one ```bash command```.")
                    transcript.append("--- no command parsed ---")
                    continue
                transcript.append(f"--- command ---\n{command}")
                safe = ("timeout 30s bash -c "
                        + shlex.quote(command) + " < /dev/null")
                try:
                    result = await environment.exec(
                        safe, timeout_sec=COMMAND_TIMEOUT)
                    return_code = result.return_code
                    output = (result.stdout or "") + (result.stderr or "")
                except Exception as exc:
                    return_code = 124
                    output = f"command failed or timed out: {type(exc).__name__}: {exc}"
                output = output[-3000:]
                transcript.append(f"--- output (exit {return_code}) ---\n"
                                  f"{output}")
                history.append(f"Command:\n{command}\nOutput:\n{output}")
                if command.strip() == \
                        "echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT":
                    break
        context.n_input_tokens = input_tokens
        context.n_output_tokens = output_tokens
        context.metadata = {
            "agent": "atomzero",
            "version": "4.13.0",
            "commands": sum(1 for line in transcript
                            if line.startswith("--- command ---")),
            "elapsed_sec": round(time.time() - started, 1),
        }
        log = Path(self.logs_dir) / "atomzero.txt"
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text("\n\n".join(transcript), encoding="utf-8")
