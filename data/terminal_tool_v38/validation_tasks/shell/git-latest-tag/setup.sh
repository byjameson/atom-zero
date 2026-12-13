#!/usr/bin/env bash
set -eu
rm -rf .git
git init -q
git config user.email "eval@example.com"
git config user.name "Eval"
printf 'hello\n' > app.txt
git add app.txt
git commit -qm "initial"
git tag v1.0
printf 'world\n' >> app.txt
git add app.txt
git commit -qm "second"
git tag v2.0
