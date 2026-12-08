"""Single source of truth for the code-model prompts.

The dense 287M SFT and the 1.5B code LoRA are trained on the **file-fix**
format. Chat control models can also use the "write a function" format, but
the training-distribution prompt must not drift between training and eval.
"""
from __future__ import annotations


def file_fix_prompt(target_file: str, current: str,
                    tests: str = "", last_error: str = "none") -> str:
    return (
        "Fix this Python file so the tests pass. Return only the "
        "complete fixed file in one Python code block.\n\n"
        f"File: {target_file}\n{current}\n\n"
        f"Tests:\n{tests or 'not available'}\n\n"
        f"Test failure:\n{last_error or 'none'}"
    )


def generate_prompt(doc: str, signature: str) -> str:
    return (
        "Write a Python function for this task.\n"
        f"{doc}\n"
        f"Signature: {signature}\n"
        "Return only the complete function code in one Python code block."
    )
