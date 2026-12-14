from pathlib import Path

from research.cava_function_agent import add_method, extract_function, focus_code

text = Path("src/atomzero/sandbox.py").read_text(encoding="utf-8")
focused = focus_code(text, "run_command")
assert "def run_command" in focused
assert len(focused) < len(text), (len(focused), len(text))
assert "def run_tests" not in focused

raw = (
    "Here is the fix.\n\n"
    "def run_command(worktree, *, command=None, timeout=900, env=None):\n"
    "    return {'duration_ms': 1}\n\n"
    "Hope this helps."
)
source, imports = extract_function(raw, "run_command")
assert "duration_ms" in source
assert "Hope this helps" not in source

class_text = "class A:\n    def x(self):\n        return 1\n"
new_text = add_method(class_text, "A", "y", "def y(self):\n    return 2\n")
assert "def y(self):" in new_text
assert "    def y(self):" in new_text

method_source, _ = extract_function(
    "def y(self):\n    return 2\n", "y")
assert method_source.startswith("def y")

print("offline function-agent checks passed")
print("focused chars", len(focused), "full file chars", len(text))
