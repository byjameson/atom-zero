# instruction_verifier CLI crashes with NameError because ROOT is undefined

`main` in `src/atomzero/instruction_verifier.py` builds data paths under the
global name `ROOT`, but the packaged module never defines `ROOT` (the research
copy defines its own root at module scope). Running the CLI with `--holdout` or
`--train` raises `NameError: name 'ROOT' is not defined` before any report is
produced, so both scoring paths are unusable.

Define the repository root inside `main` from `Path(__file__).resolve()
.parents[2]` (the module lives at `src/atomzero/instruction_verifier.py`) right
before the `report = {}` initialization, and keep the rest of `main` and
`parse_accuracy` behavior unchanged. With the fix, `main(["--holdout", "37"])`
and `main(["--train"])` return 0 and produce report entries from `data/`.
