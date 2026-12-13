#!/usr/bin/env bash
set -eu
git init -q
git config user.email "eval@example.com"
git config user.name "Eval"
printf 'hello\n' > app.txt
git add app.txt
git commit -qm "initial"
git branch -M main
